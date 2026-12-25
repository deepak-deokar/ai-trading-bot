"""Swings, states and coin-flip gold. Definitions: docs/gold-volatility.md."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from trading_bot.backtesting.behaviour import Market
from trading_bot.backtesting.box_theory import DAY_START
from trading_bot.backtesting.conditions import BUSY, Frame, prior_mean
from trading_bot.backtesting.session_window import Array

QUIET, NORMAL, HIGH, SUSTAINED = 0, 1, 2, 3
STATES = ("quiet", "normal", "high", "sustained high")
ALIVE = (15, 30, 60, 120, 240)


def coin_flip(
    bars: dict[str, Array], rng: np.random.Generator, block: int = 1
) -> dict[str, Array]:
    """The same 1-minute bars, each block of minutes mirrored with chance one half."""
    mid = {
        p: (bars[f"bid_{p}"] + bars[f"ask_{p}"]) / 2
        for p in ("open", "high", "low", "close")
    }
    before = np.r_[mid["open"][0], mid["close"][:-1]]
    group = np.unique(bars["minute_utc"] // (60 * block), return_inverse=True)[1]
    sign = rng.choice([-1.0, 1.0], int(group[-1]) + 1)[group]
    close = mid["open"][0] + np.cumsum(sign * (mid["close"] - before))
    start = np.r_[mid["open"][0], close[:-1]]
    up, down = mid["high"] - before, mid["low"] - before
    new = {
        "open": start + sign * (mid["open"] - before),
        "high": start + np.where(sign > 0, up, -down),
        "low": start + np.where(sign > 0, down, -up),
        "close": close,
    }
    out = {k: v for k, v in bars.items() if not k.startswith(("bid", "ask"))}
    return out | {f"{s}_{p}": v for p, v in new.items() for s in ("bid", "ask")}


def states(f: Frame) -> tuple[Array, Array]:
    """Volatility state (-1 unknown) and busy candles in a row at every close."""
    c = f.c
    hi = pd.Series(c.h).rolling(4).max().to_numpy()
    lo = pd.Series(c.low).rolling(4).min().to_numpy()
    whole = np.r_[np.zeros(3, bool), f.together(3)[: f.n - 3]]
    size = np.where(whole, hi - lo, np.nan)
    ratio = size / prior_mean(size, f.slot)
    out = np.full(f.n, -1)
    out[ratio <= 0.7] = QUIET
    out[(ratio > 0.7) & (ratio < BUSY)] = NORMAL
    out[ratio >= BUSY] = HIGH
    joined = np.r_[np.zeros(4, bool), f.together(4)[: f.n - 4]]
    earlier = np.r_[np.full(4, np.nan), ratio[:-4]]
    out[(ratio >= BUSY) & joined & (earlier >= BUSY)] = SUSTAINED
    run, linked = np.zeros(f.n, dtype=int), np.r_[False, f.together(1)[:-1]]
    for i in range(1, f.n):
        if f.busy[i] >= BUSY:
            run[i] = 1 + (run[i - 1] if linked[i] else 0)
    return out, run


def swings(mk: Market, atr: Array, size: float) -> pd.DataFrame:
    """Confirmed moves of one trading day after another.

    ``atr`` is per minute, as known at that minute's close. ``begin`` and ``top`` are
    the minutes of a move's extremes, ``back`` is the distance that ends it.
    """
    price: list[float] = mk.mid["close"].tolist()
    known: list[float] = atr.tolist()
    day = (mk.wall - DAY_START) // 1440
    first = np.r_[0, np.flatnonzero(np.diff(day)) + 1]
    rows: list[tuple[Any, ...]] = []
    for a, b in zip(first.tolist(), [*first[1:].tolist(), len(price)], strict=True):
        r = known[a] * size
        if not r > 0:
            continue
        hi = lo = a
        way, at, unit, begin = 0, a, r, a
        for i in range(a, b):
            p = price[i]
            if way >= 0 and p > price[hi]:
                hi = i
            if way <= 0 and p < price[lo]:
                lo = i
            if way >= 0 and p <= price[hi] - r:
                if way:
                    rows.append((at, begin, hi, i, 1, unit, True))
                r = known[i] * size
                way, at, begin, lo, unit = -1, i, hi, i, r
            elif way <= 0 and p >= price[lo] + r:
                if way:
                    rows.append((at, begin, lo, i, -1, unit, True))
                r = known[i] * size
                way, at, begin, hi, unit = 1, i, lo, i, r
        if way:
            rows.append((at, begin, hi if way > 0 else lo, b - 1, way, unit, False))
    names = ["confirmed", "begin", "top", "end", "d", "back", "ended"]
    return pd.DataFrame(rows, columns=names)


def pullbacks(mk: Market, t: pd.DataFrame) -> Array:
    """Largest step back between each move's start and its furthest point."""
    x = mk.mid["close"]
    out = np.zeros(len(t))
    for n, (a, b, d) in enumerate(zip(t.begin, t.top, t.d, strict=True)):
        path = x[a : b + 1] * d
        out[n] = float((np.maximum.accumulate(path) - path).max())
    return out
