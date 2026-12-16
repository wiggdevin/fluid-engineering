"""Opt-in synthetic checks of the installed profile, never a recording."""

from smoke import query

NOTE = (
    "so what I would really like you to do is to put the weekly totals in the calendar "
    "and I also need it to keep the filters when I switch months"
)
LIMIT = (
    "I want you to look into the import bug in the latest build but the change "
    "shouldn't be merged until I approve it"
)


def check():
    for stream in (False, True):
        text, status = query(NOTE, stream)
        if status != "rewritten" or text == NOTE or "\n" in text:
            raise RuntimeError("Long-form editing unavailable")
        if not all(
            word in text.lower() for word in ("week", "calendar", "filter", "month")
        ):
            raise RuntimeError("Missing calendar details")
        if query(LIMIT, stream) != (LIMIT, "protected"):
            raise RuntimeError("Approval condition not protected")
        print("Draft and protected request passed, stream =", stream, text)


if __name__ == "__main__":
    check()
