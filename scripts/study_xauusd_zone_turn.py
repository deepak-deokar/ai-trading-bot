# ruff: noqa: E501
"""Zone plan with the 4h and 1h trends agreeing and entry on the turn.

Rules: docs/xauusd-zone-turn-plan.md. Step 1 on 2014-2020; 2021-2022 only for a version
that passes. Writes docs/xauusd-zone-turn.{json,md}, its trades and example charts.
Usage: PYTHONPATH=src .venv/bin/python scripts/study_xauusd_zone_turn.py
"""

from __future__ import annotations

import csv
import itertools
import json
import multiprocessing as mp
from pathlib import Path
from typing import Any

import numpy as np
import study_xauusd_zone_plan as S

from trading_bot.backtesting import box_theory as B
from trading_bot.backtesting import zone_plan as Z
from trading_bot.backtesting.trend_align import SERVER_SHIFT, atr, higher_candles
from trading_bot.backtesting.video_pullback import swings

OUT = Path("docs/xauusd-zone-turn")
TURNS, HOURS, LIQ, TREND = ("shift", "candle"), ("his", "longer"), (False, True), (True, False)
WAIT_MIN, BACK_5M = 240, 24
Variant = tuple[str, str, bool, bool]
MAIN: Variant = ("shift", "his", False, True)
W: dict[str, Any] = {}


def world(first: int, last: int) -> dict[str, Any]:
    w = S.world(first, last)
    wall = B.ny_wall_minutes(w["m"])
    c5 = B.build_candles(w["bars"], 5, wall)
    side5 = {d: Z.Side.of(c5, d) for d in (1, -1)}
    w |= {"wall": wall, "c5": c5, "side5": side5, "low5": {d: swings(s.h, s.low)[1] for d, s in side5.items()}}
    w["big"] = {}
    for tf in (60, 240):
        h = higher_candles(w["bars"], tf, wall)
        way = Z.directions(Z.find_ranges(h, np.nan_to_num(atr(h), nan=1e9)), len(h))
        way[:100] = 0  # warm-up
        w["big"][tf] = (h.wall - SERVER_SHIFT + tf, way)
    w["mid_h"] = (w["bars"]["bid_high"] + w["bars"]["ask_high"]) / 2
    w["mid_l"] = (w["bars"]["bid_low"] + w["bars"]["ask_low"]) / 2
    return w


def big_trend(w: dict[str, Any], tf: int, i: int) -> int:
    """Trend of the last higher candle completed by the start of minute ``i``."""
    done, way = w["big"][tf]
    j = int(np.searchsorted(done, w["wall"][i], side="right")) - 1
    return int(way[j]) if j >= 0 else 0


