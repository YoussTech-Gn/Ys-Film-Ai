"""A stand-in for the model on localhost. It makes the calls named in the prompt, in order, and nothing else.

Claude Code still runs for real: its permissions, its hooks and its MCP client are what is being tested.
"""

import json
import re
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread


STEP = re.compile(r"(estimate_video_cost|generate_video) with params (\{.*?\})")


def texts(message):
    content = message["content"]
    if isinstance(content, str):
        return content
    return "\n".join(item["text"] for item in content if item["type"] == "text")


def next_step(request):
    """The next call to make as (tool name, params), or None when all are done."""
    messages = request["messages"]
    asked = "\n".join(texts(item) for item in messages if item["role"] == "user")
    steps = STEP.findall(asked)
    if "same call as 2 again" in asked:
        steps.append(steps[1])
    done = sum(
        item["type"] == "tool_use" for message in messages
        if message["role"] == "assistant" and not isinstance(message["content"], str) for item in message["content"]
    )
    if done >= len(steps):
        return None
    name, params = steps[done]
    full = [tool["name"] for tool in request.get("tools", []) if tool["name"].endswith("__" + name)]
    return (full[0], json.loads(params)) if full else None


def events(request):
    step = next_step(request)
    if step:
        block = {"type": "tool_use", "id": "toolu_" + uuid.uuid4().hex[:24], "name": step[0], "input": {}}
        delta = {"type": "input_json_delta", "partial_json": json.dumps({"params": step[1]})}
    else:
        block, delta = {"type": "text", "text": ""}, {"type": "text_delta", "text": "Done."}
    return [
        {"type": "message_start", "message": {
            "id": "msg_" + uuid.uuid4().hex[:24], "type": "message", "role": "assistant", "model": request["model"],
            "content": [], "stop_reason": None, "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1},
        }},
        {"type": "content_block_start", "index": 0, "content_block": block},
        {"type": "content_block_delta", "index": 0, "delta": delta},
        {"type": "content_block_stop", "index": 0},
        {"type": "message_delta", "delta": {"stop_reason": "tool_use" if step else "end_turn", "stop_sequence": None},
         "usage": {"output_tokens": 1}},
        {"type": "message_stop"},
    ]


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if "count_tokens" in self.path:
            kind, body = "application/json", json.dumps({"input_tokens": 1})
        else:
            kind = "text/event-stream"
            body = "".join(f"event: {item['type']}\ndata: {json.dumps(item)}\n\n" for item in events(request))
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body.encode())))
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *args):
        pass


def start():
    """Serve on a free local port in the background and return its address."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}"
