# ruff: noqa: E501
"""The best leads repriced with the lower costs a friend of the user reports.

A sensitivity on rules and years already used, not a new test: $5 per lot commission
and a 1-2 pip ($0.10-0.20) spread, plus $0.05 slippage per fill. 2023-2026 not loaded.
Writes docs/xauusd-low-costs.{json,md}.
Usage: PYTHONPATH=src .venv/bin/python scripts/study_xauusd_low_costs.py
"""

from __future__ import annotations

import json
from datetime import time
from pathlib import Path
from typing import Any

import numpy as np
import study_xauusd_asia_drift as AD
import study_xauusd_trend_align as TA

from trading_bot.backtesting import box_theory as B
from trading_bot.backtesting.news_day import execute
from trading_bot.backtesting.session_window import CostModel, Sizing, load_bars
from trading_bot.backtesting.sweep_strategy import build_days
from trading_bot.data.histdata_bulk import BARS_DIR

BX = TA.BX
OUT = Path("docs/xauusd-low-costs")
# name: (spread $, commission $ per lot round trip, slippage $ per fill)
COSTS = {
    "best": (0.10, 5.0, 0.05),
    "worse": (0.20, 5.0, 0.05),
    "both_ways": (0.20, 10.0, 0.05),
}
LABEL = {"none": "no costs", "best": "$0.25/oz", "worse": "$0.35/oz", "both_ways": "$0.40/oz", "equiti": "my old ~$0.55/oz"}


def stats(pnl: list[float], year: list[int]) -> dict[str, Any]:
    x, y = np.array(pnl), np.array(year)
    return {
        "trades": len(x), "wins": round(float((x > 0).mean()), 3), "net": round(float(x.sum()), 0),
        "per_10": round(float(x.mean()) * 10, 2), "avg_win": round(float(x[x > 0].mean()), 2), "avg_loss": round(float(x[x <= 0].mean()), 2),
        "t": round(float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))), 2), "without_best_5": round(float(np.sort(x)[:-5].sum()), 0),
        "years": {int(k): round(float(x[y == k].sum()), 0) for k in np.unique(y)},
    }  # fmt: skip


def from_fills(w_bars: Any, c: B.Candles, fills: list[B.Fill]) -> dict[str, Any]:
    k = np.searchsorted(c.i0, [f.entry_min for f in fills], side="right") - 1
    yr = (c.day[k] + 1).astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
    return stats([f.pnl for f in fills], list(yr))


def add_prices(px: dict[str, B.Prices], bars: Any) -> None:
    for n, (s, cm, sl) in COSTS.items():
        px[n] = B.Prices.fixed(bars, s, cm, sl)


def box() -> dict[str, Any]:
    BX.TFS, BX.CROSS_DAY, BX.RISK = (15,), True, 30.0
    w = BX.build_world(201401, 202012)
    add_prices(w.px, w.bars)
    BX.SCENARIOS = tuple(LABEL)
    out = {}
    for name, ex in (("1.5R", 1.5), ("3R", 3.0), ("measured move", "measured")):
        got = BX.run_variant(w, BX.Variant(15, "A", "mid", ex, False, False))
        out[f"15m box, stop at midpoint, target {name}"] = {s: from_fills(w.bars, w.cd[15], got[s]) for s in LABEL}
    return out


def trend() -> dict[str, Any]:
    w = TA.world(201401, 202012)
    add_prices(w["px"], w["bars"])
    TA.SCENARIOS = tuple(LABEL)
    out = {}
    for name, stop in (("ATR stop", "atr"), ("swing stop", "swing")):
        got = TA.trades(w, ("swing", TA.MAIN, "pullback", stop, None))
        out[f"4h/1h/15m swings match + pullback, {name}, out 16:45"] = {s: from_fills(w["bars"], w["c"], got[s]) for s in LABEL}
    return out


