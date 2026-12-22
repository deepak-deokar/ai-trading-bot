# ruff: noqa: E501
"""Search for conditions after which gold behaves differently. Rules: docs/gold-behaviour.md.

Usage: PYTHONPATH=src .venv/bin/python scripts/study_gold_behaviour.py [shuffles] [ai shuffles]
Writes ~/TradingData/gold-behaviour.json; the page is written by hand from it.
"""

from __future__ import annotations

import os

os.environ.setdefault("OMP_NUM_THREADS", "1")

import itertools
import json
import multiprocessing as mp
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from study_xauusd_box_theory import load

from trading_bot.backtesting import behaviour as H

OUT = Path.home() / "TradingData/gold-behaviour.json"
MAIN = (1, 1)  # 1.5 ATR, until 16:45
MIN_N, MIN_DAYS = 500, 200
SIDES = ("buy", "sell")
D: dict[str, Any] = {}


def build(first: int, last: int, keep_from: int) -> dict[str, Any]:
    bars = load(first, last)
    mk = H.market(bars)
    f = H.features(mk, bars["ask_close"] - bars["bid_close"])
    o = H.outcomes(mk)
    x = f.iloc[o.k].reset_index(drop=True)
    day = mk.c.day[o.k]
    year = (day + 1).astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
    use = (year >= keep_from) & x.notna().all(axis=1).to_numpy()
    close = mk.c.wall[o.k] + 15
    slot = ((close - H.DAY_START) % 1440) // 15
    ids, dn = np.unique(day[use], return_inverse=True)
    d = {
        "x": x[use].reset_index(drop=True),
        "gross": o.gross[use],
        "net": o.net[use],
        "how": o.how[use],
        "minutes": o.minutes[use],
        "dist": o.dist[use],
        "day": dn,
        "slot": slot[use],
        "year": year[use],
        "unclear": o.unclear,
        "dropped": float(1 - use[year >= keep_from].mean()),
    }
    at = np.full((len(ids), 96), -1)
    at[dn, d["slot"]] = np.arange(len(dn))
    d["at"], d["day_year"] = at, year[use][np.unique(dn, return_index=True)[1]]
    hour = d["slot"] // 4
    d["block"] = np.unique(d["year"] * 100 + hour, return_inverse=True)[1]
    d["year_block"] = np.unique(d["year"], return_inverse=True)[1]
    return d


def shuffled(d: dict[str, Any], rng: np.random.Generator) -> np.ndarray:
    """For each moment the row of another day of that year at the same time (-1: none)."""
    other = np.arange(len(d["day_year"]))
    for y in np.unique(d["day_year"]):
        w = np.flatnonzero(d["day_year"] == y)
        other[w] = rng.permutation(w)
    return np.asarray(d["at"][other[d["day"]], d["slot"]])


