"""The video's simple 15-minute plan (rules: docs/xauusd-zone-plan-plan.md).

``find_ranges`` follows the structure (breaks and shifts by candle close).
``zone_of`` draws the entry zone, ``swept`` and ``inner_swing`` check liquidity, and
``walk`` simulates one trade minute by minute. Buys run on negated prices.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from trading_bot.backtesting.box_theory import Candles, Prices, lots_for
from trading_bot.backtesting.session_window import Array

SWEEP_LOOK, SWEEP_NEAR = 96, 4
THROUGH, STOP_ATR, TARGET_R = 0.05, 0.1, 3.0
PULLBACK_ATR = 3.0


@dataclass(frozen=True)
class Range:
    """One trend range, as known after the close of candle ``known``."""

    direction: int  # -1: sell the top of a downtrend range, +1: buy the bottom
    known: int  # candle whose close broke structure
    end: int  # candle whose close replaced this range (or the last candle)
    k_start: int  # candle of the real high (sell) / low (buy)
    start: float  # its price
    shift: bool  # made by a trend change rather than a continuation


@dataclass(frozen=True)
class Side:
    """Prices as seen by a seller: for buys everything is negated."""

    o: Array
    h: Array
    low: Array
    c: Array

    @classmethod
    def of(cls, c: Candles, direction: int) -> Side:
        if direction < 0:
            return cls(c.o, c.h, c.low, c.c)
        return cls(-c.o, -c.low, -c.h, -c.c)


def find_ranges(c: Candles, atr: Array) -> list[Range]:
    out: list[Range] = []
    n = len(c)
    d = -1  # arbitrary start; the first breaks set it right
    s = Side.of(c, d)
    k_top, k_low = 0, 0
    top, low = float(s.h[0]), float(s.low[0])
    pulled = False
    known, was_shift = 0, False

    def close_range(k: int) -> None:
        out.append(Range(d, known, k, k_top, -d * top, was_shift))

    for k in range(1, n):
        if s.c[k] > top:  # shift: the trend turns
            close_range(k)
            k_ext = k_top + int(np.argmin(s.low[k_top : k + 1]))
            d = -d
            s = Side.of(c, d)
            k_top, top = k_ext, float(s.h[k_ext])
            k_low = k_top + int(np.argmin(s.low[k_top : k + 1]))
            low, pulled, known, was_shift = float(s.low[k_low]), False, k, True
            continue
        if not pulled:
            if s.low[k] < low:
                k_low, low = k, float(s.low[k])
            elif s.h[k] >= low + PULLBACK_ATR * atr[k]:
                pulled = True
            continue
        if s.c[k] < low:  # break of structure: the trend goes on
            close_range(k)
            k_top = k_low + int(np.argmax(s.h[k_low : k + 1]))
            top = float(s.h[k_top])
            k_low = k_top + int(np.argmin(s.low[k_top : k + 1]))
            low, pulled, known, was_shift = float(s.low[k_low]), False, k, False
    close_range(n - 1)
    return out


def zone_of(s: Side, atr: Array, r: Range, method: str) -> float | None:
    """The zone's near edge in seller's prices; None while it is not finished."""
    k, top = r.k_start, float(s.h[r.k_start])
    if method == "candle":
        j = k
        while j > 0 and s.c[j] <= s.o[j] and k - j < SWEEP_NEAR:
            j -= 1
        return float(s.low[j : k + 1].min()) if s.c[j] > s.o[j] else float(s.low[k])
    if method != "pause":
        raise ValueError(method)
    for j in range(k, r.known + 1):
        if s.c[j] < top - atr[j]:
            return float(s.low[k : max(j, k + 1)].min())
    return None


def swept(s: Side, swing: Array, k: int, known: int) -> bool:
    """Did the high at ``k`` poke above an earlier untouched high and fall back?"""
    first = max(0, k - SWEEP_LOOK)
    last = min(known, k + SWEEP_NEAR)
    back = float(s.c[k : last + 1].min())
    before = float("-inf")  # highest price from the candidate to 4 candles before k
    for j in range(k - SWEEP_NEAR, first - 1, -1):
        level = float(s.h[j])
        if swing[j] and j + 2 <= k and level >= before and back < level < s.h[k]:
            return True
        before = max(before, level)
    return False


def inner_swing(s: Side, swing: Array, k_start: int, k: int, edge: float) -> bool:
    """A swing high made inside the drop, below the zone, known after candle k."""
    lo = s.low[k_start : k + 1]
    k_low = k_start + int(np.argmin(lo))
    j = np.flatnonzero(swing[k_start + 1 : min(k_low, k - 1)]) + k_start + 1
    return bool((s.h[j] < edge).any())


def directions(ranges: list[Range], n: int) -> Array:
    """Trend known at each candle's close."""
    out = np.zeros(n, dtype=int)
    for r in ranges:
        out[r.known : r.end + 1] = r.direction
    return out


