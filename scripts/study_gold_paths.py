# ruff: noqa: E501
"""Paths, state changes and entry timing. Rules: docs/gold-behaviour.md, third question.

Usage: PYTHONPATH=src .venv/bin/python scripts/study_gold_paths.py counts|find|check
``check`` opens 2021-2023 and only for what ``find`` passed. 2024 and later are refused.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from study_xauusd_box_theory import load
from study_xauusd_day_trend import adx

from trading_bot.backtesting import behaviour as H
from trading_bot.backtesting.trend_align import SERVER_SHIFT, higher_candles

OUT = Path.home() / "TradingData/gold-paths.json"
STOP_ATR, STEP, WAIT = 1.5, 1 / 3, 120
PATHS, CHANGES = (
    ("sudden after quiet", "steady", "choppy"),
    ("sideways to trending", "tight to wide", "strong to slowing"),
)
TIMING = ("on a pullback", "on confirmation")
Cuts = dict[str, float]


def world(first: int, last: int) -> dict[str, Any]:
    if last > 202312:
        raise ValueError(
            "2024 needs an exceptional result first; 2025-2026 are never opened"
        )
    bars = load(first, last)
    mk = H.market(bars)
    return {
        "bars": bars,
        "mk": mk,
        "keep": first // 100 + (first % 100 > 1),
        "day": (mk.wall - H.DAY_START) // 1440,
    }


def year_of(day: Any) -> Any:
    return (day + 1).astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970


def allowed(w: dict[str, Any], close_min: Any) -> tuple[Any, Any, Any]:
    """Entry minute, 16:45 minute and whether a trade may start after each closing minute."""
    mk = w["mk"]
    i = np.minimum(close_min + 1, len(mk.wall) - 1)
    after = (mk.wall[close_min] + 1 - H.DAY_START) % 1440
    flat = np.minimum(H.flat_minute(mk, w["day"][close_min]), len(mk.wall) - 1)
    ok = (
        (after >= H.FIRST_CLOSE)
        & (after <= H.LAST_CLOSE)
        & (mk.wall[i] - mk.wall[close_min] <= 5)
        & (flat - i > 60)
    )
    return i, flat, ok & (year_of(w["day"][close_min]) >= w["keep"])


def path_events(w: dict[str, Any], cuts: Cuts) -> pd.DataFrame:
    mk = w["mk"]
    ev, close = H.events(mk), mk.mid["close"]
    first = np.searchsorted(w["day"], w["day"][ev.at])
    i, flat, ok = allowed(w, ev.at)
    rows = []
    for a, j, d, atr, m0 in zip(
        ev.start, ev.at, ev.direction, ev.atr, first, strict=True
    ):
        steps = close[np.unique(np.r_[np.arange(a, j, 5), j])]
        total = float(np.abs(np.diff(steps)).sum())
        straight = abs(float(steps[-1] - steps[0])) / total if total > 0 else 1.0
        sudden = False
        if j - 135 >= m0:
            before = slice(j - 135, j - 15)
            quiet = (
                float(mk.mid["high"][before].max() - mk.mid["low"][before].min())
                <= 1.25 * atr
            )
            sudden = quiet and (close[j] - close[j - 15]) * d >= 2 / 3 * atr
        rows.append((straight, sudden, (mk.wall[j] - mk.wall[a])))
    t = (
        pd.DataFrame(rows, columns=["straight", "sudden", "minutes"])
        .assign(i=i, flat=flat, d=ev.direction, atr=ev.atr)[ok]
        .reset_index(drop=True)
    )
    cut = cuts.setdefault("straight", float(t.straight[~t.sudden].median()))
    t["group"] = np.where(
        t.sudden, PATHS[0], np.where(t.straight > cut, PATHS[1], PATHS[2])
    )
    return t


def change_events(w: dict[str, Any], cuts: Cuts) -> dict[str, pd.DataFrame]:
    mk, c = w["mk"], w["mk"].c
    n, x, a = len(c), c.c, mk.atr1h
    i, flat, ok = allowed(w, c.i1 - 1)
    ok &= np.isfinite(a) & (np.arange(n) >= 100)

    def back(v: Any, k: int) -> Any:
        return np.r_[np.full(k, np.nan), v[:-k]]

    def table(change: Any, same: Any, d: Any) -> pd.DataFrame:
        use = (change | same) & ok & (d != 0) & np.isfinite(d)
        return pd.DataFrame(
            {
                "i": i[use],
                "flat": flat[use],
                "d": d[use].astype(int),
                "atr": a[use],
                "change": change[use],
            }
        )

    h1 = higher_candles(w["bars"], 60, mk.wall)
    v = np.nan_to_num(adx(h1), nan=-1)
    fire, held, armed, run = np.zeros(len(v), bool), np.zeros(len(v), bool), False, 0
    for q in range(len(v)):
        run = run + 1 if v[q] >= 25 else 0
        fire[q], held[q] = armed and run > 0, run > 12
        armed = v[q] < 20 and v[q] >= 0 or (armed and run == 0)
    done = h1.wall - SERVER_SHIFT + 60
    q = np.searchsorted(done, c.wall + 15)
    on = (q < len(done)) & (done[np.minimum(q, len(done) - 1)] == c.wall + 15)
    q = np.minimum(q, len(done) - 1)
    out = {CHANGES[0]: table(on & fire[q], on & held[q], np.sign(x - back(x, 16)))}

    hi, lo = (
        back(pd.Series(c.h).rolling(16).max().to_numpy(), 1),
        back(pd.Series(c.low).rolling(16).min().to_numpy(), 1),
    )
    d = (x > hi).astype(int) - (x < lo).astype(int)
    fresh = (d != 0) & (back(d.astype(float), 1) == 0)
    wide = (hi - lo) / a
    cut = cuts.setdefault("tight", float(np.nanquantile(wide[ok], 0.25)))
    out[CHANGES[1]] = table(fresh & (wide <= cut), fresh & (wide > cut), d)

    big = back(x, 4) - back(x, 16)
    d3 = np.sign(big)
    strong, lately = np.abs(big) >= 2 * a, d3 * (x - back(x, 4))
    slow, on_it = strong & (lately < 0.25 * a), strong & (lately >= 0.5 * a)

    def begins(z: Any) -> Any:
        return z & ~np.r_[False, z[:-1]]

    out[CHANGES[2]] = table(begins(slow), begins(on_it), np.nan_to_num(d3))
    return out


def trade(mk: H.Market, t: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for i, flat, d, atr in zip(t.i, t.flat, t.d, t.atr, strict=True):
        size = STOP_ATR * atr
        a, b = H.follow(mk, i, flat, d, size), H.follow(mk, i, flat, -d, size)
        rows.append(
            (
                a[0],
                a[1],
                a[2],
                b[0],
                b[1],
                b[2],
                (mk.mid["open"][flat] - mk.mid["open"][i]) * d,
            )
        )
    r = pd.DataFrame(
        rows,
        columns=[
            "g_with",
            "n_with",
            "h_with",
            "g_against",
            "n_against",
            "h_against",
            "end",
        ],
        index=t.index,
    )
    t = pd.concat([t, r], axis=1)
    t["score"] = t.g_with - t.g_against
    return t


def later(mk: H.Market, t: pd.DataFrame, better: bool) -> pd.DataFrame:
    """The same events entered a third of an ATR better or later, within two hours."""
    rows = []
    for i, flat, d, atr in zip(t.i, t.flat, t.d, t.atr, strict=True):
        start = float(mk.mid["open"][i])
        level = start - d * STEP * atr if better else start + d * STEP * atr
        end = min(i + WAIT, flat)
        up = level > start
        hit = mk.mid["high"][i:end] >= level if up else mk.mid["low"][i:end] <= level
        j = i + int(np.argmax(hit)) + 1
        if not hit.any() or j >= flat - 1:
            rows.append((0.0, np.nan, -1))
            continue
        jump = float(
            mk.mid["open"][j - 1]
        )  # a price that jumped past the level fills there
        fill = max(level, jump) if up else min(level, jump)
        r = H.follow(mk, j, flat, d, STOP_ATR * atr, fill)
        rows.append(r[:3])
    return pd.DataFrame(rows, columns=["g", "n", "h"], index=t.index)


def slope(y: Any, g: Any, year: Any, day: Any) -> tuple[float, float, Any]:
    """Group minus the rest within each year, t with days as units, and each day's part."""
    f = pd.DataFrame({"y": y, "g": np.asarray(g, float), "year": year})
    x = (f.g - f.groupby("year").g.transform("mean")).to_numpy()
    z = (f.y - f.groupby("year").y.transform("mean")).to_numpy()
    b = float((x * z).sum() / (x**2).sum())
    s = np.bincount(day, x * (z - b * x))
    return b, float((x * z).sum() / np.sqrt((s**2).sum())), np.bincount(day, x * z)


