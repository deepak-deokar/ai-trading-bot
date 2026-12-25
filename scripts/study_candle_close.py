# ruff: noqa: E501
"""Closer look at strong moves whose last candle closes at its end, and at the chance
comparison for breakouts. Exploratory; definitions: docs/gold-conditions.md, last part.

Usage: PYTHONPATH=src .venv/bin/python scripts/study_candle_close.py
"""

from __future__ import annotations

from math import erfc, sqrt
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from study_xauusd_box_theory import load

from trading_bot.backtesting import behaviour as H
from trading_bot.backtesting import conditions as Q

OUT = Path("docs/gold-conditions")
YEARS = range(2014, 2021)
STEPS = (2, 5, 15, 30, 60, 120, 240)
WORDS = ("far from end", "middle", "near end")
CONTROLS = ["hour", "year", "vol3"]


def p_of(t: float) -> float:
    return erfc(abs(t) / sqrt(2))


def paths(f: Q.Frame, k: Any, d: Any) -> dict[int, Any]:
    """Signed move in $ after each number of minutes (nan if the day ends first)."""
    mk, c = f.mk, f.c
    close_at, out = c.wall[k] + 15, {}
    day_end = c.day[k] * 1440 + H.DAY_START + 1440
    for m in STEPS:
        i = np.searchsorted(mk.wall, close_at + m) - 1
        ok = (close_at + m <= day_end) & (mk.wall[i] >= close_at + m - 10)
        if m in Q.HORIZONS:
            ok &= f.ahead[m].close.notna().to_numpy()[k]
        out[m] = np.where(ok, (mk.mid["close"][i] - c.c[k]) * d, np.nan)
    return out


def usual_5(f: Q.Frame) -> Any:
    """Average range of the same 5 minutes on the 20 days before."""
    mk, i = f.mk, f.c.i1
    n = len(mk.wall)
    ok = i + 5 < n
    j = np.where(ok, i, 0)
    hi = np.max([mk.mid["high"][j + q] for q in range(5)], axis=0)
    lo = np.min([mk.mid["low"][j + q] for q in range(5)], axis=0)
    ok &= mk.wall[j + 4] - (f.c.wall + 15) <= 9
    return Q.prior_mean(np.where(ok, hi - lo, np.nan), f.slot)


class Days:
    """Draws whole days again, to give ranges for medians and averages."""

    def __init__(self, day: Any, runs: int = 1000) -> None:
        ids, self.of = np.unique(day, return_inverse=True)
        rng = np.random.default_rng(7)
        self.w = np.array(
            [
                np.bincount(rng.integers(0, len(ids), len(ids)), minlength=len(ids))
                for _ in range(runs)
            ]
        )

    def ranges(self, x: Any) -> tuple[float, float, float, float]:
        o = np.argsort(x)
        w = self.w[:, self.of[o]]
        cum = np.cumsum(w, axis=1)
        med = x[o][(cum >= cum[:, -1:] / 2).argmax(1)]
        mean = (w * x[o]).sum(1) / cum[:, -1]
        return (*np.percentile(med, [2.5, 97.5]), *np.percentile(mean, [2.5, 97.5]))


def contrast(
    t: pd.DataFrame, col: str, one: Any, zero: Any, controls: list[str] = CONTROLS
) -> dict[str, Any]:
    one, zero = np.asarray(one, bool), np.asarray(zero, bool)
    use = (one | zero) & t[col].notna().to_numpy() & (t.vol3 >= 0).to_numpy()
    q, g = t[use], one[use]
    b, se = Q.compare(
        q[col].to_numpy(float), g, q.day.to_numpy(), [q[c].to_numpy() for c in controls]
    )
    out = {
        "n_near": int(g.sum()),
        "n_far": int((~g).sum()),
        "days": q.day.nunique(),
        "near": q[col][g].mean(),
        "far": q[col][~g].mean(),
        "difference": b,
        "low95": b - 1.96 * se,
        "high95": b + 1.96 * se,
        "t": b / se,
        "p": p_of(b / se),
    }
    for y in YEARS:
        w = (q.year == y).to_numpy()
        rest = [q[c].to_numpy()[w] for c in controls if c != "year"]
        out[str(y)] = (
            Q.compare(q[col].to_numpy(float)[w], g[w], q.day.to_numpy()[w], rest)[0]
            if min(g[w].sum(), (~g[w]).sum()) > 5
            else np.nan
        )
    return out


