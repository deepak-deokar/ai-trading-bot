# ruff: noqa: E501
"""How gold moves: sizes, speed and probabilities, 2014-2020. A description, not a trade test.

Usage: PYTHONPATH=src .venv/bin/python scripts/describe_gold_behaviour.py
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from study_xauusd_box_theory import load

from trading_bot.backtesting import behaviour as H

SESSIONS = {
    "Asia 18-02": range(0, 32),
    "London 02-08": range(32, 60),
    "New York 08-12": range(60, 76),
    "Afternoon 12-16": range(76, 92),
}


def share(ok: Any, day: Any, year: Any) -> str:
    """Probability with a 95% range (days as units) and the lowest and highest year."""
    ok = np.asarray(ok, dtype=float)
    d = (
        pd.DataFrame({"x": ok, "d": np.asarray(day)})
        .groupby("d")
        .x.agg(["sum", "count"])
    )
    p = d["sum"].sum() / d["count"].sum()
    se = np.sqrt(((d["sum"] - p * d["count"]) ** 2).sum()) / d["count"].sum()
    y = pd.Series(ok).groupby(np.asarray(year)).mean()
    return f"{p:.1%} (+-{1.96 * se:.1%}) years {y.min():.0%}-{y.max():.0%} n={len(ok)}"


def main() -> None:
    bars = load(201401, 202012)
    mk = H.market(bars)
    f = H.features(mk, bars["ask_close"] - bars["bid_close"])
    c, a = mk.c, mk.atr1h
    slot = ((c.wall - H.DAY_START) % 1440) // 15
    year = (c.day + 1).astype("datetime64[D]").astype("datetime64[Y]").astype(
        int
    ) + 1970
    g = (
        pd.DataFrame({"day": c.day, "h": c.h, "l": c.low, "n": 1})
        .groupby("day")
        .agg({"h": "max", "l": "min", "n": "sum"})
    )
    g = g[g.n > 60]
    rng = g.h - g.l
    adr = rng.rolling(20).mean().shift(1)
    base = pd.Series(c.day).map(adr).to_numpy()
    print(
        "normal day $ by year",
        rng.groupby(
            (g.index.to_numpy() + 1)
            .astype("datetime64[D]")
            .astype("datetime64[Y]")
            .astype(int)
            + 1970
        )
        .median()
        .round(1)
        .to_dict(),
    )

    print("\n1. AVERAGE HOURLY RANGE, % of a normal day, by New York hour")
    hr = (
        pd.DataFrame(
            {"day": c.day, "hour": (c.wall % 1440) // 60, "h": c.h, "l": c.low}
        )
        .groupby(["day", "hour"])
        .agg({"h": "max", "l": "min"})
    )
    hr = ((hr.h - hr.l) / hr.index.get_level_values(0).map(adr)).dropna().groupby(
        "hour"
    ).mean() * 100
    print({int(k): round(float(v), 1) for k, v in hr.items()})
    for what, pos in (("high", "idxmax"), ("low", "idxmin")):
        s = pd.Series(c.h if what == "high" else c.low)
        at = slot[getattr(s.groupby(c.day), pos)().loc[g.index].to_numpy()]
        print(
            f"day's {what} made in",
            {k: f"{np.isin(at, list(r)).mean():.0%}" for k, r in SESSIONS.items()},
        )

    print(
        "\n2. HOW FAR from any moment, % of a normal day (median, 1 in 5 more than, 1 in 20 more than)"
    )
    n = len(c)
    ahead: dict[int, Any] = {}
    for hours in (1, 2, 4):
        k = hours * 4
        i = np.arange(n - k)
        i = i[
            (c.day[i + k] == c.day[i])
            & (c.wall[i + k] - c.wall[i] == k * 15)
            & np.isfinite(base[i])
            & (a[i] > 0)
        ]
        ahead[k] = i
        up = np.lib.stride_tricks.sliding_window_view(c.h[1:], k).max(1)[i] - c.c[i]
        dn = c.c[i] - np.lib.stride_tricks.sliding_window_view(c.low[1:], k).min(1)[i]
        for name, v in (
            ("end to end", np.abs(c.c[i + k] - c.c[i])),
            ("furthest one way", np.maximum(up, dn)),
            ("against you", np.maximum(dn, 0)),
        ):
            print(
                f"{hours}h {name}",
                np.round(np.percentile(v / base[i], [50, 80, 95]) * 100, 0),
            )
        print(
            "   after a quiet / busy last hour, median furthest move:",
            [
                round(float(np.median((np.maximum(up, dn) / base[i])[q])) * 100, 0)
                if q.any()
                else None
                for q in (
                    f["activity 1h"].to_numpy()[i] < 0.7,
                    f["activity 1h"].to_numpy()[i] > 1.5,
                )
            ],
        )

    print("\n3. AFTER A MOVE: chance the next stretch goes the same way")
    for back, name in ((1, "15m"), (4, "1h"), (16, "4h")):
        move = np.full(n, np.nan)
        move[back:] = (c.c[back:] - c.c[:-back]) / a[back:]
        for lo, hi in ((0.5, 1), (1, 2), (2, 3), (3, 99)):
            for k in (4, 16):
                i = ahead[k]
                m = move[i]
                q = i[(np.abs(m) >= lo) & (np.abs(m) < hi)]
                nxt = c.c[q + k] - c.c[q]
                q, nxt = q[nxt != 0], nxt[nxt != 0]
                if len(q) > 300:
                    print(
                        f"{name} move of {lo}-{hi} ATR, next {k // 4}h:",
                        share(np.sign(nxt) == np.sign(move[q]), c.day[q], year[q]),
                    )
    move = np.full(n, np.nan)
    move[4:] = (c.c[4:] - c.c[:-4]) / a[4:]
    i = ahead[4]
    q = i[np.abs(move[i]) >= 1]
    same = np.sign(c.c[q + 4] - c.c[q]) == np.sign(move[q])
    for k, r in SESSIONS.items():
        w = np.isin(slot[q], list(r))
        print("  1h move >=1 ATR,", k, share(same[w], c.day[q][w], year[q][w]))
    act = f["activity 1h"].to_numpy()[q]
    for name, w in (("busy", act > 1.5), ("quiet", act < 1.0)):
        print("  1h move >=1 ATR,", name, share(same[w], c.day[q][w], year[q][w]))

    print(
        "\n3b. TURNING BACK in $ an ounce: next hour, measured from 2 minutes after the close"
    )
    mid, wall = (bars["bid_open"] + bars["ask_open"]) / 2, mk.wall
    i0 = np.minimum(c.i1[i] + 2, len(mid) - 1)
    i1 = np.minimum(np.searchsorted(wall, wall[i0] + 60), len(mid) - 1)
    back = -(mid[i1] - mid[i0]) * np.sign(move[i])
    ok = (wall[i1] - wall[i0] < 70) & (wall[i0] - c.wall[i] < 25) & (back != 0)
    busy1, size1 = f["activity 1h"].to_numpy()[i] > 1.5, np.abs(move[i])
    for name, w in (
        ("0.5+ ATR", size1 >= 0.5),
        ("1+ ATR", size1 >= 1),
        ("1+ ATR, busy", (size1 >= 1) & busy1),
    ):
        v, dd, yy = back[w & ok], c.day[i][w & ok], year[i][w & ok]
        ds = pd.DataFrame({"x": v, "d": dd}).groupby("d").x.agg(["sum", "count"])
        se = np.sqrt(((ds["sum"] - v.mean() * ds["count"]) ** 2).sum()) / len(v)
        print(
            name,
            "turned back",
            share(v > 0, dd, yy),
            f"average {v.mean():+.3f} (+-{1.96 * se:.3f}) typical move {np.median(np.abs(v)):.2f}",
        )
        print(
            "   by year",
            {int(z): round(float(v[yy == z].mean()), 3) for z in np.unique(yy)},
        )

    print(
        "\n4. PULLBACK after a 4h move of 2+ ATR that is at its 4h high/low (first such moment, then wait)"
    )
    m4 = np.full(n, np.nan)
    m4[16:] = c.c[16:] - c.c[:-16]
    hi16, lo16 = (
        pd.Series(c.h).rolling(16).max().to_numpy(),
        pd.Series(c.low).rolling(16).min().to_numpy(),
    )
    rows, busy = [], -1
    ends = np.r_[np.flatnonzero(np.diff(c.day)), n - 1]
    for k in np.flatnonzero(
        (np.abs(m4) >= 2 * a) & (c.day == np.r_[np.full(16, -1), c.day[:-16]])
    ):
        d = 1 if m4[k] > 0 else -1
        top = hi16[k] if d > 0 else -lo16[k]
        start = lo16[k] if d > 0 else -hi16[k]
        if k <= busy or top - d * c.c[k] > 0.25 * a[k]:
            continue
        end = int(ends[np.searchsorted(ends, k)])
        size, deep, res = top - start, 0.0, "neither"
        for j in range(k + 1, end + 1):
            best, worst = (c.h[j], c.low[j]) if d > 0 else (-c.low[j], -c.h[j])
            deep = max(deep, (top - worst) / size)
            if deep >= 1:
                res = "gave it all back"
                break
            if best > top + 0.1 * a[k]:
                res = "went on"
                break
        busy = j if end > k else k
        rows.append(
            (res, deep, (j - k) * 15 if end > k else 0, c.day[k], year[k], end - k, k)
        )
    p = pd.DataFrame(rows, columns=["res", "deep", "min", "day", "year", "left", "k"])
    p = p[p.left >= 16]
    for r in ("went on", "gave it all back", "neither"):
        print(
            r,
            share(p.res == r, p.day, p.year),
            "median minutes",
            p[p.res == r]["min"].median(),
        )
    w = p[p.res == "went on"].deep
    print(
        "pullback of those that went on: median, 80%, 95%:",
        w.quantile([0.5, 0.8, 0.95]).round(2).tolist(),
    )
    for x in (0.25, 0.5, 0.75):
        v = p[p.deep >= x]
        print(
            f"pulled back at least {x:.0%}: then made a new extreme",
            share(v.res == "went on", v.day, v.year),
        )

    for lim in (0.25, 0.5, 0.75):
        print(
            f"pulled back {lim:.0%}+:",
            p[p.deep >= lim].res.value_counts(normalize=True).round(3).to_dict(),
        )
    fair = []
    for k, day0 in zip(p.k, p.day, strict=True):
        d, end, half = (
            np.sign(m4[k]),
            int(ends[np.searchsorted(ends, k)]) + 1,
            abs(m4[k]) / 2,
        )
        above, below = (
            c.h[k + 1 : end] - c.c[k] >= half,
            c.c[k] - c.low[k + 1 : end] >= half,
        )
        go, turn = (above, below) if d > 0 else (below, above)
        first_go, first_turn = (
            int(np.argmax(z)) if z.any() else 10**6 for z in (go, turn)
        )
        if first_go != first_turn:
            fair.append((first_go < first_turn, day0, year[k]))
    x3 = np.array(fair)
    print(
        "from the extreme, half the move further before half given back (chance 50%)",
        share(x3[:, 0], x3[:, 1], x3[:, 2]),
    )

    print("\n5. QUIET AND WILD DAYS")
    r = (rng / adr).dropna()
    yest, dy = r.shift(1).loc[r.index[1:]], r.iloc[1:]
    yr = (dy.index.to_numpy() + 1).astype("datetime64[D]").astype(
        "datetime64[Y]"
    ).astype(int) + 1970
    for name, big in (
        ("wild (1.3x normal)", dy > 1.3),
        ("quiet (under 0.7x)", dy < 0.7),
    ):
        print("any day", name, share(big, dy.index, yr))
        for w_name, w in (
            ("after a quiet day", yest < 0.7),
            ("after a wild day", yest > 1.3),
        ):
            print("  ", w_name, share(big[w], dy.index[w], yr[w.to_numpy()]))
    early = (
        pd.DataFrame({"day": c.day, "h": c.h, "l": c.low})[slot < 32]
        .groupby("day")
        .agg({"h": "max", "l": "min"})
    )
    late = (
        pd.DataFrame({"day": c.day, "h": c.h, "l": c.low})[slot >= 32]
        .groupby("day")
        .agg({"h": "max", "l": "min"})
    )
    e, t = (
        ((early.h - early.l) / adr).loc[r.index],
        ((late.h - late.l) / adr).loc[r.index],
    )
    cut = e.quantile([0.2, 0.8])
    print(
        "rest-of-day range (% of normal) after calm / middle / busy Asia:",
        [
            round(float(t[z].median()) * 100)
            for z in (e < cut[0.2], (e >= cut[0.2]) & (e <= cut[0.8]), e > cut[0.8])
        ],
    )
    wk = (r.index.to_numpy() + 4) % 7
    print(
        "median range by weekday Mon-Fri:",
        [round(float(r[wk == z].median()) * 100) for z in range(5)],
    )

    print("\n6. UP OR DOWN FIRST from any moment, 4h or 16:45 limits")
    o = H.outcomes(mk)
    good = np.isfinite(base[o.k])
    for s, size in enumerate(H.STOPS):
        for h, hold in enumerate(("4h", "16:45")):
            how, mins = o.how[good][:, :, s, h], o.minutes[good][:, :, s, h]
            print(
                f"stop {size} ATR, {hold}:",
                " | ".join(
                    f"{b} target {np.mean(how[:, x] == 1):.0%} stop {np.mean(how[:, x] == 0):.0%} neither {np.mean(how[:, x] == 2):.0%}, minutes to target {np.median(mins[:, x][how[:, x] == 1]):.0f}, to stop {np.median(mins[:, x][how[:, x] == 0]):.0f}"
                    for x, b in enumerate(("buy", "sell"))
                ),
            )
    print("1h ATR as % of normal day", round(float(np.nanmedian(a / base)) * 100, 1))


if __name__ == "__main__":
    main()