def asia() -> dict[str, Any]:
    bars = load_bars(BARS_DIR, 201401, 202212)
    m = bars["minute_utc"]
    td = build_days(bars)
    close, rng = [d.close for d in td], [d.high - d.low for d in td]
    days = []
    for k in range(50, len(td)):
        adr = float(np.mean(rng[k - 20 : k]))
        days.append((td[k], adr, (close[k - 1] - close[k - 21]) / adr, close[k - 1] < float(np.mean(close[k - 50 : k]))))
    cut = float(np.quantile([x for d, _, x, _ in days if d.day.year <= 2020], 1 / 3))
    mid = {p: (bars[f"bid_{p}"] + bars[f"ask_{p}"]) / 2 for p in ("open", "high", "low", "close")}
    out: dict[str, Any] = {}
    for label, flt, h0 in (("every night, 19:00-02:00", "none", 19), ("after a 20-day fall, 19:00-02:00", "fall", 19), ("below the 50-day average, 19:00-02:00", "below", 19), ("after a 20-day fall, 18:00-02:00", "fall", 18)):
        row = {}
        for s in LABEL:
            b = bars
            cm = CostModel(0.0, 10.0, 0.05)
            if s != "equiti":
                sp, co, sl = COSTS.get(s, (0.0, 0.0, 0.0))
                cm = CostModel(0.0, co, sl)
                b = {"minute_utc": m}
                for p in mid:
                    b[f"bid_{p}"], b[f"ask_{p}"] = mid[p] - sp / 2, mid[p] + sp / 2
            pnl, yr = [], []
            for d, adr, chg, below in days:
                if (flt == "fall" and chg > cut) or (flt == "below" and not below) or 0.75 * adr > 30:
                    continue
                i = int(np.searchsorted(m, AD.ts(d.day, time(h0), True)))
                j = int(np.searchsorted(m, AD.ts(d.day, time(2), False)))
                if not (d.i0 <= i < j <= d.i1):
                    continue
                t = execute(b, d.day, i, j - 1, 1, cm, Sizing(), risk=0.75 * adr)
                if t:
                    pnl.append(t.pnl_usd)
                    yr.append(t.day.year)
            row[s] = stats(pnl, yr)
        out[f"Asia buy, {label}"] = row
    return out


def main() -> None:
    res = {**asia(), **box(), **trend()}
    OUT.with_suffix(".json").write_text(json.dumps(res, indent=1) + "\n")
    L = ["# Best leads with lower costs", "", "The same trades as the earlier studies, repriced: $5 per lot and a $0.10 or $0.20 spread, $0.05 slippage per fill ($0.25 and $0.35 per ounce in all; $0.40 if the $5 is charged each way). The spread is held the same all day, which real accounts do not do. Asia buy: 2014-2022. Box and trend: 2014-2020. Risk $30. These rules were picked after seeing these years, so this is a what-if, not proof.", "", "## $ per 10 trades", "", "| lead | trades | " + " | ".join(LABEL.values()) + " |", "|---|---:|" + "---:|" * len(LABEL)]
    for k, r in res.items():
        L.append(f"| {k} | {r['best']['trades']} | " + " | ".join(f"{r[s]['per_10']:+.2f}" for s in LABEL) + " |")
    L += ["", "## Detail at $0.35/oz", "", "| lead | total $ | wins | avg win | avg loss | t | total without best 5 | " + " | ".join(str(y) for y in range(2014, 2023)) + " |", "|---|" + "---:|" * 15]
    for k, r in res.items():
        x = r["worse"]
        L.append(f"| {k} | {x['net']:,.0f} | {x['wins']:.0%} | {x['avg_win']:.2f} | {x['avg_loss']:.2f} | {x['t']:.1f} | {x['without_best_5']:,.0f} | " + " | ".join(f"{x['years'][y]:,.0f}" if y in x["years"] else "-" for y in range(2014, 2023)) + " |")
    L += ["", "## Detail at $0.25/oz", "", "| lead | total $ | wins | t | total without best 5 | years up |", "|---|---:|---:|---:|---:|---:|"]
    for k, r in res.items():
        x = r["best"]
        L.append(f"| {k} | {x['net']:,.0f} | {x['wins']:.0%} | {x['t']:.1f} | {x['without_best_5']:,.0f} | {sum(v > 0 for v in x['years'].values())}/{len(x['years'])} |")
    OUT.with_suffix(".md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
