# ruff: noqa: E501
"""4h trend first, then a limit order waiting at a 1h or 15m zone.

Rules: docs/xauusd-zone-wait-plan.md. Writes docs/xauusd-zone-wait.{json,md}, the main
version's trades and example charts.
Usage: PYTHONPATH=src .venv/bin/python scripts/study_xauusd_zone_wait.py [draw OUT.html]
"""

from __future__ import annotations

import csv
import itertools
import json
import multiprocessing as mp
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import draw_xauusd_zone_plan as D
import numpy as np
import study_xauusd_zone_plan as S

from trading_bot.backtesting import box_theory as B
from trading_bot.backtesting import zone_plan as Z
from trading_bot.backtesting.trend_align import SERVER_SHIFT, atr, higher_candles
from trading_bot.backtesting.video_pullback import swings

OUT = Path("docs/xauusd-zone-wait")
CHARTS, ENTRIES, TARGETS, TREND = (
    (60, 15),
    ("waiting", "come back"),
    (3.0, 1.0),
    (True, False),
)
COME_BACK_MIN, TURN_5M, BACK_5M = 240, 48, 24
Variant = tuple[int, str, float, bool]
MAIN: Variant = (60, "waiting", 3.0, True)
W: dict[str, Any] = {}


@dataclass(frozen=True)
class Order:
    r: Z.Range
    edge: float
    stop: float
    i: int  # minute the order filled
    touch: int  # minute the zone was first reached
    trend: bool  # 4h confirmed and 1h agreeing at the fill


def world(first: int, last: int) -> dict[str, Any]:
    w = S.world(first, last)
    wall = B.ny_wall_minutes(w["m"])
    c5 = B.build_candles(w["bars"], 5, wall)
    side5 = {d: Z.Side.of(c5, d) for d in (1, -1)}
    w |= {
        "wall": wall,
        "c5": c5,
        "side5": side5,
        "low5": {d: swings(s.h, s.low)[1] for d, s in side5.items()},
    }
    w["chart"], w["state"] = {}, {}
    for tf in (15, 60, 240):
        h = w["c"] if tf == 15 else higher_candles(w["bars"], tf, wall)
        a = atr(h)
        ranges = Z.find_ranges(h, np.nan_to_num(a, nan=1e9))
        way = Z.directions([r for r in ranges if tf != 240 or not r.shift], len(h))
        way[:100] = 0
        w["chart"][tf] = (h, a, ranges, {d: Z.Side.of(h, d) for d in (1, -1)})
        w["state"][tf] = (h.wall - (0 if tf == 15 else SERVER_SHIFT) + tf, way)
    w["mid_h"] = (w["bars"]["bid_high"] + w["bars"]["ask_high"]) / 2
    w["mid_l"] = (w["bars"]["bid_low"] + w["bars"]["ask_low"]) / 2
    return w


def state(w: dict[str, Any], tf: int, i: int) -> int:
    """Structure of the last candle completed by the start of minute ``i`` (4h: 0 is sideways)."""
    done, way = w["state"][tf]
    j = int(np.searchsorted(done, w["wall"][i], side="right")) - 1
    return int(way[j]) if j >= 0 else 0


def orders(w: dict[str, Any], chart: int, entry: str, px: B.Prices) -> list[Order]:
    h, a, ranges, sides = w["chart"][chart]
    c5, out = w["c5"], []
    for r in ranges:
        if r.known < 100 or r.known + 1 > r.end:
            continue
        s, d = sides[r.direction], r.direction
        e = Z.zone_of(s, a, r, "pause")
        assert e is not None
        edge, top = -d * e, float(s.h[r.k_start])
        first, last = int(h.i0[r.known + 1]), int(h.i1[r.end])
        if entry == "waiting":
            i = touch = Z.limit_fill(px, d, edge, first, last)
        else:
            hit = np.flatnonzero(
                w["mid_h"][first:last] >= e if d < 0 else w["mid_l"][first:last] <= -e
            )
            if not len(hit):
                continue
            touch = first + int(hit[0])
            q = int(np.searchsorted(c5.i0, touch, side="right")) - 1
            t = Z.find_turn(
                w["side5"][d], w["low5"][d], q, q + TURN_5M - 1, top, BACK_5M
            )
            if t < 0:
                continue
            j = int(c5.i1[t])
            i = (
                Z.limit_fill(px, d, edge, j, min(j + COME_BACK_MIN, last))
                if j < last
                else -1
            )
        if i < 0:
            continue
        k = int(np.searchsorted(h.i0, touch, side="right")) - 1
        if e <= (top + float(s.low[r.k_start : k].min())) / 2:
            continue
        stop = r.start - d * Z.STOP_ATR * float(a[k - 1])
        out.append(
            Order(
                r, edge, stop, i, touch, state(w, 240, i) == d and state(w, 60, i) == d
            )
        )
    return sorted(out, key=lambda o: o.i)