def strong_part(f: Q.Frame) -> pd.DataFrame:
    t = Q.strong_moves(f, 4, 1.0)
    t["vol3"], t["close3"] = (
        Q.third(t.volatility.to_numpy()),
        Q.third(t.closed_at.to_numpy()),
    )
    k, d = t.k.to_numpy(), t.d.to_numpy()
    for m, v in paths(f, k, d).items():
        t[f"p{m}"], t[f"a{m}"] = v, v / t.atr
    u5 = usual_5(f)[k]
    t["5_state"] = np.where(
        np.isfinite(t.p5) & (u5 > 0),
        np.where(t.p5 >= Q.NEAR * u5, 1.0, np.where(t.p5 <= -Q.NEAR * u5, -1.0, 0.0)),
        np.nan,
    )
    assert np.nanmax(np.abs(t.p60 - t["60_move"])) < 1e-9
    return t


def cut_points(f: Q.Frame, t: pd.DataFrame) -> None:
    c = f.c
    print("## thirds of the closing position, from all events so far")
    for y in YEARS:
        x = t.closed_at[t.year <= y]
        print(y, x.quantile([1 / 3, 2 / 3]).round(3).tolist(), end="; ")
    print(
        "\nactual closing positions",
        {
            w: t.closed_at[t.close3 == z].quantile([0.05, 0.5, 0.95]).round(2).tolist()
            for z, w in enumerate(WORDS)
        },
    )
    print("first example of each kind in 2019:")
    for d, way in ((1, "rise"), (-1, "fall")):
        for z, w in enumerate(WORDS):
            e = t[(t.year == 2019) & (t.d == d) & (t.close3 == z)].iloc[0]
            k = int(e.k)
            when = np.datetime64(int(c.wall[k]) + 15, "m")
            print(
                way,
                w,
                when,
                f"hour start {c.c[k - 4]:.2f} ATR {e.atr:.2f} size {e['size']:.2f} | O {c.o[k]:.2f} H {c.h[k]:.2f} L {c.low[k]:.2f} C {c.c[k]:.2f} position {e.closed_at:.2f} | after 60 min {e.p60:+.2f} state {e['60_state']:.0f}",
            )


