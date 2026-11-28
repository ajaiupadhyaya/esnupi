"""Shared helpers (stdlib only): answer parsing and result loading."""
import json, re

_NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
_JSON_VAL = re.compile(r'"value"\s*:\s*"?(' + _NUM + r')')
_ANY_NUM = re.compile(_NUM)


def parse_value(text):
    """Number from a reply. Prefers {"value": x}; falls back to the last number in the
    text (a reasoning model may restate the history before answering). None if absent."""
    if not text:
        return None
    m = _JSON_VAL.search(text)
    if m:
        return float(m.group(1))
    nums = _ANY_NUM.findall(text.replace(",", ""))
    return float(nums[-1]) if nums else None


def load_results(path):
    """Last successful row per id (a resumed run may have retried an id)."""
    rows = {}
    with open(path) as f:
        for line in f:
            try:
                r = json.loads(line)
            except Exception:
                continue
            if "texts" in r:
                rows[r["id"]] = r
    return rows


def parse_rate(path):
    rows = load_results(path)
    vals = [parse_value(t) for r in rows.values() for t in (r.get("texts") or [])]
    ok = sum(v is not None for v in vals)
    ctoks = [((r.get("usage") or {}).get("completion_tokens") or 0) / max(len(r.get("texts") or [1]), 1)
             for r in rows.values()]
    return {"rows": len(rows), "samples": len(vals), "parsed": ok,
            "rate": ok / len(vals) if vals else 0.0,
            "mean_completion_tokens": sum(ctoks) / len(ctoks) if ctoks else 0.0}


if __name__ == "__main__":
    import sys
    print(json.dumps(parse_rate(sys.argv[1])))