def trades(w: dict[str, Any], v: Variant, scenario: str) -> list[tuple[Order, Z.Trade]]:
    px = w["px"][scenario]
    out: list[tuple[Order, Z.Trade]] = []
    busy, day, losses = -1, -1, 0
    for o in orders(w, v[0], v[1], px):
        d, i = o.r.direction, o.i
        if not w["hours"]["longer"][i] or o.trend != v[3]:
            continue
        if w["day"][i] != day:
            day, losses = int(w["day"][i]), 0
        entry = (
            max(o.edge, float(px.bid_o[i]))
            if d < 0
            else min(o.edge, float(px.ask_o[i]))
        )
        dist = (entry - o.stop) * d
        if i <= busy or losses >= S.MAX_LOSSES or dist < S.MIN_STOP:
            continue
        t = Z.walk(
            px, d, i, int(w["flat"][i]), entry, o.stop, entry + d * v[2] * dist, S.RISK
        )
        if t is None:
            continue
        out.append((o, t))
        losses += t.pnl < 0
        busy = t.exit_min
    return out


def evaluate(args: tuple[Variant, int]) -> dict[str, Any]:
    v, seed = args
    row: dict[str, Any] = dict(
        zip(("chart", "entry", "target", "trend"), v, strict=True)
    )
    for s in S.SCENARIOS:
        got = [t for _, t in trades(W, v, s)]
        row[s] = S.stats(W, got)
        if s in ("none", "c35") and len(got) >= 20:
            sims = S.twins(W, got, s, seed)
            row[f"random_{s}"] = round(float(sims.mean()) * 10, 2)
            row[f"beats_{s}"] = round(
                float((sims < np.mean([t.pnl for t in got])).mean()), 4
            )
    return row


def run(vs: list[Variant]) -> list[dict[str, Any]]:
    with mp.get_context("fork").Pool(8) as pool:
        return pool.map(evaluate, [(v, 131 + i) for i, v in enumerate(vs)], chunksize=1)


def main() -> None:
    global W
    W = world(201401, 202012)
    vs: list[Variant] = [
        (c, e, t, g)
        for g, c, e, t in itertools.product(TREND, CHARTS, ENTRIES, TARGETS)
    ]
    way = W["state"][240][1][100:]
    res: dict[str, Any] = {
        "sideways_4h": round(float((way == 0).mean()), 3),
        "step1": run(vs),
    }
    main_rows = [(v, r) for v, r in zip(vs, res["step1"], strict=True) if v[3]]
    res["passed"] = sum(S.passes(r, ("c35", "old"), 0.99) for _, r in main_rows)
    go = [
        v
        for v, r in main_rows
        if r["c35"].get("net", 0) > 0 and r.get("beats_c35", 0) >= 0.95
    ]
    trade_list(OUT.with_name(OUT.name + "-trades.csv"))
    if go:
        W = world(202101, 202212)
        res["check_2021_2022"] = run(go)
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
            ]
        )
        for o, t in trades(W, MAIN, "c35"):
            wr.writerow(
                [
                    "buy" if t.direction > 0 else "sell",
                    *(np.datetime64(int(m[x]), "s") for x in (t.entry_min, t.exit_min)),
                    *(
                        round(x, 2)
                        for x in (
                            o.r.start,
                            t.entry,
                            t.stop,
                            t.target,
                            t.exit,
                            t.lots,
                            t.pnl,
                        )
                    ),
                    t.reason,
                ]
            )


NOTES = (
    "## Reading the result (written after the run)",
    "",
    "- Entering at the zone instead of chasing is better than the turn version (-$52 against -$157 per 10 trades), but it still loses, also without costs.",
    "- Main version: 41 trades in 7 years, -$214 at $0.35 per ounce. The 1h target at 1x the risk was reached before the stop 47% of the time; chance is 50%.",
    "- The 4h trend did not separate good setups from bad ones: with 15m zones and a 1:1 target, 46% came right when the 4h agreed and 45% when it was sideways or opposite. The 56% hint from the previous study (trend without the second-break rule, all hours) did not hold up here.",
    "- 'Come back' after the turn gave only 10 and 15 trades in 7 years, far too few to judge.",
    "- Checked separately: all exits match a minute-by-minute recheck, and every entry is at the zone line or up to $0.10 better. So the entry error of the previous version is fixed and the result stands.",
    "- No version was profitable at $0.35 and better than 95% of random runs, so 2021-2022 was not opened.",
)


def rnd(r: dict[str, Any], s: str) -> str:
    """Random-trade columns; blank when there were too few trades to compare."""
    return (
        f"{r[f'random_{s}']:+.2f} | {r[f'beats_{s}']:.0%} of runs"
        if f"beats_{s}" in r
        else "too few | -"
    )


