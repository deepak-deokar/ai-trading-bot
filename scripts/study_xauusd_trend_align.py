# ruff: noqa: E501
"""Matching trends on 4h, 1h and 15m (rules: docs/xauusd-trend-align-plan.md).

Step 1 on 2014-2020; 2021-2022 only for candidates that pass. 2023-2024 is not run here.
Usage: PYTHONPATH=src .venv/bin/python scripts/study_xauusd_trend_align.py
"""

from __future__ import annotations

import importlib.util
import itertools
import json
import multiprocessing as mp
import sys
from pathlib import Path
from typing import Any

import numpy as np

from trading_bot.backtesting import box_theory as B
from trading_bot.backtesting import trend_align as T

_spec = importlib.util.spec_from_file_location("box", Path(__file__).with_name("study_xauusd_box_theory.py"))
assert _spec and _spec.loader
BX = importlib.util.module_from_spec(_spec)
sys.modules["box"] = BX
_spec.loader.exec_module(BX)

OUT = Path("docs/xauusd-trend-align")
TF, RISK, RUNS, SEED, HOLD = 15, 30.0, 200, 31, 96
LAST_SIGNAL_ENTRY = 14 * 60 + 45
MAX_DAY_LOSS, MIN_TRADES = -60.0, 300
GROUPS = ("15m only", "1h+15m", "4h+1h+15m", "4h opposite")
MAIN = "4h+1h+15m"
ENTRIES, STOPS, EXITS = ("align", "pullback"), ("atr", "swing"), (1.5, 3.0, None)
SCENARIOS = ("none", "raw", "equiti", "equiti2x")
NOTES = (
    "## Reading the result (written after the run)",
    "",
    "- None of the 24 candidates passes. One is above zero at Equiti costs (+$154 on 320 trades in 7 years, 21% winners) and it loses at 2x.",
    "- With the EMA trend, requiring the 4h to agree adds nothing: results are about the same when the 4h points the other way.",
    "- With the swing trend, full agreement plus a pullback is the best group: +0.23R before costs against -0.04R with the 4h opposite. It is a weak lead: about 320-350 trades, t about 2, found among 96 rows.",
    "- Those profits sit in a few trades. Hold-to-16:45 with the atr stop made $4,073 before costs, $2,799 of it from 5 trades of 326.",
    "- **Fairness check missed its target for the hold exit.** Random trades without costs average about +$2 to +$3 instead of $0. A separate check with random entries taken both long and short gives the same (+$2.01, se 0.44; 1.5R +$0.07, 3R +$0.55), so it comes from cutting losers and holding winners, not from knowing the direction. The twins get the same benefit, so the 'beats random' columns stay usable, but 'R no costs' for the hold exit is flattered by about 0.07R.",
)
W: dict[str, Any] = {}


def world(first: int, last: int) -> dict[str, Any]:
    bars = BX.load(first, last)
    wall = B.ny_wall_minutes(bars["minute_utc"])
    c = B.build_candles(bars, TF, wall)
    agreed, state = {}, {}
    for name, fn in T.TRENDS.items():
        s = {}
        for tf in (15, 60, 240):
            hc = T.higher_candles(bars, tf, wall)
            s[tf] = T.on_base(c, hc, fn(hc))
        a = s[15]
        state[name] = s
        agreed[name, GROUPS[0]] = a
        agreed[name, GROUPS[1]] = np.where(s[60] == a, a, 0)
        agreed[name, GROUPS[2]] = np.where((s[60] == a) & (s[240] == a), a, 0)
        agreed[name, GROUPS[3]] = np.where((s[60] == a) & (s[240] == -a), a, 0)
    lo = np.lib.stride_tricks.sliding_window_view(c.low, T.SWING_STOP_N).min(1)
    hi = np.lib.stride_tricks.sliding_window_view(c.h, T.SWING_STOP_N).max(1)
    pad = np.full(T.SWING_STOP_N - 1, np.nan)
    return {
        "bars": bars, "c": c, "agreed": agreed, "state": state, "atr": T.atr(c),
        "lo": np.concatenate((pad, lo)), "hi": np.concatenate((pad, hi)),
        "px": {s: B.Prices.scenario(bars, s) for s in SCENARIOS}, "pool": BX.TwinPool.of(c),
    }


def entry_ok(c: B.Candles) -> Any:
    """Signal candles whose next candle is the same day and opens 18:00-14:45."""
    n = len(c)
    clock = c.wall % 1440
    ok = np.zeros(n, dtype=bool)
    ok[:-1] = (c.day[1:] == c.day[:-1]) & ((clock[1:] <= LAST_SIGNAL_ENTRY) | (clock[1:] >= 18 * 60))
    ok[: 50 * 16 * 2] = False  # warm-up of the 4-hour EMA 50
    return ok


# ---------------------------------------------------------------- question 1
def clustered(x: Any, day: Any) -> tuple[float, float]:
    m = float(x.mean())
    _, inv = np.unique(day, return_inverse=True)
    s = np.bincount(inv, x - m)
    return m, m / (float(np.sqrt((s**2).sum())) / len(x))


