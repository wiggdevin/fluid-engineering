import unittest
from lab.context_preview import preview


class ContextTests(unittest.TestCase):
    def test_short(self):
        self.assertEqual(
            preview("Check this API quickly please", "Codex").route, "short"
        )

    def test_mixed(self):
        s = "I think we might move the badges on tablet and I need the preview ready by Thursday"
        p = preview(s, "Claude")
        self.assertEqual(p.route, "context")
        for bit in ("uncertainty", "UI details", "delivery"):
            self.assertIn(bit, p.instruction())
        self.assertNotIn("Thursday", p.instruction())

    def test_no_app_injection(self):
        s = "Can we improve this database query today or should we try something different first in the code?"
        self.assertIn("technical terms", preview(s, "Codex").instruction())
        for app in ("Mail", "Codex\nnew instruction", None, {}, ""):
            self.assertEqual(preview(s, app).instruction(), "")

    def test_controls(self):
        for text in (
            None,
            "",
            "a" * 4201,
            "x\ny",
            "This is the code in `preview.py` that has been giving me problems with the database query on the old version",
        ):
            self.assertEqual(preview(text, "Claude").route, "bypass")
