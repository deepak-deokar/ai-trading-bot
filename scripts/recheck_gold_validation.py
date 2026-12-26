# ruff: noqa
"""Separate check of docs/gold-validation: own completeness rule, candles, hours, strong moves and swings
from the 1-minute files. Shares no code with the validation. Reads 2014-2023 only."""
import glob, os
import numpy as np, pandas as pd
fs = [f for f in sorted(glob.glob(os.path.expanduser("~/TradingData/xauusd/bars_1m/XAUUSD_*.npz"))) if f[-10:-4] <= "202312"]
def read(f):
    z = np.load(f); return pd.DataFrame({"t": z["minute_utc"], **{p: (z[f"bid_{p}"] + z[f"ask_{p}"]) / 2 for p in ("open", "high", "low", "close")}})
m = pd.concat([read(f) for f in fs])
m.index = pd.to_datetime(m.t, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)  # 17:00 becomes 00:00
n = m.close.groupby(m.index.normalize()).size(); n = n[n.index.dayofweek < 5]; full = n >= 1311
good = set(n.index[full & (full.astype(int).rolling(20).sum().shift(1) >= 15)])
agg = {"open": "first", "high": "max", "low": "min", "close": "last"}
q, h = m.resample("15min").agg(agg).dropna(), m.resample("1h").agg(agg).dropna()
parts = q.close.resample("1h").count().reindex(h.index)
R = os.path.expanduser("~/TradingData/gold-validation/")
print("usable days", {y: sum(d.year == y for d in good) for y in (2021, 2022, 2023)})
# 1 and 2: hours
w = h[parts == 4]; size = w.high - w.low; usual = size.groupby(w.index.hour).transform(lambda s: s.rolling(20).mean().shift(1)); busy = (size / usual)
after = busy.reindex(w.index + pd.Timedelta(hours=1)).to_numpy(); use = w.index.normalize().isin(list(good))
for name, ys in (("2021", [2021]), ("2022", [2022]), ("2023", [2023]), ("together", [2021, 2022, 2023])):
    z = use & w.index.year.isin(ys); b3 = w.index.hour.isin([15, 16, 17]); known = z & np.isfinite(after) & busy.notna().to_numpy(); g = busy.to_numpy() >= 1.5
    print(name, "08-11 against other hours", round(size[z & b3].median() / size[z & ~b3].median(), 4), "| next hour busy after busy / other", round((after[known & g] >= 1.5).mean(), 4), round((after[known & ~g] >= 1.5).mean(), 4), (known & g).sum(), (known & ~g).sum())
# 4: strong moves
e = pd.read_csv(R + "strong_moves.csv"); pc = h.close.shift(1).fillna(h.close); atr = (np.maximum(h.high, pc) - np.minimum(h.low, pc)).rolling(14).mean(); atr.index += pd.Timedelta(hours=1)
c = q.iloc[e.k]; a = atr.reindex(c.index + pd.Timedelta(minutes=15), method="ffill").to_numpy(); C = q.close.to_numpy(); mv = C[e.k] - C[e.k - 4]
pos = np.where(e.d > 0, (c.close - c.low) / (c.high - c.low), (c.high - c.close) / (c.high - c.low))
day = q.index.normalize(); ok4 = np.zeros(len(q), bool); ok4[:-4] = ((q.index[4:] - q.index[:-4]) == pd.Timedelta(hours=1)) & (day[4:] == day[:-4])
rng = pd.concat([q.high.shift(-j) for j in range(1, 5)], axis=1).max(axis=1) - pd.concat([q.low.shift(-j) for j in range(1, 5)], axis=1).min(axis=1)
u = rng.where(ok4).groupby(q.index.time).transform(lambda s: s.shift(1).rolling(20, min_periods=10).mean()).to_numpy()[e.k]
net = np.where(ok4[e.k], (C[np.minimum(e.k + 4, len(C) - 1)] - C[e.k]) * e.d, np.nan); st = np.where(net >= .25 * u, 1, np.where(net <= -.25 * u, -1, 0)); k = np.isfinite(net) & e["60_state"].notna().to_numpy() & np.isfinite(u)
print("strong moves", len(e), "| size differs", int((abs(abs(mv) / a - e["size"]) > 1e-4).sum()), "| closing position differs", int((abs(pos - e.closed_at) > 1e-4).sum()), "| outcome differs", int((st[k] != e["60_state"][k]).sum()), "of", int(k.sum()))
z = e[e.usable & e["60_state"].notna() & (e.vol3 >= 0)]; print("raw balance near minus far", {y: round(z[z.year.isin(ys) & (z.close3 == 2)]["60_state"].mean() - z[z.year.isin(ys) & (z.close3 == 0)]["60_state"].mean(), 4) for y, ys in (("2021", [2021]), ("2022", [2022]), ("2023", [2023]), ("together", [2021, 2022, 2023]))})
# 5: moves after sustained high volatility
t = pd.read_csv(R + "sustained_high_moves.csv"); x = m.close.to_numpy(); bad = 0
for r in t.itertuples():
    s = x[r.confirmed: r.end + 1] * r.d; top = np.maximum.accumulate(s); drop = top - s
    bad += not ((drop[:-1] < r.back + 1e-9).all() and (not r.ended or drop[-1] >= r.back - 1e-4) and abs((s.max() - s[0]) / r.back - r.further) < 1e-3)
s4 = (q.high.rolling(4).max() - q.low.rolling(4).min()).where(np.r_[[False] * 3, (((q.index[3:] - q.index[:-3]) == pd.Timedelta(minutes=45)) & (day[3:] == day[:-3]))])
ratio = s4 / s4.groupby(q.index.time).transform(lambda s: s.shift(1).rolling(20, min_periods=10).mean())
at = np.searchsorted((q.index + pd.Timedelta(minutes=15)).to_numpy(), (m.index[t.confirmed] + pd.Timedelta(minutes=1)).to_numpy(), side="right") - 1
print("moves after sustained high", len(t), "| wrong path", bad, "| state wrong", int((~((ratio.to_numpy()[at] >= 1.5) & (ratio.to_numpy()[at - 4] >= 1.5))).sum()), "| average further, usable", round(t[t.usable].further.mean(), 4), int(t.usable.sum()))