def find_turn(
    s: Side, swing_low: Array, k_touch: int, last: int, top: float, back: int
) -> int:
    """Seller's view: after the touch, the first candle closing below the last swing
    low made before the highest point so far. ``back`` candles before the touch may
    hold that swing. -1 if none by ``last`` or if price passes ``top`` first."""
    a = max(0, k_touch - back)
    k_high = a + int(np.argmax(s.h[a : k_touch + 1]))
    for k in range(k_touch, min(last, len(s.c) - 1) + 1):
        if s.h[k] > top:
            return -1
        if s.h[k] >= s.h[k_high]:
            k_high = k
        j = np.flatnonzero(swing_low[a : min(k_high, k - 1)])
        if len(j) and s.c[k] < s.low[a + int(j[-1])]:
            return k
    return -1


def candle_turn(s: Side, k_touch: int, last: int, top: float) -> int:
    """Seller's view: the first candle closing below the low of the one before."""
    for k in range(k_touch, min(last, len(s.c) - 1) + 1):
        if s.h[k] > top:
            return -1
        if s.c[k] < s.low[k - 1]:
            return k
    return -1


# ---------------------------------------------------------------- execution
@dataclass(frozen=True)
class Trade:
    direction: int
    entry_min: int
    exit_min: int
    entry: float
    stop: float
    target: float
    exit: float
    lots: float
    pnl: float
    reason: str


def limit_fill(px: Prices, d: int, level: float, a: int, b: int) -> int:
    """First minute in [a, b) that trades $0.05 through a limit order; -1 if none."""
    hit = (
        px.bid_h[a:b] >= level + THROUGH if d < 0 else px.ask_l[a:b] <= level - THROUGH
    )
    j = np.flatnonzero(hit)
    return a + int(j[0]) if len(j) else -1


def walk(
    px: Prices,
    d: int,
    i: int,
    flat: int,
    entry: float,
    stop: float,
    target: float,
    risk_usd: float,
) -> Trade | None:
    """Hold from minute ``i`` (stop can be hit at once, the target only later) until
    stop, target or the first minute at or after the flat time."""
    dist = (entry - stop) * d
    if dist <= 0 or flat <= i:
        return None
    lots = lots_for(risk_usd, dist, px.slip)
    if lots < 0.01:
        return None
    if d < 0:
        bad, good = px.ask_h[i:flat] >= stop, px.ask_l[i:flat] <= target
        opens = px.ask_o
    else:
        bad, good = px.bid_l[i:flat] <= stop, px.bid_h[i:flat] >= target
        opens = px.bid_o
    good = good.copy()
    good[0] = False
    jb = int(np.argmax(bad)) if bad.any() else 10**9
    jg = int(np.argmax(good)) if good.any() else 10**9
    if jb <= jg and jb < 10**9:
        x, why = i + jb, "stop"
        level = stop if jb == 0 else d * min(d * stop, d * float(opens[x]))
        out = level - d * px.slip
    elif jg < 10**9:
        x, why, out = i + jg, "target", target
    else:
        x, why = min(flat, len(opens) - 1), "16:45"
        out = float(opens[x]) - d * px.slip
    paid = entry + d * px.slip
    pnl = (out - paid) * d * 100 * lots - px.comm_per_lot * lots
    return Trade(d, i, x, entry, stop, target, out, lots, pnl, why)
