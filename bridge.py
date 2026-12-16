"""Single-user, loopback-only FluidVoice formatting provider. No history or logging."""

import http.server
import json
import threading
import time
from editor import edit, propose, MODEL, PROBE_TIMEOUT

HOST = "127.0.0.1"
PORT = 11472
BASE = f"http://{HOST}:{PORT}/v1"
NAME = "engineering-local"
BRIEF = "Clean up engineering dictation locally. Preserve wording, identifiers, questions, uncertainty, corrections and permissions. Apply only validated changes."
PROVIDER = "355ACECB-2C65-4D35-B166-121DAAD19729"
PROFILE_ID = "8DBDD2A0-B125-4FD4-9E2F-32AB7BFD93B3"
BUSY = threading.Lock()


def parse(request):
    if (
        not isinstance(request, dict)
        or request.get("model") != NAME
        or type(request.get("stream", False)) is not bool
    ):
        raise ValueError("invalid input")
    msgs = request["messages"]
    if msgs == [dict(role="user", content="test")]:
        return None
    if (
        not isinstance(msgs, list)
        or len(msgs) != 2
        or msgs[0].get("role") != "system"
        or msgs[1].get("role") != "user"
    ):
        raise ValueError("invalid messages")
    user = json.loads(msgs[1]["content"])
    if (
        not isinstance(user, dict)
        or set(user) != {"transcript"}
        or not isinstance(user["transcript"], str)
        or not user["transcript"].strip()
    ):
        raise ValueError("expected a transcript")
    user["transcript"].encode(
        "utf-8"
    )  # lone surrogates: UnicodeEncodeError (ValueError)
    return user["transcript"]


def response(text, stream):
    common = dict(id="chatcmpl-local", model=NAME, created=int(time.time()))
    msg = dict(role="assistant", content=text)
    if not stream:
        return "application/json", json.dumps(
            dict(
                **common,
                object="chat.completion",
                choices=[dict(index=0, message=msg, finish_reason="stop")],
            )
        ).encode()

    def event(delta, reason):
        item = dict(
            **common,
            object="chat.completion.chunk",
            choices=[dict(index=0, delta=delta, finish_reason=reason)],
        )
        return b"data: " + json.dumps(item, ensure_ascii=False).encode() + b"\n\n"

    return "text/event-stream", event(msg, None) + event(
        {}, "stop"
    ) + b"data: [DONE]\n\n"


class Handler(http.server.BaseHTTPRequestHandler):
    timeout = 6

    def log_message(self, *args):
        pass

    def reply(self, status=400, kind="application/json", body=b"{}", outcome=None):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        if outcome:
            self.send_header("X-Engineering-Result", outcome)
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        return self.headers.get(
            "Host"
        ) == f"{HOST}:{self.server.server_port}" and not any(
            x in self.headers for x in ("Origin", "Authorization", "Transfer-Encoding")
        )

    def do_GET(self):
        if not self.local() or self.path != "/v1/models":
            return self.reply(404)
        self.reply(
            200,
            body=json.dumps(
                dict(
                    object="list",
                    data=[dict(id=NAME, object="model", owned_by="local")],
                )
            ).encode(),
        )

    def do_POST(self):
        if (
            not self.local()
            or self.path != "/v1/chat/completions"
            or self.headers.get_content_type() != "application/json"
        ):
            return self.reply(400)
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 262144:
                return self.reply(413)
            req = json.loads(self.rfile.read(size))
            raw = parse(req)
        except (
            OSError,
            ValueError,
            KeyError,
            AttributeError,
            TypeError,
            RecursionError,
        ):
            return self.reply(400)
        if raw is None:
            # FluidVoice's "Test connection" must exercise the real, local model,
            # but never queue behind or alongside a dictation.
            if not BUSY.acquire(blocking=False):
                return self.reply(503)
            try:
                propose("Can you check the server logs?", MODEL, PROBE_TIMEOUT)
            except Exception:
                return self.reply(503)
            finally:
                BUSY.release()
            out, why = "Ready", "verified"
        elif BUSY.acquire(blocking=False):
            try:
                out, why = edit(raw)
            except Exception:
                out, why = raw, "unavailable"
            finally:
                BUSY.release()
        else:
            out, why = raw, "busy"
        self.reply(200, *response(out, req.get("stream", False)), outcome=why)


class Server(http.server.ThreadingHTTPServer):
    # Bound handler threads so a flood of slow clients cannot exhaust memory.
    slots = threading.BoundedSemaphore(4)

    def handle_error(self, *args):
        pass

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()


if __name__ == "__main__":
    with Server((HOST, PORT), Handler) as server:
        server.serve_forever()
