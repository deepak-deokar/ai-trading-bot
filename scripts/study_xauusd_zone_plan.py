# ruff: noqa: E501
"""The video's simple 15-minute zone plan on gold.

Rules: docs/xauusd-zone-plan-plan.md. Step 1 on 2014-2020; 2021-2022 only for a version
that passes. Writes docs/xauusd-zone-plan.{json,md} and the main version's trades.
Usage: PYTHONPATH=src .venv/bin/python scripts/study_xauusd_zone_plan.py
"""

from __future__ import annotations

import csv
import itertools
import json
import multiprocessing as mp
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import study_xauusd_box_theory as BX

from trading_bot.backtesting import box_theory as B
from trading_bot.backtesting import zone_plan as Z
from trading_bot.backtesting.trend_align import atr
from trading_bot.backtesting.video_pullback import swings

OUT = Path("docs/xauusd-zone-plan")
RISK, RUNS, SEED, MIN_TRADES, MIN_STOP, MAX_LOSSES = 30.0, 200, 61, 150, 1.0, 3
ZONES, HOURS, LIQ = ("pause", "candle"), ("his", "longer"), (True, False)
SCENARIOS = ("none", "c25", "c35", "old")
LABEL = {"none": "no costs", "c25": "$0.25/oz", "c35": "$0.35/oz", "old": "~$0.55/oz"}
Variant = tuple[str, str, bool]
MAIN: Variant = ("pause", "his", True)
W: dict[str, Any] = {}


@dataclass(frozen=True)
class Setup:
    r: Z.Range
    edge: float  # real price of the limit order
    k: int  # candle in which the order filled
    stop: float
    liquidity: bool