def coded(
    x: pd.DataFrame, edges: dict[str, Any] | None = None
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    five, three, used = {}, {}, {}
    for name in x:
        v = x[name].to_numpy()
        if name in ("session", "weekday"):
            five[name] = v.astype(int)
            three[name] = (
                np.where(v < 3, 0, np.where(v < 5, 1, 2))
                if name == "session"
                else np.where(v < 1, 0, np.where(v < 4, 1, 2))
            )
            continue
        e = edges[name] if edges else (None, None)
        five[name], e5 = H.groups(v, 5, e[0])
        three[name], e3 = H.groups(v, 3, e[1])
        used[name] = (e5, e3)
    return five, three, used


def search(
    row: np.ndarray | None, rng: np.random.Generator | None = None
) -> dict[str, Any]:
    """t of every cell on the main version; ``row`` shuffles the outcomes."""
    d, res = D, {}
    y = d["gross"][:, :, MAIN[0], MAIN[1]]
    ex, ex_year = H.excess(y, d["block"]), H.excess(y, d["year_block"])
    if row is not None:
        gone = row < 0
        ex, ex_year = ex[row], ex_year[row]
        ex[gone], ex_year[gone] = np.nan, np.nan
    for name, code in d["five"].items():
        use, c = ex, code
        if name == "session":
            use = ex_year
            if rng is not None:  # move the clock labels, a different shift each day
                c = (
                    (
                        d["slot"] * 15
                        + 180 * rng.integers(0, 7, int(d["day"].max()) + 1)[d["day"]]
                    )
                    // 180
                ) % 7
        for s in (0, 1):
            res[(name, SIDES[s])] = H.score(c, 8, use[:, s], d["day"], MIN_N, MIN_DAYS)
    for a, b in itertools.combinations(d["three"], 2):
        c = d["three"][a] * 3 + d["three"][b]
        for s in (0, 1):
            res[(a, b, SIDES[s])] = H.score(c, 9, ex[:, s], d["day"], MIN_N, MIN_DAYS)
    return res


def luck(seed: int) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    r = search(shuffled(D, rng), rng)
    one = [
        np.nanmax(v[1]) for k, v in r.items() if len(k) == 2 and np.isfinite(v[1]).any()
    ]
    two = [
        np.nanmax(v[1]) for k, v in r.items() if len(k) == 3 and np.isfinite(v[1]).any()
    ]
    return float(max(one)), float(max(two))


def fit(x: np.ndarray, y: np.ndarray) -> Any:
    ok = np.isfinite(y)
    m = HistGradientBoostingRegressor(
        max_depth=3,
        learning_rate=0.05,
        max_iter=150,
        min_samples_leaf=1000,
        l2_regularization=10.0,
        early_stopping=False,
        random_state=1,
    )
    return m.fit(x[ok], y[ok])


def ai(seed: int | None) -> dict[str, Any]:
    d = D
    x, year = d["x"].to_numpy(), d["year"]
    net, ex = (
        d["net"][:, :, MAIN[0], MAIN[1]].copy(),
        H.excess(d["gross"][:, :, MAIN[0], MAIN[1]], d["block"]),
    )
    if seed is not None:
        row = shuffled(d, np.random.default_rng(seed))
        gone = row < 0
        net, ex = net[row], ex[row]
        net[gone], ex[gone] = np.nan, np.nan
    pick = np.full(len(x), -1)
    rank = np.full(len(x), np.nan)
    for y in range(2017, 2021):
        early, late = year < y - 1, year < y
        before, now = year == y - 1, year == y
        cut = np.quantile(
            np.max(
                [fit(x[early], net[early, s]).predict(x[before]) for s in (0, 1)],
                axis=0,
            ),
            0.9,
        )
        p = np.array([fit(x[late], net[late, s]).predict(x[now]) for s in (0, 1)])
        pick[now] = np.where(p.max(0) >= cut, p.argmax(0), -1)
        rank[now] = pd.Series(p.max(0)).rank(pct=True).to_numpy()
        if seed is None:
            d.setdefault("side", np.zeros(len(x), dtype=int))[now] = p.argmax(0)
    r = np.flatnonzero(pick >= 0)
    if len(r) < 100:
        return {"t": 0.0, "n": len(r)}
    _, t, n, days = H.score(
        np.zeros(len(r), dtype=int), 1, ex[r, pick[r]], d["day"][r], 100, 20
    )
    out: dict[str, Any] = {
        "t": float(np.nan_to_num(t[0])),
        "n": int(n[0]),
        "days": int(days[0]),
    }
    if seed is None:
        out |= describe(d, r, pick[r])
        tenth = np.floor(np.nan_to_num(rank, nan=-1) * 9.999)
        side = d["side"]
        out["by_tenth"] = [
            round(float(ex[q, side[q]].mean()), 4)
            for q in (np.flatnonzero(tenth == k) for k in range(10))
        ]
    return out


def describe(d: dict[str, Any], r: np.ndarray, side: np.ndarray) -> dict[str, Any]:
    """What trading these moments gives, in units of the stop, after costs."""
    v = d["net"][r, side]
    how, y = d["how"][r, side][:, MAIN[0], MAIN[1]], d["year"][r]
    main = v[:, MAIN[0], MAIN[1]]
    decided = how != H.TIME
    rnd = d["how"][:, :, MAIN[0], MAIN[1]]
    return {
        "moments": len(r), "net": float(main.mean()), "gross": float(d["gross"][r, side][:, MAIN[0], MAIN[1]].mean()),
        "target": float((how == H.TARGET).mean()), "stop": float((how == H.STOP).mean()), "time": float((~decided).mean()),
        "target_when_decided": float((how[decided] == H.TARGET).mean()), "random_target": float((rnd == H.TARGET).mean()),
        "wins": float((main > 0).mean()), "avg_win": float(main[main > 0].mean()), "avg_loss": float(main[main <= 0].mean()),
        "years": {int(k): round(float(main[y == k].mean()), 4) for k in np.unique(y)},
        "versions": v.mean(0).round(4).tolist(), "median_stop": float(np.median(d["dist"][r, MAIN[0]])),
    }  # fmt: skip


def cells(res: dict[Any, Any]) -> list[dict[str, Any]]:
    rows = []
    for key, (mean, t, n, days) in res.items():
        for c in np.flatnonzero(np.isfinite(t)):
            rows.append(
                {
                    "what": list(key[:-1]),
                    "side": key[-1],
                    "cell": int(c),
                    "t": float(t[c]),
                    "excess": float(mean[c]),
                    "n": int(n[c]),
                    "days": int(days[c]),
                }
            )
    return sorted(rows, key=lambda q: -q["t"])


def moments(d: dict[str, Any], q: dict[str, Any]) -> np.ndarray:
    w = q["what"]
    code = d["five"][w[0]] if len(w) == 1 else d["three"][w[0]] * 3 + d["three"][w[1]]
    return np.flatnonzero(code == q["cell"])


def full(d: dict[str, Any], q: dict[str, Any]) -> dict[str, Any]:
    r = moments(d, q)
    return q | describe(d, r, np.full(len(r), SIDES.index(q["side"])))


def main() -> None:
    n1, n2 = (int(v) for v in (sys.argv[1:] + ["200", "40"][len(sys.argv) - 1 :])[:2])
    D.update(build(201401, 202012, 2014))
    D["five"], D["three"], D["edges"] = coded(D["x"])
    every = np.arange(len(D["x"]))
    res: dict[str, Any] = {
        "moments": len(every),
        "days": len(D["day_year"]),
        "unclear": D["unclear"],
        "dropped": D["dropped"],
        "measurements": list(D["x"]),
    }
    res["random"] = {
        s: describe(D, every, np.full(len(every), i)) for i, s in enumerate(SIDES)
    }
    rows = cells(search(None))
    res["cells"] = {
        "single": sum(len(q["what"]) == 1 for q in rows),
        "pairs": sum(len(q["what"]) == 2 for q in rows),
    }
    with mp.get_context("fork").Pool(
        7
    ) as pool:  # everything at once, one core left free
        real = pool.apply_async(ai, (None,))
        trees = pool.map_async(ai, range(5000, 5000 + n2), chunksize=1)
        lucky = np.array(pool.map(luck, range(1000, 1000 + n1), chunksize=1))
        res["ai"] = real.get()
        res["ai"]["lucky"] = sorted(r["t"] for r in trees.get())
    best = lucky.max(1)
    res["lucky_best_95"], res["lucky_best_median"] = (
        float(np.quantile(best, 0.95)),
        float(np.median(best)),
    )
    for q in rows:
        q["beats"] = float((best < q["t"]).mean())
    single = [full(D, q) for q in rows if len(q["what"]) == 1]
    pairs = [full(D, q) for q in rows if len(q["what"]) == 2]

    def ok(q: dict[str, Any]) -> bool:
        good = (
            q["beats"] >= 0.95
            and q["net"] > 0
            and sum(v > 0 for v in q["years"].values()) >= 5
        )
        return good and (
            len(q["what"]) == 2 or sum(v > 0 for r in q["versions"] for v in r) >= 4
        )

    res["beat_luck"] = [q for q in single + pairs if q["beats"] >= 0.95]
    res["profitable"] = [sum(q["net"] > 0 for q in g) for g in (single, pairs)]
    res["passed"] = [q for q in single + pairs if ok(q)]
    res["single_top"], res["single_worst"], res["pairs_top"] = (
        single[:12],
        single[-8:],
        pairs[:12],
    )
    res["best_net"] = sorted(single + pairs, key=lambda q: -q["net"])[:10]
    for name in ("session", "weekday"):
        res[name] = [q for q in single if q["what"] == [name]]
    OUT.write_text(json.dumps(res, indent=1, default=float) + "\n")
    show(res)


def show(res: dict[str, Any]) -> None:
    def line(q: dict[str, Any]) -> str:
        return f"{' + '.join(q['what'])} [{q['cell']}] {q['side']} t={q['t']:.2f} beats={q['beats']:.2f} n={q['n']} days={q['days']} excess={q['excess']:+.3f} net={q['net']:+.3f} target={q['target']:.3f} decided={q['target_when_decided']:.3f} years+={sum(v > 0 for v in q['years'].values())}"

    print(
        {k: v for k, v in res.items() if not isinstance(v, list | dict)},
        res["cells"],
        "profitable",
        res["profitable"],
    )
    for s in SIDES:
        print("random", s, res["random"][s])
    for k in (
        "single_top",
        "single_worst",
        "pairs_top",
        "best_net",
        "session",
        "weekday",
        "beat_luck",
        "passed",
    ):
        print("\n--", k, len(res[k]))
        for q in res[k][:14]:
            print(line(q))
    print(
        "\nAI",
        {k: v for k, v in res["ai"].items() if k != "lucky"},
        "\nlucky",
        np.round(res["ai"]["lucky"], 2),
    )


if __name__ == "__main__":
    main()
