# ruff: noqa: E501
"""The video's 4h trend / deep pullback / 15m turn setup on gold.

Rules: docs/xauusd-video-pullback-plan.md. Step 1 on 2014-2020; 2021-2022 only for a
version that passes. Writes docs/xauusd-video-pullback.{json,md} and a trade list.
Usage: PYTHONPATH=src .venv/bin/python scripts/study_xauusd_video_pullback.py
"""

from __future__ import annotations

import csv
import itertools
import json
import multiprocessing as mp
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np
import study_xauusd_trend_align as TA

from trading_bot.backtesting import box_theory as B
from trading_bot.backtesting import trend_align as T
from trading_bot.backtesting import video_pullback as V

BX = TA.BX
OUT = Path("docs/xauusd-video-pullback")
RISK, RUNS, SEED, HOLD, MIN_TRADES = 30.0, 200, 47, 96, 150
OPEN_DAYS = 10
ENTRIES = ("higher low", "higher low, wide stop", "shift, wide stop")
TARGETS = ("4h high", "2R")
SCENARIOS = TA.SCENARIOS
Variant = tuple[str, str, bool]
MAIN: Variant = ("higher low", "4h high", False)
W: dict[str, Any] = {}


def world(first: int, last: int) -> dict[str, Any]:
    bars = BX.load(first, last)
    wall = B.ny_wall_minutes(bars["minute_utc"])
    c = B.build_candles(bars, 15, wall)
    h1, h4 = (T.higher_candles(bars, tf, wall) for tf in (60, 240))
    setups, fun = V.find_setups(c, h1, h4, TA.entry_ok(c))
    return {
        "bars": bars, "c": c, "atr": T.atr(c), "setups": setups, "funnel": fun,
        "px": {s: B.Prices.scenario(bars, s) for s in SCENARIOS}, "pool": BX.TwinPool.of(c),
    }


def plan(w: dict[str, Any], s: V.Setup, v: Variant) -> B.Plan | None:
    entry, target, zone = v
    if s.kind != ("shift" if entry.startswith("shift") else "higher_low") or (zone and not s.in_zone):
        return None
    d, e = s.direction, s.k + 1
    level = s.turn_low if entry == "higher low" else s.pull_low
    mid = float(w["c"].o[e])
    dist = (mid - level) * d + 0.1 * float(w["atr"][s.k])
    far = s.leg_end - mid
    reward = 2 * dist if target == "2R" else far * d
    if dist <= 0 or reward < dist:
        return None
    return B.Plan(e, d, dist, None, reward, None, None)


def trades(w: dict[str, Any], v: Variant) -> tuple[dict[str, list[B.Fill]], list[tuple[V.Setup, B.Plan]]]:
    c = w["c"]
    out: dict[str, list[B.Fill]] = {s: [] for s in SCENARIOS}
    used = []
    busy, day, lost = -1, -1, 0.0
    for s in w["setups"]:
        p = plan(w, s, v)
        if p is None or p.entry_k <= busy:
            continue
        if c.day[p.entry_k] != day:
            day, lost = int(c.day[p.entry_k]), 0.0
        if lost <= TA.MAX_DAY_LOSS:
            continue
        got = {x: B.simulate(c, w["px"][x], p, RISK, HOLD) for x in SCENARIOS}
        f = got["equiti"]
        if f is None:
            continue
        for x, g in got.items():
            if g is not None:
                out[x].append(g)
        used.append((s, p))
        lost += min(f.pnl, 0.0)
        busy = int(np.searchsorted(c.i0, f.exit_min, side="right") - 1)
    return out, used


def left_open(w: dict[str, Any], plans: list[B.Plan]) -> dict[str, Any]:
    """Target or stop first if nothing were closed at 16:45 (mid prices, information only)."""
    c = w["c"]
    hits = []
    chance = []
    for p in plans:
        e, d = p.entry_k, p.direction
        m, n = float(c.o[e]), min(len(c), e + 92 * OPEN_DAYS)
        assert p.target_dist is not None
        up, dn = c.h[e:n], c.low[e:n]
        good = (up >= m + p.target_dist) if d > 0 else (dn <= m - p.target_dist)
        bad = (dn <= m - p.stop_dist) if d > 0 else (up >= m + p.stop_dist)
        g = int(np.argmax(good)) if good.any() else 10**9
        b = int(np.argmax(bad)) if bad.any() else 10**9
        if g == b == 10**9:
            continue
        hits.append(g < b)
        chance.append(p.stop_dist / (p.stop_dist + p.target_dist))
    q = np.array(chance)
    z = (np.sum(hits) - q.sum()) / np.sqrt((q * (1 - q)).sum())
    return {"decided": len(hits), "target_first": round(float(np.mean(hits)), 4), "by_chance": round(float(q.mean()), 4), "z": round(float(z), 2)}


