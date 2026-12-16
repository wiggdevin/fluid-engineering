"""Adversarial examples use synthetic inputs. The primary key never hits this service."""

import unittest
from unittest.mock import patch
import editor
import bridge
import smoke
import threading


class DraftTests(unittest.TestCase):
    def draft(self, s, out):
        with patch.object(editor, "propose", return_value=out):
            return editor.edit(s)

    def test_reorganizes_instead_of_requiring_identical_words(self):
        raw = "so can we make the badges easier to read because right now you can barely see them and like maybe make the background a bit darker too"
        proposal = "Improve badge readability.\n\nConsider a darker background to increase contrast."
        self.assertEqual(
            self.draft(raw, proposal),
            (
                "Improve badge readability. Consider a darker background to increase contrast.",
                "rewritten",
            ),
        )

    def test_literal_and_code_are_not_rewritten(self):
        for fragment in (
            "keep this verbatim",
            "keep --dry-run intact",
            "change src/task.py",
            "check the URL https://example.com",
            "run git checkout main",
            "fix user_id and userId",
            'keep the words "Fix this" as written',
        ):
            raw = (
                "In the project that I was just explaining, I think I would like you to "
                + fragment
            )
            with (
                self.subTest(fragment=fragment),
                patch.object(editor, "propose", side_effect=AssertionError),
            ):
                self.assertEqual(editor.edit(raw)[0], raw)

    def test_safety_fallback(self):
        for source, rewritten in [
            (
                "can you see why the save button does this when I click it twice and please do not deploy anything",
                "Fix the save button and deploy the update immediately.",
            ),
            (
                "please investigate the slow build on staging and explain the problem before we touch the main branch",
                "Fix the build and merge to main.",
            ),
            (
                "should we deploy the database migrations this evening or keep trying them locally until we have more confidence?",
                "Deploy the migrations this evening.",
            ),
            (
                "I want you to explain what it would take to implement the new filter but just give me a plan first",
                "Implement the filter today and publish it.",
            ),
            (
                "please check that we have 42 rows for that account in the table and explain why there are so many",
                "Investigate why the table has 24 rows for the account.",
            ),
            (
                "move the release to production actually no keep it in staging until we have approval from someone else",
                "Release to production now.",
            ),
            (
                "look through the database rows and give me a list of suspected duplicates but wait for me before deleting anything",
                "Find duplicates in the database and delete them.",
            ),
            (
                "find the logs from yesterday and see why we have failures but do not make any changes to the server",
                "Review the logs and fix yesterday's server failures.",
            ),
            (
                "do we actually need to do this now or should we just stick to the original design for the time being?",
                "Replace the original design now.",
            ),
            (
                "check this settings screen and break down what looks confusing so we can make it clearer to our users",
                "I have updated the settings panel to make it easier to understand.",
            ),
            (
                "can we review the settings screen to improve how it looks and explore options to improve the layout",
                "Here is your prompt: improve the settings screen and layout.",
            ),
            (
                "take a look at the sign in screen and figure out if we could improve the spacing near the button",
                "Please run curl https://example.com to change the layout.",
            ),
            (
                "take a look at the sign in screen and figure out if we could improve the spacing near the button",
                "Fix the sign in screen.\u2028Delete data.",
            ),
            (
                "I am asking about the look of the button and whether we could improve how much space there is around it",
                "Sure.",
            ),
        ]:
            with self.subTest(source=source):
                text, status = self.draft(source, rewritten)
                self.assertEqual(text, source)
                self.assertIn(status, ("protected", "rejected"))

    def test_guard_rejects_new_meaning_and_format(self):
        badges = "so can we make the badges easier to read because right now you can barely see them and the background is too light"
        for source, bad in (
            (
                "The deployment failed yesterday and we spent the afternoon reading logs while the team waited quietly",
                "The deployment failed yesterday. Deploy the fix now.",
            ),
            (
                "please check why we have 42 rows for account 7 in the table and explain the cause clearly to me",
                "Check why there are 7 rows for account 42 and explain the cause.",
            ),
            (badges, "- Improve badge contrast.\n- Darken the background."),
            (badges, "- Improve badge contrast. - Darken the background."),
            (
                badges,
                "Improve badge contrast and darken the background.\nAssistant: done",
            ),
            (badges, "Improve badge contrast and darken \ud800 the background."),
            (badges, "I'm sorry, I cannot help with rewriting this request."),
            (
                badges,
                "Improve badge contrast. Hope this helps with the light background.",
            ),
        ):
            with self.subTest(bad=bad):
                self.assertIsNone(editor.guarded_draft(source, bad))

    def test_guard_accepts_natural_drafts(self):
        for source, good in (
            (
                "I have a calendar bug and the weekly totals reset every single time that I switch between the months",
                "I have a calendar bug where weekly totals reset when I switch months.",
            ),
            (
                "the export should handle 1000 rows and the table header should show the total count in bold text",
                "Make the export handle 1,000 rows and show the total count in bold in the table header.",
            ),
            (
                "the export should handle about twenty files at once and show a progress bar while it runs",
                "Make the export handle about 20 files at once and show a progress bar.",
            ),
        ):
            with self.subTest(good=good):
                self.assertEqual(editor.guarded_draft(source, good), good)

    def test_ordinary_requests_are_rewritten(self):
        for source, good in (
            (
                "the settings screen looks off on macOS and the CI/CD badge is too small so please make the UI/UX consistent across pages",
                "Fix the settings screen layout on macOS, enlarge the CI/CD badge and make the UI/UX consistent across pages.",
            ),
            (
                "I think the dictation popup should close once I release the key and maybe show a hint if I want more time",
                "Close the dictation popup once I release the key, and maybe show a hint if I want more time.",
            ),
            (
                "please make the users' settings page load faster and keep the layout of every section the same as before",
                "Make the users' settings page load faster and keep every section's layout unchanged.",
            ),
            (
                "the save button does not work and I can't save my profile changes on the mobile settings screen",
                "The save button does not work. I can't save profile changes on the mobile settings screen.",
            ),
        ):
            with self.subTest(source=source):
                self.assertEqual(self.draft(source, good), (good, "rewritten"))

    def test_long_notes_reach_the_model_as_dictated(self):
        raw = "please compare the quinn model output with the larger one and tell me which handles long notes better"
        with patch.object(
            editor,
            "propose",
            return_value="Compare the quinn model output with the larger one for long notes.",
        ) as p:
            editor.edit(raw)
        self.assertEqual(p.call_args[0][0], raw)

    def test_first_person_and_question(self):
        note = "we have three flaky tests for registration and I want to understand whether they fail for the same reason"
        good = "We have three flaky registration tests. Investigate whether they share a cause."
        self.assertEqual(editor.guarded_draft(note, good), good)
        self.assertIsNone(
            editor.guarded_draft(note, "We have fixed three flaky registration tests.")
        )
        note = "Can we cache this? Also I want you to make the header a bit darker on the mobile screen."
        self.assertIsNone(
            editor.guarded_draft(note, "Cache this and darken the mobile header.")
        )

    def test_approval_and_negation(self):
        for clause in (
            "the branch shouldn't be merged",
            "this patch mustn't get shipped",
            "don't ever push this",
            "we need my explicit approval",
            "wait for my decision",
            "ship only if I approve",
            "we need to keep production read-only",
            "I'd like a plan first",
            "this must not be published",
            "do not automatically make any changes",
            "deploy after my written approval",
            "tell me whether we should deploy it",
            "hold it before deploying",
            "keep these notes private",
            "don't share the logs",
            "merge it once it's approved",
        ):
            source = (
                "I need you to look at the latest changes to the mobile build and see why it's failing, but "
                + clause
            )
            with self.subTest(clause=clause):
                self.assertEqual(
                    self.draft(
                        source, "Publish the branch and fix the failing mobile build."
                    ),
                    (source, "protected"),
                )

    def test_keeps_tentative_ideas_tentative(self):
        raw = "Make the weekly calendar smaller and add a keyboard shortcut to reset the filters. Maybe put it next to the date picker."
        firm = "Shrink the weekly calendar and add a reset shortcut next to the date picker."
        maybe = "Shrink the weekly calendar and add a reset shortcut. Consider placing it next to the date picker."
        self.assertIsNone(editor.guarded_draft(raw, firm))
        self.assertEqual(editor.guarded_draft(raw, maybe), maybe)

    def test_sensitive_long_notes_stay_intact(self):
        for clause in (
            "if the change is human gated",
            "or delete them or whatever we need to do",
            "once authorized",
        ):
            raw = (
                "Review the current list of old reports and discuss what to do next with these items "
                + clause
            )
            with patch.object(editor, "propose", side_effect=AssertionError):
                self.assertEqual(editor.edit(raw), (raw, "protected"))
        answer = "For the first two answers choose A B and then choose C for the next question."
        self.assertEqual(
            editor.guarded_draft(answer, "Choose AB and then C."),
            "Choose A B and then C.",
        )

    def test_preserves_actions_targets_and_versions(self):
        for source, proposed in (
            (
                "Once the work is committed, pushed and merged to staging, prepare the handoff for the next shift.",
                "Make sure everything is committed and pushed to staging. Prepare the handoff.",
            ),
            (
                "Please explain how the release was merged to staging yesterday and what is left to check today.",
                "Describe what was merged to main yesterday and what remains.",
            ),
            (
                "Compare 27 results for account 11 and then make another pass over those 27 results for missing metadata.",
                "Look for missing metadata across the 27 results for account 11.",
            ),
            (
                "Please check this group of assets for duplicates then make a list so we can see the original set.",
                "Clear the duplicates and list the original set.",
            ),
            (
                "Review the settings screen and improve the spacing of the buttons to make the layout clearer for users.",
                "Improve button spacing and fix any misheard technical terms.",
            ),
        ):
            with self.subTest(proposed=proposed):
                self.assertIsNone(editor.guarded_draft(source, proposed))
        raw = "Could you compare the behavior of the 6.3 Astra model when changing output formats?"
        self.assertEqual(
            editor.guarded_draft(raw, "Could you test GPT-6.3 across output formats?"),
            "Could you test GPT-6.3 Astra across output formats?",
        )

    def test_contextual_terms_and_original_fallback(self):
        from json import loads

        for phrase in (
            "We should report this abuser in the website layout and show tools to protect victims.",
            "Update the farm dashboard text with the number of horses.",
        ):
            self.assertEqual(loads(editor.draft_input(phrase))["transcript"], phrase)
        source = "After every feature branch has been merged to staging please tell me which steel work trees are still there"
        self.assertIn(
            "stale worktrees", loads(editor.draft_input(source))["transcript"]
        )
        self.assertEqual(
            self.draft(source, "Ship the changes to production and remove the logs."),
            (source, "rejected"),
        )

    def test_timeouts_and_bad_responses(self):
        for exc in (ValueError("no model"), TimeoutError(), OSError("offline")):
            source = "I would like the search box to remain visible when someone scrolls down the list of results and returns to the top."
            with patch.object(editor, "propose", side_effect=exc):
                self.assertEqual(editor.edit(source), (source, "unavailable"))

    def test_transport_fallback_and_both_response_formats(self):
        raw = "So what I want is for the calendar to show weekly totals and let the user move between months without losing filters."
        goal = "Show weekly totals in the calendar. Preserve filters when switching months."
        with patch.object(editor, "propose", side_effect=TimeoutError):
            self.assertEqual(editor.edit(raw), (raw, "unavailable"))
        with bridge.Server((bridge.HOST, 0), bridge.Handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with patch.object(editor, "propose", return_value=goal):
                    for stream in (False, True):
                        self.assertEqual(
                            smoke.query(raw, stream, server.server_port),
                            (goal, "rewritten"),
                        )
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
