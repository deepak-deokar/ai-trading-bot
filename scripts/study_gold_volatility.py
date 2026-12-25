# ruff: noqa: E501
"""How gold moves inside quiet and volatile periods. Definitions: docs/gold-volatility.md.

Usage: PYTHONPATH=src .venv/bin/python scripts/study_gold_volatility.py [coin-flip series]
Writes docs/gold-volatility/*.csv and the raw rows to ~/TradingData/gold-volatility/.
"""

from __future__ import annotations

import os

os.environ.setdefault("OMP_NUM_THREADS", "1")

import multiprocessing as mp
import sys
import warnings
from math import erfc, sqrt
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from study_xauusd_box_theory import load

from trading_bot.backtesting import behaviour as H
from trading_bot.backtesting import conditions as Q
from trading_bot.backtesting import volatility as V

OUT, RAW = Path("docs/gold-volatility"), Path.home() / "TradingData/gold-volatility"
YEARS = range(2014, 2021)
WINDOWS = (60, 120, 240)
BARS: dict[str, Any] = {}
RUNS = ("0 busy candles", "1 busy candle", "2 in a row", "3 in a row", "4+ in a row")
MEDIAN = (
    "minutes_to_top",
    "total_minutes",
    "net_usd",
    "range_usd",
    "further_usd",
    "total_usd",
    "pullback_usd",
)


def measure(bars: dict[str, Any]) -> dict[str, pd.DataFrame]:
    f = Q.Frame(H.market(bars))
    mk, c = f.mk, f.c
    state, run = V.states(f)
    minute_close = mk.wall + 1
    last = np.searchsorted(c.wall + 15, minute_close, side="right") - 1
    atr = np.where(last >= 0, f.atr[np.clip(last, 0, None)], np.nan)
    sets: dict[str, pd.DataFrame] = {}
    for name, size in (("moves_1", 1.0), ("moves_half", 0.5)):
        t = V.swings(mk, atr, size)
        x, k = mk.mid["close"], last[t.confirmed]
        t["k"], t["day"], t["year"], t["hour"] = (
            k,
            c.day[k],
            f.year[k],
            f.after[k] // 60,
        )
        t["state"], t["run"] = state[k], np.minimum(run[k], 4)
        further = (x[t.top] - x[t.confirmed]) * t.d
        total = (x[t.top] - x[t.begin]) * t.d
        now = atr[t.confirmed]
        t["go1"], t["go2"] = (
            (further >= t.back).astype(float),
            (further >= 2 * t.back).astype(float),
        )
        t["further_atr"], t["further_usd"] = further / now, further
        t["minutes_to_top"] = (mk.wall[t.top] - mk.wall[t.confirmed]).astype(float)
        left = c.day[k] * 1440 + H.DAY_START + 1440 - minute_close[t.confirmed]
        lived = np.where(t.ended, mk.wall[t.end] - mk.wall[t.confirmed], 10**6)
        for m in V.ALIVE:
            t[f"alive{m}"] = np.where(left >= m, (lived > m).astype(float), np.nan)
        done = t.ended.to_numpy()
        pull = V.pullbacks(mk, t)
        for col, v in (
            ("total_atr", total / now),
            ("total_usd", total),
            ("pullback_atr", pull / now),
            ("pullback_usd", pull),
            ("pullback_share", pull / total),
            ("total_minutes", (mk.wall[t.top] - mk.wall[t.begin]).astype(float)),
        ):
            t[col] = np.where(done, v, np.nan)
        big = t.total_atr.shift(1).to_numpy()
        t["after_big"] = np.where(
            (t.day.shift(1) == t.day) & np.isfinite(big),
            (big >= 3).astype(float),
            np.nan,
        )
        sets[name] = t[np.isfinite(f.normal_day[k])].reset_index(drop=True)
    k = np.flatnonzero(
        (f.after % 60 == 0) & (f.after > 0) & (state >= 0) & np.isfinite(f.normal_day)
    )
    turn = np.sort(mk.wall[sets["moves_half"].confirmed.to_numpy()] + 1)
    rows = []
    for m in WINDOWS:
        w = f.ahead[m].iloc[k].reset_index(drop=True)
        usual, net = w.usual.to_numpy(), w.close.to_numpy() - c.c[k]
        size = (w.high - w.low).to_numpy()
        up, down = (
            np.maximum(w.high.to_numpy() - c.c[k], 0),
            np.maximum(c.c[k] - w.low.to_numpy(), 0),
        )
        way = np.abs(net) / np.where(size > 0, size, np.nan)
        t = pd.DataFrame(
            {
                "k": k,
                "day": c.day[k],
                "year": f.year[k],
                "hour": f.after[k] // 60,
                "state": state[k],
                "run": np.minimum(run[k], 4),
                "minutes": m,
            }
        )
        start = c.wall[k] + 15
        t["directional"], t["one_directional"], t["sideways"] = (
            way,
            np.where(np.isfinite(way), way > 0.6, np.nan),
            np.where(np.isfinite(way), way < 0.3, np.nan),
        )
        t["range_u"], t["net_u"] = size / usual, np.abs(net) / usual
        t["bigger_u"], t["smaller_u"] = (
            np.maximum(up, down) / usual,
            np.minimum(up, down) / usual,
        )
        t["two_way"] = ((up >= Q.NEAR * usual) & (down >= Q.NEAR * usual)).astype(float)
        t["turns"] = (
            np.searchsorted(turn, start + m, side="right")
            - np.searchsorted(turn, start, side="right")
        ).astype(float)
        t["net_usd"], t["range_usd"] = np.abs(net), size
        ratio = size / usual
        t["own_state"] = np.where(ratio <= 0.7, 0, np.where(ratio < Q.BUSY, 1, 2))
        rows.append(t[np.isfinite(net) & (usual > 0) & np.isfinite(way)])
    sets["windows"] = pd.concat(rows, ignore_index=True)
    return sets