def find(w: dict[str, Any], turn: str) -> list[tuple[S.Setup, int, bool, int]]:
    """Every setup that touched its zone and turned: setup, entry minute, do the 4h and
    1h trends agree, and the minute of the touch."""
    c, c5 = w["c"], w["c5"]
    out = []
    for r in w["ranges"]:
        if r.known < 100 or r.known + 1 > r.end:
            continue
        s, d = w["sides"][r.direction], r.direction
        e = Z.zone_of(s, w["atr"], r, "pause")
        assert e is not None
        a, b = int(c.i0[r.known + 1]), int(c.i1[r.end])
        hit = np.flatnonzero(w["mid_h"][a:b] >= e if d < 0 else w["mid_l"][a:b] <= -e)
        if not len(hit):
            continue
        i = a + int(hit[0])
        k = int(np.searchsorted(c.i0, i, side="right")) - 1
        top, low = float(s.h[r.k_start]), float(s.low[r.k_start : k].min())
        if e <= (top + low) / 2:
            continue
        if turn == "shift":
            q = int(np.searchsorted(c5.i0, i, side="right")) - 1
            t = Z.find_turn(w["side5"][d], w["low5"][d], q, q + WAIT_MIN // 5 - 1, top, BACK_5M)
            j = int(c5.i1[t]) if t >= 0 else -1
        else:
            t = Z.candle_turn(s, k, k + WAIT_MIN // 15 - 1, top)
            j = int(c.i1[t]) if t >= 0 else -1
        if j < 0 or j >= len(w["m"]):
            continue
        kj = int(np.searchsorted(c.i0, j, side="right")) - 1
        if kj - 1 >= r.end:  # the 15m range was replaced before the entry
            continue
        liq = Z.swept(s, w["swing"][d], r.k_start, r.known) and Z.inner_swing(s, w["swing"][d], r.k_start, k - 1, e)
        agree = big_trend(w, 60, j) == d and big_trend(w, 240, j) == d
        out.append((S.Setup(r, -d * e, kj, r.start - d * Z.STOP_ATR * float(w["atr"][kj - 1]), liq), j, agree, i))
    return out


def trades(w: dict[str, Any], v: Variant, scenario: str) -> list[tuple[S.Setup, Z.Trade, int]]:
    px = w["px"][scenario]
    out: list[tuple[S.Setup, Z.Trade, int]] = []
    busy, day, losses = -1, -1, 0
    for s, i, agree, touch in sorted(w["found"][v[0]], key=lambda x: x[1]):
        d = s.r.direction
        if not w["hours"][v[1]][i] or (v[2] and not s.liquidity) or (v[3] and not agree):
            continue
        if w["day"][i] != day:
            day, losses = int(w["day"][i]), 0
        entry = float(px.bid_o[i] if d < 0 else px.ask_o[i])
        dist = (entry - s.stop) * d
        if i <= busy or losses >= S.MAX_LOSSES or dist < S.MIN_STOP:
            continue
        t = Z.walk(px, d, i, int(w["flat"][i]), entry, s.stop, entry + d * Z.TARGET_R * dist, S.RISK)
        if t is None:
            continue
        out.append((s, t, touch))
        losses += t.pnl < 0
        busy = t.exit_min
    return out


def evaluate(args: tuple[Variant, int]) -> dict[str, Any]:
    v, seed = args
    row: dict[str, Any] = dict(zip(("turn", "hours", "liquidity", "trend"), v, strict=True))
    for s in S.SCENARIOS:
        got = [t for _, t, _ in trades(W, v, s)]
        row[s] = S.stats(W, got)
        if s in ("none", "c35") and len(got) >= 30:
            sims = S.twins(W, got, s, seed)
            row[f"random_{s}"] = round(float(sims.mean()) * 10, 2)
            row[f"beats_{s}"] = round(float((sims < np.mean([t.pnl for t in got])).mean()), 4)
    return row


def run(vs: list[Variant]) -> list[dict[str, Any]]:
    with mp.get_context("fork").Pool(8) as pool:
        return pool.map(evaluate, [(v, 91 + i) for i, v in enumerate(vs)], chunksize=1)


def load(first: int, last: int) -> None:
    global W
    W = world(first, last)
    W["found"] = {t: find(W, t) for t in TURNS}


def main() -> None:
    load(201401, 202012)
    vs: list[Variant] = [(t, h, q, g) for g, t, h, q in itertools.product(TREND, TURNS, HOURS, LIQ)]
    res: dict[str, Any] = {"step1": run(vs)}
    f = W["found"]["shift"]
    res["funnel"] = {"ranges": len(W["ranges"]), "turned": len(f), "trend_agrees": sum(x[2] for x in f), "his_hours": sum(x[2] and bool(W["hours"]["his"][x[1]]) for x in f)}
    ok = [v for v, r in zip(vs, res["step1"], strict=True) if v[3] and S.passes(r, ("c35", "old"), 0.99)]
    res["passed"] = len(ok)
    res["needs_friend_costs"] = sum(r["trend"] and S.passes(r, ("c35",), 0.99) for r in res["step1"]) - len(ok)
    trade_list(OUT.with_name(OUT.name + "-trades.csv"))
    if ok:
        load(202101, 202212)
        res["step2"] = run(ok)
    OUT.with_suffix(".json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    report(res)


def trade_list(path: Path) -> None:
    m = W["m"]
    with path.open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["direction", "touch_utc", "entry_utc", "exit_utc", "real_high_low", "zone_edge", "entry", "stop", "target", "exit", "lots", "pnl_c35", "reason"])
        for s, t, i in trades(W, MAIN, "c35"):
            wr.writerow(["buy" if t.direction > 0 else "sell", *(np.datetime64(int(m[x]), "s") for x in (i, t.entry_min, t.exit_min)), *(round(x, 2) for x in (s.r.start, s.edge, t.entry, t.stop, t.target, t.exit, t.lots, t.pnl)), t.reason])


NOTES = (
    "## Reading the result (written after the run)",
    "",
    "- The main version gave only 31 trades in 7 years and lost $487 at $0.35 per ounce. It loses without costs too, and did worse than every random run. With 31 trades the size of the loss is mostly noise, but nothing here points to a profit.",
    "- It never reached the 3R target. After waiting for the turn the stop is about $5 away, so 3R is about $15, a whole normal day's move in most of these years.",
    "- All 31 trades match a separate minute-by-minute recheck, and the 4h and 1h trend labels match the past moves, so this is not an execution error.",
    "- Looked at afterwards, in all hours, without costs or time limit, with a target as far as the stop (a fair coin gives 50%): trends agree and buy on the **touch** 126 of 226 = 56%; trends agree and wait for the 5m turn 33 of 84 = 39%; trends agree and wait for the 15m candle turn 67 of 138 = 49%; trends do not agree, on the touch 183 of 364 = 50%.",
    "- So trend agreement may help a little and waiting for the turn took that away. 56% of 226 is 1.7 standard errors from 50%, was found after looking at many numbers, and is about what costs need on a $2-3 stop. It is a hint, not an edge.",
)


def rnd(r: dict[str, Any], s: str) -> str:
    """Random-trade columns; blank when there were too few trades to compare."""
    return f"{r[f'random_{s}']:+.2f} | {r[f'beats_{s}']:.0%} of runs" if f"beats_{s}" in r else "too few | -"


def report(res: dict[str, Any]) -> None:
    def name(r: dict[str, Any]) -> str:
        return f"{'yes' if r['trend'] else 'no'} | {'5m shift' if r['turn'] == 'shift' else '15m candle'} | {r['hours']} | {'yes' if r['liquidity'] else 'no'}"

    f = res["funnel"]
    head = "| 4h + 1h agree | turn | hours | liquidity rules |"
    L = ["# Big trend agrees, pullback to the zone, enter on the turn: gold 2014-2020", "", "Rules: [xauusd-zone-turn-plan.md](xauusd-zone-turn-plan.md).", "", f"**{res['passed']} of 8 versions pass**; {res['needs_friend_costs']} more would need the friend's costs. The first row is the main version; rows without the 4h and 1h trends are comparisons.", "", f"15m ranges {f['ranges']:,} -> reached the zone and turned (5m) {f['turned']:,} -> 4h and 1h agree {f['trend_agrees']:,} -> in his hours {f['his_hours']:,}.", ""]
    L += ["## $ per 10 trades ($30 risk)", "", head + " trades | " + " | ".join(S.LABEL.values()) + " | wins | avg win | avg loss | random trades at $0.35 | better than random |", "|---|---|---|---|" + "---:|" * 10]
    for r in res["step1"]:
        x = r["c35"]
        L.append(f"| {name(r)} | {x['trades']} | " + " | ".join(f"{r[s].get('per_10', 0):+.2f}" for s in S.SCENARIOS) + f" | {x['wins']:.0%} | {x['avg_win']:.0f} | {x['avg_loss']:.0f} | {rnd(r, 'c35')} |")
    L += ["", "## Target before stop, without costs (chance is 25%)", "", head + " target | stop | 16:45 | target first | median stop $ | t | random, no costs | better than random |", "|---|---|---|---|" + "---:|" * 8]
    for r in res["step1"]:
        x = r["none"]
        L.append(f"| {name(r)} | {x['target']} | {x['stop']} | {x['16:45']} | {x['target_first']:.1%} | {x['median_stop']:.2f} | {x['t']:.1f} | {rnd(r, 'none')} |")
    L += ["", "## Detail at $0.35/oz", "", head + " total $ | t | longest losing run | without best 5 | " + " | ".join(str(y) for y in range(2014, 2021)) + " |", "|---|---|---|---|" + "---:|" * 11]
    for r in res["step1"]:
        x = r["c35"]
        yr = {int(k): q for k, q in x["years"].items()}
        L.append(f"| {name(r)} | {x['net']:,.0f} | {x['t']:.1f} | {x['streak']} | {x['without_best_5']:,.0f} | " + " | ".join(f"{yr.get(y, 0):,.0f}" for y in range(2014, 2021)) + " |")
    L += ["", *NOTES]
    OUT.with_suffix(".md").write_text("\n".join(L).rstrip() + "\n")


if __name__ == "__main__":
    main()
