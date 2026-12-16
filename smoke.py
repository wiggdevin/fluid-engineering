"""Use FluidVoice 1.6.14's local-provider request and streaming format."""

import http.client
import json
import time
from contextlib import closing
from bridge import HOST, PORT, NAME, BRIEF
from editor import EDIT_TIMEOUT


def post(body, port=PORT):
    with closing(http.client.HTTPConnection(HOST, port, timeout=EDIT_TIMEOUT + 5)) as c:
        c.request(
            "POST",
            "/v1/chat/completions",
            json.dumps(body),
            {"Content-Type": "application/json"},
        )
        r = c.getresponse()
        assert r.status == 200, r.status
        data = r.read()
        return data, r.headers["X-Engineering-Result"]


def request(t, stream=True):
    return dict(
        model=NAME,
        temperature=0.2,
        stream=stream,
        messages=[
            dict(role="system", content=BRIEF),
            dict(
                role="user", content=json.dumps(dict(transcript=t), ensure_ascii=False)
            ),
        ],
    )


def query(t, stream=True, port=PORT):
    buf, why = post(request(t, stream), port)
    if not stream:
        return json.loads(buf)["choices"][0]["message"]["content"], why
    lines = [line[6:] for line in buf.splitlines() if line.startswith(b"data: ")]
    assert lines[-1] == b"[DONE]"
    return "".join(
        json.loads(x)["choices"][0]["delta"].get("content", "") for x in lines[:-1]
    ), why


def connection():
    start = time.monotonic()
    data, why = post(
        dict(model=NAME, max_tokens=50, messages=[dict(role="user", content="test")])
    )
    if (
        why != "verified"
        or json.loads(data)["choices"][0]["message"]["content"] != "Ready"
    ):
        raise RuntimeError("local verification failed")
    print("Connection verified", round(time.monotonic() - start, 3))
    for stream in (False, True):
        raw = "Run only tests/test_orders.py on port 5241. Don't deploy."
        out, why = query(raw, stream)
        if out != raw or why not in ("kept", "rejected"):
            raise RuntimeError("literal check failed")
        print("stream", stream, why)
    s, why = query(
        "can you check the super base database for duplicate rows please do not edit it"
    )
    if "Supabase" not in s or "do not" not in s.lower() or why != "edited":
        raise RuntimeError("engineering term test failed")
    print("Vocabulary and negation:", s)


if __name__ == "__main__":
    connection()
