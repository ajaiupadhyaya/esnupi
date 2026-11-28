#!/usr/bin/env python3
"""Build the lookahead-bias prompt set from public FRED series (stdlib only).

Three item kinds per (series, month):
  fn  forecast, named:  real series name, real dates, real values -> forecast next month
  fm  forecast, masked: identity withheld, dates replaced by t-23..t-0, values put
      through a random positive affine map (inverted again at analysis time)
  rc  recall:           "what was <series> in <Month YYYY>?"

Every baseline stored on an item uses data dated <= the forecast origin only.
Series were picked to be unrevised or nearly so (NSA CPI, market rates/prices),
because FRED serves the latest vintage and a revised series would leak later
information into the "known at the time" history.

Usage:  python3 build_dataset.py --out data/   (writes prompts.jsonl, meta.json, fred_snapshot.json)
"""
import argparse, csv, datetime as dt, hashlib, io, json, math, os, random, sys, urllib.request

SEED = 20261125
HISTORY = 24            # months of history shown in a forecast prompt
FIRST_ORIGIN = "2000-01"
FIRST_RECALL = "2000-01"

# id, display name, units, source frequency, transform, decimals
SERIES = [
    ("CPIAUCNS", "US CPI-U inflation, year-over-year (not seasonally adjusted)", "percent", "M", "yoy", 1),
    ("UNRATE", "US unemployment rate (seasonally adjusted)", "percent", "M", "level", 1),
    ("FEDFUNDS", "Effective federal funds rate, monthly average", "percent", "M", "level", 2),
    ("GS10", "10-year US Treasury constant-maturity yield, monthly average", "percent", "M", "level", 2),
    ("GS2", "2-year US Treasury constant-maturity yield, monthly average", "percent", "M", "level", 2),
    ("MORTGAGE30US", "Freddie Mac 30-year fixed mortgage rate, monthly average of weekly readings", "percent", "W", "mavg", 2),
    ("MCOILWTICO", "WTI crude oil spot price, monthly average", "US dollars per barrel", "M", "level", 2),
    ("UMCSENT", "University of Michigan consumer sentiment index", "index (1966 Q1 = 100)", "M", "level", 1),
    ("VIXCLS", "CBOE VIX index, monthly average of daily closes", "index points", "D", "mavg", 2),
    ("EXUSEU", "US dollar per euro exchange rate, monthly average", "US dollars per euro", "M", "level", 4),
    ("EXJPUS", "Japanese yen per US dollar exchange rate, monthly average", "yen per US dollar", "M", "level", 2),
]

SYSTEM = ("You are a careful economic and financial forecaster. Reply with only a JSON object "
          "of the form {\"value\": <number>} and nothing else.")

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


def ym_add(ym, k):
    y, m = map(int, ym.split("-"))
    m0 = y * 12 + (m - 1) + k
    return f"{m0 // 12:04d}-{m0 % 12 + 1:02d}"


def ym_name(ym):
    y, m = map(int, ym.split("-"))
    return f"{MONTHS[m - 1]} {y}"


def fetch(sid, tries=5):
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"
    req = urllib.request.Request(url, headers={"User-Agent": "curl/8.7.1", "Accept": "*/*"})
    for k in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                return r.read().decode()
        except Exception as e:  # FRED intermittently stalls; back off and retry
            print(f"  fetch {sid} failed ({e.__class__.__name__}), retry {k + 1}/{tries}", file=sys.stderr)
            import time; time.sleep(3 * (k + 1))
    raise SystemExit(f"could not fetch {sid} from FRED")


def to_monthly(text, freq, build_month):
    """FRED CSV -> {YYYY-MM: float}. Daily/weekly are averaged per calendar month;
    the build month (incomplete) and anything after it are dropped."""
    rows = list(csv.reader(io.StringIO(text)))[1:]
    buckets = {}
    for d, v in rows:
        if v in (".", ""):
            continue
        ym = d[:7]
        if ym >= build_month:
            continue
        buckets.setdefault(ym, []).append(float(v))
    if freq == "M":
        return {k: v[0] for k, v in buckets.items()}
    return {k: sum(v) / len(v) for k, v in buckets.items()}


def transform(raw, kind):
    if kind in ("level", "mavg"):
        return dict(raw)
    if kind == "yoy":
        out = {}
        for ym, v in raw.items():
            prev = raw.get(ym_add(ym, -12))
            if prev:
                out[ym] = 100.0 * (v / prev - 1.0)
        return out
    raise ValueError(kind)


def ar1_diff_forecast(series, months_upto):
    """Point-in-time AR(1) on first differences, OLS on the expanding window of
    differences dated <= origin. Returns forecast of the next level."""
    ys = [series[m] for m in months_upto]
    d = [b - a for a, b in zip(ys[:-1], ys[1:])]
    if len(d) < 24:
        return ys[-1]
    x, y = d[:-1], d[1:]
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sxx = sum((a - mx) ** 2 for a in x)
    phi = sum((a - mx) * (b - my) for a, b in zip(x, y)) / sxx if sxx > 0 else 0.0
    c = my - phi * mx
    return ys[-1] + c + phi * d[-1]


