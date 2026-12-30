"""Hijri seasons in Saudi weekly point-of-sale spending.  python analysis.py
Data: SAMA weekly POS reports, republished by KAPSARC (public domain)."""
import json
import numpy as np, pandas as pd, statsmodels.api as sm
from hijridate import Gregorian

V, URL = "Value of Transactions (In Thousand SAR)", __file__.rsplit("analysis.py", 1)[0] + "raw/"
WINDOWS = ["pre_ramadan", "ramadan_1_20", "ramadan_last", "eid_fitr", "pre_adha", "eid_adha"]
START = "2020-07-05"          # first full week after the VAT rise of 1 July 2020
TEST = "2023-01-01"           # first forecast origin


def window(d):
    h = Gregorian(d.year, d.month, d.day).to_hijri(); m, x = h.month, h.day
    if m == 8 and x >= 16: return "pre_ramadan"
    if m == 9: return "ramadan_1_20" if x <= 20 else "ramadan_last"
    if m == 10 and x <= 7: return "eid_fitr"
    if m == 12 and x <= 9: return "pre_adha"
    if m == 12 and x <= 16: return "eid_adha"
    return "ordinary"


def load():
    a = pd.read_csv(URL + "pos.csv", encoding="utf-8-sig", parse_dates=["starting_date"])
    b = pd.read_csv(URL + "detailed-point-of-sale-transactions-by-sector-and-city.csv", encoding="utf-8-sig", parse_dates=["starting_date"])
    a = a[(a.number_value_change_transactions == V) & (a.city == "Total")]
    b = b[(b.number_value_change_transactions == V) & (b.sectors.str.strip() == "20.Total")].set_index("starting_date").value
    p = a.pivot(index="starting_date", columns="sectors", values="value").sort_index()
    # The source labels one week 20 June 2020; its neighbours show it starts on Sunday 21 June.
    p.index = p.index.where(p.index != "2020-06-20", pd.Timestamp("2020-06-21"))
    both = p.index.intersection(b.index)
    assert np.allclose(p.Total[both], b[both], rtol=1e-5)
    total = pd.concat([p.Total, b[~b.index.isin(p.index)]]).sort_index() / 1e6   # SAR billion
    assert (total.index.to_series().diff().dropna().dt.days == 7).all()
    return total[START:], p.drop(columns="Total")[START:] / 1e6


def features(index, shift=0):
    """Share of each week's seven days in each window. `shift` moves the Hijri windows (placebo)."""
    f = pd.DataFrame(0.0, index=index, columns=WINDOWS + ["payday", "after_payday", "national_day"])
    for w in index:
        for k in range(7):
            d = w + pd.Timedelta(days=k)
            s = window(d + pd.Timedelta(days=shift))
            if s in WINDOWS: f.loc[w, s] += 1 / 7
            if d.day >= 27: f.loc[w, "payday"] += 1 / 7       # state salaries: 27th
            if d.day <= 5: f.loc[w, "after_payday"] += 1 / 7
            if (d.month, d.day) == (9, 23): f.loc[w, "national_day"] = 1
    return f


def base(index):
    t = np.asarray((index - pd.Timestamp(START)).days / 365.25, float)
    return pd.DataFrame({"const": 1.0, "t": t, "t2": t ** 2}, index=index)


def gregorian(index, harmonics=2):
    a = 2 * np.pi * np.asarray(index.dayofyear + 3) / 365.25
    return pd.DataFrame({f"{n}{k}": g(k * a) for k in range(1, harmonics + 1) for n, g in (("s", np.sin), ("c", np.cos))}, index=index)


PAY = ["payday", "after_payday", "national_day"]


def design(index, kind, F):
    parts = [base(index), F.loc[index, PAY]]
    if kind in ("gregorian", "both"): parts.append(gregorian(index))
    if kind in ("hijri", "both"): parts.append(F.loc[index, WINDOWS])
    return pd.concat(parts, axis=1)


def effects(y, F, lags=8):
    r = sm.OLS(np.log(y), design(y.index, "both", F)).fit(cov_type="HAC", cov_kwds={"maxlags": lags}, use_t=True)
    ci = r.conf_int().loc[WINDOWS + PAY]
    pct = lambda x: (np.exp(x) - 1) * 100
    return r, pd.DataFrame({"effect_pct": pct(r.params[ci.index]), "low": pct(ci[0]), "high": pct(ci[1]), "p": r.pvalues[ci.index]})


def backtest(y, F, kinds=("trend", "gregorian", "hijri", "both"), horizons=(1, 4, 13)):
    """Refit every week on past data only, then forecast one week h weeks ahead."""
    out, ly = [], np.log(y)
    X = {k: design(y.index, k, F) for k in kinds}
    for i in range(y.index.get_loc(pd.Timestamp(TEST)), len(y)):
        for h in horizons:
            o = i - h                                  # last observed week
            for k in kinds:
                A, b = X[k].iloc[:o + 1], ly.iloc[:o + 1]
                c = np.linalg.lstsq(A.to_numpy(), b.to_numpy(), rcond=None)[0]
                level = (b - A.to_numpy() @ c).iloc[-8:].mean()   # same level correction for all models
                out.append((y.index[i], h, k, y.iloc[i], np.exp(X[k].iloc[i].to_numpy() @ c + level)))
            # Same week last year, scaled by growth over the last eight observed weeks.
            growth = y.iloc[o - 7:o + 1].sum() / y.iloc[o - 59:o - 51].sum()
            out.append((y.index[i], h, "last_year", y.iloc[i], y.iloc[i - 52] * growth))
    r = pd.DataFrame(out, columns="week h model actual forecast".split())
    r["ape"] = (r.forecast / r.actual - 1).abs() * 100
    return r