def world(first: int, last: int) -> dict[str, Any]:
    bars = BX.load(first, last)
    m = bars["minute_utc"]
    wall = B.ny_wall_minutes(m)
    c = B.build_candles(bars, 15, wall)
    a = atr(c)
    day = (wall - B.DAY_START) // 1440
    day_last = np.searchsorted(day, day, side="right") - 1
    flat = np.minimum(
        np.searchsorted(
            wall, day * 1440 + B.DAY_START + (B.FLAT_AT - B.DAY_START) % 1440
        ),
        day_last,
    )
    utc, ny = (m // 60) % 1440, wall % 1440
    sides = {d: Z.Side.of(c, d) for d in (1, -1)}
    return {
        "bars": bars, "m": m, "c": c, "atr": a, "day": day, "flat": flat,
        "hours": {"his": ((utc >= 360) & (utc < 540)) | ((utc >= 660) & (utc < 840)), "longer": (ny >= 120) & (ny < 720)},
        "sides": sides, "swing": {d: swings(s.h, s.low)[0] for d, s in sides.items()},
        "ranges": Z.find_ranges(c, np.nan_to_num(a, nan=1e9)), "pool": BX.TwinPool.of(c),
        "px": {"none": B.Prices.scenario(bars, "none"), "c25": B.Prices.fixed(bars, 0.10, 5.0, 0.05), "c35": B.Prices.fixed(bars, 0.20, 5.0, 0.05), "old": B.Prices.scenario(bars, "equiti")},
    }  # fmt: skip


def find(w: dict[str, Any], v: Variant, px: B.Prices) -> list[tuple[Setup, int]]:
    """Every order that fills in trading hours, with its minute, before account rules."""
    c, out = w["c"], []
    for r in w["ranges"]:
        if r.known < 100 or r.known + 1 > r.end:
            continue
        s, d = w["sides"][r.direction], r.direction
        e = Z.zone_of(s, w["atr"], r, v[0])
        if e is None:
            continue
        edge = -d * e
        i = Z.limit_fill(px, d, edge, int(c.i0[r.known + 1]), int(c.i1[r.end]))
        if i < 0 or not w["hours"][v[1]][i]:
            continue
        k = int(np.searchsorted(c.i0, i, side="right")) - 1
        top, low = float(s.h[r.k_start]), float(s.low[r.k_start : k].min())
        if e <= (top + low) / 2:
            continue
        liq = Z.swept(s, w["swing"][d], r.k_start, r.known) and Z.inner_swing(
            s, w["swing"][d], r.k_start, k - 1, e
        )
        if v[2] and not liq:
            continue
        out.append(
            (
                Setup(
                    r, edge, k, r.start - d * Z.STOP_ATR * float(w["atr"][k - 1]), liq
                ),
                i,
            )
        )
    return out


def trades(w: dict[str, Any], v: Variant, scenario: str) -> list[tuple[Setup, Z.Trade]]:
    px = w["px"][scenario]
    out: list[tuple[Setup, Z.Trade]] = []
    busy, day, losses = -1, -1, 0
    for s, i in sorted(find(w, v, px), key=lambda x: x[1]):
        d = s.r.direction
        if w["day"][i] != day:
            day, losses = int(w["day"][i]), 0
        if i <= busy or losses >= MAX_LOSSES:
            continue
        entry = (
            max(s.edge, float(px.bid_o[i]))
            if d < 0
            else min(s.edge, float(px.ask_o[i]))
        )
        dist = (entry - s.stop) * d
        if dist < MIN_STOP:
            continue
        t = Z.walk(
            px,
            d,
            i,
            int(w["flat"][i]),
            entry,
            s.stop,
            entry + d * Z.TARGET_R * dist,
            RISK,
        )
        if t is None:
            continue
        out.append((s, t))
        losses += t.pnl < 0
        busy = t.exit_min
    return out


def twins(w: dict[str, Any], got: list[Z.Trade], scenario: str, seed: int) -> Any:
    """Average $ per trade of each random run: same UTC time, another day of that year."""
    px, m, pool = w["px"][scenario], w["m"], w["pool"]
    rng = np.random.default_rng(seed)
    tot, cnt = np.zeros(RUNS), np.zeros(RUNS)
    ids = np.array(sorted(pool.row_of_day, key=pool.row_of_day.get))
    for t in got:
        day = int(w["day"][t.entry_min])
        own = pool.row_of_day[day]
        ok = (pool.year == pool.year[own]) & ~np.isnan(pool.adr)
        ok[own] = False
        if np.isnan(pool.adr[own]):
            continue
        ts = int(m[t.entry_min]) + (ids[ok] - day) * 86400
        j = np.searchsorted(m, ts)
        good = (j < len(m) - 1) & (m[np.minimum(j, len(m) - 1)] - ts < 300)
        j, x = j[good], pool.adr[ok][good] / pool.adr[own]
        for q, p in enumerate(rng.integers(0, len(j), RUNS)):
            i, dist = int(j[p]), abs(t.entry - t.stop) * float(x[p])
            e = float(px.bid_o[i] if t.direction < 0 else px.ask_o[i])
            far = dist * abs(t.target - t.entry) / abs(t.entry - t.stop)
            g = Z.walk(
                px,
                t.direction,
                i,
                int(w["flat"][i]),
                e,
                e - t.direction * dist,
                e + t.direction * far,
                RISK,
            )
            if g is not None:
                tot[q] += g.pnl
                cnt[q] += 1
    return tot / np.maximum(cnt, 1)


def stats(w: dict[str, Any], got: list[Z.Trade]) -> dict[str, Any]:
    if not got:
        return {"trades": 0}
    x = np.array([t.pnl for t in got])
    y = (w["day"][[t.entry_min for t in got]] + 1).astype("datetime64[D]").astype(
        "datetime64[Y]"
    ).astype(int) + 1970
    why = [t.reason for t in got]
    done = why.count("target") + why.count("stop")
    streak = best = 0
    for p in x:
        streak = streak + 1 if p <= 0 else 0
        best = max(best, streak)
    return {
        "trades": len(x), "net": round(float(x.sum()), 0), "per_10": round(float(x.mean()) * 10, 2), "wins": round(float((x > 0).mean()), 3),
        "avg_win": round(float(x[x > 0].mean()), 2) if (x > 0).any() else 0.0, "avg_loss": round(float(x[x <= 0].mean()), 2) if (x <= 0).any() else 0.0,
        "t": round(float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))), 2) if len(x) > 1 else 0.0,
        "target": why.count("target"), "stop": why.count("stop"), "16:45": why.count("16:45"), "target_first": round(why.count("target") / max(done, 1), 4),
        "streak": best, "median_stop": round(float(np.median([abs(t.entry - t.stop) for t in got])), 2),
        "without_best_5": round(float(np.sort(x)[:-5].sum()), 0), "buys": round(float(x[[t.direction > 0 for t in got]].sum()), 0),
        "years": {int(k): round(float(x[y == k].sum()), 0) for k in np.unique(y)},
    }  # fmt: skip


