# ruff: noqa: E501
"""One check of the trend-matching pullback lead on 2021-2022 at lower costs.

Rule: docs/xauusd-trend-align-plan.md, amendment 1. Writes docs/xauusd-trend-align-check.{json,md}.
Usage: PYTHONPATH=src .venv/bin/python scripts/check_xauusd_trend_align.py
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import study_xauusd_low_costs as LC
import study_xauusd_trend_align as TA

from trading_bot.backtesting import box_theory as B

OUT = Path("docs/xauusd-trend-align-check")
RUNS = 1000
NOTES = (
    "## Reading the result (written after the run)",
    "",
    "- The ATR-stop version made $621 but beat only 89% of random runs; the rule asked for 95%. Dropped.",
    "- One trade (3 February 2021) made $723, more than the whole profit. The other 80 trades together lost about $100. 2022 lost $32.",
    "- With the swing stop the same trade is lost when costs go from $0.25 to $0.35, and the result goes from +$144 to -$5 per 10 trades.",
    "- 2014-2022 together at $0.35: 407 trades, +$1,733, 22% winners, t 0.9; without the best 10 trades -$2,668; largest drop $1,376 on a $3,000 account; longest losing run 14. At this size of effect about 1,900 trades would be needed to tell it from luck, some 40 years of gold.",
)


def random_runs(w: dict[str, Any], fills: list[B.Fill], cost: str) -> Any:
    """Same clock time, another day of the same year, same direction, stop in ADR units."""
    c, rng = w["c"], np.random.default_rng(77)
    tot, cnt = np.zeros(RUNS), np.zeros(RUNS)
    for f in fills:
        k0 = int(np.searchsorted(c.i0, f.entry_min, side="right") - 1)
        ks, scale = w["pool"].picks(c, k0, RUNS, rng)
        for r, (k, x) in enumerate(zip(ks, scale, strict=True)):
            g = B.simulate(c, w["px"][cost], B.Plan(int(k), f.direction, f.stop_dist * x, None, None, None, None), TA.RISK, TA.HOLD)
            if g is not None:
                tot[r] += g.pnl
                cnt[r] += 1
    return tot / np.maximum(cnt, 1)


def main() -> None:
    # 2020 is loaded only to warm up the 4h trend and average ranges; its trades are not counted
    w = TA.world(202007, 202212)
    LC.add_prices(w["px"], w["bars"])
    TA.SCENARIOS = tuple(LC.LABEL)
    res: dict[str, Any] = {}
    c = w["c"]
    start = int(np.datetime64("2021-01-01", "D").astype(int)) - 1
    for stop in ("atr", "swing"):
        got = TA.trades(w, ("swing", TA.MAIN, "pullback", stop, None))
        got = {s: [f for f in fs if c.day[np.searchsorted(c.i0, f.entry_min, side="right") - 1] >= start] for s, fs in got.items()}
        row = {s: LC.from_fills(w["bars"], c, got[s]) for s in LC.LABEL}
        sims = random_runs(w, got["worse"], "worse")
        row["random_per_10"] = round(float(sims.mean()) * 10, 2)
        row["beats"] = round(float((sims < np.mean([f.pnl for f in got["worse"]])).mean()), 4)
        res[stop] = row
    a = res["atr"]
    res["keep"] = bool(a["worse"]["net"] > 0 and a["beats"] >= 0.95)
    OUT.with_suffix(".json").write_text(json.dumps(res, indent=1) + "\n")
    L = ["# Trend-matching pullback: one check on 2021-2022", "", "Rule: amendment 1 of [xauusd-trend-align-plan.md](xauusd-trend-align-plan.md). $30 risk per trade.", "", f"**Decision: {'keep' if res['keep'] else 'drop'}.**", "", "| stop | trades | wins | avg win | avg loss | " + " | ".join(f"$ per 10, {x}" for x in LC.LABEL.values()) + " | random per 10 at $0.35 | better than random | total at $0.35 | 2021 | 2022 | without best 5 |", "|---|" + "---:|" * 15]
    for stop in ("atr", "swing"):
        r, x = res[stop], res[stop]["worse"]
        L.append(f"| {stop} | {x['trades']} | {x['wins']:.0%} | {x['avg_win']:.0f} | {x['avg_loss']:.0f} | " + " | ".join(f"{r[s]['per_10']:+.2f}" for s in LC.LABEL) + f" | {r['random_per_10']:+.2f} | {r['beats']:.0%} of runs | {x['net']:,.0f} | {x['years'].get(2021, 0):,.0f} | {x['years'].get(2022, 0):,.0f} | {x['without_best_5']:,.0f} |")
    L += ["", *NOTES]
    OUT.with_suffix(".md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