def move_map(w: dict[str, Any]) -> list[dict[str, Any]]:
    c = w["c"]
    ok = entry_ok(c)
    clock = (c.wall - B.DAY_START) % 1440
    flat = np.searchsorted(c.wall, c.day * 1440 + B.DAY_START + (B.FLAT_AT - B.DAY_START) % 1440)
    rows = []
    for (trend, group), a in w["agreed"].items():
        k = np.flatnonzero(ok & (a != 0))
        d = a[k]
        e = k + 1
        row: dict[str, Any] = {"trend": trend, "group": group, "candles": len(k), "share": round(len(k) / int(ok.sum()), 3), "up_share": round(float((d > 0).mean()), 3)}
        for name, ahead in (("1h", 4), ("4h", 16), ("16:45", None)):
            end = flat[e] if ahead is None else np.minimum(e + ahead, flat[e])
            end = np.minimum(end, len(c) - 1)
            mv = (c.o[end] - c.o[e]) * d
            m, t = clustered(mv, c.day[e])
            # the same clock time's ordinary move, so gold's general drift is removed
            slot = clock[e] // TF
            allk = np.flatnonzero(ok) + 1
            alle = flat[allk] if ahead is None else np.minimum(allk + ahead, flat[allk])
            allmv = c.o[np.minimum(alle, len(c) - 1)] - c.o[allk]
            s2 = clock[allk] // TF
            base = np.bincount(s2, allmv, 96) / np.maximum(np.bincount(s2, minlength=96), 1)
            m2, t2 = clustered(mv - base[slot] * d, c.day[e])
            row[name] = {"move": round(m, 3), "t": round(t, 2), "right": round(float((mv > 0).mean()), 4), "less_drift": round(m2, 3), "t_less_drift": round(t2, 2)}
        rows.append(row)
    return rows


def agreement(w: dict[str, Any]) -> dict[str, Any]:
    ok = entry_ok(w["c"])
    out = {}
    for name, s in w["state"].items():
        q, h, f = s[15][ok], s[60][ok], s[240][ok]
        up = f != 0
        out[name] = {
            "4h_has_trend": round(float(up.mean()), 3),
            "1h_same_as_4h": round(float((h == f)[up].mean()), 3),
            "1h_opposite_4h": round(float((h == -f)[up].mean()), 3),
            "15m_same_as_4h": round(float((q == f)[up].mean()), 3),
            "15m_opposite_4h": round(float((q == -f)[up].mean()), 3),
            "all_three_same": round(float(((q == f) & (h == f) & up).mean()), 3),
        }
    return out


# ---------------------------------------------------------------- question 2
Variant = tuple[str, str, str, str, Any]


def trades(w: dict[str, Any], v: Variant) -> dict[str, list[B.Fill]]:
    trend, group, entry, stop, target = v
    c = w["c"]
    sig = T.signals(c, w["agreed"][trend, group], entry)
    out: dict[str, list[B.Fill]] = {s: [] for s in SCENARIOS}
    busy, day, lost = -1, -1, 0.0
    for k in np.flatnonzero((sig != 0) & entry_ok(c)):
        e, d, a = int(k) + 1, int(sig[k]), float(w["atr"][k])
        if e <= busy:
            continue
        if c.day[e] != day:
            day, lost = int(c.day[e]), 0.0
        if lost <= MAX_DAY_LOSS:
            continue
        if stop == "atr":
            dist = 1.5 * a
        else:
            level = w["lo"][k] - 0.1 * a if d > 0 else w["hi"][k] + 0.1 * a
            dist = float((c.o[e] - level) * d)
        if not dist > 0:
            continue
        p = B.Plan(e, d, dist, target, None, None, None)
        got = {s: B.simulate(c, w["px"][s], p, RISK, HOLD) for s in SCENARIOS}
        f = got["equiti"]
        if f is None:
            continue
        for s, g in got.items():
            if g is not None:
                out[s].append(g)
        lost += min(f.pnl, 0.0)
        busy = int(np.searchsorted(c.i0, f.exit_min, side="right") - 1)
    return out


def twins(w: dict[str, Any], v: Variant, fills: list[B.Fill], seed: int) -> dict[str, Any]:
    c = w["c"]
    rng = np.random.default_rng(seed)
    tot = {s: np.zeros(RUNS) for s in ("none", "equiti")}
    cnt = {s: np.zeros(RUNS) for s in tot}
    for f in fills:
        k0 = int(np.searchsorted(c.i0, f.entry_min, side="right") - 1)
        ks, scale = w["pool"].picks(c, k0, RUNS, rng)
        for r, (k, x) in enumerate(zip(ks, scale, strict=True)):
            p = B.Plan(int(k), f.direction, f.stop_dist * x, v[4], None, None, None)
            for s in tot:
                g = B.simulate(c, w["px"][s], p, RISK, HOLD)
                if g is not None:
                    tot[s][r] += g.pnl
                    cnt[s][r] += 1
    return {s: tot[s] / np.maximum(cnt[s], 1) for s in tot}