def distributions(t: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for z, word in [*enumerate(WORDS), (-9, "all strong moves")]:
        g = t if z == -9 else t[t.close3 == z]
        for m in STEPS[1:]:
            q = g[g[f"p{m}"].notna()]
            days = Days(q.day.to_numpy())
            state = g[f"{m}_state"].dropna()
            for unit, col in (("$", f"p{m}"), ("ATR", f"a{m}")):
                x = q[col].to_numpy()
                lo, hi, ml, mh = days.ranges(x)
                r = {
                    "group": word,
                    "minutes": m,
                    "unit": unit,
                    "events": len(x),
                    "days": q.day.nunique(),
                    "continues": (state > 0).mean(),
                    "reverses": (state < 0).mean(),
                    "neither": (state == 0).mean(),
                    "median": np.median(x),
                    "median_low95": lo,
                    "median_high95": hi,
                    "average": x.mean(),
                    "average_low95": ml,
                    "average_high95": mh,
                }
                r |= {f"p{p}": np.percentile(x, p) for p in (5, 10, 25, 75, 90, 95)}
                r |= {f"median_{y}": q[col][q.year == y].median() for y in YEARS}
                rows.append(r)
    return pd.DataFrame(rows)


def follow_up(f: Q.Frame, t: pd.DataFrame) -> pd.DataFrame:
    near, far, rows = t.close3 == 2, t.close3 == 0, []

    def add(
        part: str, name: str, q: pd.DataFrame, col: str, one: Any, zero: Any
    ) -> None:
        rows.append(
            {"part": part, "name": name, "column": col} | contrast(q, col, one, zero)
        )

    for m in STEPS[1:]:
        add("main", f"{m} min, balance", t, f"{m}_state", near, far)
        add("main", f"{m} min, average move in ATR", t, f"a{m}", near, far)
    pieces = [(0, 2), (2, 15), (15, 30), (30, 60), (60, 120), (120, 240)]
    whole = t[t.a240.notna()].copy()
    whole["a0"] = 0.0
    for a, b in pieces:
        whole[f"s{a}_{b}"] = whole[f"a{b}"] - whole[f"a{a}"]
        add(
            "piece",
            f"{a}-{b} min, ATR (moves with a full 4 hours)",
            whole,
            f"s{a}_{b}",
            whole.close3 == 2,
            whole.close3 == 0,
        )
    for m in (60, 240):
        for size in (0.5, 1.0):
            t[f"back{m}_{size}"] = np.where(
                t[f"{m}_state"].notna(),
                (t[f"{m}_back"] >= size * t.atr).astype(float),
                np.nan,
            )
            t[f"fore{m}_{size}"] = np.where(
                t[f"{m}_state"].notna(),
                (t[f"{m}_forward"] >= size * t.atr).astype(float),
                np.nan,
            )
            add(
                "reach",
                f"goes back {size} ATR within {m} min",
                t,
                f"back{m}_{size}",
                near,
                far,
            )
            add(
                "reach",
                f"goes on {size} ATR within {m} min",
                t,
                f"fore{m}_{size}",
                near,
                far,
            )
    t["later"], t["held"] = (
        t.a60 - t.a15,
        np.where(t.p60.notna(), (t.p60 < 0).astype(float), np.nan),
    )
    turned = t["15_state"] == -1
    add(
        "after a 15-minute reversal",
        "15-60 min, average move in ATR",
        t,
        "later",
        near & turned,
        far & turned,
    )
    add(
        "after a 15-minute reversal",
        "still below the start at 60 min",
        t,
        "held",
        near & turned,
        far & turned,
    )
    sizes = pd.cut(t["size"], [1, 1.5, 2, 3, 99], right=False, labels=False)
    for m in (15, 60, 240):
        for d, word in ((1, "rises"), (-1, "falls")):
            add(
                "split",
                f"{word}, {m} min",
                t,
                f"{m}_state",
                near & (t.d == d),
                far & (t.d == d),
            )
        for z, word in enumerate(("1-1.5 ATR", "1.5-2 ATR", "2-3 ATR", "over 3 ATR")):
            add(
                "split",
                f"{word}, {m} min",
                t,
                f"{m}_state",
                near & (sizes == z),
                far & (sizes == z),
            )
    first = ~t.day.duplicated()
    apart, last = np.zeros(len(t), bool), -99
    for i, k in enumerate(t.k):
        if k >= last + 16:
            apart[i], last = True, k
    for m in Q.HORIZONS:
        add(
            "fewer events",
            f"first strong move of the day, {m} min",
            t,
            f"{m}_state",
            near & first,
            far & first,
        )
        add(
            "fewer events",
            f"moves 4 hours apart, {m} min",
            t,
            f"{m}_state",
            near & apart,
            far & apart,
        )
    base = Q.every_moment(f)
    base["size"] = np.abs(f.change(4)[base.k]) / f.atr[base.k]
    calm = base[(base["size"] < 1) & (base.k % 4 == 0)].reset_index(drop=True)
    calm["vol3"], calm["close3"] = (
        Q.third(calm.volatility.to_numpy()),
        Q.third(calm.closed_at.to_numpy()),
    )
    for m in Q.HORIZONS:
        add(
            "hours under 1 ATR",
            f"{m} min",
            calm,
            f"{m}_state",
            calm.close3 == 2,
            calm.close3 == 0,
        )
    return pd.DataFrame(rows)


def fairness(f: Q.Frame) -> tuple[pd.DataFrame, pd.DataFrame]:
    b, base = Q.breakouts(f), Q.every_moment(f)
    cuts = np.nanquantile(base.volatility, [1 / 3, 2 / 3])
    for q in (b, base):
        q["cell"] = q.year * 1000 + q.hour * 10 + np.searchsorted(cuts, q.volatility)
    b = b[b["240_break"].notna()].reset_index(drop=True)
    w = {x: f.ahead[240][x].to_numpy() for x in ("high", "low", "close", "usual")}
    full = base[np.isfinite(w["close"][base.k])]
    clean = np.ones(f.n, bool)
    for k in b.k:
        clean[k : k + 17] = False
    pools = {
        "all": {c: g.k.to_numpy() for c, g in full.groupby("cell")},
        "clean": {c: g.k.to_numpy() for c, g in full[clean[full.k]].groupby("cell")},
    }
    unit = {"atr": f.atr, "usual": w["usual"]}
    c = f.c.c
    rows, balance = [], []

    def run(
        name: str,
        e: pd.DataFrame,
        pool: str,
        scale: str,
        own_day: bool,
        draws: int = 40,
    ) -> None:
        rng, d, k0 = np.random.default_rng(21), e.d.to_numpy(), e.k.to_numpy()
        s = unit[scale]
        edge, far = e.to_edge.to_numpy() / s[k0], e.to_far.to_numpy() / s[k0]
        n, fail, keep = np.zeros(len(e)), np.zeros(len(e)), np.zeros(len(e))
        got = {"hour": [], "volatility": [], "atr": []}  # type: dict[str, list[float]]
        have = e.cell.isin(pools[pool]).to_numpy()
        for _ in range(draws):
            k = np.array(
                [
                    rng.choice(pools[pool][x]) if h else 0
                    for x, h in zip(e.cell, have, strict=True)
                ]
            )
            ok = have & (np.isfinite(s[k])) & (own_day | (f.c.day[k] != f.c.day[k0]))
            back = np.where(d > 0, c[k] - w["low"][k], w["high"][k] - c[k]) / s[k]
            move = (w["close"][k] - c[k]) * d / s[k]
            bad = ok & (back >= far)
            n, fail, keep = n + ok, fail + bad, keep + (ok & ~bad & (move > -edge))
            got["hour"].append(float((f.after[k] // 60)[ok].mean()))
            got["volatility"].append(float((f.atr / f.normal_day)[k][ok].mean()))
            got["atr"].append(float(f.atr[k][ok].mean()))
        use = n >= 10
        real_fail, real_keep = (e.result == -1).to_numpy(), (e.result == 1).to_numpy()
        for what, real, chance in (
            ("failed", real_fail, fail),
            ("sustained", real_keep, keep),
        ):
            x = real[use] - chance[use] / n[use]
            ids, day = np.unique(e.day[use], return_inverse=True)
            se = np.sqrt((np.bincount(day, x - x.mean()) ** 2).sum()) / len(x)
            r = {
                "comparison": name,
                "outcome": what,
                "events": int(use.sum()),
                "days": len(ids),
                "real": real[use].mean(),
                "chance": (chance[use] / n[use]).mean(),
                "difference": x.mean(),
                "low95": x.mean() - 1.96 * se,
                "high95": x.mean() + 1.96 * se,
            }
            y = e.year.to_numpy()[use]
            rows.append(
                r
                | {f"real_{v}": real[use][y == v].mean() for v in YEARS}
                | {f"chance_{v}": (chance[use] / n[use])[y == v].mean() for v in YEARS}
            )
        balance.append(
            {
                "comparison": name,
                "real_hour": e.hour[use].mean(),
                "drawn_hour": np.mean(got["hour"]),
                "real_volatility": e.volatility[use].mean(),
                "drawn_volatility": np.mean(got["volatility"]),
                "real_atr": e.atr[use].mean(),
                "drawn_atr": np.mean(got["atr"]),
            }
        )

    d = b.d.to_numpy()
    b["to_edge"], b["to_far"], b["result"] = (
        d * (c[b.k] - b.edge),
        d * (c[b.k] - b.far_edge),
        b["240_break"],
    )
    run("as published", b, "all", "atr", True)
    run("distances in usual 4-hour ranges", b, "all", "usual", True)
    run(
        "not from the same day or within 4 hours after a breakout",
        b,
        "clean",
        "atr",
        False,
    )
    rng = np.random.default_rng(5)
    fake = b.copy()
    fake["k"] = [
        int(rng.choice(pools["all"][x])) if x in pools["all"] else -1 for x in b.cell
    ]
    fake = fake[fake.k >= 0].reset_index(drop=True)
    k, ratio = fake.k.to_numpy(), f.atr[fake.k] / fake.atr
    fake["to_edge"], fake["to_far"] = fake.to_edge * ratio, fake.to_far * ratio
    back = np.where(fake.d > 0, c[k] - w["low"][k], w["high"][k] - c[k])
    move = (w["close"][k] - c[k]) * fake.d
    fake["result"] = np.where(
        back >= fake.to_far, -1, np.where(move > -fake.to_edge, 1, 0)
    )
    fake["day"], fake["atr"], fake["hour"], fake["volatility"] = (
        f.c.day[k],
        f.atr[k],
        f.after[k] // 60,
        (f.atr / f.normal_day)[k],
    )
    run("random moments treated as breakouts", fake, "all", "atr", True)
    return pd.DataFrame(rows), pd.DataFrame(balance)


def main() -> None:
    f = Q.Frame(H.market(load(201401, 202012)))
    t = strong_part(f)
    cut_points(f, t)
    dist, more = distributions(t), follow_up(f, t)
    fair, balance = fairness(f)
    for name, x in (
        ("close_distributions", dist),
        ("close_follow_up", more),
        ("breakout_fairness", fair),
        ("breakout_match", balance),
    ):
        x.to_csv(OUT / f"{name}.csv", index=False, float_format="%.5f")
    old = pd.read_csv(OUT / "tests.csv")
    old = old[old.p.notna()].sort_values("p").reset_index(drop=True)
    old["holm210"] = np.minimum(
        np.maximum.accumulate(old.p * (len(old) - np.arange(len(old)))), 1
    )
    print("\n## all", len(old), "earlier comparisons; closing position:")
    print(
        old[old.test == "where the last candle closed"][
            ["minutes", "difference", "low95", "high95", "t", "p", "holm210"]
        ]
        .round(6)
        .to_string(index=False)
    )
    pd.set_option("display.width", 260)
    print(
        "\n## distributions\n",
        dist.drop(columns=[c for c in dist if c.startswith("median_20")])
        .round(3)
        .to_string(index=False),
    )
    print(
        "\n## yearly medians, ATR\n",
        dist[(dist.unit == "ATR")][
            ["group", "minutes", *[f"median_{y}" for y in YEARS]]
        ]
        .round(3)
        .to_string(index=False),
    )
    print(
        "\n## follow-up\n", more.drop(columns="column").round(4).to_string(index=False)
    )
    print(
        "\n## fairness\n",
        fair.round(3).to_string(index=False),
        "\n",
        balance.round(3).to_string(index=False),
    )


if __name__ == "__main__":
    main()
