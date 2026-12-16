"""Synthetic engineering fixtures. No private transcripts."""

from editor import edit
import time

SAMPLES = [
    "um can you check the super base database for duplicate rows I think it's happening when I click save twice don't change anything yet",
    "can you check the get hub actions for this repo don't push anything",
    "I think the server stopped can you look at the logs",
    "Run only tests/test_orders.py and leave the fixture userID_3 unchanged.",
    "should we use the quinn model or just keep the local model",
    "Can you check if Quinn needs help with the account?",
    "Move it to production, actually no, keep it on staging and just show me the diff.",
    "do not deploy do not commit only explain the error",
    "Use Qwen 3.5 0.8B, not Qwen 3.5 9B.",
    "Keep user_id and userId separate in src/db.ts. Is that clear?",
    "before you do anything can you check if it is the database or the front end I don't know yet",
    "I said don't merge PR 118 unless both checks pass and I say yes.",
    "Can you keep --dry-run and the port 5201 in both commands? Don't run them.",
    "Is it safe to delete the rows?",
    "why is it failing I don't want changes yet can you check the logs first and let me know",
    "review the branch and give me three options please don't write code",
    "hey run the tests first and then look at the logs if those fail I would also like a summary of what changed",
    "do not rename build_ID to build_id anywhere",
    "Don't touch staging. Don't touch production. Explain what would happen first.",
    "Can you check the cloud code and codex settings first do not edit them",
]
if __name__ == "__main__":
    for m in ("qwen3.5:0.8b", "qwen3.5:4b"):
        for i, t in enumerate(SAMPLES):
            a = time.monotonic()
            out, status = edit(t, m)
            print(
                m,
                i,
                status,
                round(time.monotonic() - a, 3),
                out if out != t else "same",
                flush=True,
            )