def evaluate(args: tuple[Variant, int]) -> dict[str, Any]:
    v, seed = args
    row: dict[str, Any] = {"zone": v[0], "hours": v[1], "liquidity": v[2]}
    for s in SCENARIOS:
        got = [t for _, t in trades(W, v, s)]
        row[s] = stats(W, got)
        if s in ("none", "c35") and len(got) >= 30:
            sims = twins(W, got, s, seed)
            row[f"random_{s}"] = round(float(sims.mean()) * 10, 2)
            row[f"beats_{s}"] = round(
                float((sims < np.mean([t.pnl for t in got])).mean()), 4
            )
    return row


def run(vs: list[Variant]) -> list[dict[str, Any]]:
    with mp.get_context("fork").Pool(8) as pool:
        return pool.map(
            evaluate, [(v, SEED + i) for i, v in enumerate(vs)], chunksize=1
        )


def passes(r: dict[str, Any], costs: tuple[str, ...], beats: float) -> bool:
    return (
        r["c35"]["trades"] >= MIN_TRADES
        and all(r[c]["net"] > 0 for c in costs)
        and r.get("beats_c35", 0) >= beats
    )


def main() -> None:
    global W
    W = world(201401, 202012)
    vs: list[Variant] = list(itertools.product(ZONES, HOURS, LIQ))
    res: dict[str, Any] = {"ranges": len(W["ranges"]), "step1": run(vs)}
    ok = [
        v
        for v, r in zip(vs, res["step1"], strict=True)
        if passes(r, ("c35", "old"), 0.99)
    ]
    res["passed"] = len(ok)
    res["needs_friend_costs"] = sum(
        passes(r, ("c35",), 0.99) for r in res["step1"]
    ) - len(ok)
    trade_list(OUT.with_name(OUT.name + "-trades.csv"))
    if ok:
        W = world(202101, 202212)
        res["step2"] = run(ok)
    OUT.with_suffix(".json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    report(res)


def trade_list(path: Path) -> None:
    m = W["m"]
    with path.open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(
            [
                "direction",
                "entry_utc",
                "exit_utc",
                "real_high_low",
                "entry",
                "stop",
                "target",
                "exit",
                "lots",
                "pnl_c35",
                "reason",
                "k_start",
                "k_break",
                "k_entry",
            ]
        )
        for s, t in trades(W, MAIN, "c35"):
            wr.writerow(
                [
                    "buy" if t.direction > 0 else "sell",
                    *(np.datetime64(int(m[x]), "s") for x in (t.entry_min, t.exit_min)),
                    *(
                        round(x, 2)
                        for x in (
                            s.r.start,
                            t.entry,
                            t.stop,
                            t.target,
                            t.exit,
                            t.lots,
                            t.pnl,
                        )
                    ),
                    t.reason,
                    s.r.k_start,
                    s.r.known,
                    s.k,
                ]
            )


NOTES = (
    "## Reading the result (written after the run)",
    "",
    "- His plan as drawn: 139 trades in 7 years, 29% made money, -$485 at $0.35 per ounce. Without any costs it ends at about zero (-$21). It has fewer than the 150 trades asked for, but it would not have passed with more: random trades did as well or better in 43% of runs.",
    "- The target came before the stop 22.7% of the time; chance gives 25%.",
    "- The liquidity rules did help compared with leaving them out (-$35 against -$56 per 10 trades), but only back up to chance.",
    "- More trading hours and no liquidity rules made it clearly worse: those versions lose even without costs (t -2.8). Price reaching the zone tended to go through it.",
    "- A separate check with its own code, starting from the mid price after the entry minute, found no direction in the next 15 minutes, hour or 4 hours in any of the four whole-pause versions (|t| under 1), so the result does not come from the order simulation. In that check a 1:1 target won 58.7% of 138 trades in the main version; costs need about 58%, and it was one of several numbers looked at afterwards, so it is not evidence.",
    "- Limits: zones, real highs and sweeps follow fixed rules here; he adjusts them by eye. He trades currency pairs, not gold.",
)


def report(res: dict[str, Any]) -> None:
    def name(r: dict[str, Any]) -> str:
        return f"{'whole pause' if r['zone'] == 'pause' else 'one candle'} | {r['hours']} | {'yes' if r['liquidity'] else 'no'}"

    L = [
        "# The video's simple 15-minute plan on gold (2014-2020)",
        "",
        "Rules: [xauusd-zone-plan-plan.md](xauusd-zone-plan-plan.md).",
        "",
        f"**{res['passed']} of 8 versions pass**; {res['needs_friend_costs']} more would need the friend's costs. The first row is his plan as he draws it. {res['ranges']:,} trend ranges found.",
        "",
    ]
    L += [
        "## $ per 10 trades ($30 risk)",
        "",
        "| zone | hours | liquidity rules | trades | "
        + " | ".join(LABEL.values())
        + " | wins | avg win | avg loss | random trades at $0.35 | better than random |",
        "|---|---|---|" + "---:|" * 10,
    ]
    for r in res["step1"]:
        x = r["c35"]
        L.append(
            f"| {name(r)} | {x['trades']} | "
            + " | ".join(f"{r[s].get('per_10', 0):+.2f}" for s in SCENARIOS)
            + f" | {x['wins']:.0%} | {x['avg_win']:.0f} | {x['avg_loss']:.0f} | {r.get('random_c35', 0):+.2f} | {r.get('beats_c35', 0):.0%} of runs |"
        )
    L += [
        "",
        "## Was the target reached before the stop more often than chance? (no costs)",
        "",
        "| zone | hours | liquidity rules | target | stop | 16:45 | target first | chance |",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for r in res["step1"]:
        x = r["none"]
        L.append(
            f"| {name(r)} | {x['target']} | {x['stop']} | {x['16:45']} | {x['target_first']:.1%} | 25% |"
        )
    L += [
        "",
        "## Detail at $0.35/oz",
        "",
        "| zone | hours | liquidity rules | total $ | t | median stop $ | longest losing run | without best 5 | "
        + " | ".join(str(y) for y in range(2014, 2021))
        + " |",
        "|---|---|---|" + "---:|" * 12,
    ]
    for r in res["step1"]:
        x = r["c35"]
        yr = {int(k): q for k, q in x["years"].items()}
        L.append(
            f"| {name(r)} | {x['net']:,.0f} | {x['t']:.1f} | {x['median_stop']:.2f} | {x['streak']} | {x['without_best_5']:,.0f} | "
            + " | ".join(f"{yr.get(y, 0):,.0f}" for y in range(2014, 2021))
            + " |"
        )
    L += ["", *NOTES]
    OUT.with_suffix(".md").write_text("\n".join(L).rstrip() + "\n")


if __name__ == "__main__":
    main()
