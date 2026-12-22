# ruff: noqa: E501
"""15m day trend with zones marked fresh each day. Rules: docs/xauusd-day-trend-plan.md.

Usage: PYTHONPATH=src .venv/bin/python scripts/study_xauusd_day_trend.py
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import study_xauusd_zone_plan as S
import study_xauusd_zone_wait as ZW

from trading_bot.backtesting import zone_plan as Z

OUT = Path("docs/xauusd-day-trend")
ADX_MIN = 20.0


def rma(x: Any, n: int = 14) -> Any:
    """Wilder's average, started with a simple average as TradingView does."""
    out = np.full(len(x), np.nan)
    out[n - 1] = x[:n].mean()
    for i in range(n, len(x)):
        out[i] = out[i - 1] + (x[i] - out[i - 1]) / n
    return out


def adx(h: Any, n: int = 14) -> Any:
    prev = np.r_[h.c[0], h.c[:-1]]
    tr = np.maximum(h.h, prev) - np.minimum(h.low, prev)
    up, dn = np.r_[0, np.diff(h.h)], np.r_[0, -np.diff(h.low)]
    a = rma(tr, n)
    p = 100 * rma(np.where((up > dn) & (up > 0), up, 0.0), n) / a
    m = 100 * rma(np.where((dn > up) & (dn > 0), dn, 0.0), n) / a
    dx = np.abs(p - m) / np.where(p + m == 0, 1, p + m)
    out = np.full(len(dx), np.nan)
    out[n - 1 :] = 100 * rma(dx[n - 1 :], n)
    return out


def setups(w: dict[str, Any], px: Any) -> list[tuple[ZW.Order, bool]]:
    """Orders from zones made today, with whether the 4h is trending at the fill."""
    c, done = w["c"], w["state"][240][0]
    out = []
    for o in ZW.orders(w, 15, "waiting", px):
        today = w["day"][o.i]
        if o.r.shift or c.day[o.r.k_start] != today or c.day[o.r.known] != today:
            continue
        j = int(np.searchsorted(done, w["wall"][o.i], side="right")) - 1
        out.append((o, bool(w["adx"][j] >= ADX_MIN)))
    return out


def trades(
    w: dict[str, Any], scenario: str, filter_side: bool, hours: bool
) -> list[Z.Trade]:
    px = w["px"][scenario]
    out: list[Z.Trade] = []
    busy, day, losses = -1, -1, 0
    for o, trending in setups(w, px):
        d, i = o.r.direction, o.i
        if (
            (filter_side and not trending)
            or (hours and not w["hours"]["longer"][i])
            or i >= int(w["flat"][i])
        ):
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
            px, d, i, int(w["flat"][i]), entry, o.stop, entry + 3 * d * dist, S.RISK
        )
        if t is not None:
            out.append(t)
            losses += t.pnl < 0
            busy = t.exit_min
    return out


def main() -> None:
    S.W = w = ZW.world(201401, 202012)
    w["adx"] = adx(w["chart"][240][0])
    rows = []
    for side in (True, False):
        for hours in (True, False):
            row: dict[str, Any] = {"sideways_rule": side, "hours": hours}
            for s in S.SCENARIOS:
                got = trades(w, s, side, hours)
                row[s] = S.stats(w, got)
                if s in ("none", "c35"):
                    sims = S.twins(w, got, s, 201)
                    row[f"random_{s}"] = round(float(sims.mean()) * 10, 2)
                    row[f"beats_{s}"] = round(
                        float((sims < np.mean([t.pnl for t in got])).mean()), 4
                    )
            rows.append(row)
    OUT.with_suffix(".json").write_text(
        json.dumps(rows, indent=1, default=float) + "\n"
    )
    ok = sum(S.passes(r, ("c35", "old"), 0.99) for r in rows)
    L = [
        "# 15-minute day trend, zones marked fresh each day: gold 2014-2020",
        "",
        "Rules: [xauusd-day-trend-plan.md](xauusd-day-trend-plan.md). $30 risk per trade.",
        "",
        f"**{ok} of 4 versions pass.** First row is the main version.",
        "",
        "| skip sideways | hours | trades | "
        + " | ".join(f"$ per 10, {x}" for x in S.LABEL.values())
        + " | wins | avg win | avg loss | random per 10 | better than random | target first, no costs (chance 25%) | total $ | "
        + " | ".join(str(y) for y in range(2014, 2021))
        + " |",
        "|---|---|" + "---:|" * 19,
    ]
    for r in rows:
        x, yr = r["c35"], {int(k): v for k, v in r["c35"]["years"].items()}
        L.append(
            f"| {'yes' if r['sideways_rule'] else 'no'} | {'02-12 NY' if r['hours'] else 'any'} | {x['trades']} | "
            + " | ".join(f"{r[s]['per_10']:+.2f}" for s in S.SCENARIOS)
            + f" | {x['wins']:.0%} | {x['avg_win']:.0f} | {x['avg_loss']:.0f} | {r['random_c35']:+.2f} | {r['beats_c35']:.0%} | {r['none']['target_first']:.0%} | {x['net']:,.0f} | "
            + " | ".join(f"{yr.get(y, 0):,.0f}" for y in range(2014, 2021))
            + " |"
        )
    L += [
        "",
        "Wins to total are at $0.35 per ounce. TradingView script: [tools/tradingview/day_trend.pine](../tools/tradingview/day_trend.pine).",
    ]
    OUT.with_suffix(".md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