def evaluate(args: tuple[Variant, int]) -> dict[str, Any]:
    v, seed = args
    got = trades(W, v)
    row: dict[str, Any] = dict(zip(("trend", "group", "entry", "stop", "target"), v, strict=True))
    for s in SCENARIOS:
        row[s] = BX.summary(got[s])
    fl = got["none"]
    r = np.array([f.pnl / (f.lots * 100 * f.stop_dist) for f in fl])
    usd = np.array([(f.exit - f.entry) * f.direction for f in fl])
    if len(r) > 1:
        row["none"]["t"] = round(float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))), 2)
        row["none"]["per_oz"] = round(float(usd.mean()), 3)
    years = (W["c"].day[np.searchsorted(W["c"].i0, [f.entry_min for f in got["equiti"]], side="right") - 1] + 1).astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
    pnl = np.array([f.pnl for f in got["equiti"]])
    row["years"] = {int(y): round(float(pnl[years == y].sum()), 0) for y in np.unique(years)}
    sims = twins(W, v, got["equiti"], seed)
    for s, x in sims.items():
        row[f"twin_{s}"] = round(float(x.mean()), 3)
        row[f"beats_{s}"] = round(float((x < row[s]["per_trade"]).mean()), 4)
    return row


def run(vs: list[Variant]) -> list[dict[str, Any]]:
    with mp.get_context("fork").Pool(8) as pool:
        return pool.map(evaluate, [(v, SEED + i) for i, v in enumerate(vs)], chunksize=1)


def main() -> None:
    global W
    W = world(201401, 202012)
    res: dict[str, Any] = {"agreement": agreement(W), "map": move_map(W)}
    vs: list[Variant] = list(itertools.product(T.TRENDS, GROUPS, ENTRIES, STOPS, EXITS))
    res["step1"] = run(vs)
    passed = [
        r for r in res["step1"]
        if r["group"] == MAIN and r["equiti"]["trades"] >= MIN_TRADES
        and r["equiti"]["net_usd"] > 0 and r["equiti2x"]["net_usd"] > 0 and r["beats_equiti"] >= 0.99
    ]
    res["passed_step1"] = len(passed)
    if passed:
        W = world(202101, 202212)
        res["step2"] = run([(r["trend"], r["group"], r["entry"], r["stop"], r["target"]) for r in passed])
    OUT.with_suffix(".json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    report(res)


def report(res: dict[str, Any]) -> None:
    L = ["# Matching trends on 4h, 1h and 15m: results (2014-2020)", "", "Rules: [xauusd-trend-align-plan.md](xauusd-trend-align-plan.md).", ""]
    L += ["## How often the timeframes agree", "", "| trend | 4h has a trend | 1h same | 1h opposite | 15m same | 15m opposite | all three same (of all time) |", "|---|---:|---:|---:|---:|---:|---:|"]
    for n, a in res["agreement"].items():
        L.append(f"| {n} | " + " | ".join(f"{a[k]:.0%}" for k in a) + " |")
    L += ["", "## Move after the close in the trend's direction, $/oz before costs", "", "Costs are about $0.55/oz. t above 2 would be notable. 'Less drift' removes the usual move at that clock time.", "", "| trend | who agrees | candles | 1h (t) | 4h (t) | to 16:45 (t) | 4h less drift (t) | right after 4h |", "|---|---|---:|---:|---:|---:|---:|---:|"]
    for m in res["map"]:
        L.append(f"| {m['trend']} | {m['group']} | {m['candles']:,} | " + " | ".join(f"{m[h]['move']:+.2f} ({m[h]['t']:.1f})" for h in ("1h", "4h", "16:45")) + f" | {m['4h']['less_drift']:+.2f} ({m['4h']['t_less_drift']:.1f}) | {m['4h']['right']:.1%} |")
    L += ["", f"## Trades ({res['passed_step1']} of 24 candidates pass)", "", "Only rows with 4h+1h+15m can pass; the rest are comparisons.", "", "| trend | who agrees | entry | stop | target | trades | wins | R no costs (t) | R raw | R Equiti | $ Equiti | $ 2x | beats random no costs | beats random |", "|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in res["step1"]:
        e, z = r["equiti"], r["none"]
        L.append(f"| {r['trend']} | {r['group']} | {r['entry']} | {r['stop']} | {str(r['target']) + 'R' if r['target'] else '16:45'} | {e['trades']} | {e['win_rate']:.0%} | {z['r_per_trade']:+.3f} ({z['t']:.1f}) | {r['raw']['r_per_trade']:+.3f} | {e['r_per_trade']:+.3f} | {e['net_usd']:,.0f} | {r['equiti2x']['net_usd']:,.0f} | {r['beats_none']:.0%} | {r['beats_equiti']:.0%} |")
    L += ["", *NOTES]
    OUT.with_suffix(".md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