def twins(w: dict[str, Any], fills: list[B.Fill], plans: list[B.Plan], seed: int) -> dict[str, Any]:
    c = w["c"]
    rng = np.random.default_rng(seed)
    tot = {s: np.zeros(RUNS) for s in ("none", "equiti")}
    cnt = {s: np.zeros(RUNS) for s in tot}
    for f, q in zip(fills, plans, strict=True):
        ks, scale = w["pool"].picks(c, q.entry_k, RUNS, rng)
        for r, (k, x) in enumerate(zip(ks, scale, strict=True)):
            assert q.target_dist is not None
            p = B.Plan(int(k), f.direction, q.stop_dist * x, None, q.target_dist * x, None, None)
            for s in tot:
                g = B.simulate(c, w["px"][s], p, RISK, HOLD)
                if g is not None:
                    tot[s][r] += g.pnl
                    cnt[s][r] += 1
    return {s: tot[s] / np.maximum(cnt[s], 1) for s in tot}


def year_of(c: B.Candles, k: Any) -> Any:
    return (c.day[k] + 1).astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970


def evaluate(args: tuple[Variant, int]) -> dict[str, Any]:
    v, seed = args
    got, used = trades(W, v)
    plans = [p for _, p in used]
    row: dict[str, Any] = {"entry": v[0], "target": v[1], "zone": v[2]}
    for s in SCENARIOS:
        row[s] = BX.summary(got[s])
    z = got["none"]
    r = np.array([f.pnl / (f.lots * 100 * f.stop_dist) for f in z])
    row["none"]["t"] = round(float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))), 2)
    row["none"]["per_oz"] = round(float(np.mean([(f.exit - f.entry) * f.direction for f in z])), 3)
    row["median_target_r"] = round(float(np.median([p.target_dist / p.stop_dist for p in plans if p.target_dist])), 2)
    pnl = np.array([f.pnl for f in got["equiti"]])
    yr = year_of(W["c"], np.array([p.entry_k for p in plans]))
    row["years"] = {int(y): round(float(pnl[yr == y].sum()), 0) for y in np.unique(yr)}
    row["without_best_5"] = round(float(np.sort(pnl)[:-5].sum()), 0)
    row["left_open"] = left_open(W, plans)
    for s, x in twins(W, got["equiti"], plans, seed).items():
        row[f"twin_{s}"] = round(float(x.mean()), 3)
        row[f"beats_{s}"] = round(float((x < row[s]["per_trade"]).mean()), 4)
    return row


def run(vs: list[Variant]) -> list[dict[str, Any]]:
    with mp.get_context("fork").Pool(8) as pool:
        return pool.map(evaluate, [(v, SEED + i) for i, v in enumerate(vs)], chunksize=1)


def main() -> None:
    global W
    W = world(201401, 202012)
    res: dict[str, Any] = {"funnel": asdict(W["funnel"])}
    vs: list[Variant] = list(itertools.product(ENTRIES, TARGETS, (False, True)))
    res["step1"] = run(vs)
    ok = [
        v for v, r in zip(vs, res["step1"], strict=True)
        if r["equiti"]["trades"] >= MIN_TRADES and r["equiti"]["net_usd"] > 0
        and r["equiti2x"]["net_usd"] > 0 and r["beats_equiti"] >= 0.99
    ]
    res["passed_step1"] = len(ok)
    trade_list(OUT.with_name(OUT.name + "-trades.csv"))
    if ok:
        W = world(202101, 202212)
        res["step2"] = run(ok)
    OUT.with_suffix(".json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    report(res)


def trade_list(path: Path) -> None:
    got, used = trades(W, MAIN)
    c, t = W["c"], W["bars"]["minute_utc"]
    with path.open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["direction", "entry_utc", "exit_utc", "leg_start", "leg_end", "pullback", "higher_low", "entry", "stop", "target", "exit", "lots", "pnl_equiti", "reason", "k_high", "k_pull", "k_shift", "k_turn", "entry_k"])
        for f, (s, p) in zip(got["equiti"], used, strict=True):
            m, d = float(c.o[p.entry_k]), p.direction
            assert p.target_dist is not None
            wr.writerow([
                "buy" if d > 0 else "sell", np.datetime64(int(t[f.entry_min]), "s"), np.datetime64(int(t[f.exit_min]), "s"),
                *(round(x, 2) for x in (s.leg_start, s.leg_end, s.pull_low, s.turn_low, f.entry, m - d * p.stop_dist, m + d * p.target_dist, f.exit, f.lots, f.pnl)),
                f.reason, s.k_high, s.k_pull, s.k_shift, s.k_turn, p.entry_k,
            ])  # fmt: skip


