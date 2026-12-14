"""Box-theory breakout scalping on XAUUSD (rules: tag before-cleanup, xauusd-box-theory).

Pieces:
  * ``build_candles``  1/3/5/15-minute mid candles on the New York clock, with tick
    volume and the 1-minute index range of each candle;
  * ``find_events``    box lifecycle and breakouts (one box at a time, frozen until
    the first close beyond its buffer or 30 candles), with every filter recorded
    on the event so variants only switch filters on or off;
  * ``simulate``       one trade on the 1-minute bid/ask bars: stop, target or
    trailing stop, false-breakout exit, 20-candle and 16:45 time exits;
  * ``Prices``         fill prices for a cost scenario (recorded spread, raw
    account, no costs, or everything doubled).
Only completed candles are used for signals; entries are at the next candle's open.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from trading_bot.backtesting.session_window import Array

LOOKBACK, ATR_N, MAX_WIDTH_ATR = 20, 14, 3.0
TOUCH_ATR, MIN_TOUCHES_GAP, BUFFER_ATR = 0.2, 2, 0.1
VOL_MULT, BODY_MIN, EXPIRY = 1.5, 0.5, 30
RETEST_WINDOW, STOP_BUF_ATR, ATR_STOP, TRAIL_ATR = 5, 0.1, 1.5, 1.5
MAX_HOLD, EMA_N, TREND_TF = 20, 50, 15
DAY_START = 17 * 60  # trading day starts 17:00 New York
LAST_ENTRY = 16 * 60 + 30
FLAT_AT = 16 * 60 + 45


# ---------------------------------------------------------------- candles
@dataclass(frozen=True)
class Candles:
    tf: int
    wall: Array  # candle start, New York wall-clock minutes since epoch
    day: Array  # trading-day number
    o: Array
    h: Array
    low: Array
    c: Array
    v: Array
    i0: Array  # 1-minute index range [i0, i1)
    i1: Array

    def __len__(self) -> int:
        return len(self.o)

    def clock(self, k: int) -> int:
        """Minutes after midnight New York at the candle's start."""
        return int(self.wall[k] % 1440)


def ny_wall_minutes(minute_utc: Array) -> Array:
    ts = pd.to_datetime(minute_utc, unit="s", utc=True).tz_convert("America/New_York")
    naive = ts.tz_localize(None).to_numpy().astype("datetime64[m]")
    return np.asarray(naive.astype(np.int64), dtype=np.int64)


def build_candles(
    bars: dict[str, Array], tf: int, wall: Array | None = None
) -> Candles:
    wall = ny_wall_minutes(bars["minute_utc"]) if wall is None else wall
    slot = wall // tf
    cut = np.flatnonzero(np.diff(slot)) + 1
    i0 = np.concatenate(([0], cut))
    i1 = np.concatenate((cut, [len(slot)]))
    mid_o = (bars["bid_open"] + bars["ask_open"]) / 2
    mid_h = (bars["bid_high"] + bars["ask_high"]) / 2
    mid_l = (bars["bid_low"] + bars["ask_low"]) / 2
    mid_c = (bars["bid_close"] + bars["ask_close"]) / 2
    ticks = bars.get("tick_count", np.ones(len(slot)))
    start_wall = slot[i0] * tf
    return Candles(
        tf=tf,
        wall=start_wall,
        day=(start_wall - DAY_START) // 1440,
        o=mid_o[i0],
        h=np.maximum.reduceat(mid_h, i0),
        low=np.minimum.reduceat(mid_l, i0),
        c=mid_c[i1 - 1],
        v=np.add.reduceat(ticks.astype(float), i0),
        i0=i0,
        i1=i1,
    )


def ema(x: Array, n: int) -> Array:
    out = np.empty_like(x)
    a = 2.0 / (n + 1)
    acc = x[0]
    for i, v in enumerate(x):
        acc = a * v + (1 - a) * acc
        out[i] = acc
    return out


# ---------------------------------------------------------------- boxes
@dataclass(frozen=True)
class Event:
    k: int  # breakout candle
    direction: int
    box_high: float
    box_low: float
    atr: float
    vol_ok: bool
    body_ok: bool
    trend_ok: bool
    retest_k: int  # candle whose close confirms the retest, -1 if none


@dataclass
class BoxStats:
    boxes: int = 0
    expired: int = 0
    breakouts: int = 0
    notes: dict[str, int] = field(default_factory=dict)


