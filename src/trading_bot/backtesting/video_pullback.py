"""4h trend leg, deep pullback, 15m turn (rules: tag before-cleanup, xauusd-video-pullback).

Sells are found by running the buy rules on negated prices. A signal at candle ``k``
uses only candles completed by the close of ``k``; the entry is the open of ``k + 1``.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from trading_bot.backtesting.box_theory import Candles
from trading_bot.backtesting.session_window import Array
from trading_bot.backtesting.trend_align import SERVER_SHIFT, WING, atr

MAX_WAIT = 96
ZONE_LOOK = 3


@dataclass(frozen=True)
class Setup:
    k: int  # signal candle (15m)
    direction: int
    kind: str  # "higher_low" or "shift"
    leg_start: float  # 4h low for buys, 4h high for sells (real prices)
    leg_end: float  # 4h high for buys, 4h low for sells: the target
    pull_low: float
    turn_low: float  # the higher low; equals pull_low for "shift"
    in_zone: bool
    k_high: int  # 15m candles where each point was made
    k_pull: int
    k_shift: int
    k_turn: int


@dataclass
class Funnel:
    legs: int = 0
    discount: int = 0
    shift: int = 0
    higher_low: int = 0


def swings(h: Array, low: Array) -> tuple[Array, Array]:
    """Candles above / below their two neighbours on each side."""
    n, w = len(h), WING
    hi = np.zeros(n, dtype=bool)
    lo = np.zeros(n, dtype=bool)
    mid = slice(w, n - w)
    hi[mid] = lo[mid] = True
    for a in [w - s for s in range(1, w + 1)] + [w + s for s in range(1, w + 1)]:
        b = n - 2 * w + a
        hi[mid] &= h[mid] > h[a:b]
        lo[mid] &= low[mid] < low[a:b]
    return hi, lo


def _side(c: Candles, d: int) -> tuple[Array, Array, Array]:
    return (c.h, c.low, c.c) if d > 0 else (-c.low, -c.h, -c.c)


def find_setups(
    base: Candles, h1: Candles, h4: Candles, entry_ok: Array
) -> tuple[list[Setup], Funnel]:
    out: list[Setup] = []
    fun = Funnel()
    for d in (1, -1):
        _one_side(base, h1, h4, entry_ok, d, out, fun)
    out.sort(key=lambda s: s.k)
    return out, fun


def _one_side(
    base: Candles,
    h1: Candles,
    h4: Candles,
    entry_ok: Array,
    d: int,
    out: list[Setup],
    fun: Funnel,
) -> None:
    bh, bl, bc = _side(base, d)
    fh, fl, _ = _side(h4, d)
    is_h, is_l = swings(fh, fl)
    highs, lows = np.flatnonzero(is_h), np.flatnonzero(is_l)
    b_hi, b_lo = swings(bh, bl)
    b_highs = np.flatnonzero(b_hi)
    end_time = base.wall + base.tf
    known_wall = h4.wall - SERVER_SHIFT + h4.tf  # completion of each 4h candle
    zones = _zones(h1, d)
    n = len(base)
    for a in range(1, len(highs)):
        i = highs[a]
        before = lows[lows < i]
        if len(before) < 2 or fh[i] <= fh[highs[a - 1]]:
            continue
        if fl[before[-1]] <= fl[before[-2]]:
            continue
        top, bottom = float(fh[i]), float(fl[before[-1]])
        known = int(np.searchsorted(end_time, known_wall[i + WING]))
        stop_at = n - 1
        if a + 1 < len(highs):
            stop_at = int(np.searchsorted(end_time, known_wall[highs[a + 1] + WING]))
        s0 = int(np.searchsorted(base.wall, h4.wall[i] - SERVER_SHIFT))
        s1 = int(np.searchsorted(base.wall, h4.wall[i] - SERVER_SHIFT + h4.tf))
        k_top = s0 + int(np.argmax(bh[s0:s1]))
        fun.legs += 1
        low_wall = h4.wall[before[-1]] - SERVER_SHIFT
        _walk(
            (bh, bl, bc), b_highs, b_lo, zones, entry_ok, d, base, top, bottom,
            k_top, known, min(stop_at, n - 1), int(low_wall), out, fun,
        )  # fmt: skip


def _walk(
    px: tuple[Array, Array, Array],
    b_highs: Array,
    b_lo: Array,
    zones: tuple[Array, Array, Array, Array],
    entry_ok: Array,
    d: int,
    base: Candles,
    top: float,
    bottom: float,
    k_top: int,
    known: int,
    end: int,
    low_wall: int,
    out: list[Setup],
    fun: Funnel,
) -> None:
    h, low, c = px
    mid = (top + bottom) / 2
    pull, k_pull, k_shift, done = float(low[k_top]), k_top, -1, False
    seen = [False, False, False]

    def add(k: int, kind: str, turn: float, k_turn: int) -> None:
        zl, zh, z_from, z_known = zones
        ok = (zl <= pull) & (zh >= pull) & (zl < mid)
        ok &= (z_from >= low_wall) & (z_from < base.wall[k_top])
        ok &= z_known <= base.wall[k] + base.tf
        a, b = (bottom, top) if d > 0 else (-bottom, -top)
        out.append(
            Setup(
                k, d, kind, a, b, d * pull, d * turn, bool(ok.any()),
                k_top, k_pull, k_shift, k_turn,
            )
        )  # fmt: skip

    for k in range(k_top + 1, end):
        if h[k] > top or low[k] < bottom:
            break
        if low[k] < pull:
            pull, k_pull, k_shift, done = float(low[k]), k, -1, False
            continue
        if pull >= mid:
            continue
        if not seen[0]:
            seen[0] = True
            fun.discount += 1
        if k_shift < 0:
            q = int(np.searchsorted(b_highs, min(k_pull, k - WING + 1))) - 1
            if q < 0 or b_highs[q] <= k_top or c[k] <= h[b_highs[q]]:
                continue
            k_shift = k
            fun.shift += not seen[1]
            seen[1] = True
            if k >= known and entry_ok[k]:
                add(k, "shift", pull, k_pull)
            continue
        j = k - WING
        if done or j <= k_shift or k - k_shift > MAX_WAIT or not b_lo[j]:
            continue
        if low[j] > pull and k >= known and entry_ok[k]:
            done = True
            fun.higher_low += not seen[2]
            seen[2] = True
            add(k, "higher_low", float(low[j]), j)


def _zones(h1: Candles, d: int) -> tuple[Array, Array, Array, Array]:
    """1h down candles followed by a strong rise: low, high, start, known-from time."""
    h, low, c = _side(h1, d)
    o = h1.o * d
    a = atr(h1)
    n = len(h1)
    known = np.full(n, np.iinfo(np.int64).max)
    start = h1.wall - SERVER_SHIFT
    for s in range(ZONE_LOOK, 0, -1):
        hit = np.zeros(n, dtype=bool)
        hit[:-s] = c[s:] >= h[:-s] + a[:-s]
        hit &= c < o
        idx = np.flatnonzero(hit)
        known[idx] = start[idx + s] + h1.tf
    keep = known < np.iinfo(np.int64).max
    return low[keep], h[keep], start[keep], known[keep]