NOTES = (
    "## Reading the result (written after the run)",
    "",
    "- The video's own version: 288 trades in 7 years, 21% winners, -$2,897 at Equiti costs. It also loses on the raw account.",
    "- **The setup does not predict direction.** Left open with no costs, it reached the 4h high before the stop 19.4% of the time; pure chance with the same distances gives 18.7%. So the same-day rule is not what breaks it.",
    "- Costs hurt it more than most ideas: the stop under the higher low is only about $1.29 away, and about $0.55 of costs is over 40% of that.",
    "- The demand-zone filter (as defined in the plan) did not help the video's version.",
    "- The first run wrongly skipped every sell aimed at the 4h target (wrong end of the leg used as the target). The bug was found from a zero short total, fixed and the whole study rerun; rules unchanged.",
)


def report(res: dict[str, Any]) -> None:
    fu = res["funnel"]
    L = ["# Video setup on gold: 4h trend, deep pullback, 15m turn (2014-2020)", "", "Rules: [xauusd-video-pullback-plan.md](xauusd-video-pullback-plan.md).", ""]
    L += [f"4h trend legs: {fu['legs']:,} -> pulled back past halfway: {fu['discount']:,} -> 15m shift: {fu['shift']:,} -> higher low in entry hours: {fu['higher_low']:,}.", ""]
    L += [f"**{res['passed_step1']} of 12 versions pass.** The first row is the video's own version.", "", "| entry | target | zone | trades | wins | median target | R no costs (t) | R raw | R Equiti | $ Equiti | $ 2x | $ without best 5 | beats random (no costs) | beats random | target / stop / 16:45 |", "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for r in res["step1"]:
        e, z, m = r["equiti"], r["none"], r["equiti"]["exit_mix"]
        L.append(f"| {r['entry']} | {r['target']} | {'yes' if r['zone'] else 'no'} | {e['trades']} | {e['win_rate']:.0%} | {r['median_target_r']:.1f}R | {z['r_per_trade']:+.3f} ({z['t']:.1f}) | {r['raw']['r_per_trade']:+.3f} | {e['r_per_trade']:+.3f} | {e['net_usd']:,.0f} | {r['equiti2x']['net_usd']:,.0f} | {r['without_best_5']:,.0f} | {r['beats_none']:.0%} | {r['beats_equiti']:.0%} | {m['target']} / {m['stop']} / {m['16:45'] + m['time']} |")
    L += ["", "## If trades were left open until stop or target (information only, no costs)", "", "| entry | target | zone | decided | target first | pure chance | z |", "|---|---|---|---:|---:|---:|---:|"]
    for r in res["step1"]:
        o = r["left_open"]
        L.append(f"| {r['entry']} | {r['target']} | {'yes' if r['zone'] else 'no'} | {o['decided']} | {o['target_first']:.1%} | {o['by_chance']:.1%} | {o['z']:+.1f} |")
    L += ["", "## $ per year at Equiti costs", "", "| entry | target | zone | " + " | ".join(str(y) for y in range(2014, 2021)) + " |", "|---|---|---|" + "---:|" * 7]
    for r in res["step1"]:
        L.append(f"| {r['entry']} | {r['target']} | {'yes' if r['zone'] else 'no'} | " + " | ".join(f"{r['years'].get(y, r['years'].get(str(y), 0)):,.0f}" for y in range(2014, 2021)) + " |")
    L += ["", *NOTES]
    OUT.with_suffix(".md").write_text("\n".join(L).rstrip() + "\n")


if __name__ == "__main__":
    main()
