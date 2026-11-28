"""Figures + derived numbers for the Case Study Dashboard report.

Sources (read-only): ~/Documents/case-study — the course workbook
"Dynamic Wealth Management (DWM).xlsx" (inputs), data/processed/workbook.json
(inputs as the dashboard ingests them) and data/processed/results.json (the
dashboard's computed answers). Every case is recomputed here in plain Python
from the workbook cells and asserted equal to results.json before anything is
drawn or derived.
"""
import hashlib, json, sys
from pathlib import Path

import numpy as np
import openpyxl
from scipy.optimize import brentq

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from chartstyle import *  # noqa: E402,F403

REPO = Path.home() / "Documents/case-study"
XLSX = REPO / "Dynamic Wealth Management (DWM).xlsx"
FIG = HERE / "fig"; FIG.mkdir(exist_ok=True)
RES = json.loads((REPO / "data/processed/results.json").read_text())
WBJ = json.loads((REPO / "data/processed/workbook.json").read_text())
out = {}


def close(a, b, tol=1e-9):
    assert abs(a - b) <= tol * max(1, abs(b)), (a, b)


# ── Workbook: confirm the file the dashboard hashed, read the input cells ──
assert hashlib.sha256(XLSX.read_bytes()).hexdigest()[:16] == WBJ["sha256"]
wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
wf = openpyxl.load_workbook(XLSX, read_only=True, data_only=False)
c1, c1f = wb["Case 1"], wf["Case 1"]
c1v = {c.coordinate: c.value for row in c1.iter_rows() for c in row if c.value is not None}
c1fv = {c.coordinate: c.value for row in c1f.iter_rows() for c in row if c.value is not None}
out["case1_cells"] = dict(D4=c1v["D4"], E21=c1v["E21"], F21_formula=c1fv["F21"], J21=c1v["J21"])
assert "$15,000" in c1v["D4"] and "2%" in c1v["D4"]
assert c1v["E21"] == 20000 and c1fv["F21"] == "=E21*1.03"

# ── Case 1: annuities at r = 6% ──
r = 0.06
pv_ann = lambda A, N, r: A * (1 - (1 + r) ** -N) / r
pvA = lambda r: pv_ann(30000, 25, r)
pvB = lambda r: pv_ann(50000, 15, r) / (1 + r) ** 10
pvC = lambda C, g, r: C / (r - g)
# Plan A and B cross-checked against the explicit workbook cash-flow rows
rowA = [c1v[f"{col}13"] for col in ["E","F","G","H","I","J","K","L","M","N","O","P","Q","R","S","T","U","V","W","X","Y","Z","AA","AB","AC"]]
rowB = {t: c1v.get(f"{col}17", 0) for t, col in enumerate(["D","E","F","G","H","I","J","K","L","M","N","O","P","Q","R","S","T","U","V","W","X","Y","Z","AA","AB","AC"])}
close(sum(cf / (1 + r) ** (t + 1) for t, cf in enumerate(rowA)), pvA(r))
close(sum(cf / (1 + r) ** t for t, cf in rowB.items()), pvB(r))
close(pvA(r), RES["case1"]["A"]); close(pvB(r), RES["case1"]["B"])
close(pvC(20000, .02, r), RES["case1"]["C"]); close(pvC(15000, .02, r), RES["case1"]["C_textbook_15k"])
variants = [("Case brief and workbook text (D4)", 15000, .02), ("Dashboard and memo (ingest-excel.mjs)", 20000, .02),
            ("Workbook cash-flow cells (E21:J21)", 20000, .03)]
out["case1"] = dict(A=pvA(r), B=pvB(r), variants=[dict(basis=b, C=C, g=g, pv=pvC(C, g, r),
                    rank=1 + sum(pvC(C, g, r) < x for x in (pvA(r), pvB(r)))) for b, C, g in variants])
out["case1"]["breakeven_C_at_2pct"] = pvA(r) * (r - .02)
out["case1"]["breakeven_g_at_15k"] = r - 15000 / pvA(r)
# Discount rate at which Plan A overtakes Plan C ($20k, 2%), and B vs A ordering
out["case1"]["r_C20_equals_A"] = brentq(lambda x: pvC(20000, .02, x) - pvA(x), 0.0201 + 1e-6, 0.30)
out["case1"]["r_C15_equals_A"] = brentq(lambda x: pvC(15000, .02, x) - pvA(x), 0.0201 + 1e-6, 0.30)
rs = np.linspace(0.03, 0.10, 141)
assert all(pvA(x) > pvB(x) for x in rs)

