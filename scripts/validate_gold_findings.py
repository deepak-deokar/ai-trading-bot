# ruff: noqa: E501
"""Do five findings from 2014-2020 hold in 2021, 2022 and 2023? Rules: docs/gold-validation.md.

Usage: PYTHONPATH=src .venv/bin/python scripts/validate_gold_findings.py [coin-flip series]
Refuses 2024 and later. Writes docs/gold-validation/*.csv, events to ~/TradingData/gold-validation/.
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
import study_gold_volatility as S
import verify_gold_volatility as W
from study_xauusd_box_theory import load

from trading_bot.backtesting import behaviour as H
from trading_bot.backtesting import conditions as Q

OUT, RAW = Path("docs/gold-validation"), Path.home() / "TradingData/gold-validation"
LAST = 202312  # 2024 is kept for later, 2025-2026 are never opened
NEW: dict[str, Any] = {}
PERIODS: dict[str, tuple[int, ...]] = {
    "2014-2020": tuple(range(2014, 2021)),
    "2021": (2021,),
    "2022": (2022,),
    "2023": (2023,),
    "2021-2023": (2021, 2022, 2023),
}


def usable_days(bars: dict[str, Any]) -> set[int]:
    """Days with 95% of their minutes after 20 weekdays of which 15 were as complete."""
    wall = H.ny_wall_minutes(bars["minute_utc"])
    day, count = np.unique((wall - H.DAY_START) // 1440, return_counts=True)
    week = pd.Series(count, index=day)[((day + 1) + 3) % 7 < 5]
    full = (week >= 0.95 * 1380).astype(float)
    before = full.rolling(20).sum().shift(1)
    return set(week.index[(full == 1) & (before >= 15)].tolist())


def redraw(day: Any, runs: int = 2000) -> tuple[Any, Any]:
    """How often each day is drawn in each of ``runs`` samples of whole days."""
    ids, of = np.unique(day, return_inverse=True)
    rng = np.random.default_rng(17)
    return np.array(
        [
            np.bincount(rng.integers(0, len(ids), len(ids)), minlength=len(ids))
            for _ in range(runs)
        ]
    ), of


def middle(x: Any, w: Any) -> Any:
    """Median of x under each row of weights."""
    o = np.argsort(x)
    c = np.cumsum(w[:, o], axis=1)
    return x[o][(c >= c[:, -1:] / 2).argmax(axis=1)]


def mean_se(x: Any, day: Any) -> tuple[float, float]:
    x = np.asarray(x, float)
    d = np.unique(day, return_inverse=True)[1]
    return float(x.mean()), float(
        np.sqrt((np.bincount(d, x - x.mean()) ** 2).sum()) / len(x)
    )


def gap_se(x: Any, g: Any, day: Any) -> tuple[float, float]:
    """Average of group one minus group zero, days as units."""
    return Q.compare(np.asarray(x, float), np.asarray(g, float), np.asarray(day), [])


def hours(f: Q.Frame) -> pd.DataFrame:
    c = f.c
    h = (
        pd.DataFrame({"day": c.day, "hr": f.slot // 4, "h": c.h, "l": c.low, "n": 1})
        .groupby(["day", "hr"])
        .agg({"h": "max", "l": "min", "n": "sum"})
        .reset_index()
    )
    h = h[h.n == 4].reset_index(drop=True)
    h["r"] = h.h - h.l
    h["ratio"] = h.r / h.groupby("hr").r.transform(
        lambda z: z.rolling(20).mean().shift(1)
    )
    h["key"] = h.day * 24 + h.hr
    nxt = h.set_index("key").ratio.reindex(h.key + 1).to_numpy()
    h["next_busy"] = np.where(np.isfinite(nxt), (nxt >= 1.5).astype(float), np.nan)
    h["next_ratio"] = nxt
    return h


def candles(f: Q.Frame) -> pd.DataFrame:
    c, n = f.c, f.n
    size = pd.Series(c.h - c.low)
    ratio = (
        size / size.groupby(f.slot).transform(lambda z: z.rolling(20).mean().shift(1))
    ).to_numpy()
    linked = np.r_[False, (c.day[1:] == c.day[:-1]) & (np.diff(c.wall) == 15)]
    run = np.zeros(n, int)
    for k in range(1, n):
        run[k] = (run[k - 1] if linked[k] else 0) + 1 if ratio[k] >= 1.5 else 0
    k = np.flatnonzero(linked[1:] & np.isfinite(ratio[:-1]) & np.isfinite(ratio[1:]))
    return pd.DataFrame(
        {
            "day": c.day[k],
            "run": run[k],
            "next_busy": (ratio[k + 1] >= 1.5).astype(float),
        }
    )


def coin(seed: int) -> pd.DataFrame:
    warnings.simplefilter("ignore")
    t = W.moves(Q.Frame(H.market(W.V.coin_flip(NEW, np.random.default_rng(seed)))))
    return t.loc[t.state == 3, ["day", "year", "further"]]


def main() -> None:
    warnings.simplefilter("ignore")
    series = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    bars = load(201401, LAST)
    NEW.update(load(202010, LAST))
    good = usable_days(bars)
    with mp.get_context("fork").Pool(7) as pool:
        flips = pool.map_async(coin, range(7000, 7000 + series), chunksize=1)
        f = Q.Frame(H.market(bars))
        h, r = hours(f), candles(f)
        w = S.measure(bars)["windows"]
        w = w[w.minutes == 60].reset_index(drop=True)
        t = Q.strong_moves(f, 4, 1.0)
        t["vol3"], t["close3"] = (
            Q.third(t.volatility.to_numpy()),
            Q.third(t.closed_at.to_numpy()),
        )
        m = W.moves(f)
        m = m[m.state == 3].reset_index(drop=True)
        fake = flips.get()
    old = pd.read_csv("docs/gold-volatility/verification.csv")
    old = old[old.part == "sustained high"].set_index("measure").coin_flip
    for x in (h, r):
        x["year"] = (x.day.to_numpy() + 1).astype("datetime64[D]").astype(
            "datetime64[Y]"
        ).astype(int) + 1970
    rows, detail = [], []

    def put(
        code: str,
        name: str,
        period: str,
        days_used: str,
        value: float,
        se: float,
        n: str,
        days: int,
        zero: float = 0.0,
        low: float | None = None,
        high: float | None = None,
    ) -> None:
        low, high = (
            value - 1.96 * se if low is None else low,
            value + 1.96 * se if high is None else high,
        )
        rows.append(
            {
                "finding": code,
                "measure": name,
                "period": period,
                "days_used": days_used,
                "value": value,
                "low95": low,
                "high95": high,
                "no_effect": zero,
                "z": (value - zero) / se,
                "p": erfc(abs(value - zero) / se / sqrt(2)),
                "cases": n,
                "days": days,
            }
        )

    def note(code: str, name: str, period: str, days_used: str, **k: Any) -> None:
        detail.append(
            {"finding": code, "measure": name, "period": period, "days_used": days_used}
            | k
        )

    for period, years in PERIODS.items():
        for used in ("published",) if period == "2014-2020" else ("complete", "all"):

            def cut(
                x: pd.DataFrame, years: tuple[int, ...] = years, used: str = used
            ) -> pd.DataFrame:
                keep = x.year.isin(years)
                return x[keep & x.day.isin(good)] if used == "complete" else x[keep]

            # V1
            q = cut(h)
            busy3 = q.hr.isin([15, 16, 17]).to_numpy()
            size = q.r.to_numpy()
            per = q.groupby("hr").r.median()
            top = sorted(int((17 + z) % 24) for z in per.nlargest(3).index)
            draws, of = redraw(q.day.to_numpy(), 500)
            full = draws[:, of]
            many = middle(size[busy3], full[:, busy3]) / middle(
                size[~busy3], full[:, ~busy3]
            )
            v = float(np.median(size[busy3]) / np.median(size[~busy3]))
            put(
                "V1",
                "range of 08-11 over other hours",
                period,
                used,
                v,
                float(many.std()),
                f"{busy3.sum()} / {(~busy3).sum()}",
                q.day.nunique(),
                1.0,
                *np.percentile(many, [2.5, 97.5]),
            )
            note(
                "V1",
                "three widest hours",
                period,
                used,
                text=str(top),
                **{
                    f"usual_{(17 + z) % 24:02d}": per.get(z, np.nan)
                    for z in range(1, 24)
                },
            )
            # V2
            q = cut(h)
            q = q[q.next_busy.notna() & q.ratio.notna()]
            g = (q.ratio >= 1.5).to_numpy()
            d, se = gap_se(q.next_busy, g, q.day)
            put(
                "V2",
                "next hour busy: after busy minus after other",
                period,
                used,
                d,
                se,
                f"{g.sum()} / {(~g).sum()}",
                q.day.nunique(),
            )
            for word, z in (("busy", g), ("other", ~g)):
                a, s = mean_se(q.next_busy[z], q.day[z])
                note(
                    "V2",
                    f"next hour busy after a {word} hour",
                    period,
                    used,
                    value=a,
                    low95=a - 1.96 * s,
                    high95=a + 1.96 * s,
                    cases=int(z.sum()),
                    size=float(q.next_ratio[z].median()),
                )
            q = cut(r)
            for k in range(6):
                z = q[q.run == k]
                a, s = mean_se(z.next_busy, z.day)
                note(
                    "V2",
                    f"next candle busy after {k} in a row",
                    period,
                    used,
                    value=a,
                    low95=a - 1.96 * s,
                    high95=a + 1.96 * s,
                    cases=len(z),
                )
            z = q[q.run.isin([0, 3])]
            put(
                "V2b",
                "next candle busy: after 3 minus after 0 in a row",
                period,
                used,
                *gap_se(z.next_busy, z.run == 3, z.day),
                f"{(z.run == 3).sum()} / {(z.run == 0).sum()}",
                z.day.nunique(),
            )
            # V3
            q = cut(w)
            draws, of = redraw(q.day.to_numpy())
            for state, word in ((2, "high"), (3, "sustained high")):
                both = {}
                for col, label in (
                    ("net_u", "net move"),
                    ("smaller_u", "smaller side"),
                    ("range_u", "range"),
                ):
                    x = q[col].to_numpy()
                    avg = {}
                    for z in (state, 1):
                        i = (q.state == z).to_numpy()
                        top_, num = (
                            np.bincount(of[i], x[i], draws.shape[1]),
                            np.bincount(of[i], minlength=draws.shape[1]),
                        )
                        avg[z] = (x[i].mean(), draws @ top_ / (draws @ num))
                    value, many = avg[state][0] / avg[1][0], avg[state][1] / avg[1][1]
                    both[col] = (value, many)
                    n = f"{(q.state == state).sum()} / {(q.state == 1).sum()}"
                    put(
                        "V3",
                        f"{word} against normal: {label}",
                        period,
                        used,
                        value,
                        float(many.std()),
                        n,
                        q.day.nunique(),
                        1.0,
                        *np.percentile(many, [2.5, 97.5]),
                    )
                value, many = (
                    both["net_u"][0] / both["smaller_u"][0],
                    both["net_u"][1] / both["smaller_u"][1],
                )
                put(
                    "V3b",
                    f"{word}: net ratio over smaller-side ratio",
                    period,
                    used,
                    value,
                    float(many.std()),
                    n,
                    q.day.nunique(),
                    1.0,
                    *np.percentile(many, [2.5, 97.5]),
                )
            for z, word in ((1, "normal"), (2, "high"), (3, "sustained high")):
                e = q[q.state == z]
                note(
                    "V3",
                    f"next hour after {word}",
                    period,
                    used,
                    cases=len(e),
                    net_u=e.net_u.mean(),
                    smaller_u=e.smaller_u.mean(),
                    range_u=e.range_u.mean(),
                    net_usd=e.net_usd.median(),
                    range_usd=e.range_usd.median(),
                    one_directional=e.one_directional.mean(),
                )
            # V4
            q = cut(t)
            for mins in (60, 15, 30):
                col = f"{mins}_state"
                e = q[q[col].notna() & (q.vol3 >= 0) & q.close3.isin([0, 2])]
                g = (e.close3 == 2).to_numpy()
                d, se = Q.compare(
                    e[col].to_numpy(float),
                    g,
                    e.day.to_numpy(),
                    [
                        e[c].to_numpy()
                        for c in ("hour", "year", "vol3")
                        if e[c].nunique() > 1
                    ],
                )
                put(
                    "V4" if mins == 60 else "V4 (reading)",
                    f"{mins} min, near end minus far from end",
                    period,
                    used,
                    d,
                    se,
                    f"{g.sum()} / {(~g).sum()}",
                    e.day.nunique(),
                )
                for z, word in ((2, "near end"), (0, "far from end")):
                    i = e[e.close3 == z]
                    a, s = mean_se(i[f"{mins}_move"] / i.atr, i.day)
                    note(
                        "V4",
                        f"{word}, {mins} min",
                        period,
                        used,
                        cases=len(i),
                        continues=(i[col] > 0).mean(),
                        reverses=(i[col] < 0).mean(),
                        middle_usd=i[f"{mins}_move"].median(),
                        average_usd=i[f"{mins}_move"].mean(),
                        average_atr=a,
                        low95=a - 1.96 * s,
                        high95=a + 1.96 * s,
                    )
            # V5
            q = cut(m)
            for code, name, x, base in (
                (
                    "V5",
                    "further distance, ATR, real minus coin-flip",
                    q.further,
                    "average further, ATR",
                ),
                (
                    "V5 (reading)",
                    "goes on 1 ATR, real minus coin-flip",
                    (q.further >= 1).astype(float),
                    "reaches 1.0 ATR further",
                ),
            ):
                a, s = mean_se(x, q.day)
                if period == "2014-2020":
                    chance, extra = float(old[base]), 0.0
                else:
                    each = np.array(
                        [
                            (
                                z.further
                                if code == "V5"
                                else (z.further >= 1).astype(float)
                            ).mean()
                            for z in (cut(y) for y in fake)
                        ]
                    )
                    chance, extra = (
                        float(each.mean()),
                        float(each.std(ddof=1) / sqrt(series)),
                    )
                put(
                    code,
                    name,
                    period,
                    used,
                    a - chance,
                    sqrt(s**2 + extra**2),
                    str(len(q)),
                    q.day.nunique(),
                )
                note("V5", name, period, used, cases=len(q), real=a, coin_flip=chance)

    x = pd.DataFrame(rows)
    main_rows = {
        "V1": "range of 08-11 over other hours",
        "V2": "next hour busy: after busy minus after other",
        "V3": "",
        "V4": "60 min, near end minus far from end",
        "V5": "further distance, ATR, real minus coin-flip",
    }
    both = x[(x.period == "2021-2023") & (x.days_used == "complete")]
    p = {}
    for code in main_rows:
        e = both[both.finding == code]
        if code == "V3":  # all four must hold, so the weakest counts
            e = e[~e.measure.str.endswith("range")]
        p[code] = float(e.p.max())
    order, passed, open_ = sorted(p, key=lambda c: p[c]), {}, True
    for i, code in enumerate(order):
        open_ = open_ and p[code] <= 0.05 / (5 - i)
        passed[code] = open_
    sign = {"V1": 1, "V2": 1, "V3": 1, "V4": -1, "V5": -1}
    verdict = []
    for code in main_rows:
        e = x[(x.finding == code) & (x.days_used == "complete")]
        if code == "V3":
            e = e[~e.measure.str.endswith("range")]
        e = e.assign(right=np.sign(e.value - e.no_effect) == sign[code])
        years = {
            y: bool(e[e.period == y].right.all()) for y in ("2021", "2022", "2023")
        }
        pooled = bool(e[e.period == "2021-2023"].right.all())
        holds = passed[code] and pooled and all(years.values())
        if code == "V1":
            tops = [
                q["text"]
                for q in detail
                if q["measure"] == "three widest hours" and q["days_used"] == "complete"
            ]
            holds = holds and all(q == "[8, 9, 10]" for q in tops)
        verdict.append(
            {
                "finding": code,
                "p_together": p[code],
                "passes_correction": passed[code],
                "right_sign_2021": years["2021"],
                "right_sign_2022": years["2022"],
                "right_sign_2023": years["2023"],
                "verdict": "holds"
                if holds
                else "right direction, not proven"
                if pooled and sum(years.values()) >= 2
                else "does not hold",
            }
        )
    OUT.mkdir(exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    x.to_csv(OUT / "results.csv", index=False, float_format="%.5f")
    pd.DataFrame(detail).to_csv(OUT / "details.csv", index=False, float_format="%.5f")
    pd.DataFrame(verdict).to_csv(OUT / "verdicts.csv", index=False, float_format="%.6f")
    for name, e in (("hours", h), ("strong_moves", t), ("sustained_high_moves", m)):
        e[e.year >= 2021].assign(usable=lambda q: q.day.isin(good)).to_csv(
            RAW / f"{name}.csv", index=False, float_format="%.5f"
        )
    pd.set_option(
        "display.width", 250, "display.max_rows", 500, "display.max_colwidth", 60
    )
    print(
        {
            y: sum(
                1
                for d in good
                if (
                    np.datetime64(int(d) + 1, "D").astype("datetime64[Y]").astype(int)
                    + 1970
                )
                == y
            )
            for y in (2021, 2022, 2023)
        },
        "usable days",
    )
    print(
        x.sort_values(["finding", "measure"], kind="stable")[
            [
                "finding",
                "measure",
                "period",
                "days_used",
                "value",
                "low95",
                "high95",
                "cases",
                "days",
                "p",
            ]
        ]
        .round(4)
        .to_string(index=False)
    )
    print(pd.DataFrame(verdict).to_string(index=False))


if __name__ == "__main__":
    main()
