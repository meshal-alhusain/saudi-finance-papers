"""Figures for both papers.  python figures.py"""
import sys
sys.path[:0] = ["flat-rate", "hijri-pos"]
import matplotlib; matplotlib.use("svg")
import matplotlib.pyplot as plt, pandas as pd
from flat_rate import nominal, effective
from analysis import window

INK, SOFT, GRID, BLUE, ORANGE = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT,
    "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .7, "axes.axisbelow": True, "svg.fonttype": "path"})

# A1: rate against term
f, a = plt.subplots(figsize=(6.6, 3))
n = list(range(6, 301)); e = [effective(1, .03, k) * 100 for k in n]; m = [nominal(1, .03, k) * 100 for k in n]
a.plot(n, e, color=BLUE, lw=2); a.plot(n, m, color=ORANGE, lw=2); a.axhline(3, color=SOFT, lw=1.5, ls=(0, (4, 3)))
a.text(304, e[-1] + .03, "Effective annual rate", va="center"); a.text(304, m[-1] - .12, "Monthly rate × 12", va="center"); a.text(304, 3, "Quoted flat rate", va="center")
a.set(xlabel="Term in months", ylabel="Percent a year", ylim=(2.5, 6.2), xlim=(0, 300)); a.set_xticks(range(0, 301, 60)); f.savefig("flat-rate/fig1.svg", bbox_inches="tight"); plt.close(f)

# B1: weekly series with Ramadan marked
w = pd.read_csv("hijri-pos/weekly_total.csv", index_col=0, parse_dates=True)
f, a = plt.subplots(figsize=(6.6, 2.7)); a.plot(w.index, w.sar_bn, color=BLUE, lw=1.3)
d = pd.Series([window(x).startswith("ramadan") for x in pd.date_range(w.index[0], w.index[-1])], pd.date_range(w.index[0], w.index[-1]))
for _, g in d[d].groupby((~d).cumsum()[d]): a.axvspan(g.index[0], g.index[-1], color="#e3e3e3", lw=0)
a.set(ylabel="SAR billion a week", ylim=(0, None)); a.grid(axis="x", visible=False); f.savefig("hijri-pos/fig1.svg", bbox_inches="tight"); plt.close(f)

# B2: effects with intervals
x = pd.read_csv("hijri-pos/effects.csv", index_col=0)
L = {"pre_ramadan": "Last half of Shaban", "ramadan_1_20": "Ramadan 1 to 20", "ramadan_last": "Ramadan 21 to end", "eid_fitr": "Shawwal 1 to 7 (Eid al-Fitr)", "pre_adha": "Dhu al-Hijjah 1 to 9", "eid_adha": "Dhu al-Hijjah 10 to 16 (Eid al-Adha)"}
f, a = plt.subplots(figsize=(6.6, 2.6)); x = x.loc[list(L)][::-1]; y = range(len(x))
a.axvline(0, color=SOFT, lw=1); a.hlines(y, x.low, x.high, color=BLUE, lw=2); a.plot(x.effect_pct, y, "o", color=BLUE, ms=8, mec="white", mew=1.5)
for i, r in enumerate(x.itertuples()): a.text(r.high + 1.2, i, f"{r.effect_pct:+.0f}%", va="center")
a.set_yticks(list(y), [L[k] for k in x.index], color=INK); a.set(xlabel="Change in weekly spending, percent", xlim=(-36, 52)); a.grid(axis="y", visible=False); f.savefig("hijri-pos/fig2.svg", bbox_inches="tight"); plt.close(f)

# B3: forecast error, 4 weeks ahead
b = pd.read_csv("hijri-pos/backtest.csv", parse_dates=["week"]); b = b[b.h == 4]
W = ["pre_ramadan", "ramadan_1_20", "ramadan_last", "eid_fitr", "pre_adha", "eid_adha"]
s = b.week.map(w[W].sum(axis=1) > 0); t = b.groupby([s, "model"]).ape.mean().unstack(0)
M = {"last_year": "Same week\nlast year", "trend": "Trend and\npayday", "gregorian": "Gregorian\nseason", "hijri": "Hijri\nwindows", "both": "Both\ncalendars"}; t = t.loc[list(M)]
f, a = plt.subplots(figsize=(6.6, 2.8)); h = .36
for off, col, c, name in ((-.2, True, BLUE, "41 weeks touching a Hijri window"), (.2, False, ORANGE, "128 other weeks")):
    a.bar([i + off for i in range(5)], t[col], h, color=c, label=name)
    for i, v in enumerate(t[col]): a.text(i + off, v + .25, f"{v:.1f}", ha="center")
a.set_xticks(range(5), M.values(), color=INK, fontsize=8); a.set(ylabel="Mean absolute error, percent", ylim=(0, 20)); a.grid(axis="x", visible=False); a.legend(frameon=False, loc="upper right"); f.savefig("hijri-pos/fig3.svg", bbox_inches="tight"); plt.close(f)
print(t.round(1))
