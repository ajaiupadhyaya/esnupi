#!/usr/bin/env python3
"""Send the prompt set to an OpenAI-compatible server (vLLM). Stdlib only.

- Resumable: ids already in --out are skipped, so a restart continues.
- Deadline-aware: stops submitting at --deadline (epoch seconds), lets in-flight
  requests finish for --grace seconds, then exits. Prompts are pre-shuffled, so a
  run cut short is a uniform random subset, not the earliest dates.
- Every line is flushed as written; a crash loses at most the in-flight requests.
"""
import argparse, json, os, sys, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED


def post(url, body, timeout):
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)          # e.g. http://127.0.0.1:8001
    ap.add_argument("--model", required=True)             # served model name
    ap.add_argument("--tag", required=True)               # label written on every row
    ap.add_argument("--prompts", required=True)
    ap.add_argument("--meta", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--max-tokens", type=int, default=48)
    ap.add_argument("--concurrency", type=int, default=256)
    ap.add_argument("--deadline", type=float, default=0)  # epoch seconds; 0 = none
    ap.add_argument("--grace", type=float, default=90)
    ap.add_argument("--extra", default="{}", help="JSON merged into each request body")
    ap.add_argument("--timeout", type=float, default=900)
    ap.add_argument("--limit", type=int, default=0, help="only the first N prompts (probe runs)")
    a = ap.parse_args()

    system = json.load(open(a.meta))["system"]
    extra = json.loads(a.extra)
    url = a.base_url.rstrip("/") + "/v1/chat/completions"

    done = set()
    if os.path.exists(a.out):
        with open(a.out) as f:
            for line in f:
                try:
                    r = json.loads(line)
                    if not r.get("error"):
                        done.add(r["id"])
                except Exception:
                    pass  # a torn last line from a crash
    todo = []
    with open(a.prompts) as f:
        for k, line in enumerate(f):
            if a.limit and k >= a.limit:
                break
            it = json.loads(line)
            if it["id"] not in done:
                todo.append(it)
    total = len(todo) + len(done)
    print(f"[{a.tag}] {len(done)} done, {len(todo)} to go", flush=True)

    out = open(a.out, "a")
    lock = threading.Lock()
    stats = {"ok": 0, "err": 0, "ctok": 0, "ptok": 0}
    t0 = time.time()
    stop = threading.Event()

    def one(it):
        body = {"model": a.model, "n": a.n, "temperature": a.temperature,
                "max_tokens": a.max_tokens,
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": it["prompt"]}], **extra}
        row = {"id": it["id"], "tag": a.tag, "model": a.model, "n": a.n,
               "temperature": a.temperature, "t_sent": time.time()}
        for attempt in range(3):
            if stop.is_set():
                return
            try:
                r = post(url, body, a.timeout)
                ch = r.get("choices", [])
                row.update({
                    "texts": [c.get("message", {}).get("content") for c in ch],
                    "reasoning_chars": [len((c.get("message", {}).get("reasoning_content")
                                             or c.get("message", {}).get("reasoning") or ""))
                                        for c in ch],
                    "finish": [c.get("finish_reason") for c in ch],
                    "usage": r.get("usage", {}), "latency": time.time() - row["t_sent"]})
                break
            except Exception as e:  # server busy / restarting: back off, retry
                row["error"] = f"{e.__class__.__name__}: {str(e)[:200]}"
                time.sleep(2 * (attempt + 1))
        else:
            pass
        if "texts" in row:
            row.pop("error", None)
        with lock:
            out.write(json.dumps(row) + "\n")
            out.flush()
            if "texts" in row:
                stats["ok"] += 1
                u = row.get("usage") or {}
                stats["ctok"] += u.get("completion_tokens", 0) or 0
                stats["ptok"] += u.get("prompt_tokens", 0) or 0
            else:
                stats["err"] += 1

    def report(final=False):
        el = max(time.time() - t0, 1e-6)
        rate = stats["ok"] / el
        left = len(todo) - stats["ok"] - stats["err"]
        eta = left / rate / 60 if rate > 0 else float("inf")
        print(f"[{a.tag}] {'FINAL ' if final else ''}{len(done) + stats['ok']}/{total} ok, "
              f"{stats['err']} err, {rate:.1f} req/s, {stats['ctok'] / el:.0f} gen tok/s, "
              f"{stats['ptok'] / el:.0f} prompt tok/s, eta {eta:.1f} min", flush=True)

    last = time.time()
    with ThreadPoolExecutor(max_workers=a.concurrency) as ex:
        pending = set()
        it_iter = iter(todo)
        exhausted = False
        while True:
            if a.deadline and time.time() >= a.deadline:
                print(f"[{a.tag}] deadline reached; no new requests", flush=True)
                break
            while not exhausted and len(pending) < a.concurrency:
                try:
                    pending.add(ex.submit(one, next(it_iter)))
                except StopIteration:
                    exhausted = True
            if not pending:
                break
            _, pending = wait(pending, timeout=5, return_when=FIRST_COMPLETED)
            if time.time() - last > 30:
                report(); last = time.time()
        if pending:
            wait(pending, timeout=a.grace)
            stop.set()
        report(final=True)
    out.close()
    os._exit(0)  # do not wait on stragglers stuck in a socket read


if __name__ == "__main__":
    sys.exit(main())
