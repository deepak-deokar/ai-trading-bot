# ruff: noqa: E501
"""Statistics of how gold moves, 2014-2020, every value by year. No trades.

Definitions: docs/gold-behaviour.md. Usage:
PYTHONPATH=src .venv/bin/python scripts/gold_statistics.py
Writes docs/gold-statistics-by-year.md.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from study_xauusd_box_theory import load

from trading_bot.backtesting import behaviour as H

OUT = Path("docs/gold-statistics-by-year.md")
YEARS = range(2014, 2021)
SESSIONS = {
    "Asia 17-02": (0, 9),
    "London 02-08": (9, 15),
    "New York 08-12": (15, 19),
    "Afternoon 12-17": (19, 24),
}
LENGTHS = ((60, 90), (90, 120), (120, 180), (180, 240), (240, 360), (360, 9999))
LINES: list[str] = []


def title(text: str) -> None:
    LINES.extend(
        [
            "",
            f"### {text}",
            "",
            "| Statistic | Cases | Days | All | " + " | ".join(map(str, YEARS)) + " |",
            "|---|" + "---:|" * 10,
        ]
    )


def add(
    name: str, x: Any, year: Any, day: Any, how: str = "mean", kind: str = "$"
) -> list[float]:
    x, year = np.asarray(x, float), np.asarray(year)
    ok = np.isfinite(x)
    x, year, day = x[ok], year[ok], np.asarray(day)[ok]
    fn: Callable[[Any], float] = {
        "mean": np.mean,
        "median": np.median,
        "p80": lambda v: np.percentile(v, 80),
    }[how]
    out = [float(fn(x)) if len(x) else np.nan] + [
        float(fn(x[year == y])) if (year == y).sum() >= 10 else np.nan for y in YEARS
    ]
    show = (
        (lambda v: "-" if np.isnan(v) else f"{v:.0%}")
        if kind == "%"
        else (lambda v: "-" if np.isnan(v) else f"{v:.2f}")
    )
    LINES.append(
        f"| {name} | {len(x):,} | {len(np.unique(day)):,} | "
        + " | ".join(show(v) for v in out)
        + " |"
    )
    return out


def year_of(day: Any) -> Any:
    return (np.asarray(day) + 1).astype("datetime64[D]").astype("datetime64[Y]").astype(
        int
    ) + 1970


def stretches(c: Any, adr: Any, slot: Any, width: float) -> pd.DataFrame:
    """Quiet stretches of an hour or more, and what happens in the 4 hours after the breakout."""
    rows, n = [], len(c)
    starts = np.r_[0, np.flatnonzero(np.diff(c.day)) + 1]
    for s0, e0 in zip(starts, np.r_[starts[1:], n], strict=True):
        if not np.isfinite(adr[s0]) or e0 - s0 < 60:
            continue
        s = int(s0)
        while s < e0:
            hi, lo, b = c.h[s], c.low[s], s + 1
            while b < e0 and max(hi, c.h[b]) - min(lo, c.low[b]) <= width * adr[s]:
                hi, lo, b = max(hi, c.h[b]), min(lo, c.low[b]), b + 1
            if hi - lo > width * adr[s] or b - s < 4:
                s += 1
                continue
            row = {
                "minutes": (b - s) * 15,
                "width": (hi - lo) / adr[s],
                "broke": b < e0,
                "slot": slot[min(b, e0 - 1)],
                "day": c.day[s],
                "far": np.nan,
                "failed": np.nan,
                "back10": np.nan,
            }
            if b + 16 < e0:
                up = c.h[b] - hi > lo - c.low[b]
                top, bottom = c.h[b : b + 16].max(), c.low[b : b + 16].min()
                far, back = (top - hi, hi - bottom) if up else (lo - bottom, top - lo)
                row |= {
                    "far": far,
                    "failed": float(back >= hi - lo),
                    "back10": float(back >= 0.15 * adr[s]),
                }
            rows.append(row)
            s = b
    return pd.DataFrame(rows)


def main() -> None:
    mk = H.market(load(201401, 202012))
    c, a, n = mk.c, mk.atr1h, len(mk.c)
    year, slot = year_of(c.day), ((c.wall - H.DAY_START) % 1440) // 15
    g = (
        pd.DataFrame({"day": c.day, "o": c.o, "c": c.c, "h": c.h, "l": c.low, "n": 1})
        .groupby("day")
        .agg({"o": "first", "c": "last", "h": "max", "l": "min", "n": "sum"})
    )
    g = g[g.n > 60]
    rng = g.h - g.l
    normal = rng.rolling(20).mean().shift(1)
    adr = pd.Series(c.day).map(normal).to_numpy()

    title("Background")
    add("Daily range, median $", rng, year_of(g.index), g.index, "median")
    add("Hourly ATR, median $", a, year, c.day, "median")

    hr = (
        pd.DataFrame(
            {
                "day": c.day,
                "hr": slot // 4,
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
    hr["r"], hr["year"] = hr.h - hr.l, year_of(hr.day)
    title("1. High-low range of each New York hour, median $")
    for h, q in hr.groupby("hr"):
        add(f"{(h + 17) % 24:02d}:00", q.r, q.year, q.day, "median")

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

    def before(k: int) -> Any:
        m = np.full(n, np.nan)
        m[k:] = np.where(
            (c.day[k:] == c.day[:-k]) & (c.wall[k:] - c.wall[:-k] == 15 * k),
            c.c[k:] - c.c[:-k],
            np.nan,
        )
        return m

    m1 = before(4) / a
    title("2. How far price goes, $")
    for k, name in (
        (1, "15 min"),
        (2, "30 min"),
        (4, "1 hour"),
        (8, "2 hours"),
        (16, "4 hours"),
        (32, "8 hours"),
    ):
        i, up, dn, _ = ahead(k)
        far, y, d = np.maximum(up, dn), year[i], c.day[i]
        add(f"{name}: furthest, usual", far, y, d, "median")
        add(f"{name}: furthest, 1 in 5 above", far, y, d, "p80")
        add(f"{name}: up, usual", up, y, d, "median")
        add(f"{name}: up, 1 in 5 above", up, y, d, "p80")
        add(f"{name}: down, usual", dn, y, d, "median")
        add(f"{name}: down, 1 in 5 above", dn, y, d, "p80")
        w = slot[i] % k == k - 1
        add(f"{name}: furthest, usual, no overlap", far[w], y[w], d[w], "median")
        key = pd.Series(slot[i] * 10_000 + y)
        fair = far / pd.Series(far).groupby(key).transform("median").to_numpy()
        s = np.abs(m1[i])
        add(
            f"{name}: after a strong hour, $",
            far[s >= 1],
            y[s >= 1],
            d[s >= 1],
            "median",
        )
        add(
            f"{name}: after a strong hour, against the same clock time and year",
            fair[s >= 1],
            y[s >= 1],
            d[s >= 1],
            "median",
            "%",
        )

    title("3. After a large move: next period of the same length")
    for back, sizes in (
        (4, ((0.5, 1), (1, 2), (2, 3), (3, 99))),
        (16, ((1, 2), (2, 3), (3, 4), (4, 99))),
    ):
        mv = before(back)
        i, _, _, net = ahead(back)
        grid = slot[i] % back == back - 1
        for lo, hi in sizes:
            for label, extra in (("", np.ones(len(i), bool)), (", no overlap", grid)):
                s = np.abs(mv[i]) / a[i]
                w = (s >= lo) & (s < hi) & (net != 0) & extra
                on, y, d, at = (
                    net[w] * np.sign(mv[i][w]),
                    year[i][w],
                    c.day[i][w],
                    a[i][w],
                )
                nm = f"{back // 4}h move {lo}-{hi if hi < 99 else 'more'} ATR{label}"
                add(f"{nm}: continues", on > 0, y, d, kind="%")
                p, q = on > 0, on < 0
                add(f"{nm}: average continuation $", on[p], y[p], d[p])
                add(f"{nm}: average reversal $", -on[q], y[q], d[q])
                add(f"{nm}: average continuation, ATR", (on / at)[p], y[p], d[p])
                add(f"{nm}: average reversal, ATR", (-on / at)[q], y[q], d[q])
                add(f"{nm}: average result in the move's direction, ATR", on / at, y, d)
                ds = (
                    pd.DataFrame({"x": on / at, "d": d})
                    .groupby("d")
                    .x.agg(["sum", "count"])
                )
                se = np.sqrt(
                    ((ds["sum"] - (on / at).mean() * ds["count"]) ** 2).sum()
                ) / len(on)
                LINES[-1] = LINES[-1].replace(
                    "direction, ATR", f"direction, ATR (+-{1.96 * se:.2f})", 1
                )
    title(
        "3b. How long it lasts: followed until half the first move is given back, moves an hour or 4 hours apart"
    )
    ends = np.r_[np.flatnonzero(np.diff(c.day)), n - 1]
    for back, least in ((4, 1), (16, 2)):
        mv, legs, last = before(back), [], -1
        for k in np.flatnonzero(np.abs(mv) >= least * a):
            end = int(ends[np.searchsorted(ends, k)])
            if k <= last or end - k < 16:
                continue
            last, half = k + back, abs(mv[k]) / 2
            hh, ll = c.h[k + 1 : end + 1] - c.c[k], c.low[k + 1 : end + 1] - c.c[k]
            fav, bad = (hh, -ll) if mv[k] > 0 else (-ll, hh)
            j1 = int(np.argmax(fav >= half)) if (fav >= half).any() else 9999
            j2 = int(np.argmax(bad >= half)) if (bad >= half).any() else 9999
            if j1 == j2:
                legs.append((0, np.nan, np.nan, c.day[k]))
                continue
            res, j, run, other = (1, j1, fav, bad) if j1 < j2 else (2, j2, bad, fav)
            top, at = run[j], j
            for q in range(j + 1, len(run)):
                if -other[q] <= top - half:
                    break
                if run[q] > top:
                    top, at = run[q], q
            legs.append((res, (at + 1) * 15, top, c.day[k]))
        t = pd.DataFrame(legs, columns=["res", "minutes", "size", "day"])
        t["year"] = year_of(t.day)
        nm = f"{back // 4}h move of {least}+ ATR"
        add(f"{nm}: goes half as far again first", t.res == 1, t.year, t.day, kind="%")
        add(f"{nm}: gives half back first", t.res == 2, t.year, t.day, kind="%")
        for r, word in ((1, "continuation"), (2, "reversal")):
            q = t[t.res == r]
            add(f"{nm}: {word} size, usual $", q["size"], q.year, q.day, "median")
            add(
                f"{nm}: {word} length, usual minutes",
                q.minutes,
                q.year,
                q.day,
                "median",
            )

    title(
        "4. After quiet and wide periods (range in the lowest / highest fifth for that clock time)"
    )
    for back in (4, 8, 16, 32):
        hi, lo = (
            pd.Series(c.h).rolling(back).max().to_numpy(),
            pd.Series(c.low).rolling(back).min().to_numpy(),
        )
        whole = np.r_[
            np.full(back - 1, False), c.day[back - 1 :] == c.day[: n - back + 1]
        ] & np.isfinite(adr)
        rank = (
            pd.Series(np.where(whole, (hi - lo) / adr, np.nan))
            .groupby(slot)
            .rank(pct=True)
            .to_numpy()
        )
        for k in (4, 16):
            i, up, dn, _ = ahead(k)
            r = (up + dn) / adr[i]
            ratio = r / pd.Series(r).groupby(slot[i]).transform("median").to_numpy()
            out = (c.c[i] + up > hi[i]) | (c.c[i] - dn < lo[i])
            grid = slot[i] % max(back, k) == max(back, k) - 1
            for word, w in (("quiet", rank[i] <= 0.2), ("wide", rank[i] > 0.8)):
                y, d, nm = year[i], c.day[i], f"{back // 4}h {word}, next {k // 4}h"
                add(f"{nm}: range against usual", ratio[w], y[w], d[w], "median", "%")
                add(f"{nm}: big move", ratio[w] > 1.5, y[w], d[w], kind="%")
                add(f"{nm}: leaves the old range", out[w], y[w], d[w], kind="%")
                v = w & grid
                add(f"{nm}: big move, no overlap", ratio[v] > 1.5, y[v], d[v], kind="%")

    for width in (0.20, 0.10):
        q = stretches(c, adr, slot, width)
        q["year"], q["part"] = (
            year_of(q.day),
            pd.cut(q.slot, [-1, 35, 59, 75, 96], labels=False),
        )
        title(
            f"4b. Quiet stretches: an hour or more inside {width:.0%} of a normal day"
        )
        add(
            "How many a day",
            q.groupby("day").size(),
            year_of(np.unique(q.day)),
            np.unique(q.day),
        )
        add("Length, usual minutes", q.minutes, q.year, q.day, "median")
        add("Length, 1 in 5 above, minutes", q.minutes, q.year, q.day, "p80")
        add("Ends in a breakout the same day", q.broke, q.year, q.day, kind="%")
        for t0 in (60, 120, 180, 240):
            w = q[q.minutes >= t0]
            add(
                f"Still quiet an hour later, after {t0} min",
                w.minutes >= t0 + 60,
                w.year,
                w.day,
                kind="%",
            )
        b = q[q.far.notna()].copy()
        b["bin"] = pd.qcut(b.width, 5, labels=False)
        for col in ("failed", "back10"):
            b[col + "_fair"] = (
                b[col]
                - b.groupby(["bin", "part"])[col].transform("mean")
                + b[col].mean()
            )
        for lo_m, hi_m in LENGTHS:
            w = b[(b.minutes >= lo_m) & (b.minutes < hi_m)]
            nm = f"Quiet {lo_m}-{hi_m if hi_m < 9999 else 'more'} min"
            add(f"{nm}: failed", w.failed, w.year, w.day, kind="%")
            add(
                f"{nm}: failed, same width and session",
                w.failed_fair,
                w.year,
                w.day,
                kind="%",
            )
            add(
                f"{nm}: comes back 15% of a normal day",
                w.back10,
                w.year,
                w.day,
                kind="%",
            )
            add(
                f"{nm}: comes back 15%, same width and session",
                w.back10_fair,
                w.year,
                w.day,
                kind="%",
            )
            add(
                f"{nm}: width, share of normal day",
                w.width,
                w.year,
                w.day,
                "median",
                "%",
            )
            add(
                f"{nm}: distance past the edge in 4h, usual $",
                w.far,
                w.year,
                w.day,
                "median",
            )
        for z in range(5):
            w = b[b.bin == z]
            add(
                f"Width group {z + 1} of 5 (narrow to wide): failed",
                w.failed,
                w.year,
                w.day,
                kind="%",
            )

    hr["ratio"] = hr.r / hr.groupby("hr").r.transform(
        lambda z: z.rolling(20).mean().shift(1)
    )
    hr["abs"] = hr.day * 24 + hr.hr
    ok = hr.dropna(subset=["ratio"]).set_index("abs")
    busy = ok.ratio >= 1.5
    title("5. Busy hours (1.5 times the 20-day average of that clock hour)")
    add("Share of hours that are busy", busy, ok.year, ok.day, kind="%")
    for lag in (1, 2, 3, 4, 6, 8, 12, 24, 48, 120):
        r = ok.ratio.reindex(ok.index + lag).to_numpy()
        for word, w in (("busy", busy.to_numpy()), ("other", ~busy.to_numpy())):
            v = w & np.isfinite(r)
            add(
                f"{lag}h after a {word} hour: busy",
                r[v] >= 1.5,
                ok.year[v],
                ok.day[v],
                kind="%",
            )
            add(
                f"{lag}h after a {word} hour: range against average",
                r[v],
                ok.year[v],
                ok.day[v],
                "median",
                "%",
            )
    r = ok.ratio.reindex(ok.index + 1).to_numpy()
    for name, (x0, x1) in SESSIONS.items():
        for word, z in (("busy", busy.to_numpy()), ("other", ~busy.to_numpy())):
            v = z & np.isfinite(r) & (ok.hr >= x0).to_numpy() & (ok.hr < x1).to_numpy()
            add(
                f"{name}: next hour busy after a {word} hour",
                r[v] >= 1.5,
                ok.year[v],
                ok.day[v],
                kind="%",
            )

    ratio15 = pd.Series(c.h - c.low)
    ratio15 = (
        ratio15
        / ratio15.groupby(slot).transform(lambda z: z.rolling(20).mean().shift(1))
    ).to_numpy()
    same = np.r_[False, (c.day[1:] == c.day[:-1]) & (np.diff(c.wall) == 15)]
    streak = np.zeros(n, int)
    for k in range(1, n):
        streak[k] = (streak[k - 1] if same[k] else 0) + 1 if ratio15[k] >= 1.5 else 0
    title(
        "5b. After busy 15-minute candles in a row (each run counted once at each length)"
    )
    for m in (0, 1, 2, 3, 4, 5, 6, 8):
        k = np.flatnonzero(streak[:-1] == m)
        k = k[same[k + 1] & np.isfinite(ratio15[k + 1]) & np.isfinite(ratio15[k])]
        add(
            f"{m} in a row: next is busy",
            ratio15[k + 1] >= 1.5,
            year[k],
            c.day[k],
            kind="%",
        )
        add(
            f"{m} in a row: next range against average",
            ratio15[k + 1],
            year[k],
            c.day[k],
            "median",
            "%",
        )

    eff, up = (ok.c - ok.o).abs() / ok.r, ok.c > ok.o
    nxt = eff.reindex(ok.index + 1).to_numpy()
    sgn = np.sign(ok.c - ok.o)
    nsg = sgn.reindex(ok.index + 1).to_numpy()
    title(
        "6. Direction in busy, normal and quiet hours (one-directional: start to end over 60% of the range)"
    )
    for word, w in (
        ("Busy", busy),
        ("Normal", (ok.ratio > 0.7) & ~busy),
        ("Quiet", ok.ratio <= 0.7),
    ):
        y, d = ok.year[w], ok.day[w]
        add(f"{word} hours: one-directional", eff[w] > 0.6, y, d, kind="%")
        add(f"{word} hours: sideways (under 30%)", eff[w] < 0.3, y, d, kind="%")
        add(f"{word} hours: closed up", up[w], y, d, kind="%")
        v = w.to_numpy() & np.isfinite(nxt)
        add(
            f"Hour after a {word.lower()} hour: one-directional",
            nxt[v] > 0.6,
            ok.year[v],
            ok.day[v],
            kind="%",
        )
        v = w.to_numpy() & np.isfinite(nsg) & (nsg != 0) & (sgn.to_numpy() != 0)
        add(
            f"Hour after a {word.lower()} hour: same direction",
            nsg[v] == sgn.to_numpy()[v],
            ok.year[v],
            ok.day[v],
            kind="%",
        )

    dr = (rng / normal).dropna()
    wild, yy = dr >= 1.3, year_of(dr.index)
    title("7. Wild days (1.3 times the average range of the last 20 days)")
    add("Share of days that are wild", wild, yy, dr.index, kind="%")
    for lag in (1, 2, 5, 10):
        later = (rng[dr.index].shift(-lag) / normal[dr.index]).to_numpy()
        for word, w in (("wild", wild.to_numpy()), ("other", ~wild.to_numpy())):
            v = w & np.isfinite(later)
            add(
                f"{lag} days after a {word} day: wild",
                later[v] >= 1.3,
                yy[v],
                dr.index[v],
                kind="%",
            )
    e = ((g.c - g.o).abs() / rng)[dr.index]
    for word, w in (("Wild", wild), ("Other", ~wild)):
        add(f"{word} days: one-directional", e[w] > 0.6, yy[w], dr.index[w], kind="%")

    head = '# Gold statistics by year, 2014-2020\n\nMade by `scripts/gold_statistics.py`. Definitions: [gold-behaviour.md](gold-behaviour.md). $ an ounce, New York time. Cases overlap unless the row says otherwise. "-" means fewer than 10 cases.\n'
    OUT.write_text(head + "\n".join(LINES).rstrip() + "\n")


if __name__ == "__main__":
    main()
