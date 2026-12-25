# ruff: noqa: E501
"""Checks on the volatility findings. Plan: docs/gold-volatility.md, "Verification".

Usage: PYTHONPATH=src .venv/bin/python scripts/verify_gold_volatility.py [series]
"""

from __future__ import annotations

import os

os.environ.setdefault("OMP_NUM_THREADS", "1")

import multiprocessing as mp
import sys
import warnings
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from study_xauusd_box_theory import load

from trading_bot.backtesting import behaviour as H
from trading_bot.backtesting import conditions as Q
from trading_bot.backtesting import volatility as V

OUT = Path("docs/gold-volatility")
YEARS = range(2014, 2021)
FAR, TIMES = (0.25, 0.5, 0.75, 1.0, 1.5, 2.0), (15, 30, 60, 120)
BARS: dict[str, Any] = {}


def moves(f: Q.Frame) -> pd.DataFrame:
    """Confirmed 1 ATR moves and what followed, all measured from the confirmation."""
    mk, c = f.mk, f.c
    state, _ = V.states(f)
    last = np.searchsorted(c.wall + 15, mk.wall + 1, side="right") - 1
    atr = np.where(last >= 0, f.atr[np.clip(last, 0, None)], np.nan)
    t = V.swings(mk, atr, 1.0)
    x, k, i = mk.mid["close"], last[t.confirmed], t.confirmed.to_numpy()
    t["state"], t["day"], t["year"], t["hour"] = (
        state[k],
        c.day[k],
        f.year[k],
        f.after[k] // 60,
    )
    t["further"] = (x[t.top] - x[i]) * t.d / t.back
    t["to_top"] = (mk.wall[t.top] - mk.wall[i]).astype(float)
    t["lived"] = (mk.wall[t.end] - mk.wall[i]).astype(float)
    day_end = c.day[k] * 1440 + H.DAY_START + 1440
    for m in TIMES:
        j = np.searchsorted(mk.wall, mk.wall[i] + m, side="right") - 1
        ok = mk.wall[i] + m < day_end
        t[f"after{m}"] = np.where(ok, (x[j] - x[i]) * t.d / t.back, np.nan)
    t = t[np.isfinite(f.normal_day[k]) & (state[k] >= 0)].reset_index(drop=True)
    stop = np.searchsorted(mk.wall, t.day.to_numpy() * 1440 + H.DAY_START + 1440)
    race = np.zeros(len(t))
    for n, (a, b, d, r) in enumerate(zip(t.confirmed, stop, t.d, t.back, strict=True)):
        path = (x[a:b] - x[a]) * d
        up, down = path >= r, path <= -r
        first_up = int(up.argmax()) if up.any() else 10**9
        first_down = int(down.argmax()) if down.any() else 10**9
        race[n] = np.sign(first_down - first_up)
    t["race"] = race
    return t


def survival(t: pd.DataFrame) -> tuple[dict[int, float], float]:
    """Kaplan-Meier: a move cut by the day's end is only known to have lived that long."""
    time, dead = t.lived.to_numpy(), t.ended.to_numpy(bool)
    grid = np.unique(time[dead])
    risk = np.array([(time >= v).sum() for v in grid])
    died = np.array([((time == v) & dead).sum() for v in grid])
    s = np.cumprod(1 - died / risk)
    at = {m: float(s[grid <= m][-1]) if (grid <= m).any() else 1.0 for m in V.ALIVE}
    return at, float(grid[(s <= 0.5).argmax()]) if (s <= 0.5).any() else np.nan


def describe(t: pd.DataFrame) -> dict[str, float]:
    alive, middle = survival(t)
    out = {f"alive {m} min": v for m, v in alive.items()} | {
        "middle lifetime, min": middle
    }
    out |= {
        "middle time to furthest point, min": float(t.to_top.median()),
        "average further, ATR": float(t.further.mean()),
        "middle further, ATR": float(t.further.median()),
    }
    out |= {f"reaches {q} ATR further": float((t.further >= q).mean()) for q in FAR}
    out |= {f"change after {m} min, ATR": float(t[f"after{m}"].mean()) for m in TIMES}
    out |= {
        "race: further first": float((t.race > 0).mean()),
        "race: back first": float((t.race < 0).mean()),
        "cut by the day's end": float(1 - t.ended.mean()),
    }
    return out