def tell(t: pd.DataFrame, net: str, how: str) -> dict[str, Any]:
    v, y = t[net].dropna(), t.year[t[net].notna()]
    h = t[how][t[net].notna()]
    return {
        "trades": len(v), "per_10": round(float(v.mean()) * 300, 1), "target": round(float((h == H.TARGET).mean()), 3), "stop": round(float((h == H.STOP).mean()), 3),
        "target_when_decided": round(float((h == H.TARGET).sum() / max((h != H.TIME).sum(), 1)), 3), "years": {int(k): round(float(q) * 300, 1) for k, q in v.groupby(y).mean().items()},
    }  # fmt: skip


def study(w: dict[str, Any], cuts: Cuts) -> list[dict[str, Any]]:
    mk = w["mk"]
    paths = trade(mk, path_events(w, cuts))
    sets = [(n, paths, (paths.group == n).to_numpy()) for n in PATHS]
    sets += [
        (n, trade(mk, t), t.change.to_numpy())
        for n, t in change_events(w, cuts).items()
    ]
    all_days = np.unique(w["day"])
    res, parts = [], []

    def day_id(t: pd.DataFrame) -> Any:
        return np.searchsorted(all_days, w["day"][t.i])

    for name, t, g in sets:
        t["year"] = year_of(w["day"][t.i.to_numpy()])
        b, score, part = slope(t.score.to_numpy(), g, t.year.to_numpy(), day_id(t))
        side = "with" if b > 0 else "against"
        mine, rest = t[g], t[~g]
        parts.append(np.pad(part, (0, len(all_days) - len(part))))
        res.append(
            {
                "what": name,
                "n": len(mine),
                "days": len(np.unique(day_id(mine))),
                "others": len(rest),
                "t": score,
                "side": side,
                "difference": b,
                "right_at_end": [
                    round(float((q.end > 0).mean()), 3) for q in (mine, rest)
                ],
                "with": tell(mine, "n_with", "h_with"),
                "against": tell(mine, "n_against", "h_against"),
                "others_with": tell(rest, "n_with", "h_with"),
                "others_against": tell(rest, "n_against", "h_against"),
            }
        )
    for name, better in zip(TIMING, (True, False), strict=True):
        r = later(mk, paths, better)
        diff = (r.g - paths.g_with).to_numpy()
        part = np.bincount(day_id(paths), diff, minlength=len(all_days))
        cnt = np.bincount(day_id(paths), minlength=len(all_days))
        spread = np.sqrt(((part - diff.mean() * cnt) ** 2).sum())
        parts.append(part)
        q = tell(paths.assign(n=r.n, h=r.h), "n", "h")
        res.append(
            {
                "what": name,
                "n": len(paths),
                "days": int((cnt > 0).sum()),
                "t": float(diff.sum() / spread),
                "side": "with",
                "difference": float(diff.mean()),
                "filled": round(float(r.n.notna().mean()), 3),
                "with": q,
                "at_once": tell(paths, "n_with", "h_with"),
                "right_at_end": [round(float((paths.end > 0).mean()), 3)],
            }
        )
    z = np.array(parts)
    flips = np.random.default_rng(11).choice([-1.0, 1.0], (4000, z.shape[1]))
    best = np.abs(flips @ z.T / np.sqrt((z**2).sum(1))).max(1)
    for q in res:
        q["beats"] = float((best < abs(q["t"])).mean())
        mine = q[q["side"]]
        good = sum(v > 0 for v in mine["years"].values())
        q["passed"] = bool(
            q["beats"] >= 0.95
            and mine["per_10"] > 0
            and good >= 5
            and (q["what"] not in TIMING or q["t"] > 0)
        )
    return res


def main() -> None:
    mode = sys.argv[1]
    cuts: Cuts = {}
    if mode == "counts":
        w = world(201401, 202012)
        print(
            path_events(w, cuts)
            .groupby("group")
            .agg(
                n=("d", "size"),
                minutes=("minutes", "median"),
                straight=("straight", "median"),
            )
        )
        for name, t in change_events(w, cuts).items():
            print(name, t.change.value_counts().to_dict())
        print(cuts)
        return
    if mode == "find":
        res = study(world(201401, 202012), cuts)
        OUT.write_text(json.dumps({"cuts": cuts, "found": res}, indent=1) + "\n")
    elif mode == "check":
        saved = json.loads(OUT.read_text())
        names = [q["what"] for q in saved["found"] if q["passed"]]
        if not names:
            raise SystemExit("nothing passed on 2014-2020, so 2021-2023 stays closed")
        res = [
            q for q in study(world(202010, 202312), saved["cuts"]) if q["what"] in names
        ]
        OUT.write_text(json.dumps(saved | {"checked": res}, indent=1) + "\n")
    else:
        raise SystemExit(__doc__)
    for q in res:
        print(json.dumps(q))


if __name__ == "__main__":
    main()