def _windows_ok(
    cd: Candles, plain: bool, cross_day: bool = False, chunk: int = 200_000
) -> tuple[Array, ...]:
    """For each candle t: box high/low, ATR and average volume from the candles
    before t (same day only), and whether a box is valid there."""
    n = len(cd)
    prev_c = np.concatenate(([np.nan], cd.c[:-1]))
    same = np.concatenate(([False], cd.day[1:] == cd.day[:-1]))
    if cross_day:
        same = np.concatenate(([False], np.ones(n - 1, dtype=bool)))
    tr = np.where(
        same,
        np.maximum.reduce(
            [cd.h - cd.low, np.abs(cd.h - prev_c), np.abs(cd.low - prev_c)]
        ),
        cd.h - cd.low,
    )
    bh = np.full(n, np.nan)
    bl = np.full(n, np.nan)
    atr = np.full(n, np.nan)
    vavg = np.full(n, np.nan)
    valid = np.zeros(n, dtype=bool)
    lb = LOOKBACK
    for a in range(lb, n, chunk):
        b = min(n, a + chunk)
        t = np.arange(a, b)
        hw = sliding_window_view(cd.h, lb)[t - lb]
        lw = sliding_window_view(cd.low, lb)[t - lb]
        hi, lo = hw.max(1), lw.min(1)
        at = sliding_window_view(tr, ATR_N)[t - ATR_N].mean(1)
        va = sliding_window_view(cd.v, lb)[t - lb].mean(1)
        same_day = (cd.day[t - lb] == cd.day[t]) | cross_day
        bh[t], bl[t], atr[t], vavg[t] = hi, lo, at, va
        if plain:
            valid[t] = same_day
            continue
        near_h = hw >= (hi - TOUCH_ATR * at)[:, None]
        near_l = lw <= (lo + TOUCH_ATR * at)[:, None]
        span_h = (lb - 1 - np.argmax(near_h[:, ::-1], 1)) - np.argmax(near_h, 1)
        span_l = (lb - 1 - np.argmax(near_l[:, ::-1], 1)) - np.argmax(near_l, 1)
        valid[t] = (
            same_day
            & (hi - lo <= MAX_WIDTH_ATR * at)
            & (span_h >= MIN_TOUCHES_GAP)
            & (span_l >= MIN_TOUCHES_GAP)
            & (at > 0)
        )
    return bh, bl, atr, vavg, valid


def trend_side(cd: Candles, trend: Candles) -> Array:
    """+1 / -1 if the last completed 15-minute close is above / below its EMA 50,
    known at the close of each execution candle."""
    e = ema(trend.c, EMA_N)
    side = np.sign(trend.c - e)
    trend_end = trend.wall + trend.tf  # completion time
    close_time = cd.wall + cd.tf
    j = np.searchsorted(trend_end, close_time, side="right") - 1
    out = np.where(j >= EMA_N, side[np.clip(j, 0, None)], 0)
    return out.astype(int)


def find_events(
    cd: Candles, trend: Array, plain: bool = False, cross_day: bool = False
) -> tuple[list[Event], BoxStats]:
    """cross_day: boxes, ATR and volume averages may use earlier days' candles
    (the breakout must still come on the box's checking day)."""
    bh, bl, atr, vavg, valid = _windows_ok(cd, plain, cross_day)
    stats = BoxStats()
    events: list[Event] = []
    n = len(cd)
    t = LOOKBACK
    while t < n:
        if not valid[t]:
            t += 1
            continue
        hi, lo, a = bh[t], bl[t], atr[t]
        stats.boxes += 1
        k, end = t, min(n, t + EXPIRY)
        hit = -1
        while k < end and cd.day[k] == cd.day[t]:
            if cd.c[k] > hi + BUFFER_ATR * a or cd.c[k] < lo - BUFFER_ATR * a:
                hit = k
                break
            k += 1
        if hit < 0:
            stats.expired += 1
            t = k  # look for a new box from the candle after expiry
            continue
        d = 1 if cd.c[hit] > hi else -1
        rng = cd.h[hit] - cd.low[hit]
        body = abs(cd.c[hit] - cd.o[hit])
        events.append(
            Event(
                k=hit,
                direction=d,
                box_high=float(hi),
                box_low=float(lo),
                atr=float(a),
                vol_ok=bool(cd.v[hit] > VOL_MULT * vavg[hit]),
                body_ok=bool(
                    rng > 0
                    and body >= BODY_MIN * rng
                    and (cd.c[hit] - cd.o[hit]) * d > 0
                ),
                trend_ok=bool(trend[hit] == d),
                retest_k=_retest(cd, hit, d, float(hi), float(lo), float(a)),
            )
        )
        stats.breakouts += 1
        t = hit + 1
    return events, stats


