#!/usr/bin/env python3
"""Stand-in for a vLLM OpenAI server, for rehearsing run_node.sh on a laptop.
Answers with a noisy random-walk forecast in the requested JSON shape. Some replies
are deliberately malformed so the parser and failure accounting get exercised."""
import argparse, json, random, re, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int, required=True)
ap.add_argument("--model", default="mock")
ap.add_argument("--startup", type=float, default=3)
ap.add_argument("--fail-if", default="", help="substring of --args that makes startup crash (tests fallback)")
ap.add_argument("--args", default="", help="the vLLM arguments the real server would get")
ap.add_argument("--latency", type=float, default=0.02)
a = ap.parse_args()
if a.fail_if and a.fail_if in a.args:
    time.sleep(1); sys.exit("mock: simulated engine crash during startup")
T0 = time.time()
NUM = re.compile(r"[-+]?\d+\.?\d*")


class H(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        ready = time.time() - T0 >= a.startup
        self._send(200 if ready else 503, {"ok": ready})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        time.sleep(a.latency * random.uniform(0.5, 2))
        user = body["messages"][-1]["content"]
        nums = [float(x) for x in NUM.findall(user.split("\n\n")[0])]
        last = nums[-1] if nums else 1.0
        ch = []
        for i in range(body.get("n", 1)):
            v = last * (1 + random.gauss(0, 0.02))
            r = random.random()
            text = (f'{{"value": {v:.3f}}}' if r < 0.93 else
                    f"I estimate about {v:.2f}." if r < 0.97 else "I cannot know that.")
            ch.append({"index": i, "message": {"role": "assistant", "content": text},
                       "finish_reason": "stop"})
        self._send(200, {"choices": ch, "usage": {"prompt_tokens": len(user) // 4,
                                                  "completion_tokens": 8 * len(ch)}})


ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()