def likeness(f: Q.Frame, t: pd.DataFrame) -> dict[str, float]:
    c = f.c
    size = pd.Series(np.log(np.maximum(c.h - c.low, 0.01)))
    clock = size - size.groupby(f.slot).transform("mean")
    out = {
        f"15-min range follows itself, {n} apart": float(clock.corr(clock.shift(k)))
        for k, n in ((1, "15 min"), (4, "1 hour"), (92, "1 day"))
    }
    state, _ = V.states(f)
    grid = np.flatnonzero((f.after % 60 == 0) & (state >= 0))
    ratio = pd.Series(state[grid] >= 2, index=f.c.wall[grid])
    nxt = ratio.reindex(ratio.index + 60)
    known = nxt.notna().to_numpy()
    busy = ratio.to_numpy()
    out |= {
        "busy hour after a busy hour": float(nxt[known & busy].astype(float).mean()),
        "busy hour after another hour": float(nxt[known & ~busy].astype(float).mean()),
    }
    out |= {
        f"share of time {n}": float((state[grid] == z).mean())
        for z, n in enumerate(V.STATES)
    }
    out |= {
        "ATR, middle $": float(np.nanmedian(f.atr)),
        "1 ATR moves a day": len(t) / t.day.nunique(),
        "biggest 1% of hourly changes, $": float(
            np.nanpercentile(np.abs(f.change(4)), 99)
        ),
    }
    hour = pd.Series(f.ahead[60].high - f.ahead[60].low).groupby(f.after // 60).median()
    out |= {
        f"range at {(17 + h) % 24:02d}:00, $": float(hour[h])
        for h in (3, 10, 15, 16, 20)
    }
    return out


def world(seed: int | None) -> dict[str, Any]:
    warnings.simplefilter("ignore")
    bars = BARS if seed is None else V.coin_flip(BARS, np.random.default_rng(seed))
    f = Q.Frame(H.market(bars))
    t = moves(f)
    out: dict[str, Any] = {
        "like": likeness(f, t),
        "state": {z: describe(t[t.state == z]) for z in range(4)},
    }
    t["go"] = (t.further >= 1).astype(float)
    high = t[t.state == 3]
    out["year"] = high.groupby("year").go.mean().to_dict()
    out["cells"] = t.groupby(["state", "hour"]).go.agg(["sum", "count"])
    if seed is None:
        out["moves"], out["frame"] = t, f
    return out


def no_future(f: Q.Frame, t: pd.DataFrame, bars: dict[str, Any], n: int = 300) -> int:
    """Cut the data right after a confirmation: is the last confirmed move the same?"""
    state, _ = V.states(f)
    wrong, rows = 0, t.iloc[np.random.default_rng(2).choice(len(t), n, replace=False)]
    for r in rows.itertuples():
        i = int(r.confirmed)
        first = int(
            np.searchsorted(bars["minute_utc"], bars["minute_utc"][i] - 45 * 86400)
        )
        part = {k: v[first : i + 1] for k, v in bars.items()}
        g = Q.Frame(H.market(part))
        known = np.searchsorted(g.c.wall + 15, g.mk.wall + 1, side="right") - 1
        atr = np.where(known >= 0, g.atr[np.clip(known, 0, None)], np.nan)
        s = V.swings(g.mk, atr, 1.0).iloc[-1]
        same = (
            int(s.confirmed) + first == i
            and int(s.begin) + first == r.begin
            and s.d == r.d
            and abs(s.back - r.back) < 1e-9
        )
        now, _ = V.states(g)
        wrong += not (same and now[known[-1]] == r.state)
    return wrong


def main() -> None:
    warnings.simplefilter("ignore")
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    BARS.update(load(201401, 202012))
    with mp.get_context("fork").Pool(7) as pool:
        fakes = pool.map_async(world, range(5000, 5000 + n), chunksize=1)
        real = world(None)
        wrong = no_future(real["frame"], real["moves"], BARS)
        fake = fakes.get()
    rows = []

    def add(part: str, name: str, value: float, many: Any) -> None:
        many = np.array(many, float)
        rows.append(
            {
                "part": part,
                "measure": name,
                "real": value,
                "coin_flip": many.mean(),
                "low95": np.percentile(many, 2.5),
                "high95": np.percentile(many, 97.5),
                "share_of_series_at_or_below_real": (many <= value).mean(),
                "sd": many.std(ddof=1),
            }
        )

    for name, v in real["like"].items():
        add("likeness", name, v, [w["like"][name] for w in fake])
    for z, state in enumerate(V.STATES):
        for name, v in real["state"][z].items():
            add(state, name, v, [w["state"][z][name] for w in fake])
    for y in YEARS:
        add(
            "sustained high, by year",
            f"reaches 1.0 ATR further, {y}",
            real["year"][y],
            [w["year"][y] for w in fake],
        )
    x = pd.DataFrame(rows)
    x.to_csv(OUT / "verification.csv", index=False, float_format="%.5f")
    pd.set_option("display.width", 220, "display.max_rows", 400)
    print(
        "moves whose known part changed when later data was removed:", wrong, "of 300"
    )
    print(x.drop(columns="sd").round(3).to_string(index=False))

    t = real["moves"]
    high, flip = (
        t[t.state == 3],
        x[(x.part == "sustained high") & (x.measure == "reaches 1.0 ATR further")].iloc[
            0
        ],
    )
    print(
        "\nerror of the coin-flip average: 20 series",
        round(flip.sd / 20**0.5, 4),
        "200 series",
        round(flip.sd / n**0.5, 4),
    )
    batch = np.array([w["state"][3]["reaches 1.0 ATR further"] for w in fake])
    print(
        "averages of separate groups of 20 series:",
        batch[: n // 20 * 20].reshape(-1, 20).mean(1).round(3).tolist(),
    )
    for unit, code in (
        ("day", high.day),
        ("week", (high.day + 3) // 7),
        (
            "month",
            (high.day + 1)
            .to_numpy()
            .astype("datetime64[D]")
            .astype("datetime64[M]")
            .astype(int),
        ),
    ):
        for col, base in (
            ("go", flip.coin_flip),
            (
                "further",
                x[
                    (x.part == "sustained high") & (x.measure == "average further, ATR")
                ].coin_flip.iloc[0],
            ),
            *((f"after{m}", 0.0) for m in TIMES),
            ("race", 0.0),
        ):
            q = high[high[col].notna()]
            g = np.unique(np.asarray(code)[high[col].notna()], return_inverse=True)[1]
            se = np.sqrt((np.bincount(g, q[col] - q[col].mean()) ** 2).sum()) / len(q)
            print(
                f"{unit:6s}{col:9s} n={len(q)} groups={g.max() + 1} real {q[col].mean():+.3f} minus {base:+.3f} = {q[col].mean() - base:+.3f} (+-{1.96 * se:.3f}) t={(q[col].mean() - base) / se:+.2f}"
            )
    for y in YEARS:
        keep, c = (
            high[high.year != y],
            [np.mean([v for k, v in w["year"].items() if k != y]) for w in fake],
        )
        print(
            f"without {y}: {keep.go.mean():.3f} (coin-flip about {np.mean(c):.3f}) n={len(keep)}; {y} alone n={(high.year == y).sum()} days={high[high.year == y].day.nunique()}"
        )
    cell, many = real["cells"], [w["cells"] for w in fake]
    weight = cell.loc[3]["count"] / cell.loc[3]["count"].sum()

    def matched(v: pd.DataFrame, z: int) -> float:
        rate = (v.loc[z]["sum"] / v.loc[z]["count"]).reindex(weight.index)
        w = weight[rate.notna()]
        return float((rate.dropna() * w).sum() / w.sum())

    for z, state in enumerate(V.STATES):
        print(
            f"{state:15s} at the clock hours of sustained high: real {matched(cell, z):.3f} coin-flip {np.mean([matched(v, z) for v in many]):.3f}"
        )
    print(
        "sustained high by clock hour:",
        {
            f"{(17 + h) % 24:02d}": f"{r['sum'] / r['count']:.2f} (n{int(r['count'])})"
            for h, r in cell.loc[3].iterrows()
        },
    )


if __name__ == "__main__":
    main()
