import unittest
import json
import http.client
import threading
from unittest.mock import patch
from contextlib import closing
import editor
import bridge
import smoke


class TestProjection(unittest.TestCase):
    def test_protected(self):
        for a, b in [
            (
                "Only run tests/test_orders.py then stop",
                "Only run test/test_orders.py then stop",
            ),
            ("Use foo_id not fooId", "Use fooId not foo_id"),
            ("Can we do this?", "Can we do this."),
            ("Do not push to production", "Push to production"),
            ("Keep --dry-run and 2026-12-15", "Keep --dry and 2026-12-16"),
            ("Only use GitHub and Qwen", "Only use Github and qwen"),
            ("Leave v1.2.3 at ./tools/foo.js", "Leave v1.2.3 at ./tools/foo.js."),
            ("The value is 12345", "The value is 12"),
            (
                "First check with me before deploying anything to production",
                "Deploy now!",
            ),
            ("Leave the branch alone", '{"transcript":"Leave the branch alone"}'),
            (
                "Do not run git push without my approval",
                "Do not run git push. Without my approval",
            ),
            ("Do not push anything now", "Do not. Push anything now"),
        ]:
            with self.subTest(a=a), patch.object(editor, "propose", return_value=b):
                out = editor.edit(a)[0]
                self.assertEqual(out, a)

    def test_lexicon(self):
        for a, b in [
            ("um check super base database", "check Supabase database"),
            ("in get hub actions", "in GitHub actions"),
            ("a quinn model", "a Qwen model"),
            ("check cloud code and codex", "check Claude Code and codex"),
        ]:
            self.assertEqual(editor.prepare(a), b)
        for s in [
            "My friend Quinn just called",
            "use a super base layer",
            "we need a cloud code review",
            "git hub is ambiguous",
            'Quote "super base database" literally',
            "I meant get hub actions",
            "use /a/get hub actions",
            "super base databases",
        ]:
            self.assertEqual(editor.prepare(s), s)

    def test_literal(self):
        with patch.object(editor, "propose", side_effect=AssertionError):
            for t in [
                "stop",
                "yes",
                "do not",
                'leave this "as is"',
                "use `rm` as a word",
                "keep\nmy lines",
                "x " * 2200,
            ]:
                self.assertEqual(editor.edit(t)[0], t)

    def test_style(self):
        self.assertEqual(
            editor.project(
                "can you look at this do not commit",
                "Can you look at this? Do not commit.",
            ),
            "Can you look at this? Do not commit.",
        )
        self.assertEqual(
            editor.project("don't run the tests", "Don't run the tests."),
            "Don't run the tests.",
        )
        # A statement never becomes a question, and no line breaks are inserted.
        self.assertEqual(
            editor.project(
                "the API is down can you help", "The API is down?\n\nCan you help?"
            ),
            "The API is down can you help",
        )
        self.assertEqual(
            editor.project(
                "I think the API is down can you help",
                "I think the API is down. Can you help?",
            ),
            "I think the API is down. Can you help?",
        )

    def test_review_regressions(self):
        for a, b in [
            ("do not deploy", "Do not deploy?"),
            ("the API is down", "The API is down?"),
            ("Can you check? Do not merge", "Can you check? Do not merge?"),
            ("don't ship to production", "Don't ship to production?"),
            ("run the test", "Run the test?"),
        ]:
            with self.subTest(a=a):
                self.assertEqual((editor.project(a, b) or a).count("?"), a.count("?"))
        for a in ["don't", "can’t", "won't", "cannot", "never", "not", "without"]:
            with self.subTest(a=a):
                s = a + " deploy changes"
                out = editor.project(s, a + ". Deploy changes") or s
                self.assertEqual(out.lower(), s)
        for s in [
            "Quinn models the data",
            "Quinn modelled that in clay",
            "I spoke with Quinn backstage",
            "um is a unit symbol",
            "set the project name to super base database",
        ]:
            self.assertEqual(editor.prepare(s), s)
        t = "do not proceed wait for approval"
        self.assertNotIn(
            "\n", editor.project(t, "Do not proceed.\n\nWait for approval.") or t
        )

    def test_boundaries(self):
        self.assertEqual(
            editor.project("run git checkout main", "Run git checkout main."),
            "Run git checkout main",
        )
        self.assertEqual(
            editor.project("we should not deploy", "We should. Not deploy."),
            "We should not deploy.",
        )
        self.assertEqual(
            editor.project(
                "do not proceed wait for approval",
                "Do not proceed.\n\nWait for approval.",
            ),
            "Do not proceed. Wait for approval.",
        )
        # A changed or added word discards every hint.
        self.assertIsNone(editor.project("check the logs", "Check the server logs."))

    def test_approval_condition_stays_attached(self):
        for word in ("after", "once", "before", "if", "unless", "until"):
            raw = f"ship it {word} I approve the PR let me know"
            for proposed in (
                f"Ship it. {word.capitalize()} I approve the PR, let me know.",
                f"Ship it {word}. I approve the PR, let me know.",
            ):
                with self.subTest(proposed=proposed):
                    self.assertIn(f"it {word} I approve", editor.project(raw, proposed))

    def test_finish(self):
        for data in [
            {},
            {"message": {"content": "x"}, "done": True, "done_reason": "length"},
            {
                "message": {"thinking": "x", "content": "yes"},
                "done": True,
                "done_reason": "stop",
            },
        ]:
            with patch("editor.http.client.HTTPConnection") as m:
                r = m.return_value.getresponse.return_value
                r.status = 200
                r.read.return_value = json.dumps(data).encode()
                self.assertEqual(
                    editor.edit("please use the super base database"),
                    ("please use the super base database", "unavailable"),
                )


class TestBridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = bridge.Server((bridge.HOST, 0), bridge.Handler)
        cls.port = cls.s.server_port
        cls.worker = threading.Thread(target=cls.s.serve_forever, daemon=True)
        cls.worker.start()

    @classmethod
    def tearDownClass(cls):
        cls.s.shutdown()
        cls.s.server_close()
        cls.worker.join()

    def test_transport(self):
        for stream in (True, False):
            with patch("editor.propose", return_value="Can you check the server?"):
                self.assertEqual(
                    smoke.query("can you check the server", stream, self.port),
                    ("Can you check the server?", "edited"),
                )

    def test_outage(self):
        for error in (ConnectionRefusedError(), TimeoutError(), ValueError()):
            with patch("editor.propose", side_effect=error):
                t = "Check the get hub repo"
                self.assertEqual(smoke.query(t, True, self.port), (t, "unavailable"))
        with bridge.BUSY:
            self.assertEqual(
                smoke.query("do not merge", True, self.port), ("do not merge", "busy")
            )

    def test_bad_input(self):
        for payload in [
            {},
            dict(model=bridge.NAME, messages=[]),
            dict(model="wrong", messages=[]),
            dict(model=bridge.NAME, messages=[1, 2]),
        ]:
            with closing(
                http.client.HTTPConnection(bridge.HOST, self.port, timeout=3)
            ) as c:
                c.request(
                    "POST",
                    "/v1/chat/completions",
                    json.dumps(payload),
                    {"Content-Type": "application/json"},
                )
                self.assertEqual(c.getresponse().status, 400)

    def post(self, payload):
        with closing(
            http.client.HTTPConnection(bridge.HOST, self.port, timeout=3)
        ) as c:
            c.request(
                "POST",
                "/v1/chat/completions",
                json.dumps(payload),
                {"Content-Type": "application/json"},
            )
            return c.getresponse().status

    def test_probe_busy(self):
        probe = dict(model=bridge.NAME, messages=[dict(role="user", content="test")])
        with patch("bridge.propose", side_effect=AssertionError), bridge.BUSY:
            self.assertEqual(self.post(probe), 503)
        with patch("bridge.propose", return_value="ok") as m:
            self.assertEqual(self.post(probe), 200)
            self.assertEqual(m.call_args.args[2], editor.PROBE_TIMEOUT)

    def test_surrogate(self):
        payload = smoke.request("check the \ud800 logs")
        self.assertEqual(self.post(payload), 400)


