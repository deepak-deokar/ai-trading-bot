# ruff: noqa
"""Separate check of docs/gold-volatility results: own candles, ATR, states and swings from the 1-minute files.
Shares no code with the study. Usage: .venv/bin/python scripts/recheck_gold_volatility.py"""

import glob, os
import numpy as np, pandas as pd

fs = [
    f
    for f in sorted(
        glob.glob(os.path.expanduser("~/TradingData/xauusd/bars_1m/XAUUSD_*.npz"))
    )
    if f[-10:-4] <= "202012"
]


def read(f):
    z = np.load(f)
    return pd.DataFrame(
        {
            "t": z["minute_utc"],
            **{
                p: (z[f"bid_{p}"] + z[f"ask_{p}"]) / 2
                for p in ("open", "high", "low", "close")
            },
        }
    )


m = pd.concat([read(f) for f in fs])
m.index = pd.to_datetime(m.t, unit="s", utc=True).dt.tz_convert(
    "America/New_York"
).dt.tz_localize(None) + pd.Timedelta(hours=7)
agg = {"open": "first", "high": "max", "low": "min", "close": "last"}
q = m.resample("15min").agg(agg).dropna()
h = m.resample("1h").agg(agg).dropna()
before = h.close.shift(1).fillna(h.close)
atr = (np.maximum(h.high, before) - np.minimum(h.low, before)).rolling(14).mean()
atr.index = atr.index + pd.Timedelta(hours=1)
R = os.path.expanduser("~/TradingData/gold-volatility/")
# 1. swings: check each saved 1 ATR move against the raw minute prices
t = pd.read_csv(R + "moves_1.csv")
x = m.close.to_numpy()
when = m.index
pick = np.random.default_rng(0).choice(len(t), 3000, replace=False)
bad = 0
known = atr.reindex(q.index + pd.Timedelta(minutes=15), method="ffill")
known = known[~known.index.duplicated()]
for r in t.iloc[pick].itertuples():
    s = x[int(r.confirmed) : int(r.end) + 1] * r.d
    best = np.maximum.accumulate(np.r_[x[int(r.begin)] * r.d, s])[1:]
    now = known.asof(when[int(r.confirmed)] + pd.Timedelta(minutes=1))
    drop = best - s
    ok = (
        abs(now - r.back) < 1e-3
        and (drop[:-1] < r.back + 1e-9).all()
        and (not r.ended or drop[-1] >= r.back - 1e-9)
        and (s.max() - s[0] >= r.back - 1e-9) == bool(r.go1)
    )
    ok &= x[int(r.top)] * r.d >= s.max() - 1e-9
    bad += not ok
print("1 ATR moves checked", len(pick), "wrong", bad)
# 2. next-hour windows: state and directionality
w = pd.read_csv(R + "windows.csv")
w = w[w.minutes == 60]
i = q.index
H, L, C = q.high, q.low, q.close
day = i.normalize()


def joined(k):
    return (
        (i.to_series().shift(-k) - i.to_series()) == pd.Timedelta(minutes=15 * k)
    ).to_numpy() & (pd.Series(day, i).shift(-k) == pd.Series(day, i)).to_numpy()


back3 = np.r_[[False] * 3, joined(3)[:-3]]
size = (H.rolling(4).max() - L.rolling(4).min()).where(back3)
usual = size.groupby(i.time).transform(
    lambda s: s.shift(1).rolling(20, min_periods=10).mean()
)
ratio = (size / usual).to_numpy()
st = np.where(
    np.isnan(ratio), -1, np.where(ratio <= 0.7, 0, np.where(ratio < 1.5, 1, 2))
)
b4 = np.r_[[False] * 4, joined(4)[:-4]]
r4 = np.r_[[np.nan] * 4, ratio[:-4]]
st[(ratio >= 1.5) & b4 & (r4 >= 1.5)] = 3
hi = pd.concat([H.shift(-j) for j in range(1, 5)], axis=1).max(axis=1)
lo = pd.concat([L.shift(-j) for j in range(1, 5)], axis=1).min(axis=1)
way = ((C.shift(-4) - C).abs() / (hi - lo)).to_numpy()
full = joined(4)
k = w.k.to_numpy()
print(
    "hours checked",
    len(k),
    "state agrees",
    (st[k] == w.state).mean(),
    "directionality max difference",
    np.nanmax(np.abs(way[k] - w.directional)),
    "windows whole",
    full[k].mean(),
)
for z, n in enumerate(("quiet", "normal", "high", "sustained high")):
    print(n, len(k[st[k] == z]), round(way[k][st[k] == z].mean(), 4))
