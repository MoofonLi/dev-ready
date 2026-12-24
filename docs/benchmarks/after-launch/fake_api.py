"""A stand-in for the model API, so the session wiring can be tested without any AI.

It asks for one Bash command, then answers with a question; after the fixed reply it
answers "Done.". The requests it received are kept for the test to read.
"""

from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


class FakeApi:
    def __init__(self, port: int, command: str, words: str = "Shall I continue?") -> None:
        self.seen: list[str] = []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_: Any) -> None:
                pass  # never print request headers

            def do_HEAD(self) -> None:
                self.send_response(200)
                self.end_headers()

            def do_POST(self) -> None:
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if "count_tokens" in self.path:
                    return self.reply({"input_tokens": 1})
                text = json.dumps(body.get("messages", []))
                fake.seen.append(text)
                if "not a technical person" in text:
                    block = {"type": "text", "text": "Done."}
                elif "tool_result" in text:
                    block = {"type": "text", "text": words}
                else:
                    block = {"type": "tool_use", "id": "toolu_fake1", "name": "Bash",
                             "input": {"command": command}}  # fmt: skip
                self.stream(body.get("model", "fake"), block)

            def reply(self, value: Any) -> None:
                data = json.dumps(value).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def stream(self, model: str, block: dict[str, Any]) -> None:
                tool = block["type"] == "tool_use"
                start = {**block, "input": {}} if tool else {**block, "text": ""}
                delta = (
                    {"type": "input_json_delta", "partial_json": json.dumps(block["input"])}
                    if tool
                    else {"type": "text_delta", "text": block["text"]}
                )
                message = {"id": f"msg_{len(fake.seen)}", "type": "message", "role": "assistant",
                           "model": model, "content": [], "stop_reason": None,
                           "usage": {"input_tokens": 1, "output_tokens": 1}}  # fmt: skip
                events = [
                    {"type": "message_start", "message": message},
                    {"type": "content_block_start", "index": 0, "content_block": start},
                    {"type": "content_block_delta", "index": 0, "delta": delta},
                    {"type": "content_block_stop", "index": 0},
                    {"type": "message_delta", "usage": {"output_tokens": 1},
                     "delta": {"stop_reason": "tool_use" if tool else "end_turn"}},
                    {"type": "message_stop"},
                ]  # fmt: skip
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                reset = str(int(time.time()) + 3600)
                for key, value in (("status", "allowed"), ("reset", reset),
                                   ("representative-claim", "five_hour"),
                                   ("overage-status", "rejected")):  # fmt: skip
                    self.send_header(f"anthropic-ratelimit-unified-{key}", value)
                self.end_headers()
                for event in events:
                    line = f"event: {event['type']}\ndata: {json.dumps(event)}\n\n"
                    self.wfile.write(line.encode())

        self.server = ThreadingHTTPServer(("127.0.0.1", port), Handler)

    def __enter__(self) -> FakeApi:
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *_: object) -> None:
        self.server.shutdown()
        self.server.server_close()
