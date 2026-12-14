# ruff: noqa: E501
"""Box-theory scalping on XAUUSD: 432 variants plus the spec's comparisons.

Rules: docs/xauusd-box-theory-plan.md (in tag before-cleanup-2026-12-14) (written before running, amendment 1).
Step 1 on 2014-2020; step 2 (2021-2022) only for variants passing step 1; step 3
(2023-2024) once, only for the chosen variant. 2025-2026 never loaded.

Writes docs/xauusd-box-theory.{json,md} and docs/xauusd-box-theory-trades.csv
(trades of the spec default per timeframe, 2014-2020).
Usage: PYTHONPATH=src .venv/bin/python scripts/study_xauusd_box_theory.py
"""

from __future__ import annotations

import csv
import itertools
import json
import multiprocessing as mp
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from trading_bot.backtesting import box_theory as B
from trading_bot.backtesting.session_window import BAR_FIELDS, Array
from trading_bot.data.histdata_bulk import BARS_DIR

OUT = Path(os.environ.get("BOX_OUT", "docs/xauusd-box-theory"))
RUNS = int(os.environ.get("BOX_RUNS", "200"))
SEED = 23
TFS = tuple(int(x) for x in os.environ.get("BOX_TFS", "1,3,5").split(","))
CROSS_DAY = os.environ.get("BOX_CROSS_DAY") == "1"  # amendment 2
ENTRIES = ("A", "B")
STOPS = ("box", "mid", "atr")
EXITS: tuple[Any, ...] = (1.0, 1.5, 2.0, 3.0, "measured", "trail")
FALSE_EXIT = (False, True)
TREND = (False, True)
SCENARIOS = ("none", "equiti", "equiti2x", "raw")
MIN_TRADES_TWINS = int(os.environ.get("BOX_MIN_TWINS", "300"))
MIN_TRADES_PASS = int(os.environ.get("BOX_MIN_PASS", "300"))
RISK = float(os.environ.get("BOX_RISK", "15"))
MAX_DAY_TRADES, MAX_DAY_LOSS = 10, -60.0


@dataclass(frozen=True)
class Variant:
    tf: int
    entry: str
    stop: str
    exit: Any
    false_exit: bool
    trend: bool
    boxes: str = "box"  # "box" or "plain" (no width / touch rules)
    volume: bool = True

    @property
    def name(self) -> str:
        ex = f"{self.exit}R" if isinstance(self.exit, float) else self.exit
        parts = [
            f"{self.tf}m",
            f"entry {self.entry}",
            f"stop {self.stop}",
            f"exit {ex}",
        ]
        if self.false_exit:
            parts.append("false-exit")
        if self.trend:
            parts.append("trend")
        if self.boxes == "plain":
            parts.append("PLAIN RANGE")
        if not self.volume:
            parts.append("NO VOLUME")
        return " / ".join(parts)


def all_variants() -> list[Variant]:
    return [
        Variant(*v)
        for v in itertools.product(TFS, ENTRIES, STOPS, EXITS, FALSE_EXIT, TREND)
    ]


DEFAULTS = tuple(Variant(tf, "A", "box", 1.5, False, False) for tf in TFS)


def baselines() -> list[Variant]:
    out = []
    for tf in TFS:
        out.append(Variant(tf, "A", "box", 1.5, False, False, "plain", True))
        out.append(Variant(tf, "A", "box", 1.5, False, False, "box", False))
    return out


