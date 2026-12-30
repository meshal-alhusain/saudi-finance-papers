import numpy as np, pandas as pd
from analysis import WINDOWS, backtest, effects, features, window


def test_window_dates():
    # Ramadan 1446 began on 1 March 2025, Eid al-Fitr on 30 March, Eid al-Adha on 6 June.
    for d, w in {"2025-02-28": "pre_ramadan", "2025-03-01": "ramadan_1_20", "2025-03-29": "ramadan_last",
                 "2025-03-30": "eid_fitr", "2025-06-05": "pre_adha", "2025-06-06": "eid_adha", "2025-09-01": "ordinary"}.items():
        assert window(pd.Timestamp(d)) == w


def fake(effect):
    i = pd.date_range("2020-07-05", "2026-03-22", freq="7D"); F = features(i)
    t = np.arange(len(i)); rng = np.random.default_rng(3)
    return pd.Series(np.exp(2 + .001 * t + effect * F.ramadan_last + .05 * F.payday + rng.normal(0, .02, len(i))), i), F


def test_recovers_known_effect_and_no_false_one():
    y, F = fake(.3); e = effects(y, F)[1]
    assert abs(e.effect_pct["ramadan_last"] - (np.exp(.3) - 1) * 100) < 4
    assert abs(e.effect_pct["pre_adha"]) < 4


def test_backtest_uses_only_the_past():
    y, F = fake(.3); a = backtest(y, F, ("both",), (4,)).set_index("week").forecast
    z = y.copy(); z["2025":] *= 5
    b = backtest(z, F, ("both",), (4,)).set_index("week").forecast
    cut = pd.Timestamp("2025-01-05") + pd.Timedelta(weeks=3)
    assert np.allclose(a[:cut - pd.Timedelta(days=1)], b[:cut - pd.Timedelta(days=1)])