def _retest(cd: Candles, k: int, d: int, hi: float, lo: float, a: float) -> int:
    edge = hi if d > 0 else lo
    for j in range(k + 1, min(len(cd), k + 1 + RETEST_WINDOW)):
        if cd.day[j] != cd.day[k]:
            break
        if d > 0:
            ok = (
                cd.low[j] <= edge + TOUCH_ATR * a
                and cd.low[j] >= edge - TOUCH_ATR * a
                and cd.c[j] > edge
                and cd.c[j] > cd.o[j]
            )
        else:
            ok = (
                cd.h[j] >= edge - TOUCH_ATR * a
                and cd.h[j] <= edge + TOUCH_ATR * a
                and cd.c[j] < edge
                and cd.c[j] < cd.o[j]
            )
        if ok:
            return j
    return -1


# ---------------------------------------------------------------- execution
@dataclass(frozen=True)
class Prices:
    """Fill prices per minute: buy at ask_* + slip, sell at bid_* - slip."""

    bid_o: Array
    bid_h: Array
    bid_l: Array
    bid_c: Array
    ask_o: Array
    ask_h: Array
    ask_l: Array
    ask_c: Array
    slip: float
    comm_per_lot: float

    @classmethod
    def scenario(cls, bars: dict[str, Array], name: str) -> Prices:
        mid = {
            p: (bars[f"bid_{p}"] + bars[f"ask_{p}"]) / 2
            for p in ("open", "high", "low", "close")
        }
        if name == "none":
            half = {p: np.zeros_like(mid[p]) for p in mid}
            slip, comm = 0.0, 0.0
        elif name == "raw":
            half = {p: np.full_like(mid[p], 0.075) for p in mid}
            slip, comm = 0.05, 7.0
        elif name in ("equiti", "equiti2x"):
            m = 2.0 if name == "equiti2x" else 1.0
            half = {p: m * (bars[f"ask_{p}"] - bars[f"bid_{p}"]) / 2 for p in mid}
            slip, comm = 0.05 * m, 10.0 * m
        else:
            raise ValueError(name)
        return cls._around(mid, half, slip, comm)

    @classmethod
    def fixed(
        cls, bars: dict[str, Array], spread: float, comm_per_lot: float, slip: float
    ) -> Prices:
        """The same spread at every minute, around the recorded mid price."""
        mid = {
            p: (bars[f"bid_{p}"] + bars[f"ask_{p}"]) / 2
            for p in ("open", "high", "low", "close")
        }
        half = {p: np.full_like(mid[p], spread / 2) for p in mid}
        return cls._around(mid, half, slip, comm_per_lot)

    @classmethod
    def _around(
        cls, mid: dict[str, Array], half: dict[str, Array], slip: float, comm: float
    ) -> Prices:
        return cls(
            bid_o=mid["open"] - half["open"],
            bid_h=mid["high"] - half["high"],
            bid_l=mid["low"] - half["low"],
            bid_c=mid["close"] - half["close"],
            ask_o=mid["open"] + half["open"],
            ask_h=mid["high"] + half["high"],
            ask_l=mid["low"] + half["low"],
            ask_c=mid["close"] + half["close"],
            slip=slip,
            comm_per_lot=comm,
        )


@dataclass(frozen=True)
class Plan:
    entry_k: int  # candle whose open is the entry
    direction: int
    stop_dist: float  # $ from the mid at entry
    target_r: float | None  # None: no fixed target
    target_dist: float | None  # $ (measured move); overrides target_r
    trail: float | None  # $ trailing distance
    false_exit_edge: float | None  # close back beyond this ends the trade


@dataclass(frozen=True)
class Fill:
    direction: int
    entry_min: int
    exit_min: int
    entry: float
    exit: float
    stop_dist: float
    lots: float
    pnl: float
    reason: str
    mfe: float
    mae: float


def lots_for(risk_usd: float, stop_dist: float, slip: float) -> float:
    raw = risk_usd / ((stop_dist + slip) * 100)
    return float(np.floor(raw / 0.01 + 1e-9) * 0.01)


