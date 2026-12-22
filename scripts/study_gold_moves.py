# ruff: noqa: E501
"""What separates moves that go on from moves that turn back? Rules: docs/gold-behaviour.md.

Usage: PYTHONPATH=src .venv/bin/python scripts/study_gold_moves.py [shuffles]
Writes ~/TradingData/gold-moves.json.
"""

from __future__ import annotations

import multiprocessing as mp
import os
import sys

os.environ.setdefault("OMP_NUM_THREADS", "1")

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import study_gold_behaviour as G
from study_xauusd_box_theory import load

from trading_bot.backtesting import behaviour as H

OUT = Path.home() / "TradingData/gold-moves.json"
HOLDS = (60, 120, 240, 10_000)
OLD_PAIR = ("volatility against normal", "distance to 20-day low", 0, 1)  # cell 0, sell
G.MAIN, G.SIDES = (1, 3), ("with", "against")


def build(first: int, last: int, keep_from: int) -> dict[str, Any]:
    bars = load(first, last)
    mk = H.market(bars)
    f = H.features(mk, bars["ask_close"] - bars["bid_close"])
    o = H.outcomes(mk, HOLDS)
    raw = f.iloc[o.k].reset_index(drop=True)
    move = raw["move 1h"].to_numpy()
    day = mk.c.day[o.k]
    year = (day + 1).astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
    use = np.flatnonzero(
        (year >= keep_from) & raw.notna().all(axis=1).to_numpy() & (move != 0)
    )
    d = np.sign(move[use]).astype(int)
    order = np.where(d[:, None] > 0, [[0, 1]], [[1, 0]])  # columns become with, against
    row = np.arange(len(use))[:, None]
    ids, dn = np.unique(day[use], return_inverse=True)
    slot = (((mk.c.wall[o.k] + 15 - H.DAY_START) % 1440) // 15)[use]
    i0 = mk.c.i1[o.k[use]]
    i1 = np.minimum(np.searchsorted(mk.wall, mk.wall[i0] + 60), len(mk.wall) - 1)
    out: dict[str, Any] = {
        k: getattr(o, k)[use][row, order] for k in ("gross", "net", "how", "minutes")
    }
    out["start"] = i0
    out |= {
        "x": H.facing(raw.iloc[use].reset_index(drop=True), d),
        "raw": raw.iloc[use].reset_index(drop=True),
        "raw_net": o.net[use],
        "raw_gross": o.gross[use],
        "raw_how": o.how[use],
        "dist": o.dist[use],
        "day": dn,
        "slot": slot,
        "year": year[use],
        "next": (mk.mid["open"][i1] - mk.mid["open"][i0]) * d,
    }
    at = np.full((len(ids), 96), -1)
    at[dn, slot] = np.arange(len(dn))
    out["at"], out["day_year"] = at, year[use][np.unique(dn, return_index=True)[1]]
    out["block"] = np.unique(out["year"] * 100 + slot // 4, return_inverse=True)[1]
    out["year_block"] = np.unique(out["year"], return_inverse=True)[1]
    return out


def compare(
    d: dict[str, Any], good: np.ndarray, use: np.ndarray
) -> list[dict[str, Any]]:
    """Middle rank (0-100) of each measurement in the two groups, and t by days."""
    rows, y, day = [], good[use].astype(float), d["day"][use]
    y -= y.mean()
    for name in d["x"]:
        v = d["x"][name].to_numpy()[use]
        r = pd.Series(v).rank(pct=True).to_numpy() * 100
        s = np.bincount(day, y * (r - r.mean()))
        g = good[use]
        rows.append(
            {
                "what": name,
                "t": float(s.sum() / np.sqrt((s**2).sum())),
                "yes": float(r[g].mean()),
                "no": float(r[~g].mean()),
                "typical_yes": float(np.median(v[g])),
                "typical_no": float(np.median(v[~g])),
            }
        )
    return sorted(rows, key=lambda q: -abs(q["t"]))


def train(job: tuple[int, int, bool]) -> tuple[int, int, bool, np.ndarray]:
    year, side, early = job
    d = G.D
    x, y = d["x"].to_numpy(), d["net"][:, side, G.MAIN[0], G.MAIN[1]]
    past, now = (
        (d["year"] < year - 1, d["year"] == year - 1)
        if early
        else (d["year"] < year, d["year"] == year)
    )
    return year, side, early, G.fit(x[past], y[past]).predict(x[now])


def ai(
    d: dict[str, Any],
    fitted: list[Any],
    years: tuple[int, ...] = (2017, 2018, 2019, 2020),
) -> dict[str, Any]:
    p = {(y, s, e): v for y, s, e, v in fitted}
    pick, best = np.full(len(d["year"]), -1), np.zeros(len(d["year"]), dtype=int)
    rank = np.full(len(pick), np.nan)
    for y in years:
        cut = np.quantile(np.maximum(p[y, 0, True], p[y, 1, True]), 0.9)
        now, v = d["year"] == y, np.array([p[y, 0, False], p[y, 1, False]])
        best[now] = v.argmax(0)
        pick[now] = np.where(v.max(0) >= cut, best[now], -1)
        rank[now] = pd.Series(v.max(0)).rank(pct=True)
    ex = H.excess(d["gross"][:, :, G.MAIN[0], G.MAIN[1]], d["block"])
    r = np.flatnonzero(pick >= 0)

    def t_of(rows: np.ndarray) -> float:
        ok = rows >= 0
        _, t, _, _ = H.score(
            np.zeros(int(ok.sum()), dtype=int),
            1,
            ex[rows[ok], pick[r][ok]],
            d["day"][r][ok],
            100,
            20,
        )
        return float(t[0])

    real = t_of(r)
    lucky = np.array(
        [t_of(G.shuffled(d, np.random.default_rng(q))[r]) for q in range(400)]
    )
    tenth = np.floor(np.nan_to_num(rank, nan=-1) * 9.999)
    ends, busy, one = (
        d["start"][:, None] + d["minutes"][:, :, G.MAIN[0], G.MAIN[1]],
        -1,
        [],
    )
    for q in r:
        if d["start"][q] > busy:
            one.append(q)
            busy = ends[q, pick[q]]
    alone = d["net"][one, pick[one], G.MAIN[0], G.MAIN[1]]
    single = {
        "trades": len(one),
        "net": float(alone.mean()),
        "wins": float((alone > 0).mean()),
        "total_usd": float(alone.sum() * 30),
        "years": {
            int(y): round(float(alone[d["year"][one] == y].sum() * 30)) for y in years
        },
    }
    single["t"] = float(alone.mean() / alone.std(ddof=1) * np.sqrt(len(alone)))
    return G.describe(d, r, pick[r]) | {
        "t": real,
        "beats": float((lucky < real).mean()),
        "days": len(np.unique(d["day"][r])),
        "one_at_a_time": single,
        "with_share": float((pick[r] == 0).mean()),
        "by_tenth": [
            round(float(ex[q, best[q]].mean()), 4)
            for q in (np.flatnonzero(tenth == k) for k in range(10))
        ],
    }


def check(
    d: dict[str, Any], r: np.ndarray, side: int, raw: bool = False
) -> dict[str, Any]:
    key = "raw_" if raw else ""
    v = dict(d) | {k: d[key + k] for k in ("gross", "net", "how")}
    ex = H.excess(v["gross"][:, :, G.MAIN[0], G.MAIN[1]], d["block"])
    _, t, n, days = H.score(
        np.zeros(len(r), dtype=int), 1, ex[r, side], d["day"][r], 50, 20
    )
    return G.describe(v, r, np.full(len(r), side)) | {
        "t": float(t[0]),
        "n": int(n[0]),
        "days": int(days[0]),
    }


def main() -> None:
    if sys.argv[1:2] == ["confirm"]:
        confirm(int(sys.argv[2]))
        return
    n1 = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    d = G.D
    d.update(build(201401, 202012, 2014))
    d["five"], d["three"], edges = G.coded(d["x"])
    every, res = np.arange(len(d["year"])), {}
    strong = np.flatnonzero((d["x"]["move 1h"].to_numpy() >= 0.5) & (d["next"] != 0))
    res["strong"], res["went_on"] = len(strong), float((d["next"][strong] > 0).mean())
    far = d["how"][:, 0, 0, 3] == H.TARGET
    res["ran_far"] = float(far[strong].mean())
    res["next_hour"], res["far"] = (
        compare(d, d["next"] > 0, strong),
        compare(d, far, strong),
    )
    res["random"] = {
        s: G.describe(d, every, np.full(len(every), i)) for i, s in enumerate(G.SIDES)
    }
    rows = G.cells(G.search(None))
    jobs = [(y, s, e) for y in range(2017, 2021) for s in (0, 1) for e in (False, True)]
    with mp.get_context("fork").Pool(7) as pool:
        fitted = pool.map_async(train, jobs, chunksize=1)
        lucky = np.array(pool.map(G.luck, range(1000, 1000 + n1), chunksize=1)).max(1)
        res["ai"] = ai(d, fitted.get())
    res["lucky_95"], res["cells"] = float(np.quantile(lucky, 0.95)), len(rows)
    for q in rows:
        q["beats"] = float((lucky < q["t"]).mean())
    full = [G.full(d, q) for q in rows if q["t"] > 1.0]
    res["beat_luck"] = [q for q in full if q["beats"] >= 0.95]
    res["top_single"], res["top_pair"] = (
        [q for q in full if len(q["what"]) == n][:8] for n in (1, 2)
    )
    able = [
        q for q in full if q["net"] > 0 and sum(v > 0 for v in q["years"].values()) >= 5
    ]
    res["able"], chosen, used = len(able), [], []
    for q in able:
        r = G.moments(d, q)
        if len(chosen) < 5 and all(
            q["side"] != c["side"] or np.isin(r, u).mean() <= 0.5
            for c, u in zip(chosen, used, strict=True)
        ):
            chosen.append(q)
            used.append(r)
    _, raw3, raw_edges = G.coded(d["raw"][list(OLD_PAIR[:2])])
    old_r = np.flatnonzero(raw3[OLD_PAIR[0]] * 3 + raw3[OLD_PAIR[1]] == OLD_PAIR[2])
    old = {
        "what": list(OLD_PAIR[:2]),
        "cell": 0,
        "side": "sell",
        "beats": 0.78,
    } | check(d, old_r, 1, raw=True)
    if "trial" in sys.argv:
        print("trial ok", len(chosen), res["ai"]["t"])
        return
    u = build(202010, 202212, 2021)
    u["five"], u["three"], _ = G.coded(u["x"], edges)
    _, new3, _ = G.coded(u["raw"][list(OLD_PAIR[:2])], raw_edges)
    unseen = [check(u, G.moments(u, q), G.SIDES.index(q["side"])) for q in chosen]
    unseen.append(
        check(
            u,
            np.flatnonzero(new3[OLD_PAIR[0]] * 3 + new3[OLD_PAIR[1]] == 0),
            1,
            raw=True,
        )
    )
    res["checks"] = [
        {"found": a, "unseen": b} for a, b in zip([*chosen, old], unseen, strict=True)
    ]
    res["unseen_random"] = {
        s: G.describe(u, np.arange(len(u["year"])), np.full(len(u["year"]), i))
        for i, s in enumerate(G.SIDES)
    }
    OUT.write_text(json.dumps(res, indent=1, default=float) + "\n")
    show(res)


def confirm(last: int) -> None:
    """The AI's one check on unseen years, beside the years it was found on."""
    d = G.D
    d.update(build(201401, last * 100 + 12, 2014))
    jobs = [
        (y, s, e) for y in range(2017, last + 1) for s in (0, 1) for e in (False, True)
    ]
    with mp.get_context("fork").Pool(7) as pool:
        fitted = pool.map(train, jobs, chunksize=1)
    res = {
        f"{a}-{b}": ai(d, fitted, tuple(range(a, b + 1)))
        for a, b in ((2017, 2020), (2021, last))
    }
    OUT.with_name(f"gold-moves-ai-{last}.json").write_text(
        json.dumps(res, indent=1, default=float) + "\n"
    )
    for name, q in res.items():
        print("\n", name, json.dumps(q, default=float))


def show(res: dict[str, Any]) -> None:
    def line(q: dict[str, Any]) -> str:
        return f"t={q['t']:.2f} n={q.get('n', q['moments'])} days={q.get('days')} target={q['target']:.3f} stop={q['stop']:.3f} time={q['time']:.3f} decided={q['target_when_decided']:.3f} net={q['net']:+.3f} (${q['net'] * 300:+.0f}/10) years={q['years']}"

    print({k: v for k, v in res.items() if not isinstance(v, dict | list)})
    for k in ("next_hour", "far"):
        print("\n--", k)
        for q in res[k][:12]:
            print(
                {a: (round(b, 2) if isinstance(b, float) else b) for a, b in q.items()}
            )
    for k in ("random", "unseen_random"):
        for s, q in res[k].items():
            print(
                k,
                s,
                f"target={q['target']:.3f} decided={q['target_when_decided']:.3f} net=${q['net'] * 300:+.0f}/10",
            )
    for k in ("top_single", "top_pair", "beat_luck"):
        print("\n--", k, len(res[k]))
        for q in res[k][:8]:
            print(
                " + ".join(q["what"]),
                q["cell"],
                q["side"],
                f"beats={q['beats']:.2f}",
                line(q),
            )
    a = res["ai"]
    print("\nAI", f"beats={a['beats']:.2f}", line(a), a["by_tenth"])
    print("\n-- CHECKS")
    for q in res["checks"]:
        f, u = q["found"], q["unseen"]
        print(
            " + ".join(f["what"]),
            f["cell"],
            f["side"],
            f"beats={f['beats']:.2f}",
            "\n   found ",
            line(f),
            "\n   unseen",
            line(u),
            "versions+",
            sum(v > 0 for r in u["versions"] for v in r),
        )


if __name__ == "__main__":
    main()