def report(res: dict[str, Any]) -> None:
    def name(r: dict[str, Any]) -> str:
        return f"{'agrees' if r['trend'] else 'sideways / opposite'} | {'1h' if r['chart'] == 60 else '15m'} | {r['entry']} | {r['target']:.0f}R"

    head = "| 4h trend | zone chart | entry | target |"
    L = [
        "# 4h trend first, order waiting at the zone: gold 2014-2020",
        "",
        "Rules: [xauusd-zone-wait-plan.md](xauusd-zone-wait-plan.md).",
        "",
        f"**{res['passed']} of 8 versions pass.** The first row is the main version; sideways / opposite rows are comparisons. The 4h was sideways {res['sideways_4h']:.0%} of the time.",
        "",
    ]

    def table(rows: list[dict[str, Any]], years: range) -> None:
        L.extend(
            [
                "",
                head
                + " trades | "
                + " | ".join(S.LABEL.values())
                + " | wins | avg win | avg loss | random trades at $0.35 | better than random |",
                "|---|---|---|---|" + "---:|" * 10,
            ]
        )
        for r in rows:
            x = r["c35"]
            if not x["trades"]:
                L.append(f"| {name(r)} | 0 |" + " |" * 9)
                continue
            L.append(
                f"| {name(r)} | {x['trades']} | "
                + " | ".join(f"{r[s].get('per_10', 0):+.2f}" for s in S.SCENARIOS)
                + f" | {x['wins']:.0%} | {x['avg_win']:.0f} | {x['avg_loss']:.0f} | {rnd(r, 'c35')} |"
            )
        L.extend(
            [
                "",
                head
                + " target / stop / 16:45 (no costs) | target first | chance | median stop $ | t at $0.35 | total $ | without best 5 | "
                + " | ".join(str(y) for y in years)
                + " |",
                "|---|---|---|---|---|" + "---:|" * (6 + len(years)),
            ]
        )
        for r in rows:
            z, x = r["none"], r["c35"]
            if not x["trades"]:
                continue
            yr = {int(k): q for k, q in x["years"].items()}
            L.append(
                f"| {name(r)} | {z['target']} / {z['stop']} / {z['16:45']} | {z['target_first']:.0%} | {1 / (1 + r['target']):.0%} | {x['median_stop']:.2f} | {x['t']:.1f} | {x['net']:,.0f} | {x['without_best_5']:,.0f} | "
                + " | ".join(f"{yr.get(y, 0):,.0f}" for y in years)
                + " |"
            )

    L.append("## $ per 10 trades ($30 risk), then detail at $0.35/oz")
    table(res["step1"], range(2014, 2021))
    if "check_2021_2022" in res:
        L.extend(["", "## Check on 2021-2022"])
        table(res["check_2021_2022"], range(2021, 2023))
    L += ["", *NOTES]
    OUT.with_suffix(".md").write_text("\n".join(L).rstrip() + "\n")


# ---------------------------------------------------------------- drawing
def draw(out: Path, check: bool) -> None:
    global W
    W = world(201401, 201512 if check else 202012)
    got = trades(W, MAIN, "c35")
    if check:
        pick, intro = (
            got[:5],
            "Setups as the rules draw them, up to the moment of entry. No results shown.",
        )
    else:
        rng = np.random.default_rng(7)
        pick = []
        for win in (True, False):
            some = [q for q in got if (q[1].pnl > 0) == win]
            pick += [some[i] for i in sorted(rng.choice(len(some), 2, replace=False))]
        intro = f"1-hour candles, New York time. The 4h trend agrees with each trade. Four trades picked at random, two that made money and two that lost. In the full test {sum(t.pnl > 0 for _, t in got)} of {len(got)} made money."
    h = W["chart"][60][0]
    view = {
        "c": B.Candles(
            60, h.wall - SERVER_SHIFT, h.day, h.o, h.h, h.low, h.c, h.v, h.i0, h.i1
        )
    }
    data = [
        D.item(
            view,
            S.Setup(
                o.r,
                o.edge,
                int(np.searchsorted(h.i0, o.i, side="right")) - 1,
                o.stop,
                False,
            ),
            t,
            not check,
        )
        for o, t in pick
    ]
    page = D.PAGE.replace(
        "The video's 15-minute plan on real gold charts",
        "4h trend first, then an order waiting at the zone",
    ).replace("Gold 15-minute candles", "Gold 1-hour candles")
    page = page.replace(
        "(d.why=='target'?'Winner: hit the target':'Loser: stopped out')",
        "((d.pnl>0?'Winner: ':'Loser: ')+({target:'hit the target',stop:'stopped out'}[d.why]||'closed at 16:45'))",
    )
    out.write_text(
        page.replace("__INTRO__", intro).replace("__DATA__", json.dumps(data))
    )


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] in ("draw", "check"):
        draw(Path(sys.argv[2]), sys.argv[1] == "check")
    else:
        main()