fig, ax = plt.subplots(figsize=(COL_W, 2.75))
ax.plot(rs, [pvA(x) for x in rs], color=BLUE, lw=1.5, label="A  $30,000 a year for 25 years")
ax.plot(rs, [pvB(x) for x in rs], color=ORANGE, lw=1.5, label="B  $50,000 a year, years 11–25")
ax.plot(rs, [pvC(20000, .02, x) for x in rs], color=AQUA, lw=1.5, label="C  $20,000 growing 2% (dashboard)")
ax.plot(rs, [pvC(15000, .02, x) for x in rs], color=AQUA, lw=1.2, ls=(0, (4, 2.5)), label="C  $15,000 growing 2% (case brief)")
ax.axvline(r, color=GREY, lw=0.6, ls=(0, (3, 2)))
ax.text(r + 0.0007, 1.03e6, "r = 6%", fontsize=6.8, color=MUTED, va="top")
for x, y, t in [(r, pvA(r), "A"), (r, pvB(r), "B"), (r, pvC(20000, .02, r), "C"), (r, pvC(15000, .02, r), "C")]:
    ax.plot(x, y, "o", ms=3.6, color=dict(A=BLUE, B=ORANGE, C=AQUA)[t], mec="white", mew=0.8, zorder=4)
ax.legend(loc="upper right", handlelength=2.2, borderaxespad=0.2)
ax.set(xlim=(0.03, 0.10), ylim=(0, 1.05e6), xlabel="Discount rate", ylabel="Present value")
ax.xaxis.set_major_formatter(pct())
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v/1000:,.0f}k"))
save(fig, FIG / "case1_pv.svg")

# ── Case 2: OceanBlue, MWRR vs TWRR ──
yrs = [(int(row[1].value), row[2].value, row[3].value) for row in wb["Case 2"].iter_rows(min_row=8, max_row=12)]
assert [(y["year"], y["aumMn"], y["netReturn"]) for y in WBJ["case2"]["years"]] == yrs
aum = [a for _, a, _ in yrs]; ret = [x for *_, x in yrs]
end = [a * (1 + x) for a, x in zip(aum, ret)]
cfs = [-aum[0]] + [-(aum[t] - end[t - 1]) for t in range(1, 5)] + [end[-1]]
for a, b in zip(cfs, RES["case2"]["cfs"]):
    close(a, b)
npv = lambda c, x: sum(v / (1 + x) ** t for t, v in enumerate(c))
mwrr = brentq(lambda x: npv(cfs, x), 0.0, 0.5)
twrr = np.prod([1 + x for x in ret]) ** (1 / 5) - 1
close(mwrr, RES["case2"]["mwrr"], 1e-8); close(twrr, RES["case2"]["twrr"])
# Three sign changes allow up to three IRRs: scan for roots on (-90%, 1000%)
grid = np.concatenate([np.linspace(-0.9, 1, 4000), np.linspace(1, 10, 2000)])
vals = [npv(cfs, x) for x in grid]
roots = [brentq(lambda x: npv(cfs, x), grid[i], grid[i + 1]) for i in range(len(grid) - 1) if vals[i] * vals[i + 1] < 0]
out["case2"] = dict(cfs=cfs, end=end, mwrr=mwrr, twrr=twrr, gap_pp=(twrr - mwrr) * 100, irr_roots=roots,
                    cumulative_growth=float(np.prod([1 + x for x in ret]) - 1),
                    weights=[a / sum(aum) for a in aum])

fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.35), gridspec_kw=dict(wspace=0.3))
x = np.arange(1, 6)
a1.bar(x, aum, color=BLUE, width=0.58)
for xi, a in zip(x, aum):
    a1.text(xi, a + 2, f"${a}M", ha="center", fontsize=6.8, color=INK)
a1.set(xticks=x, xticklabels=[f"Y{i}" for i in x], ylim=(0, 120), ylabel="AUM at start of year ($M)")
a1.set_title("Capital at work")
cols = [BLUE if v >= 0 else ORANGE for v in ret]
a2.bar(x, ret, color=cols, width=0.58)
for xi, v in zip(x, ret):
    a2.text(xi, v + (0.008 if v >= 0 else -0.008), f"{v*100:+.0f}%".replace("-", "−"), ha="center",
            va="bottom" if v >= 0 else "top", fontsize=6.8, color=INK)
