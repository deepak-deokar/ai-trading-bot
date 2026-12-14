"""Matching trends on several timeframes (rules: tag before-cleanup, xauusd-trend-align).

Every value is known at the close of the 15-minute candle it is attached to: higher
timeframes contribute only candles that have already completed.
"""

from __future__ import annotations

import numpy as np

from trading_bot.backtesting.box_theory import (
    ATR_N,
    DAY_START,
    Candles,
    build_candles,
    ema,
)
from trading_bot.backtesting.session_window import Array

FAST, SLOW, WING = 20, 50, 2
SERVER_SHIFT = 1440 - DAY_START  # 17:00 New York becomes 00:00, as on MT5 charts
SWING_STOP_N = 10


def higher_candles(bars: dict[str, Array], tf: int, wall: Array) -> Candles:
    """Candles whose slots start at 17:00 New York (``wall`` is then shifted)."""
    return build_candles(bars, tf, wall + SERVER_SHIFT)


def ema_trend(c: Candles) -> Array:
    fast, slow = ema(c.c, FAST), ema(c.c, SLOW)
    up = (fast > slow) & (c.c > slow)
    down = (fast < slow) & (c.c < slow)
    out = up.astype(int) - down.astype(int)
    out[:SLOW] = 0
    return np.asarray(out)


def swing_trend(c: Candles) -> Array:
    n, w = len(c), WING
    is_high = np.zeros(n, dtype=bool)
    is_low = np.zeros(n, dtype=bool)
    mid = slice(w, n - w)
    is_high[mid] = True
    is_low[mid] = True
    for s in range(1, w + 1):
        for a in (w - s, w + s):
            b = n - 2 * w + a
            is_high[mid] &= c.h[mid] > c.h[a:b]
            is_low[mid] &= c.low[mid] < c.low[a:b]
    out = np.zeros(n, dtype=int)
    h1 = h2 = l1 = l2 = np.nan  # older, newer
    for i in range(w, n):
        j = i - w  # this swing becomes known now
        if is_high[j]:
            h1, h2 = h2, c.h[j]
        if is_low[j]:
            l1, l2 = l2, c.low[j]
        out[i] = int(h2 > h1 and l2 > l1) - int(h2 < h1 and l2 < l1)
    return out


TRENDS = {"ema": ema_trend, "swing": swing_trend}


def on_base(base: Candles, higher: Candles, side: Array) -> Array:
    """Trend of the last higher candle completed by each base candle's close."""
    done = higher.wall - SERVER_SHIFT + higher.tf
    j = np.searchsorted(done, base.wall + base.tf, side="right") - 1
    return np.where(j >= 0, side[np.clip(j, 0, None)], 0).astype(int)


def atr(c: Candles) -> Array:
    prev = np.concatenate((c.c[:1], c.c[:-1]))
    tr = np.maximum(c.h, prev) - np.minimum(c.low, prev)
    total = np.cumsum(np.concatenate(([0.0], tr)))
    out = np.full(len(c), np.nan)
    out[ATR_N - 1 :] = (total[ATR_N:] - total[:-ATR_N]) / ATR_N
    return out


def signals(c: Candles, agreed: Array, kind: str) -> Array:
    """+1 / -1 at candles whose close gives an entry, given the agreed direction."""
    prev = np.concatenate(([0], agreed[:-1]))
    if kind == "align":
        return np.asarray(np.where((agreed != 0) & (prev != agreed), agreed, 0))
    if kind != "pullback":
        raise ValueError(kind)
    gap = c.c - ema(c.c, FAST)
    before = np.concatenate(([0.0], gap[:-1]))
    cross = (gap * agreed > 0) & (before * agreed <= 0)
    cross[0] = False
    return np.asarray(np.where((agreed != 0) & cross, agreed, 0))