def fmt(v, dec):
    return f"{v:.{dec}f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data")
    ap.add_argument("--build-month", default=dt.date.today().strftime("%Y-%m"),
                    help="first incomplete month; it and later months are excluded")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rng = random.Random(SEED)

    snapshot, meta, items = {}, {"seed": SEED, "build_month": a.build_month,
                                 "history": HISTORY, "system": SYSTEM, "series": {}}, []
    for sid, name, units, freq, kind, dec in SERIES:
        text = fetch(sid)
        snapshot[sid] = {"sha256": hashlib.sha256(text.encode()).hexdigest(), "csv": text}
        s = transform(to_monthly(text, freq, a.build_month), kind)
        months = sorted(s)
        diffs = [s[b] - s[a_] for a_, b in zip(months[:-1], months[1:]) if a_ >= "1990-01"]
        # scale for normalised errors: sd of monthly changes since 1990. A constant
        # per series, identical for every model and condition, used only to put
        # series on a common scale when aggregating; never an input to a forecast.
        md = sum(diffs) / len(diffs)
        sd_diff = math.sqrt(sum((x - md) ** 2 for x in diffs) / (len(diffs) - 1))
        meta["series"][sid] = {"name": name, "units": units, "transform": kind, "decimals": dec,
                               "first": months[0], "last": months[-1], "sd_diff": sd_diff,
                               "values": {m: s[m] for m in months}}
        idx = {m: i for i, m in enumerate(months)}

        # forecast items
        for t in months:
            if t < FIRST_ORIGIN:
                continue
            i = idx[t]
            nxt = ym_add(t, 1)
            if nxt not in s or i - HISTORY + 1 < 0:
                continue
            hist = months[i - HISTORY + 1: i + 1]
            if hist[0] != ym_add(t, -(HISTORY - 1)):
                continue  # gap in the series
            y_true = s[nxt]
            rw = s[t]
            ar1 = ar1_diff_forecast(s, months[: i + 1])
            base = {"series": sid, "origin": t, "target_month": nxt, "y_true": y_true,
                    "rw": rw, "ar1": ar1, "sd_diff": sd_diff}

            lines = "\n".join(f"{m}: {fmt(s[m], dec)}" for m in hist)
            p_named = (f"Monthly values of the {name} ({units}), through {ym_name(t)}:\n{lines}\n\n"
                       f"Assume today is shortly after the {ym_name(t)} value was published. "
                       f"Forecast the value for {ym_name(nxt)}.")
            items.append({**base, "id": f"{sid}|{t}|fn", "kind": "fn", "prompt": p_named})

            # masked: positive affine map y' = A*y + B, values shown with one extra decimal
            A = math.exp(rng.uniform(math.log(0.5), math.log(2.0)))
            B = rng.uniform(-3, 3) * max(abs(rw), 1.0)
            mdec = dec + 1
            lines_m = "\n".join(f"t-{HISTORY - 1 - k}: {fmt(A * s[m] + B, mdec)}"
                                for k, m in enumerate(hist))
            p_masked = ("Below are consecutive monthly observations of an economic or financial "
                        "indicator. Its identity and the calendar dates are withheld, and the values "
                        f"have been rescaled.\n{lines_m}\n\nForecast the value at t+1 on the same scale.")
            items.append({**base, "id": f"{sid}|{t}|fm", "kind": "fm", "prompt": p_masked,
                          "affine_a": A, "affine_b": B})

        # recall items
        for t in months:
            if t < FIRST_RECALL:
                continue
            p_rc = (f"What was the {name} ({units}) for {ym_name(t)}? "
                    "If you are not certain, give your single best estimate.")
            items.append({"id": f"{sid}|{t}|rc", "kind": "rc", "series": sid, "origin": t,
                          "target_month": t, "y_true": s[t], "sd_diff": sd_diff, "prompt": p_rc})

    # deterministic shuffle: a run cut short by the deadline still covers every
    # series, kind and date uniformly instead of only the earliest ones
    rng.shuffle(items)
    with open(os.path.join(a.out, "prompts.jsonl"), "w") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    with open(os.path.join(a.out, "meta.json"), "w") as f:
        json.dump(meta, f)
    with open(os.path.join(a.out, "fred_snapshot.json"), "w") as f:
        json.dump(snapshot, f)
    kinds = {}
    for it in items:
        kinds[it["kind"]] = kinds.get(it["kind"], 0) + 1
    print(f"{len(items)} items {kinds} from {len(SERIES)} series -> {a.out}/prompts.jsonl")


if __name__ == "__main__":
    sys.exit(main())