# --------------------------------------------------------------------- data
def load(first: int, last: int) -> dict[str, Array]:
    months = []
    y, m = divmod(first, 100)
    while y * 100 + m <= last:
        months.append(f"{y}{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    if int(months[-1]) >= 202501:
        raise ValueError("2025-2026 stay unseen")
    parts = [np.load(BARS_DIR / f"XAUUSD_{k}.npz") for k in months]
    keys = ("minute_utc", "tick_count", *BAR_FIELDS)
    return {f: np.concatenate([p[f] for p in parts]) for f in keys}


@dataclass
class TwinPool:
    """Where a random twin may enter: the same clock time on another day of the
    same year (amendment 3; a same-day twin would know the breakout's direction
    before it happened)."""

    row_of_day: dict[int, int]
    table: Array  # [day row, clock slot] -> candle index, -1 if none
    adr: Array  # 20-day average range before each day, nan if unknown
    year: Array

    @classmethod
    def of(cls, c: B.Candles) -> TwinPool:
        starts = np.flatnonzero(np.concatenate(([True], c.day[1:] != c.day[:-1])))
        ends = np.concatenate((starts[1:], [len(c)]))
        ids = c.day[starts]
        rng = np.maximum.reduceat(c.h, starts) - np.minimum.reduceat(c.low, starts)
        adr = np.full(len(ids), np.nan)
        for i in range(20, len(ids)):
            adr[i] = rng[i - 20 : i].mean()
        table = np.full((len(ids), 1440 // c.tf), -1, dtype=np.int64)
        for r, (a, b) in enumerate(zip(starts, ends, strict=True)):
            k = np.arange(a + 1, b)  # never the day's first candle
            table[r, cls.slot(c, k)] = k
        dates = (ids + 1).astype("datetime64[D]")  # the day the session closes
        year = dates.astype("datetime64[Y]").astype(int) + 1970
        return cls({int(d): r for r, d in enumerate(ids)}, table, adr, year)

    @staticmethod
    def slot(c: B.Candles, k: Any) -> Any:
        return ((c.wall[k] - B.DAY_START) % 1440) // c.tf

    def picks(self, c: B.Candles, k: int, n: int, rng: Any) -> tuple[Array, Array]:
        """n random candles (and their day's ADR over the trade day's ADR)."""
        own = self.row_of_day[int(c.day[k])]
        col = self.table[:, self.slot(c, k)]
        ok = (self.year == self.year[own]) & (col >= 0) & ~np.isnan(self.adr)
        ok[own] = False
        rows = np.flatnonzero(ok)
        if np.isnan(self.adr[own]) or len(rows) == 0:
            return np.array([], dtype=np.int64), np.array([])
        got = rows[rng.integers(0, len(rows), n)]
        return col[got], self.adr[got] / self.adr[own]


@dataclass
class World:
    bars: dict[str, Array]
    cd: dict[int, B.Candles]
    ev: dict[tuple[int, str], list[B.Event]]
    px: dict[str, B.Prices]
    pools: dict[int, TwinPool]
    stats: dict[str, Any]


W: World | None = None


def build_world(first: int, last: int) -> World:
    bars = load(first, last)
    wall = B.ny_wall_minutes(bars["minute_utc"])
    cd, ev, pools, stats = {}, {}, {}, {}
    for tf in TFS:
        trend = B.build_candles(bars, 4 * tf if CROSS_DAY else B.TREND_TF, wall)
        c = B.build_candles(bars, tf, wall)
        side = B.trend_side(c, trend)
        cd[tf] = c
        for kind in ("box", "plain"):
            e, st = B.find_events(c, side, plain=kind == "plain", cross_day=CROSS_DAY)
            ev[(tf, kind)] = e
            stats[f"{tf}m_{kind}"] = {
                "boxes": st.boxes,
                "expired": st.expired,
                "breakouts": st.breakouts,
                "pass_volume_body": sum(x.vol_ok and x.body_ok for x in e),
            }
        pools[tf] = TwinPool.of(c)
    px = {s: B.Prices.scenario(bars, s) for s in SCENARIOS}
    return World(bars, cd, ev, px, pools, stats)


# --------------------------------------------------------------------- trades
def plan_for(c: B.Candles, e: B.Event, v: Variant) -> B.Plan | None:
    if v.entry == "A":
        k = e.k + 1
    else:
        if e.retest_k < 0:
            return None
        k = e.retest_k + 1
    if k >= len(c) or c.day[k] != c.day[e.k]:
        return None
    d, a = e.direction, e.atr
    mid_entry = float(c.o[k])
    if v.stop == "box":
        level = (
            e.box_low - B.STOP_BUF_ATR * a if d > 0 else e.box_high + B.STOP_BUF_ATR * a
        )
        dist = (mid_entry - level) * d
    elif v.stop == "mid":
        m = (e.box_high + e.box_low) / 2
        level = m - d * B.STOP_BUF_ATR * a
        dist = (mid_entry - level) * d
    else:
        dist = B.ATR_STOP * a
    if dist <= 0:
        return None
    target_r: float | None = None
    target_dist: float | None = None
    trail: float | None = None
    if isinstance(v.exit, float):
        target_r = v.exit
    elif v.exit == "measured":
        rng = e.box_high - e.box_low
        level = e.box_high + rng if d > 0 else e.box_low - rng
        target_dist = (level - mid_entry) * d
        if target_dist <= 0:
            return None
    else:
        trail = B.TRAIL_ATR * a
    edge = e.box_high if d > 0 else e.box_low
    return B.Plan(
        k, d, dist, target_r, target_dist, trail, edge if v.false_exit else None
    )


def run_variant(w: World, v: Variant) -> dict[str, list[B.Fill]]:
    c = w.cd[v.tf]
    out: dict[str, list[B.Fill]] = {s: [] for s in SCENARIOS}
    busy = -1
    day, n_day, loss_day = -1, 0, 0.0
    for e in w.ev[(v.tf, v.boxes)]:
        if not e.body_ok or (v.volume and not e.vol_ok) or (v.trend and not e.trend_ok):
            continue
        p = plan_for(c, e, v)
        if p is None or p.entry_k <= busy:
            continue
        dd = int(c.day[p.entry_k])
        if dd != day:
            day, n_day, loss_day = dd, 0, 0.0
        if n_day >= MAX_DAY_TRADES or loss_day <= MAX_DAY_LOSS:
            continue
        f = B.simulate(c, w.px["equiti"], p, RISK)
        if f is None:
            continue
        out["equiti"].append(f)
        for s in SCENARIOS:
            if s != "equiti":
                g = B.simulate(c, w.px[s], p, RISK)
                if g is not None:
                    out[s].append(g)
        n_day += 1
        loss_day += min(f.pnl, 0.0) if f.pnl < 0 else 0.0
        busy = int(np.searchsorted(c.i0, f.exit_min, side="right") - 1)
    return out


def twins(
    w: World, v: Variant, fills: list[B.Fill], runs: int, seed: int, scenario: str
) -> Array:
    """Average $ per trade of each twin run: same clock time on a random other day
    of the same year, same direction, stop / target / trail in the same ADR units."""
    c = w.cd[v.tf]
    rng = np.random.default_rng(seed)
    px = w.px[scenario]
    sums = np.zeros(runs)
    counts = np.zeros(runs)
    for f in fills:
        k0 = int(np.searchsorted(c.i0, f.entry_min, side="right") - 1)
        target_r = v.exit if isinstance(v.exit, float) else None
        dist = _measured_dist(f, v) if v.exit == "measured" else None
        trail = _trail_dist(f, v) if v.exit == "trail" else None
        ks, scale = w.pools[v.tf].picks(c, k0, runs, rng)
        for r, (k, x) in enumerate(zip(ks, scale, strict=True)):
            p = B.Plan(
                int(k),
                f.direction,
                f.stop_dist * x,
                target_r,
                None if dist is None else dist * x,
                None if trail is None else trail * x,
                None,
            )
            g = B.simulate(c, px, p, RISK)
            if g is not None:
                sums[r] += g.pnl
                counts[r] += 1
    return np.divide(sums, counts, out=np.zeros(runs), where=counts > 0)


_PLANS: dict[tuple[int, int], B.Plan] = {}


def _measured_dist(f: B.Fill, v: Variant) -> float:
    p = _PLANS.get((v.tf, f.entry_min))
    return float(p.target_dist) if p and p.target_dist else f.stop_dist * 1.5


def _trail_dist(f: B.Fill, v: Variant) -> float:
    p = _PLANS.get((v.tf, f.entry_min))
    return float(p.trail) if p and p.trail else f.stop_dist


# --------------------------------------------------------------------- metrics
def summary(fills: list[B.Fill]) -> dict[str, Any]:
    if not fills:
        return {"trades": 0}
    pnl = np.array([f.pnl for f in fills])
    r = np.array([f.pnl / (f.lots * 100 * f.stop_dist) for f in fills])
    eq = np.cumsum(pnl)
    wins, losses = pnl[pnl > 0], pnl[pnl <= 0]
    streak = best = 0
    for x in pnl:
        streak = streak + 1 if x <= 0 else 0
        best = max(best, streak)
    longs = pnl[[f.direction > 0 for f in fills]]
    return {
        "trades": len(pnl),
        "win_rate": round(float(np.mean(pnl > 0)), 4),
        "net_usd": round(float(pnl.sum()), 2),
        "per_trade": round(float(pnl.mean()), 3),
        "r_per_trade": round(float(r.mean()), 4),
        "avg_win": round(float(wins.mean()), 2) if len(wins) else 0.0,
        "avg_loss": round(float(losses.mean()), 2) if len(losses) else 0.0,
        "profit_factor": round(float(wins.sum() / -losses.sum()), 3)
        if losses.sum() < 0
        else None,
        "max_drawdown": round(float(np.max(np.maximum.accumulate(eq) - eq)), 2),
        "max_losing_streak": best,
        "long_net": round(float(longs.sum()), 2),
        "short_net": round(float(pnl.sum() - longs.sum()), 2),
        "avg_hold_min": round(
            float(np.mean([f.exit_min - f.entry_min for f in fills])), 1
        ),
        "median_stop_usd": round(float(np.median([f.stop_dist for f in fills])), 2),
        "exit_mix": {
            k: int(sum(f.reason == k for f in fills))
            for k in ("stop", "target", "false_breakout", "time", "16:45")
        },
    }


def evaluate(v: Variant, with_twins: bool, seed: int) -> dict[str, Any]:
    assert W is not None
    fills = run_variant(W, v)
    # remember plans for twins (measured / trail distances)
    c = W.cd[v.tf]
    for e in W.ev[(v.tf, v.boxes)]:
        p = plan_for(c, e, v)
        if p is not None:
            _PLANS[(v.tf, int(c.i0[p.entry_k]))] = p
    row: dict[str, Any] = {
        "variant": v.name,
        **{
            k: getattr(v, k)
            for k in ("tf", "entry", "stop", "false_exit", "trend", "boxes", "volume")
        },
    }
    row["exit"] = v.exit
    for s in SCENARIOS:
        row[s] = summary(fills[s])
    eq = fills["equiti"]
    if with_twins and len(eq) >= MIN_TRADES_TWINS:
        sims = twins(W, v, eq, RUNS, seed, "equiti")
        real = float(np.mean([f.pnl for f in eq]))
        row["twin_avg"] = round(float(sims.mean()), 3)
        row["twin_p95"] = round(float(np.quantile(sims, 0.95)), 3)
        row["beats"] = round(float(np.mean(sims < real)), 4)
        if v in DEFAULTS or v.boxes == "plain" or not v.volume:
            # fairness check: with no costs random trades should average about $0
            clean = twins(W, v, eq, RUNS, seed, "none")
            row["twin_avg_no_costs"] = round(float(clean.mean()), 3)
            row["beats_no_costs"] = round(
                float(np.mean(clean < np.mean([f.pnl for f in fills["none"]]))), 4
            )
    _PLANS.clear()
    return row


def _work(args: tuple[Variant, bool, int]) -> dict[str, Any]:
    return evaluate(*args)


def run_all(variants: list[Variant], with_twins: bool) -> list[dict[str, Any]]:
    jobs = [(v, with_twins, SEED + i) for i, v in enumerate(variants)]
    with mp.get_context("fork").Pool(8) as pool:
        rows = pool.map(_work, jobs, chunksize=4)
    return rows


def default_trades_csv(path: Path) -> None:
    assert W is not None
    with path.open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(
            [
                "timeframe",
                "direction",
                "entry_utc",
                "exit_utc",
                "entry",
                "exit",
                "stop_usd",
                "lots",
                "pnl_equiti",
                "reason",
                "mfe_usd",
                "mae_usd",
            ]
        )
        for tf in TFS:
            v = Variant(tf, "A", "box", 1.5, False, False)
            for f in run_variant(W, v)["equiti"]:
                m = W.bars["minute_utc"]
                wr.writerow(
                    [
                        tf,
                        f.direction,
                        int(m[f.entry_min]),
                        int(m[f.exit_min]),
                        round(f.entry, 2),
                        round(f.exit, 2),
                        round(f.stop_dist, 2),
                        f.lots,
                        round(f.pnl, 2),
                        f.reason,
                        round(f.mfe, 2),
                        round(f.mae, 2),
                    ]
                )


def main() -> None:
    global W
    W = build_world(201401, 202012)
    print("world 2014-2020", W.stats, flush=True)
    variants = all_variants()
    rows = run_all(variants, with_twins=True)
    base_rows = run_all(baselines(), with_twins=True)
    tested = [r for r in rows if "beats" in r]
    over95 = sum(r["beats"] >= 0.95 for r in tested)

    def step1(r: dict[str, Any]) -> bool:
        return bool(
            r["equiti"].get("trades", 0) >= MIN_TRADES_PASS
            and r["equiti"]["net_usd"] > 0
            and r["equiti2x"].get("net_usd", -1) > 0
            and r.get("beats", 0) >= 0.99
        )

    passed = [r for r in rows if step1(r)]
    default_trades_csv(Path(str(OUT) + "-trades.csv"))
    step2: list[dict[str, Any]] = []
    test: dict[str, Any] = {"run": False}
    stats_late: dict[str, Any] = {}
    if passed:
        keep = {r["variant"] for r in passed}
        W = build_world(202101, 202212)
        stats_late = W.stats
        late = run_all([v for v in variants if v.name in keep], with_twins=True)
        step2 = [
            r
            for r in late
            if r["equiti"].get("net_usd", 0) > 0 and r.get("beats", 0) >= 0.95
        ]
        if step2:
            early = {r["variant"]: r for r in rows}
            best = max(step2, key=lambda r: early[r["variant"]]["equiti"]["per_trade"])
            v = next(x for x in variants if x.name == best["variant"])
            W = build_world(202301, 202412)
            t = evaluate(v, True, SEED + 999)
            eq = t["equiti"]
            test = {
                "run": True,
                "variant": v.name,
                "result": t,
                "passed": bool(
                    eq.get("trades", 0) >= 100
                    and eq["net_usd"] > 0
                    and t["equiti2x"].get("net_usd", -1) > 0
                    and eq["max_drawdown"] < 600
                    and t.get("beats", 0) >= 0.99
                ),
            }
    payload = {
        "rules": "docs/xauusd-box-theory-plan.md",
        "boxes_2014_2020": W.stats if not passed else None,
        "runs": RUNS,
        "variants": rows,
        "baselines": base_rows,
        "twins_tested": len(tested),
        "over_95th": over95,
        "expected_by_luck": round(0.05 * len(tested), 1),
        "step1_passed": [r["variant"] for r in passed],
        "step2": step2,
        "boxes_2021_2022": stats_late,
        "test_2023_2024": test,
        "2025_2026": "not loaded",
    }
    OUT.with_suffix(".json").write_text(
        json.dumps(payload, indent=1, default=str) + "\n"
    )
    OUT.with_suffix(".md").write_text(render_md(payload, rows, base_rows))
    print("done; step1 passed", len(passed), "over95", over95, "of", len(tested))


def _row_md(r: dict[str, Any]) -> str:
    n, e, x2, raw = r["none"], r["equiti"], r["equiti2x"], r["raw"]
    if not e.get("trades"):
        return f"| {r['variant']} | 0 | | | | | | | | |"
    beats = f"{r['beats']:.1%}" if "beats" in r else "-"
    return (
        f"| {r['variant']} | {e['trades']} | {e['median_stop_usd']:.2f} | "
        f"{n.get('win_rate', 0):.0%} | {n.get('r_per_trade', 0):+.3f} | "
        f"{e['win_rate']:.0%} | {e['per_trade']:+.2f} | {e['net_usd']:+.0f} | "
        f"{x2.get('net_usd', 0):+.0f} | {raw.get('per_trade', 0):+.2f} | {beats} |"
    )


HEAD = (
    "| Variant | Trades | Median stop $ | Win % no costs | R/trade no costs | "
    "Win % Equiti | $/trade Equiti | Net Equiti | Net 2x | $/trade raw acct | "
    "Beats twins |\n| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
)


def render_md(
    p: dict[str, Any], rows: list[dict[str, Any]], base: list[dict[str, Any]]
) -> str:
    out = [
        f"# Box theory on XAUUSD, {'/'.join(str(t) + 'm' for t in TFS)} candles (2014-2020)",
        "",
        "Rules: `docs/xauusd-box-theory-plan.md` (written before running, amendment 1). "
        f"$3,000 account, ${RISK:.0f} risk per trade, one position at a time, at most 10 "
        "trades and -$60 a day, nothing overnight. Equiti cautious = recorded spread + "
        "$10/lot + $0.05 slippage per fill; 2x doubles all three; raw account = $0.15 "
        "spread + $7/lot + $0.05. Twins (amendment 3): same clock time on a random other day of the same year, same direction, stop and target in the same ADR units, "
        f"{p['runs']} runs, priced at Equiti cautious. 2025-2026 not loaded."
        + (
            " Amendment 2: boxes may use earlier days' candles; trend EMA on 4x candles."
            if CROSS_DAY
            else ""
        ),
        "",
        f"Step 1 passed: **{len(p['step1_passed'])} of {len(rows)}**. Variants with "
        f"twins ({MIN_TRADES_TWINS}+ trades): {p['twins_tested']}; beat the twins' 95th percentile: "
        f"{p['over_95th']} (about {p['expected_by_luck']} expected by luck).",
        "",
        "## Boxes found (2014-2020)",
        "",
        "| Timeframe / boxes | Boxes | Expired | Breakouts | Pass volume + body |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    bx = p["boxes_2014_2020"] or {}
    for k, s in bx.items():
        out.append(
            f"| {k} | {s['boxes']} | {s['expired']} | {s['breakouts']} | {s['pass_volume_body']} |"
        )
    out += [
        "",
        "## Spec comparisons (entry A, box stop, 1.5R, no false exit, no trend)",
        "",
        HEAD,
    ]
    defaults = [
        r
        for r in rows
        if r["entry"] == "A"
        and r["stop"] == "box"
        and r["exit"] == 1.5
        and not r["false_exit"]
        and not r["trend"]
    ]
    for r in defaults + base:
        out.append(_row_md(r))
    out += [
        "",
        "Fairness check, no costs: "
        + "; ".join(
            f"{r['variant']}: real {r['none']['per_trade']:+.2f}, random "
            f"{r['twin_avg_no_costs']:+.2f} $/trade, beats {r['beats_no_costs']:.0%}"
            for r in defaults + base
            if "twin_avg_no_costs" in r
        )
        + ".",
    ]
    out += ["", "## Best 25 by $/trade at Equiti cautious", "", HEAD]
    ranked = sorted(
        [r for r in rows if r["equiti"].get("trades", 0) >= 100],
        key=lambda r: -r["equiti"]["per_trade"],
    )
    for r in ranked[:25]:
        out.append(_row_md(r))
    out += [
        "",
        "## By timeframe (all variants with 100+ trades)",
        "",
        "| Timeframe | Variants | Profitable at Equiti | Profitable with no costs | Median R/trade no costs | Median $/trade Equiti |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for tf in TFS:
        sel = [r for r in rows if r["tf"] == tf and r["equiti"].get("trades", 0) >= 100]
        if sel:
            out.append(
                f"| {tf}m | {len(sel)} | {sum(r['equiti']['net_usd'] > 0 for r in sel)} | "
                f"{sum(r['none'].get('net_usd', 0) > 0 for r in sel)} | "
                f"{np.median([r['none'].get('r_per_trade', 0) for r in sel]):+.3f} | "
                f"{np.median([r['equiti']['per_trade'] for r in sel]):+.2f} |"
            )
    t = p["test_2023_2024"]
    out += ["", "## 2021-2022 and 2023-2024", ""]
    if not p["step1_passed"]:
        out.append("Not looked at: nothing passed step 1.")
    else:
        out.append(f"Step 2 survivors: {len(p['step2'])}.")
        if t["run"]:
            out.append(f"2023-2024 for {t['variant']}: passed **{t['passed']}**.")
            out += ["", HEAD, _row_md(t["result"])]
    out += [
        "",
        f"All trades of the spec default per timeframe (2014-2020) are in `{OUT}-trades.csv`.",
    ]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    main()