class TestSettings(unittest.TestCase):
    def test_engineering_hotkey(self):
        import install

        left = dict(
            kind="keyboard", keyCode=58, modifierFlagsRawValue=0, modifierKeyCodes=[58]
        )
        self.assertEqual(install.SHORTCUT, left)
        self.assertTrue(install.conflict(left))
        self.assertTrue(install.conflict(dict(keyCode=58, modifierFlagsRawValue=0)))
        self.assertTrue(install.conflict(dict(keyCode=55, modifierKeyCodes=[55, 58])))
        self.assertFalse(install.conflict(dict(keyCode=61, modifierFlagsRawValue=0)))
        self.assertFalse(
            install.conflict(dict(keyCode=7, modifierFlagsRawValue=1 << 19))
        )
        for name in ("AutoSendDictationShortcuts", "PrimaryDictationShortcuts"):
            with self.assertRaisesRegex(RuntimeError, "shortcut used"):
                install.added(dict(self.raw, **{name: [left]}), 1.0)

    def test_merge_undo(self):
        import install

        original = {
            "SelectedDictationPromptID": "__FLUID_1__",
            "SecondaryDictationPromptOff": True,
            "DictationPromptProfiles": [{"id": "old", "name": "Old"}],
            "VerifiedProviderFingerprints": {"fluid-1": "untouched"},
            "AvailableModelsByProvider": {"other": ["value"]},
        }
        raw = install.encode(original)
        new = install.added(raw, 1800000000.0)
        install.validate(new, raw)
        new.update(
            PromptModeSelectedPromptID=install.ID, SecondaryDictationPromptOff=False
        )
        self.assertEqual(install.decode(install.removed(new, raw)), original)
        with self.assertRaises(RuntimeError):
            install.added(new, 1800000001.0)
        for name in [
            "SpokenSendEnabled",
            "PromptModeShortcutEnabled",
            "DictationPromptOff",
        ]:
            with self.assertRaises(RuntimeError):
                install.added(dict(raw, **{name: True}), 1800000000.0)
        with self.assertRaises(RuntimeError):
            install.added(
                dict(
                    raw,
                    PrimaryDictationShortcuts=json.dumps([install.SHORTCUT]).encode(),
                ),
                1800000000.0,
            )

    def setUp(self):
        import install

        self.install = install
        self.raw = install.encode(
            {
                "SelectedDictationPromptID": "__FLUID_1__",
                "DictationPromptProfiles": [{"id": "old", "name": "Old"}],
                "SelectedModelByProvider": {},
            }
        )

    def test_settings_edges(self):
        install = self.install
        new = install.added(self.raw, 1800000000.0)
        # A pre-existing empty container survives; only ones we emptied are pruned.
        self.assertEqual(
            install.decode(install.removed(new, self.raw)), install.decode(self.raw)
        )
        # A partial write (provider only) still rolls back cleanly.
        partial = dict(self.raw, SavedProviders=new["SavedProviders"])
        self.assertEqual(
            install.decode(install.removed(partial, self.raw)),
            install.decode(self.raw),
        )
        # Unchanged binary values keep their original bytes.
        spaced = dict(new, DictationPromptProfiles=b'[ {"id": "old", "name": "Old"} ]')
        self.assertEqual(
            install.removed(spaced, self.raw)["DictationPromptProfiles"],
            spaced["DictationPromptProfiles"],
        )
        with self.assertRaises(RuntimeError):
            install.removed(
                dict(new, AppPromptBindings=json.dumps([install.ID]).encode()), self.raw
            )
        extra = install.decode(new)
        extra["DictationPromptConfigurations"][install.CFG]["extra"] = 1
        extra["DictationPromptProfiles"][-1]["extra"] = 1
        install.validate(install.encode(extra), self.raw)
        with self.assertRaises(RuntimeError):
            install.added(dict(self.raw, AISettingsAddedProviderIDs=b"[]"), 1.0)

    def test_encode_keeps_bytes(self):
        install = self.install
        raw = {"SavedProviders": b"[ ]", "DictationPromptProfiles": b"[]"}
        self.assertEqual(install.encode(install.decode(raw), raw), raw)


class TestInstallFlow(unittest.TestCase):
    """install_style with every outside effect mocked."""

    def run_flow(self, fail=None, post_fail=False):
        import install

        original = install.encode({"SelectedDictationPromptID": "__FLUID_1__"})
        state = {"live": dict(original), "calls": []}

        def write(before, after):
            state["calls"].append("write")
            if fail == "write" and state["calls"].count("write") == 1:
                state["live"] = dict(before, SavedProviders=after["SavedProviders"])
                raise RuntimeError("partial write")
            state["live"] = after

        reads = []

        def validate(snapshot, before):
            reads.append(snapshot)
            if fail == "validate" or (post_fail and len(reads) == 2):
                raise RuntimeError("validation")

        def step(name, error=None):
            def f(*a, **k):
                state["calls"].append(name)
                if error:
                    raise error
                return True

            return f

        with (
            patch.multiple(
                install,
                backup=step("backup"),
                launch=step(
                    "launch", RuntimeError("launch") if fail == "launch" else None
                ),
                closed=step("close"),
                reopen=step("reopen"),
                archive=step("archive"),
                read=lambda: dict(state["live"]),
                write=write,
                validate=validate,
            ),
            patch.object(install.smoke, "connection", step("smoke")),
        ):
            try:
                install.install_style(original)
                error = None
            except RuntimeError as e:
                error = e
        return install, original, state, error

    def test_success(self):
        install, original, state, error = self.run_flow()
        self.assertIsNone(error)
        self.assertNotIn("archive", state["calls"])
        self.assertTrue(install.references(state["live"]))

    def test_failures_restore_and_archive(self):
        for fail in ("validate", "write", "launch"):
            with self.subTest(fail=fail):
                install, original, state, error = self.run_flow(fail)
                self.assertIsNotNone(error)
                self.assertIn("archive", state["calls"])
                self.assertEqual(
                    install.decode(state["live"]), install.decode(original)
                )
                if fail != "launch":
                    self.assertEqual(state["calls"][-1], "reopen")

    def test_post_relaunch_failure_uninstalls(self):
        install, original, state, error = self.run_flow(post_fail=True)
        self.assertIsNotNone(error)
        self.assertEqual(install.decode(state["live"]), install.decode(original))
        self.assertEqual(state["calls"][-2:], ["archive", "reopen"])


if __name__ == "__main__":
    unittest.main()
