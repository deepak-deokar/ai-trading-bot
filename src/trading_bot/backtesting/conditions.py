"""Events, conditions and what gold did next. Definitions: docs/gold-conditions.md.

Conditions use only candles completed by the event; everything after it is in columns
whose names start with a horizon in minutes.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from trading_bot.backtesting.behaviour import Market
from trading_bot.backtesting.box_theory import DAY_START
from trading_bot.backtesting.session_window import Array

HORIZONS = (15, 30, 60, 120, 240)
NEAR, QUIET_WIDTH, BUSY, FIRST = 0.25, 0.20, 1.5, 200


def prior_mean(x: Array, slot: Array, days: int = 20) -> Array:
    """Average of the same clock slot on the days before (never the day itself)."""
    s = pd.Series(x).groupby(slot)
    return np.asarray(
        s.transform(lambda v: v.rolling(days, min_periods=10).mean().shift(1))
    )


def past_rank(x: Array, first: int = FIRST) -> Array:
    """Share of earlier values below each value; nan for the first ones."""
    out = np.full(len(x), np.nan)
    seen: list[float] = []
    for i, v in enumerate(x):
        if not np.isfinite(v):
            continue
        j = int(np.searchsorted(seen, v))
        if len(seen) >= first:
            out[i] = j / len(seen)
        seen.insert(j, float(v))
    return out


def third(x: Array) -> Array:
    r = past_rank(x)
    return np.where(np.isfinite(r), np.minimum(np.floor(r * 3), 2), -1).astype(int)


class Frame:
    """Everything known at each 15-minute close, plus the windows after it."""

    def __init__(self, mk: Market) -> None:
        self.mk, c = mk, mk.c
        self.c, self.n, self.atr = c, len(c), mk.atr1h
        self.slot = ((c.wall - DAY_START) % 1440) // 15
        self.after = (c.wall + 15 - DAY_START) % 1440
        self.year = (c.day + 1).astype("datetime64[D]").astype("datetime64[Y]").astype(
            int
        ) + 1970
        frame = pd.DataFrame({"day": c.day, "h": c.h, "l": c.low, "n": 1})
        by_day = frame.groupby("day")
        g = by_day.agg({"h": "max", "l": "min", "n": "sum"})
        g = g[g.n > 60]
        normal = (g.h - g.l).rolling(20).mean().shift(1)
        self.normal_day = pd.Series(c.day).map(normal).to_numpy()
        self.day_high = by_day.h.cummax().to_numpy()
        self.day_low = by_day.l.cummin().to_numpy()
        size = c.h - c.low
        self.busy = size / prior_mean(size, self.slot)
        self.ahead = {m: self._ahead(m // 15) for m in HORIZONS}

    def together(self, k: int) -> Array:
        """Is candle i + k in the same day with no gap in between?"""
        c, ok = self.c, np.zeros(self.n, bool)
        ok[: self.n - k] = (c.day[k:] == c.day[:-k]) & (
            c.wall[k:] - c.wall[:-k] == 15 * k
        )
        return ok

    def _ahead(self, k: int) -> pd.DataFrame:
        c, ok = self.c, self.together(k)
        cols = {}
        view = np.lib.stride_tricks.sliding_window_view
        for name, x, best, at in (
            ("high", c.h, np.max, np.argmax),
            ("low", c.low, np.min, np.argmin),
        ):
            win = view(x[1:], k)
            v, when = np.full(self.n, np.nan), np.full(self.n, np.nan)
            v[: len(win)], when[: len(win)] = best(win, axis=1), at(win, axis=1)
            cols[name], cols[name + "_min"] = v, (when + 1) * 15
        close = np.full(self.n, np.nan)
        close[: self.n - k] = c.c[k:]
        out = pd.DataFrame(cols | {"close": close})
        out[~ok] = np.nan
        out["usual"] = prior_mean((out.high - out.low).to_numpy(), self.slot)
        return out

    def change(self, a: int, b: int = 0) -> Array:
        """Close b candles ago minus close a candles ago (days may differ)."""
        out = np.full(self.n, np.nan)
        out[a:] = self.c.c[a - b : self.n - b] - self.c.c[: self.n - a]
        return out

    def follow(self, k: Array, d: Array) -> pd.DataFrame:
        """What came after events at candles ``k`` in directions ``d``."""
        k, d = np.asarray(k, dtype=int), np.asarray(d, dtype=int)
        c, out = self.c, {}
        for m in HORIZONS:
            w = self.ahead[m].iloc[k].reset_index(drop=True)
            usual = w.usual.to_numpy()
            move = (w.close.to_numpy() - c.c[k]) * d
            up, down = w.high.to_numpy() - c.c[k], c.c[k] - w.low.to_numpy()
            fore, back = np.where(d > 0, up, down), np.where(d > 0, down, up)
            ok = np.isfinite(move) & (usual > 0)
            state = np.where(move >= NEAR * usual, 1.0, 0.0)
            state = np.where(move <= -NEAR * usual, -1.0, state)
            fore_min = np.where(d > 0, w.high_min, w.low_min)
            back_min = np.where(d > 0, w.low_min, w.high_min)
            for name, v in (
                ("state", state),
                ("move", move),
                ("move_u", move / usual),
                ("forward", np.maximum(fore, 0)),
                ("back", np.maximum(back, 0)),
                ("range_u", (w.high - w.low).to_numpy() / usual),
                ("forward_min", fore_min),
                ("back_min", back_min),
            ):
                out[f"{m}_{name}"] = np.where(ok, v, np.nan)
        return pd.DataFrame(out)

    def known(self, k: Array, d: Array) -> pd.DataFrame:
        """Conditions shared by every kind of event."""
        k, d = np.asarray(k, dtype=int), np.asarray(d, dtype=int)
        c, a = self.c, self.atr
        rng = np.maximum(c.h - c.low, 1e-9)
        spot = (c.c - self.day_low) / np.maximum(self.day_high - self.day_low, 1e-9)
        where = (c.c - c.low) / rng
        return pd.DataFrame(
            {
                "k": k,
                "d": d,
                "day": c.day[k],
                "year": self.year[k],
                "hour": self.after[k] // 60,
                "session": np.searchsorted([540, 900, 1140], self.after[k], "right"),
                "atr": a[k],
                "volatility": a[k] / self.normal_day[k],
                "body": d * (c.c - c.o)[k] / a[k],
                "closed_at": np.where(d > 0, where[k], 1 - where[k]),
                "candle_size": self.busy[k],
                "trend_side": (d * self.mk.trend4h[k] > 0).astype(int),
                "place": np.where(d > 0, spot[k], 1 - spot[k]),
                "place_raw": spot[k],
                "day_used": ((self.day_high - self.day_low) / self.normal_day)[k],
            }
        )


def strong_moves(f: Frame, back: int, least: float) -> pd.DataFrame:
    """Separated moves of ``least`` ATR or more over ``back`` candles."""
    c, move = f.c, f.change(back)
    same = np.r_[np.zeros(back, bool), f.together(back)[: f.n - back]]
    size = np.abs(move) / f.atr
    ok = same & (size >= least) & np.isfinite(f.normal_day) & (f.after > 0)
    keep: list[int] = []
    last = -back
    for i in np.flatnonzero(ok):
        if i >= last + back:
            keep.append(int(i))
            last = int(i)
    k = np.array(keep, dtype=int)
    d = np.sign(move[k]).astype(int)
    t = f.known(k, d)
    t["size"] = size[k]
    t["last_part"] = d * f.change(1)[k] / np.abs(move[k])
    path = pd.Series(np.abs(f.change(1))).rolling(back).sum().to_numpy()
    t["straight"] = np.abs(move[k]) / path[k]
    t["before_4h"] = d * f.change(back + 16, back)[k] / f.atr[k]
    t["before_day"] = d * f.change(back + 92, back)[k] / f.atr[k]
    top = pd.Series(c.h).rolling(16).max().shift(back).to_numpy()[k]
    low = pd.Series(c.low).rolling(16).min().shift(back).to_numpy()[k]
    t["beyond"] = np.where(d > 0, c.c[k] > top, c.c[k] < low).astype(int)
    return pd.concat([t, f.follow(k, d)], axis=1)


def breakouts(f: Frame) -> pd.DataFrame:
    c, rows = f.c, []
    starts = np.r_[0, np.flatnonzero(np.diff(c.day)) + 1]
    for s0, e0 in zip(starts, np.r_[starts[1:], f.n], strict=True):
        band = QUIET_WIDTH * f.normal_day[s0]
        if not np.isfinite(band) or e0 - s0 < 60:
            continue
        s = int(s0)
        while s < e0:
            hi, lo, b = c.h[s], c.low[s], s + 1
            while b < e0 and max(hi, c.h[b]) - min(lo, c.low[b]) <= band:
                hi, lo, b = max(hi, c.h[b]), min(lo, c.low[b]), b + 1
            if hi - lo > band or b - s < 4:
                s += 1
                continue
            if b < e0 and s >= 17:
                rows.append((b, s, hi, lo, 1 if c.h[b] - hi > lo - c.low[b] else -1))
            s = b
    k, began, top, low, d = (np.array(v) for v in zip(*rows, strict=True))
    t = f.known(k, d)
    t["quiet_min"] = (k - began) * 15
    t["width"] = (top - low) / f.normal_day[k]
    t["before_4h"] = d * (c.c[began - 1] - c.c[began - 17]) / f.atr[k]
    t["edge"], t["far_edge"] = np.where(d > 0, top, low), np.where(d > 0, low, top)
    t = pd.concat([t, f.follow(k, d)], axis=1)
    for m in HORIZONS:
        w = f.ahead[m].iloc[k].reset_index(drop=True)
        edge, far = t.edge.to_numpy(), t.far_edge.to_numpy()
        touched = np.where(d > 0, w.low <= far, w.high >= far)
        beyond = (w.close.to_numpy() - edge) * d > 0
        v = np.where(touched, -1.0, np.where(beyond, 1.0, 0.0))
        t[f"{m}_break"] = np.where(np.isfinite(t[f"{m}_state"]), v, np.nan)
    return t


def busy_runs(f: Frame, length: int) -> pd.DataFrame:
    """Runs of busy candles at the moment they reach ``length``."""
    c, streak = f.c, np.zeros(f.n, dtype=int)
    joined = np.r_[False, f.together(1)[:-1]]
    for i in range(1, f.n):
        if f.busy[i] >= BUSY:
            streak[i] = 1 + (streak[i - 1] if joined[i] else 0)
    k = np.flatnonzero((streak == length) & (f.after > 0) & np.isfinite(f.normal_day))
    net = c.c[k] - c.o[k - length + 1]
    k, net = k[net != 0], net[net != 0]
    way = np.sign(c.c - c.o)
    d = np.sign(net).astype(int)
    t = f.known(k, d)
    t["same_way"] = np.all([way[k - j] == d for j in range(length)], axis=0).astype(int)
    t["size"] = np.abs(net) / f.atr[k]
    return pd.concat([t, f.follow(k, d)], axis=1)


def every_moment(f: Frame) -> pd.DataFrame:
    """The baseline: every 15-minute close, facing the last hour's direction."""
    d = np.nan_to_num(np.sign(f.change(4)))
    k = np.flatnonzero((d != 0) & np.isfinite(f.normal_day) & (f.after > 0))
    return pd.concat([f.known(k, d[k]), f.follow(k, d[k])], axis=1)


# ---------------------------------------------------------------- comparison
def compare(
    y: Array, group: Array, day: Array, controls: list[Array]
) -> tuple[float, float]:
    """Difference between group 1 and group 0 with the controls held equal, and its
    standard error with days as independent units."""
    g = np.asarray(group, dtype=float)
    parts: list[Any] = [np.ones(len(g))]
    for c in controls:
        parts += [(c == v).astype(float) for v in np.unique(c)[1:]]
    x = np.column_stack(parts)
    rest = g - x @ np.linalg.lstsq(x, g, rcond=None)[0]
    full = np.column_stack([g, x])
    err = y - full @ np.linalg.lstsq(full, y, rcond=None)[0]
    top = float((rest**2).sum())
    if top < 1e-9:
        return float("nan"), float("nan")
    s = np.bincount(np.unique(day, return_inverse=True)[1], rest * err)
    return float((rest * y).sum() / top), float(np.sqrt((s**2).sum()) / top)