def parts(
    sets: dict[str, pd.DataFrame],
) -> list[tuple[str, str, pd.DataFrame, list[str]]]:
    """Every group that is reported: (kind, group, rows, measures)."""
    out = []
    w = sets["windows"]
    cols = [
        "directional",
        "one_directional",
        "sideways",
        "range_u",
        "net_u",
        "bigger_u",
        "smaller_u",
        "two_way",
        "turns",
        "net_usd",
        "range_usd",
    ]
    for m in WINDOWS:
        q = w[w.minutes == m]
        for z, name in enumerate(V.STATES):
            out.append((f"next {m} min", name, q[q.state == z], cols))
        for z, name in enumerate(RUNS):
            out.append((f"next {m} min", name, q[q.run == z], cols))
        for z, name in enumerate(V.STATES[:3]):
            out.append(
                (f"same {m} min (descriptive)", name, q[q.own_state == z], cols[:9])
            )
    cols = [
        "go1",
        "go2",
        "further_atr",
        "further_usd",
        "minutes_to_top",
        *[f"alive{m}" for m in V.ALIVE],
        "total_atr",
        "total_usd",
        "total_minutes",
        "pullback_atr",
        "pullback_usd",
        "pullback_share",
    ]
    for key, label in (
        ("moves_1", "moves ended by 1 ATR"),
        ("moves_half", "moves ended by 0.5 ATR"),
    ):
        t = sets[key]
        out.append((label, "all", t, cols))
        out += [(label, name, t[t.state == z], cols) for z, name in enumerate(V.STATES)]
        out += [(label, name, t[t.run == z], cols) for z, name in enumerate(RUNS)]
        out += [
            (label, name, t[t.after_big == z], cols)
            for z, name in ((1, "after a move of 3+ ATR"), (0, "after a smaller move"))
        ]
        out += [
            (label, name, t[t.total_atr.between(a, b, inclusive="left")], cols[-3:])
            for a, b, name in (
                (1, 2, "whole move 1-2 ATR"),
                (2, 3, "whole move 2-3 ATR"),
                (3, 99, "whole move 3+ ATR"),
            )
        ]
    return out


def centre(q: pd.Series, name: str) -> float:
    q = q.dropna()
    return float(q.median() if name in MEDIAN else q.mean()) if len(q) >= 5 else np.nan


def summary(sets: dict[str, pd.DataFrame]) -> dict[tuple[str, str, str, int], float]:
    out = {}
    for kind, group, q, cols in parts(sets):
        by = {y: q[q.year == y] for y in YEARS}
        for col in cols:
            out[kind, group, col, 0] = centre(q[col], col)
            for y in YEARS:
                out[kind, group, col, y] = centre(by[y][col], col)
    return out