def dm(e1, e2, h):
    """Diebold-Mariano on absolute percentage errors, HAC with max(h-1, 4) lags. Positive: model 2 is better."""
    d = np.asarray(e1) - np.asarray(e2)
    r = sm.OLS(d, np.ones(len(d))).fit(cov_type="HAC", cov_kwds={"maxlags": max(h - 1, 4)}, use_t=True)
    return float(r.params[0]), float(r.pvalues[0])


def main():
    pd.set_option("display.width", 250, "display.max_columns", 30)
    y, sectors = load(); F = features(y.index)
    pd.concat([y.rename("sar_bn"), F], axis=1).round(4).to_csv("weekly_total.csv")
    print(f"{len(y)} weeks, {y.index[0].date()} to {y.index[-1].date()}")
    fit, eff = effects(y, F); print(eff.round(3)); print("R2", round(fit.rsquared, 3), "DW", round(sm.stats.durbin_watson(fit.resid), 2))
    for lags in (4, 13): print("HAC", lags, effects(y, F, lags)[1].p[WINDOWS].round(4).to_dict())
    days = dict(zip(WINDOWS, (14.5, 20, 9.5, 7, 9, 7)))   # mean days per window
    net = lambda ws: (np.exp(sum(fit.params[w] * days[w] for w in ws) / sum(days[w] for w in ws)) - 1) * 100
    print("net Ramadan season", round(net(WINDOWS[:4]), 1), "net Hajj season", round(net(WINDOWS[4:]), 1))
    print("season weeks per window", (F[WINDOWS] > 0).sum().to_dict())
    # Robustness: other Gregorian controls, dropping 2020-21
    for K in (1, 3, 4):
        X = pd.concat([base(y.index), F, gregorian(y.index, K)], axis=1); c = sm.OLS(np.log(y), X).fit().params[WINDOWS]
        print("harmonics", K, ((np.exp(c) - 1) * 100).round(1).to_dict())
    print("from 2022", effects(y["2022":], F["2022":])[1].effect_pct[WINDOWS].round(1).to_dict())
    # Leave one year out
    loo = pd.DataFrame({yr: effects(y[y.index.year != yr], F)[1].effect_pct[WINDOWS] for yr in range(2021, 2027)}); print(loo.round(1))
    # Placebo: Hijri windows moved to wrong dates
    rs = lambda S: sm.OLS(np.log(y), design(y.index, "both", S)).fit().rsquared
    true, placebo = rs(F), {s: rs(features(y.index, s)) for s in range(-168, 169, 7) if abs(s) >= 28}
    print("placebo: true R2", round(true, 4), "best placebo", round(max(placebo.values()), 4), "n", len(placebo), "without windows", round(sm.OLS(np.log(y), design(y.index, "gregorian", F)).fit().rsquared, 4))
    # Sectors
    S = {}
    for c in sectors: S[c] = effects(sectors[c], F)[1]
    sec = pd.DataFrame({c: e.effect_pct[WINDOWS] for c, e in S.items()}).T; secp = pd.DataFrame({c: e.p[WINDOWS] for c, e in S.items()}).T
    share = (sectors.loc["2024"].sum() / sectors.loc["2024"].sum().sum() * 100).rename("share_2024")
    print(pd.concat([share, sec], axis=1).round(1).sort_values("share_2024", ascending=False)); print(secp.round(3))
    pd.concat([share, sec, secp.add_suffix("_p")], axis=1).round(4).to_csv("sector_effects.csv")
    # Forecasts
    bt = backtest(y, F); bt.round({"actual": 4, "forecast": 4, "ape": 4}).to_csv("backtest.csv", index=False)
    print(bt.groupby(["h", "model"]).ape.mean().unstack().round(2))
    season = F[WINDOWS].sum(axis=1) > 0
    print("Hijri-season weeks only"); print(bt[bt.week.map(season)].groupby(["h", "model"]).ape.mean().unstack().round(2)); print("other weeks"); print(bt[~bt.week.map(season)].groupby(["h", "model"]).ape.mean().unstack().round(2))
    print("test weeks", bt.week.nunique(), "season weeks", int(season[TEST:].sum()))
    for h in (1, 4, 13):
        e = bt[bt.h == h].pivot(index="week", columns="model", values="ape")
        print(h, "greg-hijri", dm(e.gregorian, e.hijri, h), "greg-both", dm(e.gregorian, e.both, h), "last_year-hijri", dm(e.last_year, e.hijri, h))
        print("   by year", e.groupby(e.index.year).mean().round(2).to_dict("index"))
    eff.round(4).to_csv("effects.csv")


if __name__ == "__main__": main()
