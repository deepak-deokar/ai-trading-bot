# ruff: noqa: E501
"""Statistics of how gold moves, 2014-2020. No trades. Definitions: docs/gold-behaviour.md.

Usage: PYTHONPATH=src .venv/bin/python scripts/gold_statistics.py
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from study_xauusd_box_theory import load

from trading_bot.backtesting import behaviour as H

SESSIONS = {
    "Asia 18-02": (0, 8),
    "London 02-08": (8, 14),
    "New York 08-12": (14, 18),
    "Afternoon 12-17": (18, 23),
}
WIDTH = 0.20  # a quiet stretch stays inside this share of a normal day


def spread_of(v: Any) -> str:
    q = np.percentile(v, [50, 80, 95])
    return f"median {q[0]:.2f} | 1 in 5 above {q[1]:.2f} | 1 in 20 above {q[2]:.2f}"


def by_year(x: Any, year: Any) -> str:
    g = pd.Series(np.asarray(x, float)).groupby(np.asarray(year)).mean()
    return f"[{g.min():.0%}-{g.max():.0%}]"


def main() -> None:
    mk = H.market(load(201401, 202012))
    c, a, n = mk.c, mk.atr1h, len(mk.c)
    year = (c.day + 1).astype("datetime64[D]").astype("datetime64[Y]").astype(
        int
    ) + 1970
    slot = ((c.wall - H.DAY_START) % 1440) // 15
    g = (
        pd.DataFrame({"day": c.day, "h": c.h, "l": c.low, "n": 1})
        .groupby("day")
        .agg({"h": "max", "l": "min", "n": "sum"})
    )
    g = g[g.n > 60]
    rng = g.h - g.l
    normal_day = rng.rolling(20).mean().shift(1)
    adr = pd.Series(c.day).map(normal_day).to_numpy()
    gy = (g.index.to_numpy() + 1).astype("datetime64[D]").astype(
        "datetime64[Y]"
    ).astype(int) + 1970

    def ahead(k: int) -> tuple[Any, Any, Any, Any]:
        i = np.arange(n - k)
        i = i[
            (c.day[i + k] == c.day[i])
            & (c.wall[i + k] - c.wall[i] == 15 * k)
            & np.isfinite(adr[i])
            & (a[i] > 0)
        ]
        up = np.lib.stride_tricks.sliding_window_view(c.h[1:], k).max(1)[i] - c.c[i]
        dn = c.c[i] - np.lib.stride_tricks.sliding_window_view(c.low[1:], k).min(1)[i]
        return i, np.maximum(up, 0), np.maximum(dn, 0), c.c[i + k] - c.c[i]

    print("## 1. RANGE OF EACH HOUR in $ (median, all years | 2017 | 2020)")
    hr = (
        pd.DataFrame(
            {
                "day": c.day,
                "hr": (c.wall - H.DAY_START) % 1440 // 60,
                "o": c.o,
                "c": c.c,
                "h": c.h,
                "l": c.low,
                "n": 1,
            }
        )
        .groupby(["day", "hr"])
        .agg({"o": "first", "c": "last", "h": "max", "l": "min", "n": "sum"})
        .reset_index()
    )
    hr = hr[hr.n == 4].reset_index(drop=True)
    hr["r"] = hr.h - hr.l
    hr["year"] = (hr.day.to_numpy() + 1).astype("datetime64[D]").astype(
        "datetime64[Y]"
    ).astype(int) + 1970
    for h, q in hr.groupby("hr"):
        print(
            f"{(h + 17) % 24:02d}:00",
            round(q.r.median(), 2),
            round(q[q.year == 2017].r.median(), 2),
            round(q[q.year == 2020].r.median(), 2),
            end=" ; ",
        )
    print(
        "\nnormal full day $",
        rng.groupby(gy).median().round(1).to_dict(),
        "all",
        round(rng.median(), 1),
    )

    print("\n## 2. HOW FAR in real $")
    move = np.full(n, np.nan)
    move[4:] = np.where(c.day[4:] == c.day[:-4], c.c[4:] - c.c[:-4], np.nan)
    for k in (1, 2, 4, 8, 16, 32):
        i, up, dn, net = ahead(k)
        far = np.maximum(up, dn)
        print(f"-- {k * 15} minutes, n={len(i)}")
        for name, v in (
            ("furthest either way", far),
            ("up", up),
            ("down", dn),
            ("start to end", np.abs(net)),
        ):
            print(f"  {name}: {spread_of(v)}")
        y = year[i]
        print(
            "  either way median 2017/2020:",
            round(np.median(far[y == 2017]), 2),
            round(np.median(far[y == 2020]), 2),
            "1 in 5:",
            round(np.percentile(far[y == 2017], 80), 2),
            round(np.percentile(far[y == 2020], 80), 2),
            "| % of price median",
            round(np.median(far / c.c[i]) * 100, 3),
            "1 in 5",
            round(np.percentile(far / c.c[i], 80) * 100, 3),
        )
        m = move[i] / a[i]
        for name, w in (
            ("after strong 1h rise", m >= 1),
            ("after strong 1h fall", m <= -1),
            ("after calm hour", np.abs(m) < 0.25),
        ):
            print(
                f"  {name}: up {np.median(up[w]):.2f} down {np.median(dn[w]):.2f} either {np.median(far[w]):.2f} n={w.sum()}"
            )

    print("\n## 3. AFTER A LARGE MOVE")
    print(
        "1h ATR in $ median",
        round(float(np.nanmedian(a)), 2),
        {int(y): round(float(np.nanmedian(a[year == y])), 2) for y in np.unique(year)},
    )
    for back, sizes in (
        (4, ((0.5, 1), (1, 2), (2, 3), (3, 99))),
        (16, ((1, 2), (2, 3), (3, 4), (4, 99))),
    ):
        mv = np.full(n, np.nan)
        mv[back:] = np.where(
            c.day[back:] == c.day[:-back], c.c[back:] - c.c[:-back], np.nan
        )
        i, up, dn, net = ahead(back)
        s, d = np.abs(mv[i]) / a[i], np.sign(mv[i])
        for lo, hi in sizes:
            w = (s >= lo) & (s < hi) & (net != 0)
            on = net[w] * d[w]
            first = np.abs(mv[i][w])
            print(
                f"{back // 4}h move {lo}-{hi} ATR (median ${np.median(first):.2f}) n={w.sum()} days={len(np.unique(c.day[i][w]))}: next {back // 4}h continues {np.mean(on > 0):.1%} {by_year(on > 0, year[i][w])} | size if continues mean {on[on > 0].mean():.2f} median {np.median(on[on > 0]):.2f} | if reverses mean {-on[on < 0].mean():.2f} median {-np.median(on[on < 0]):.2f} | share of first move: {np.median((on / first)[on > 0]):.0%} / {np.median((-on / first)[on < 0]):.0%}"
            )
        legs = []
        ends = np.r_[np.flatnonzero(np.diff(c.day)), n - 1]
        last = -1
        for k in np.flatnonzero(np.abs(mv) >= (1 if back == 4 else 2) * a):
            end = int(ends[np.searchsorted(ends, k)])
            if k <= last or end - k < 16:
                continue
            last, d0, half = k + back, np.sign(mv[k]), abs(mv[k]) / 2
            hh, ll, x0 = (
                c.h[k + 1 : end + 1] - c.c[k],
                c.low[k + 1 : end + 1] - c.c[k],
                c.c[k],
            )
            fav, bad = (hh, -ll) if d0 > 0 else (-ll, hh)
            j1 = int(np.argmax(fav >= half)) if (fav >= half).any() else 9999
            j2 = int(np.argmax(bad >= half)) if (bad >= half).any() else 9999
            if j1 == j2:
                legs.append((0 if j1 == 9999 else 3, 0, 0, 0, year[k]))
                continue
            res, j, run = (1, j1, fav) if j1 < j2 else (2, j2, bad)
            other = bad if res == 1 else fav
            top, at = run[j], j
            for q in range(j + 1, len(run)):
                if -other[q] <= top - half:
                    break
                if run[q] > top:
                    top, at = run[q], q
            legs.append((res, (j + 1) * 15, (at + 1) * 15, top, year[k]))
            del x0
        t = pd.DataFrame(legs, columns=["res", "decide", "peak", "size", "year"])
        print(
            f"  separate {back // 4}h moves of {1 if back == 4 else 2}+ ATR: n={len(t)}; half further first {np.mean(t.res == 1):.1%}, half given back first {np.mean(t.res == 2):.1%}, neither/unclear {np.mean((t.res == 0) | (t.res == 3)):.1%}"
        )
        for r, name in ((1, "continuation"), (2, "reversal")):
            q = t[t.res == r]
            print(
                f"    {name}: total distance mean {q['size'].mean():.2f} median {q['size'].median():.2f}; minutes to furthest point median {q.peak.median():.0f}, 1 in 5 over {q.peak.quantile(0.8):.0f}"
            )

    print("\n## 4. QUIET PERIODS")
    base: dict[int, Any] = {}
    for k in (4, 16):
        i, up, dn, _ = ahead(k)
        r = (up + dn) / adr[i]
        usual = pd.Series(r).groupby(slot[i]).transform("median").to_numpy()
        base[k] = (i, r / usual, up, dn)
    for back in (4, 8, 16, 32):
        hi, lo = (
            pd.Series(c.h).rolling(back).max().to_numpy(),
            pd.Series(c.low).rolling(back).min().to_numpy(),
        )
        whole = np.r_[
            np.full(back - 1, False), c.day[back - 1 :] == c.day[: n - back + 1]
        ] & np.isfinite(adr)
        size = pd.Series(np.where(whole, (hi - lo) / adr, np.nan))
        rank = size.groupby(slot).rank(pct=True).to_numpy()
        line = f"{back // 4}h quiet (range in lowest fifth for that clock time; median ${np.median((hi - lo)[rank <= 0.2]):.2f}, usual ${np.nanmedian(np.where(whole, hi - lo, np.nan)):.2f}):"
        for k in (4, 16):
            i, ratio, up, dn = base[k]
            out = (c.c[i] + up > hi[i]) | (c.c[i] - dn < lo[i])
            big = ratio > 1.5
            for name, w in (
                ("quiet", rank[i] <= 0.2),
                ("middle", (rank[i] > 0.4) & (rank[i] <= 0.6)),
                ("wide", rank[i] > 0.8),
            ):
                line += f"\n   next {k // 4}h after {name}: range {np.median(ratio[w]):.0%} of usual, leaves old range {np.mean(out[w]):.0%}, big move (1.5x usual) {np.mean(big[w]):.0%} {by_year(big[w], year[i][w])} n={w.sum()}"
        print(line)
    rows = []
    starts = np.r_[0, np.flatnonzero(np.diff(c.day)) + 1]
    stops = np.r_[starts[1:], n]
    for s0, e0 in zip(starts, stops, strict=True):
        if not np.isfinite(adr[s0]) or e0 - s0 < 60:
            continue
        s = s0
        while s < e0:
            hi, lo, b = c.h[s], c.low[s], s + 1
            while b < e0 and max(hi, c.h[b]) - min(lo, c.low[b]) <= WIDTH * adr[s]:
                hi, lo, b = max(hi, c.h[b]), min(lo, c.low[b]), b + 1
            if hi - lo > WIDTH * adr[s] or b - s < 4:
                s += 1
                continue
            broke = b < e0
            row: list[Any] = [
                (b - s) * 15,
                broke,
                np.nan,
                np.nan,
                np.nan,
                year[s],
                slot[min(b, e0 - 1)],
                c.day[s],
            ]
            if broke and b + 16 < e0:
                d = 1 if c.h[b] - hi > lo - c.low[b] else -1
                edge = hi if d > 0 else lo
                far = (
                    (c.h[b : b + 16].max() - edge)
                    if d > 0
                    else (edge - c.low[b : b + 16].min())
                )
                back_in = (
                    (edge - c.low[b : b + 16].min())
                    if d > 0
                    else (c.h[b : b + 16].max() - edge)
                )
                row[2:5] = far, back_in >= (hi - lo), far / adr[s]
            rows.append(row)
            s = b
    q = pd.DataFrame(
        rows,
        columns=["minutes", "broke", "far", "failed", "share", "year", "slot", "day"],
    )
    print(
        f"quiet stretches (1h+ inside {WIDTH:.0%} of a normal day): {len(q)}, per day {len(q) / q.day.nunique():.1f}; length {spread_of(q.minutes)}; ended by a breakout the same day {q.broke.mean():.0%}"
    )
    usual_far = q.groupby("slot").share.transform("median")
    q["ratio"] = q.share / usual_far
    for lo_m, hi_m in (
        (60, 90),
        (90, 120),
        (120, 180),
        (180, 240),
        (240, 360),
        (360, 9999),
    ):
        w = q[(q.minutes >= lo_m) & (q.minutes < hi_m) & q.far.notna()]
        if len(w) > 30:
            print(
                f"  quiet for {lo_m}-{hi_m} min: n={len(w)}, next 4h goes {w.far.median():.2f} beyond the edge (1 in 5 over {w.far.quantile(0.8):.2f}), {w.share.median():.0%} of a normal day, {w.ratio.median():.0%} of usual for that clock time, went back through the whole range {w.failed.astype(float).mean():.0%}"
            )
    alive = [
        (
            t0,
            float(
                ((q.minutes >= t0 + 60) & (q.minutes >= t0)).sum()
                / (q.minutes >= t0).sum()
            ),
        )
        for t0 in (60, 120, 180, 240)
    ]
    print(
        "  still quiet one hour later, after being quiet for X min:",
        [(x, f"{y:.0%}") for x, y in alive],
    )

    print("\n## 5. HIGH VOLATILITY")
    hr["usual"] = hr.groupby("hr").r.transform(lambda z: z.rolling(20).mean().shift(1))
    hr["ratio"] = hr.r / hr.usual
    hr["busy"] = hr.ratio >= 1.5
    hr["abs"] = hr.day * 24 + hr.hr
    ok = hr.dropna(subset=["ratio"]).set_index("abs")
    print(
        f"busy hour = range 1.5x the average of that clock hour over 20 days: {ok.busy.mean():.1%} {by_year(ok.busy, ok.year)}; median $ {ok[ok.busy].r.median():.2f} against {ok[~ok.busy].r.median():.2f}"
    )
    for lag in (1, 2, 3, 4, 6, 8, 12, 24, 48, 120):
        nxt = ok.reindex(ok.index + lag)
        b, r = nxt.busy.to_numpy(), nxt.ratio.to_numpy()
        w = ok.busy.to_numpy() & pd.notna(r)
        z = ~ok.busy.to_numpy() & pd.notna(r)
        print(
            f"  {lag}h after a busy hour: busy again {b[w].astype(float).mean():.0%} {by_year(b[w].astype(float), ok.year[w])}, range {np.median(r[w]):.0%} of usual (after other hours {b[z].astype(float).mean():.0%}, {np.median(r[z]):.0%})"
        )
    run = (
        ok.busy
        & (ok.busy.shift(1, fill_value=False))
        & (pd.Series(ok.index, index=ok.index).diff() == 1)
    )
    grp = (ok.busy & ~run).cumsum()[ok.busy]
    length = grp.value_counts()
    print(
        "  busy hours in a row: mean",
        round(length.mean(), 2),
        {k: f"{(length == k).mean():.0%}" for k in (1, 2, 3)},
        "4+",
        f"{(length >= 4).mean():.0%}",
    )
    for name, (x0, x1) in SESSIONS.items():
        f = ok[(ok.hr >= x0) & (ok.hr < x1)]
        nx = ok.reindex(f.index + 1)
        w, z = (
            f.busy.to_numpy() & nx.ratio.notna().to_numpy(),
            ~f.busy.to_numpy() & nx.ratio.notna().to_numpy(),
        )
        print(
            f"  {name}: busy hours {f.busy.mean():.0%}; next hour busy after busy {nx.busy.to_numpy()[w].astype(float).mean():.0%}, after other {nx.busy.to_numpy()[z].astype(float).mean():.0%}, range {np.median(nx.ratio.to_numpy()[w]):.0%} of usual"
        )
    eff = (ok.c - ok.o).abs() / ok.r
    for name, w in (
        ("busy", ok.busy),
        ("normal", (ok.ratio > 0.7) & ~ok.busy),
        ("quiet", ok.ratio <= 0.7),
    ):
        print(
            f"  {name} hours: start-to-end move is {eff[w].median():.0%} of the range; one-directional (over 60%) {np.mean(eff[w] > 0.6):.0%} {by_year(eff[w] > 0.6, ok.year[w])}, sideways (under 30%) {np.mean(eff[w] < 0.3):.0%}; closed up {np.mean(ok.c[w] > ok.o[w]):.0%}"
        )

    r15 = pd.Series(c.h - c.low)
    ratio = (
        r15 / r15.groupby(slot).transform(lambda z: z.rolling(20).mean().shift(1))
    ).to_numpy()
    hot = ratio >= 1.5
    same = np.r_[False, (c.day[1:] == c.day[:-1]) & (np.diff(c.wall) == 15)]
    streak = np.zeros(n, int)
    for k in range(1, n):
        streak[k] = (streak[k - 1] if same[k] else 0) + 1 if hot[k] else 0
    print(f"15m busy candles {np.nanmean(hot[np.isfinite(ratio)]):.0%}")
    for m in (0, 1, 2, 3, 4, 5):
        k = np.flatnonzero((streak == m) if m < 5 else (streak >= 5))
        k = k[k < n - 1]
        k = k[same[k + 1] & np.isfinite(ratio[k + 1]) & np.isfinite(ratio[k])]
        k4 = k[k < n - 4]
        k4 = k4[c.day[k4 + 4] == c.day[k4]]
        print(
            f"  after {m}{'+' if m == 5 else ''} busy candles in a row: next busy {hot[k + 1].mean():.0%} {by_year(hot[k + 1], year[k])}, next size {np.median(ratio[k + 1]):.0%} of usual, one hour later {np.nanmedian(ratio[k4 + 4]):.0%} n={len(k)}"
        )

    dr = (rng / normal_day).dropna()
    wild = dr >= 1.3
    dy = (dr.index.to_numpy() + 1).astype("datetime64[D]").astype(
        "datetime64[Y]"
    ).astype(int) + 1970
    print(
        f"wild day = 1.3x the average range of the last 20 days: {wild.mean():.0%} {by_year(wild, dy)} median ${rng[dr.index][wild].median():.1f}"
    )
    fixed = normal_day[dr.index]  # normal before the wild day, held fixed afterwards
    for lag in (1, 2, 3, 5, 10):
        later = rng[dr.index].shift(-lag) / fixed
        w = wild & later.notna()
        z = ~wild & later.notna()
        print(
            f"  {lag} days after a wild day: range {later[w].median():.0%} of the old normal, 1.3x or more {np.mean(later[w] >= 1.3):.0%} (after other days {later[z].median():.0%}, {np.mean(later[z] >= 1.3):.0%})"
        )
    lens = ((wild != wild.shift()).cumsum()[wild]).value_counts()
    print(
        "  wild days in a row:",
        {k: f"{(lens == k).mean():.0%}" for k in (1, 2, 3)},
        "4+",
        f"{(lens >= 4).mean():.0%}",
    )
    days = (
        pd.DataFrame({"day": c.day, "o": c.o, "c": c.c})
        .groupby("day")
        .agg({"o": "first", "c": "last"})
        .loc[dr.index]
    )
    e = (days.c - days.o).abs() / rng[dr.index]
    for name, w in (("wild", wild), ("other", ~wild)):
        print(
            f"  {name} days: start-to-end {e[w].median():.0%} of range, one-directional {np.mean(e[w] > 0.6):.0%}, sideways {np.mean(e[w] < 0.3):.0%}, closed up {np.mean(days.c[w] > days.o[w]):.0%}"
        )


if __name__ == "__main__":
    main()