a2.axhline(0, color=INK, lw=0.6)
a2.axhline(twrr, color=INK, lw=0.7, ls=(0, (3, 2)))
a2.axhline(mwrr, color=GREY, lw=0.7, ls=(0, (1, 1.5)))
a2.text(5.58, twrr + 0.002, f"TWRR {twrr*100:.2f}%", fontsize=6.6, color=INK, ha="left", va="bottom", clip_on=False)
a2.text(5.58, mwrr - 0.002, f"MWRR {mwrr*100:.2f}%", fontsize=6.6, color=MUTED, ha="left", va="top", clip_on=False)
a2.set(xticks=x, xticklabels=[f"Y{i}" for i in x], ylim=(-0.09, 0.26), xlim=(0.5, 5.5), ylabel="Net return")
a2.yaxis.set_major_formatter(pct())
a2.set_title("Return earned")
save(fig, FIG / "case2_returns.svg")

# ── Case 3: Orion facility, NPV and IRR at 12% ──
c3 = wb["Case 3"]
cfA = [c3[f"{c}16"].value for c in "DEFGHI"]; cfB = [c3[f"{c}20"].value for c in "DEFGHI"]
cfC = [c3[f"{c}24"].value for c in "DEFG"]
assert [p["cashFlowsMn"] for p in WBJ["case3"]["projects"]] == [cfA, cfB, cfC]
k = 0.12
irrA = brentq(lambda x: npv(cfA, x), 0, 1); irrB = brentq(lambda x: npv(cfB, x), 0, 1)
for key, cf, irr in [("A", cfA, irrA), ("B", cfB, irrB)]:
    close(npv(cf, k), RES["case3"][key]["npv"]); close(irr, RES["case3"][key]["irr"], 1e-8)
close(npv(cfC, k), RES["case3"]["C"]["npv"]); assert RES["case3"]["C"]["irr"] is None
# Type C: NPV(r) = -4.3 + 10x - 6x^2 - 2x^3 with x = 1/(1+r) > 0; its maximum is negative, so no IRR exists
xs = np.linspace(1e-6, 50, 2_000_001)
fC = -4.3 + 10 * xs - 6 * xs**2 - 2 * xs**3
xmax = xs[np.argmax(fC)]
diff = lambda x: npv(cfB, x) - npv(cfA, x)
rr = np.linspace(0.0005, 1.0, 2000)
out["case3"] = dict(A=dict(npv=npv(cfA, k), irr=irrA, undiscounted=sum(cfA)), B=dict(npv=npv(cfB, k), irr=irrB, undiscounted=sum(cfB)),
                    C=dict(npv=npv(cfC, k), max_npv=float(fC.max()), r_at_max=float(1 / xmax - 1), undiscounted=sum(cfC)),
                    B_beats_A_all_r_0_to_100=bool(all(diff(x) > 0 for x in rr)),
                    pi_A=npv(cfA, k) / 9, pi_B=npv(cfB, k) / 7)
assert out["case3"]["C"]["max_npv"] < 0

fig, ax = plt.subplots(figsize=(COL_W, 2.6))
rg = np.linspace(0, 0.30, 301)
ax.plot(rg, [npv(cfA, x) for x in rg], color=BLUE, lw=1.5, label="Type A  (−$9M up front)")
ax.plot(rg, [npv(cfB, x) for x in rg], color=ORANGE, lw=1.5, label="Type B  (−$7M up front)")
ax.plot(rg, [npv(cfC, x) for x in rg], color=AQUA, lw=1.5, label="Type C  (−$4.3M up front, no IRR)")
ax.axhline(0, color=INK, lw=0.6)
ax.axvline(k, color=GREY, lw=0.6, ls=(0, (3, 2)))
ax.text(k + 0.003, 5.15, "12% hurdle", fontsize=6.8, color=MUTED, va="top")
for irr, col in [(irrA, BLUE), (irrB, ORANGE)]:
    ax.plot(irr, 0, "o", ms=3.8, color=col, mec="white", mew=0.8, zorder=4)
