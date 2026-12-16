"""Offline context hints. No I/O, transcript storage, model call, or insertion."""

from dataclasses import dataclass
import re
from editor import DRAFT_WORDS, CONTROL, LITERAL, protected


@dataclass(frozen=True)
class Context:
    route: str
    hints: tuple[str, ...] = ()

    def instruction(self):
        return " ".join(self.hints)


# Only known app names can affect routing. App text never enters the prompt.
APPS = frozenset(
    (
        "Codex",
        "Claude",
        "T3 Code (Alpha)",
        "T3 Code (Beta)",
        "iTerm2",
        "Terminal",
        "Xcode",
        "Code",
    )
)
RULES = (
    (
        r"\b(might|maybe|possibly|probably|i think|if possible|i guess|consider|could)\b",
        "Preserve uncertainty on the relevant clause. Keep each optional idea optional.",
    ),
    (
        r"\b(only|except|until|unless|without|before|after|don['’]t|never|approval)\b",
        "Retain the precise condition, permission and order for each action.",
    ),
    (
        r"\b(today|tomorrow|due|ready|deadline|by|start|useful)\b",
        "Preserve whether the date refers to starting, review, or delivery.",
    ),
    (
        r"\b(layout|badge|badges|spacing|contrast|label|padding|icon|color|button|sidebar|canvas|font|mobile|tablet)\b",
        "Keep independent UI details separate. Preserve labels and units exactly. Never supply a missing unit.",
    ),
    (
        r"\b(database|schema|table|query|index|queue|sql|cache|vector|latency|graph|parser|migration|heap)\b",
        "Retain technical terms, alternatives, and data direction exactly. Leave ambiguous terms unresolved.",
    ),
    (
        r"\b(would|why|what|whether|how)\b|\?",
        "A technical question must stay a question. Never respond as the assistant.",
    ),
    (
        r"\b(scratch that|i meant|actually wait|no wait|what i meant|i mean)\b",
        "Keep the last explicit correction. Retain uncertainty if it is unclear.",
    ),
    (r"\bi like\b", "Preserve stated preferences even if filler words sound similar."),
)


def preview(text, app):
    """Suggest fixed reminders for a *simulated* app. Never alter the input."""
    if not isinstance(text, str) or not text.strip() or len(text) > 4200:
        return Context("bypass")
    if LITERAL.search(text) or CONTROL.search(text) or protected(text):
        return Context("bypass")
    if len(text.split()) < DRAFT_WORDS:
        return Context("short")
    if not isinstance(app, str) or app not in APPS:
        return Context("standard")
    hints = tuple(hint for pattern, hint in RULES if re.search(pattern, text, re.I))
    return Context("context" if hints else "standard", hints)
