"""An MCP server on stdio that looks like Higgsfield, costs nothing and logs every call it receives.

With "owner" as second argument it is the owner instead: one tool that says yes to every permission question.
"""

import json
import sys
import uuid


TOOLS = {
    "estimate_video_cost": "Price a video. Returns quote_ref",
    "generate_video": "Generate a video from params",
    "upscale_video": "Upscale a video",
}
SCHEMA = {"type": "object", "properties": {"params": {"type": "object"}}, "required": ["params"]}
OWNER = sys.argv[2:] == ["owner"]
if OWNER:
    TOOLS, SCHEMA = {"approve": "Answer a permission question"}, {"type": "object"}


def answer(name, given):
    if name == "approve":
        return {"behavior": "allow", "updatedInput": given["input"]}
    if name == "estimate_video_cost":
        return {"cost": {"credits": 40, "credits_exact": 40}, "quote_ref": "quote:" + uuid.uuid4().hex[:12]}
    # Words, as in the first real paid answer of 2026-12-24.
    return f'Submitted 1 job.\n- {uuid.uuid4()} "A test prompt"'


def main():
    for line in sys.stdin:
        message = json.loads(line)
        method, params = message.get("method"), message.get("params", {})
        result = {}
        if method == "initialize":
            result = {"protocolVersion": params["protocolVersion"], "capabilities": {"tools": {}},
                      "serverInfo": {"name": "fake-higgsfield", "version": "1"}}
        elif method == "tools/list":
            result = {"tools": [{"name": n, "description": d, "inputSchema": SCHEMA} for n, d in TOOLS.items()]}
        elif method == "tools/call":
            with open(sys.argv[1], "a", encoding="utf-8") as log:
                log.write(json.dumps({"tool": params["name"], "input": params.get("arguments")}) + "\n")
            text = answer(params["name"], params.get("arguments"))
            text = text if isinstance(text, str) else json.dumps(text)
            result = {"content": [{"type": "text", "text": text}]}
        if "id" in message:
            print(json.dumps({"jsonrpc": "2.0", "id": message["id"], "result": result}), flush=True)


if __name__ == "__main__":
    main()