def simulate(
    cd: Candles,
    px: Prices,
    p: Plan,
    risk_usd: float = 15.0,
    max_hold: int = MAX_HOLD,
) -> Fill | None:
    e = p.entry_k
    if e >= len(cd) or e < 1 or cd.day[e] != cd.day[e - 1]:
        return None
    if LAST_ENTRY <= cd.clock(e) < DAY_START:
        return None
    d = p.direction
    s = int(cd.i0[e])
    entry = (px.ask_o[s] + px.slip) if d > 0 else (px.bid_o[s] - px.slip)
    mid_entry = (px.ask_o[s] + px.bid_o[s]) / 2
    if p.stop_dist <= 0:
        return None
    lots = lots_for(risk_usd, p.stop_dist, px.slip)
    if lots < 0.01:
        return None
    stop = mid_entry - d * p.stop_dist
    if p.target_dist is not None:
        target: float | None = mid_entry + d * p.target_dist
    elif p.target_r is not None:
        target = mid_entry + d * p.target_r * p.stop_dist
    else:
        target = None
    # candles in play: e .. last, limited by 20 candles, the day and 16:45
    last = e
    while (
        last + 1 < len(cd)
        and last + 1 - e < max_hold
        and cd.day[last + 1] == cd.day[e]
        and not _past_flat(cd, last + 1)
    ):
        last += 1
    best = mid_entry
    mfe = mae = 0.0
    for k in range(e, last + 1):
        a, b = int(cd.i0[k]), int(cd.i1[k])
        if d > 0:
            lows, highs = px.bid_l[a:b], px.bid_h[a:b]
            hs = np.flatnonzero(lows <= stop)
            ht = (
                np.flatnonzero(highs >= target)
                if target is not None
                else np.array([], int)
            )
        else:
            lows, highs = px.ask_h[a:b], px.ask_l[a:b]
            hs = np.flatnonzero(lows >= stop)
            ht = (
                np.flatnonzero(highs <= target)
                if target is not None
                else np.array([], int)
            )
        js = hs[0] if len(hs) else 10**9
        jt = ht[0] if len(ht) else 10**9
        fav = (cd.h[k] - mid_entry) if d > 0 else (mid_entry - cd.low[k])
        adv = (mid_entry - cd.low[k]) if d > 0 else (cd.h[k] - mid_entry)
        if js <= jt and js < 10**9:
            i = a + js
            o = px.bid_o[i] if d > 0 else px.ask_o[i]
            lvl = min(stop, o) if d > 0 else max(stop, o)
            return _fill(
                d, s, i, entry, lvl, px, p, lots, "stop", max(mfe, fav), max(mae, adv)
            )
        if jt < 10**9:
            i = a + jt
            assert target is not None
            o = px.bid_o[i] if d > 0 else px.ask_o[i]
            lvl = max(target, o) if d > 0 else min(target, o)
            return _fill(
                d, s, i, entry, lvl, px, p, lots, "target", max(mfe, fav), max(mae, adv)
            )
        mfe, mae = max(mfe, fav), max(mae, adv)
        # end of a completed candle: false-breakout exit, trailing stop
        nxt = k + 1
        exit_next = None
        if p.false_exit_edge is not None and (cd.c[k] - p.false_exit_edge) * d < 0:
            exit_next = "false_breakout"
        if p.trail is not None:
            best = max(best, cd.h[k]) if d > 0 else min(best, cd.low[k])
            new = best - d * p.trail
            stop = max(stop, new) if d > 0 else min(stop, new)
        if exit_next and nxt <= last:
            i = int(cd.i0[nxt])
            lvl = px.bid_o[i] if d > 0 else px.ask_o[i]
            return _fill(d, s, i, entry, lvl, px, p, lots, exit_next, mfe, mae)
    # time exit: open of the candle after the last one, or the last minute's close
    if last + 1 < len(cd) and cd.day[last + 1] == cd.day[e]:
        i = int(cd.i0[last + 1])
        lvl = px.bid_o[i] if d > 0 else px.ask_o[i]
        why = "16:45" if _past_flat(cd, last + 1) else "time"
    else:
        i = int(cd.i1[last]) - 1
        lvl = px.bid_c[i] if d > 0 else px.ask_c[i]
        why = "16:45"
    return _fill(d, s, i, entry, lvl, px, p, lots, why, mfe, mae)


def _past_flat(cd: Candles, k: int) -> bool:
    m = cd.clock(k)
    return FLAT_AT <= m < DAY_START


def _fill(
    d: int,
    s: int,
    i: int,
    entry: float,
    level: float,
    px: Prices,
    p: Plan,
    lots: float,
    reason: str,
    mfe: float,
    mae: float,
) -> Fill:
    exit_px = level - d * px.slip
    pnl = (exit_px - entry) * d * 100 * lots - px.comm_per_lot * lots
    return Fill(d, s, i, entry, exit_px, p.stop_dist, lots, pnl, reason, mfe, mae)