ax.annotate(f"IRR A {irrA*100:.2f}%", (irrA, 0), xytext=(-6, -13), textcoords="offset points", fontsize=6.8, ha="right")
ax.annotate(f"IRR B {irrB*100:.2f}%", (irrB, 0), xytext=(4, 7), textcoords="offset points", fontsize=6.8)
ax.legend(loc="upper right", handlelength=2.2, borderaxespad=0.2)
ax.set(xlim=(0, 0.30), ylim=(-2.6, 5.3), xlabel="Discount rate", ylabel="NPV ($M)")
ax.xaxis.set_major_formatter(pct()); ax.yaxis.set_major_formatter(num(1))
save(fig, FIG / "case3_npv.svg")

# ── Case 4: bonds priced at a 7% market rate ──
c4 = wb["Case 4"]
bonds = {}
for key, (fv, cr, dr, n, m) in {
        "A": [c4[c].value for c in ("C6", "C7", "C8", "C10", "C11")],
        "B": [c4[c].value for c in ("F6", "F7", "F8", "F10", "F11")],
        "C": [c4[c].value for c in ("I6", "I7", "I8", "I10", "I11")]}.items():
    pmt = cr * fv / m
    price = lambda y, pmt=pmt, n=n, m=m, fv=fv: sum(pmt / (1 + y / m) ** i for i in range(1, n * m + 1)) + fv / (1 + y / m) ** (n * m)
    p = price(dr); cy = cr * fv / p
    close(p, RES["case4"][key]["price"]); close(cy, RES["case4"][key]["currentYield"])
    bonds[key] = dict(face=fv, coupon=cr, m=m, years=n, pmt=pmt, price=p, cy=cy, premium=p > fv,
                      eff_annual_yield=(1 + dr / m) ** m - 1, price_fn=price)
out["case4"] = {k_: {kk: v for kk, v in b.items() if kk != "price_fn"} for k_, b in bonds.items()}

fig, ax = plt.subplots(figsize=(COL_W, 2.55))
ys = np.linspace(0.03, 0.11, 161)
for key, col in zip("ABC", SERIES):
    b = bonds[key]
    ax.plot(ys, [b["price_fn"](y) for y in ys], color=col, lw=1.5)
    ax.plot(0.07, b["price"], "o", ms=3.8, color=col, mec="white", mew=0.8, zorder=4)
    ax.annotate(f"${b['price']:,.2f}", (0.07, b["price"]), xytext=(5, 3), textcoords="offset points",
                fontsize=6.8, va="bottom")
for key, col, lab in [("A", BLUE, "A  6% annual coupon, 4 years"), ("B", ORANGE, "B  4% semiannual, 3 years"),
                      ("C", AQUA, "C  8% quarterly, 2 years")]:
    ax.plot([], [], color=col, lw=1.5, label=lab)
ax.legend(loc="upper right", handlelength=2.2, borderaxespad=0.2)
ax.axhline(1000, color=GREY, lw=0.6, ls=(0, (3, 2)))
ax.axvline(0.07, color=GREY, lw=0.6, ls=(0, (3, 2)))
ax.text(0.0705, 1128, "7% market rate", fontsize=6.8, color=MUTED, va="top")
ax.text(0.1095, 1003, "par", fontsize=6.6, color=MUTED, va="bottom", ha="right")
ax.set(xlim=(0.03, 0.11), ylim=(800, 1135), xlabel="Market discount rate (nominal, annual)", ylabel="Price per $1,000 face")
ax.xaxis.set_major_formatter(pct()); ax.yaxis.set_major_formatter(num(prefix="$"))
save(fig, FIG / "case4_price.svg")

# ── Case 5: money-market yields ──
c5 = wb["Case 5"]
inst = {row[1].value: dict(price=row[2].value, par=row[3].value, days=row[4].value)
        for row in c5.iter_rows(min_row=7, max_row=9)}
for key, v in inst.items():
    hpy = (v["par"] - v["price"]) / v["price"]; eay = (1 + hpy) ** (365 / v["days"]) - 1; mmy = hpy * 360 / v["days"]
    close(hpy, RES["case5"][key]["hpy"]); close(eay, RES["case5"][key]["eay"]); close(mmy, RES["case5"][key]["mmy"])
    v.update(hpy=hpy, eay=eay, mmy=mmy)
out["case5"] = inst
out["case5_ranks"] = {m: sorted(inst, key=lambda k_: -inst[k_][m]) for m in ("hpy", "eay", "mmy")}

json.dump(out, open(HERE / "derived.json", "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=float))