def world(job: tuple[int, int]) -> dict[tuple[str, str, str, int], float]:
    warnings.simplefilter("ignore")
    return summary(measure(V.coin_flip(BARS, np.random.default_rng(job[0]), job[1])))


def error(q: pd.DataFrame, col: str) -> float:
    """Standard error of an average with days as independent units."""
    x = q[col].dropna()
    day = np.unique(q.day[x.index], return_inverse=True)[1]
    return (
        float(np.sqrt((np.bincount(day, x - x.mean()) ** 2).sum()) / len(x))
        if len(x) > 1
        else np.nan
    )


def main() -> None:
    warnings.simplefilter("ignore")
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    BARS.update(load(201401, 202012))
    with mp.get_context("fork").Pool(7) as pool:
        flips = pool.map_async(world, [(300 + q, 1) for q in range(n)], chunksize=1)
        # added after the first run: is the difference only minute-to-minute flicker?
        blocks = pool.map_async(
            world,
            [(900 + 50 * b + q, b) for b in (5, 15) for q in range(n // 2)],
            chunksize=1,
        )
        sets = measure(BARS)
        real = summary(sets)
        fake, larger = flips.get(), blocks.get()
    rows = []
    for kind, group, q, cols in parts(sets):
        for col in cols:
            many = np.array([w[kind, group, col, 0] for w in fake])
            r = {
                "part": kind,
                "group": group,
                "measure": col,
                "statistic": "median" if col in MEDIAN else "average",
                "cases": int(q[col].notna().sum()),
                "days": q.day[q[col].notna()].nunique(),
                "real": real[kind, group, col, 0],
                "se": error(q, col) if col not in MEDIAN else np.nan,
                "coin_flip": many.mean(),
                "coin_flip_low": np.percentile(many, 2.5),
                "coin_flip_high": np.percentile(many, 97.5),
                "coin_flip_sd": many.std(ddof=1),
            }
            r |= {f"real_{y}": real[kind, group, col, y] for y in YEARS} | {
                f"coin_flip_{y}": np.nanmean([w[kind, group, col, y] for w in fake])
                for y in YEARS
            }
            rows.append(r)
    groups = pd.DataFrame(rows)
    groups["low95"], groups["high95"] = (
        groups.real - 1.96 * groups.se,
        groups.real + 1.96 * groups.se,
    )

    half, more = n // 2, []
    for kind, group, q, cols in parts(sets):
        if kind in (
            "next 60 min",
            "next 240 min",
            "moves ended by 1 ATR",
        ) and group in ("all", *V.STATES):
            for col in cols:
                if col in (
                    "directional",
                    "one_directional",
                    "two_way",
                    "turns",
                    "net_u",
                    "range_u",
                    "go1",
                    "go2",
                    "further_atr",
                    "pullback_share",
                ):
                    r = {
                        "part": kind,
                        "group": group,
                        "measure": col,
                        "real": real[kind, group, col, 0],
                        "se": error(q, col),
                        "flip_1_min": np.mean([w[kind, group, col, 0] for w in fake]),
                    }
                    for z, b in enumerate((5, 15)):
                        many = np.array(
                            [
                                w[kind, group, col, 0]
                                for w in larger[z * half : (z + 1) * half]
                            ]
                        )
                        r |= {
                            f"flip_{b}_min": many.mean(),
                            f"t_{b}_min": (r["real"] - many.mean())
                            / sqrt(r["se"] ** 2 + many.var(ddof=1) / half),
                        }
                        r |= {
                            f"diff_{b}_min_{y}": real[kind, group, col, y]
                            - np.nanmean(
                                [
                                    w[kind, group, col, y]
                                    for w in larger[z * half : (z + 1) * half]
                                ]
                            )
                            for y in YEARS
                        }
                    more.append(r)
    checks = pd.DataFrame(more)

    tests: list[dict[str, Any]] = []
    w60, one = sets["windows"][sets["windows"].minutes == 60], sets["moves_1"]

    def against(
        code: str, name: str, t: pd.DataFrame, col: str, one_: Any, zero: Any
    ) -> None:
        use = (one_ | zero).to_numpy()
        q, g = t[use], one_.to_numpy()[use]
        ctrl = [q.hour.to_numpy(), q.year.to_numpy()]
        b, se = Q.compare(q[col].to_numpy(float), g, q.day.to_numpy(), ctrl)
        r = {
            "set": code,
            "test": name,
            "n_group": int(g.sum()),
            "n_against": int((~g).sum()),
            "days": q.day.nunique(),
            "group": q[col][g].mean(),
            "against": q[col][~g].mean(),
            "difference": b,
            "se": se,
        }
        for y in YEARS:
            v = (q.year == y).to_numpy()
            r[str(y)] = Q.compare(
                q[col].to_numpy(float)[v], g[v], q.day.to_numpy()[v], [ctrl[0][v]]
            )[0]
        tests.append(r)

    def flipped(code: str, name: str, kind: str, group: str, col: str) -> None:
        g = groups[
            (groups.part == kind) & (groups.group == group) & (groups.measure == col)
        ].iloc[0]
        r = {
            "set": code,
            "test": name,
            "n_group": g.cases,
            "n_against": n,
            "days": g.days,
            "group": g.real,
            "against": g.coin_flip,
            "difference": g.real - g.coin_flip,
            "se": sqrt(g.se**2 + g.coin_flip_sd**2 / n),
        }
        tests.append(r | {str(y): g[f"real_{y}"] - g[f"coin_flip_{y}"] for y in YEARS})

    for z in (0, 2, 3):
        against(
            "A",
            f"next hour's directionality: {V.STATES[z]} v normal",
            w60,
            "directional",
            w60.state == z,
            w60.state == 1,
        )
        against(
            "C",
            f"1 ATR move goes on 1 ATR: {V.STATES[z]} v normal",
            one,
            "go1",
            one.state == z,
            one.state == 1,
        )
    for name in V.STATES:
        flipped(
            "B",
            f"next hour's directionality: {name} v coin-flip",
            "next 60 min",
            name,
            "directional",
        )
        flipped(
            "D",
            f"1 ATR move goes on 1 ATR: {name} v coin-flip",
            "moves ended by 1 ATR",
            name,
            "go1",
        )
    against(
        "E",
        "next hour's directionality: 3+ busy v none",
        w60,
        "directional",
        w60.run >= 3,
        w60.run == 0,
    )
    against(
        "E",
        "1 ATR move goes on 1 ATR: 3+ busy v none",
        one,
        "go1",
        one.run >= 3,
        one.run == 0,
    )
    x = pd.DataFrame(tests).sort_values(["set"], kind="stable").reset_index(drop=True)
    x["t"] = x.difference / x.se
    x["low95"], x["high95"] = x.difference - 1.96 * x.se, x.difference + 1.96 * x.se
    x["p"] = [erfc(abs(v) / sqrt(2)) for v in x.t]
    x["same_sign_years"] = (
        np.sign(x[[str(y) for y in YEARS]]).eq(np.sign(x.difference), axis=0)
    ).sum(axis=1)
    o = x.p.argsort().to_numpy()
    good = (
        (x.p.to_numpy()[o] <= 0.05 / (len(x) - np.arange(len(x))))
        .cumprod()
        .astype(bool)
    )
    passed = np.zeros(len(x), bool)
    passed[o] = good
    x["verdict"] = np.where(
        passed & (x.same_sign_years >= 6),
        "supported",
        np.where((x.t.abs() >= 2) & (x.same_sign_years >= 5), "weak", "insufficient"),
    )
    OUT.mkdir(exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    x.to_csv(OUT / "tests.csv", index=False, float_format="%.5f")
    groups.to_csv(OUT / "groups.csv", index=False, float_format="%.5f")
    checks.to_csv(OUT / "checks.csv", index=False, float_format="%.5f")
    for name, t in sets.items():
        t.to_csv(RAW / f"{name}.csv", index=False, float_format="%.5f")
    pd.set_option("display.width", 300, "display.max_colwidth", 70)
    print(
        x[
            [
                "set",
                "test",
                "n_group",
                "n_against",
                "group",
                "against",
                "difference",
                "low95",
                "high95",
                "t",
                "p",
                "same_sign_years",
                "verdict",
                *map(str, YEARS),
            ]
        ]
        .round(4)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
