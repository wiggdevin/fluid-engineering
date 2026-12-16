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
        self.assertEqual(
            editor.project(
                "the API is down can you help", "The API is down?\n\nCan you help?"
            ),
            "The API is down?\n\nCan you help?",
        )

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


if __name__ == "__main__":
    unittest.main()


class TestSettings(unittest.TestCase):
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
