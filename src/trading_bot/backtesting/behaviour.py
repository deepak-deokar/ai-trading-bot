"""Gold behaviour research: what the market looked like at each completed 15-minute
candle, and which of stop and 1:2 target came first afterwards.

Rules: docs/gold-behaviour.md. ``features`` uses only candles completed by the moment;
``outcomes`` looks forward and is kept in separate arrays.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from trading_bot.backtesting.box_theory import (
    DAY_START,
    FLAT_AT,
    Candles,
    build_candles,
    ema,
    ny_wall_minutes,
)
from trading_bot.backtesting.session_window import Array
from trading_bot.backtesting.trend_align import SERVER_SHIFT, atr, higher_candles

STOPS, HOLDS, REWARD = (1.0, 1.5, 2.0), (240, 10_000), 2.0
SPREAD, SLIP, COMMISSION = (
    0.20,
    0.05,
    0.05,
)  # dollars an ounce; $0.35 on a stopped trade
FIRST_CLOSE, LAST_CLOSE = 75, 1185  # minutes after 17:00 New York: 18:15 and 12:45
STOP, TARGET, TIME = 0, 1, 2


@dataclass(frozen=True)
class Market:
    c: Candles
    atr1h: Array  # known at each 15-minute close
    trend4h: Array  # close minus the 4h 50-candle average
    wall: Array
    mid: dict[str, Array]


def market(bars: dict[str, Array]) -> Market:
    wall = ny_wall_minutes(bars["minute_utc"])
    c = build_candles(bars, 15, wall)
    close = c.wall + 15

    def known(tf: int, value: Array, h: Candles) -> Array:
        j = np.searchsorted(h.wall - SERVER_SHIFT + tf, close, side="right") - 1
        return np.where(j >= 0, value[np.clip(j, 0, None)], np.nan)

    h1, h4 = higher_candles(bars, 60, wall), higher_candles(bars, 240, wall)
    slow = ema(h4.c, 50)
    slow[:50] = np.nan
    mid = {
        p: (bars[f"bid_{p}"] + bars[f"ask_{p}"]) / 2
        for p in ("open", "high", "low", "close")
    }
    return Market(c, known(60, atr(h1), h1), c.c - known(240, slow, h4), wall, mid)


def _back(x: Array, n: int) -> Array:
    return np.concatenate((np.full(n, np.nan), x[:-n]))


def features(mk: Market, spread: Array) -> pd.DataFrame:
    """One row per 15-minute candle, known at its close. ``spread`` is per minute."""
    c, a = mk.c, mk.atr1h
    h, low, x = (pd.Series(v) for v in (c.h, c.low, c.c))
    rng = np.maximum(c.h - c.low, 1e-9)
    day = pd.Series(c.day)
    slot = pd.Series(((c.wall - DAY_START) % 1440) // 15)
    f: dict[str, Array | pd.Series] = {}

    f["candle body"] = (c.c - c.o) / a
    f["close position"] = (c.c - c.low) / rng
    f["upper wick"] = (c.h - np.maximum(c.o, c.c)) / rng
    f["lower wick"] = (np.minimum(c.o, c.c) - c.low) / rng
    f["candle size"] = rng / a
    for name, n in (("1h", 4), ("4h", 16), ("1 day", 92), ("5 days", 460)):
        f[f"move {name}"] = (c.c - _back(c.c, n)) / a
    f["change in speed"] = (c.c - 2 * _back(c.c, 4) + _back(c.c, 8)) / a
    sign = pd.Series(np.sign(c.c - c.o))
    run = sign.groupby((sign != sign.shift()).cumsum()).cumcount() + 1
    f["candles in a row"] = run * sign
    step = x.diff().abs().rolling(16).sum()
    f["straightness 4h"] = (x - x.shift(16)) / step.clip(lower=1e-9)
    f["trend against 4h average"] = mk.trend4h / a

    per_day = pd.DataFrame({"day": day, "h": h, "low": low}).groupby("day")
    d_hi, d_lo = per_day.h.max(), per_day.low.min()
    adr = (d_hi - d_lo).rolling(20).mean().shift(1)
    f["volatility against normal"] = a / day.map(adr).to_numpy()
    last = {n: (h.rolling(n).max(), low.rolling(n).min()) for n in (8, 16, 92)}
    f["squeeze"] = (last[8][0] - last[8][1]) / (last[92][0] - last[92][1])
    hi, lo = h.groupby(day).cummax(), low.groupby(day).cummin()
    f["today's range used"] = (hi - lo) / day.map(adr).to_numpy()

    def against_normal(v: pd.Series) -> pd.Series:
        """Compared with the same clock time on the 20 trading days before."""
        usual = v.groupby(slot).transform(
            lambda s: s.rolling(20, min_periods=10).mean().shift(1)
        )
        return v / usual

    v = pd.Series(c.v)
    f["activity 15m"] = against_normal(v)
    f["activity 1h"] = against_normal(v.rolling(4).sum())
    f["activity change"] = f["activity 15m"] / f["activity 1h"]

    for name, (top, bottom) in {
        "4h": (last[16][0].shift(1), last[16][1].shift(1)),
        "today's": (hi, lo),
        "yesterday's": (day.map(d_hi.shift(1)), day.map(d_lo.shift(1))),
        "20-day": (
            day.map(d_hi.rolling(20).max().shift(1)),
            day.map(d_lo.rolling(20).min().shift(1)),
        ),
    }.items():
        f[f"distance to {name} high"] = (top - x) / a
        f[f"distance to {name} low"] = (x - bottom) / a

    near = 0.25 * a
    for name, series, edge in (
        ("high", c.h, last[92][0].to_numpy()),
        ("low", c.low, last[92][1].to_numpy()),
    ):
        count = np.full(len(c), np.nan)
        win = np.lib.stride_tricks.sliding_window_view(series, 92)
        gap = np.abs(win - edge[91:, None])
        count[91:] = (gap <= near[91:, None]).sum(axis=1)
        f[f"tests of day {name}"] = np.where(np.isfinite(a), count, np.nan)
    ret = x.diff()
    f["moves tend to continue"] = ret.rolling(92).corr(ret.shift(1))
    sp = pd.Series(np.add.reduceat(spread, c.i0) / (c.i1 - c.i0))
    f["spread against normal"] = sp / sp.rolling(1840, min_periods=460).mean().shift(1)
    close = c.wall + 15
    f["session"] = ((close - DAY_START) % 1440) // 180
    f["weekday"] = ((c.day + 1) + 3) % 7  # Monday is 0
    return pd.DataFrame({k: np.asarray(q, dtype=float) for k, q in f.items()})


@dataclass(frozen=True)
class Outcomes:
    """Arrays are [moment, buy/sell, stop size, hold]. Results in units of the stop."""

    k: Array  # candle of each moment
    dist: Array  # [moment, stop size] in dollars
    gross: Array
    net: Array
    how: Array  # STOP, TARGET or TIME, before costs
    minutes: Array
    unclear: float  # share of trades with stop and target in one minute


def outcomes(mk: Market, holds: tuple[int, ...] = HOLDS) -> Outcomes:
    c, wall = mk.c, mk.wall
    after = (c.wall + 15 - DAY_START) % 1440
    ok = (after >= FIRST_CLOSE) & (after <= LAST_CLOSE) & (mk.atr1h > 0)
    ok &= c.i1 < len(wall) - 1
    k = np.flatnonzero(ok)
    i = c.i1[k]
    flat_wall = c.day[k] * 1440 + DAY_START + (FLAT_AT - DAY_START) % 1440
    flat = np.searchsorted(wall, flat_wall)
    good = (wall[i] - (c.wall[k] + 15) <= 5) & (flat < len(wall)) & (flat - i > 60)
    k, i, flat = k[good], i[good], flat[good]
    shape = (len(k), 2, len(STOPS), len(holds))
    gross, net = np.zeros(shape), np.zeros(shape)
    how, minutes = np.zeros(shape, dtype=np.int8), np.zeros(shape, dtype=np.int32)
    dist = mk.atr1h[k][:, None] * np.array(STOPS)
    op, hi, lo = mk.mid["open"], mk.mid["high"], mk.mid["low"]
    both = 0
    for r in range(len(k)):
        a, b = int(i[r]), int(flat[r])
        e = op[a]
        up = np.maximum.accumulate(hi[a:b] - e)
        down = np.maximum.accumulate(e - lo[a:b])
        ends = [min(b - a, int(np.searchsorted(wall[a:b], wall[a] + q))) for q in holds]
        for side, (fav, adv, d) in enumerate(((up, down, 1), (down, up, -1))):
            for s in range(len(STOPS)):
                size = float(dist[r, s])
                for cost in (0.0, SPREAD):
                    js = int(np.searchsorted(adv, size - cost))
                    jt = int(np.searchsorted(fav, REWARD * size + cost))
                    for q, n in enumerate(ends):
                        if js <= jt and js < n:
                            code, j = STOP, js
                            gap = -(op[a + js] - e) * d + cost if js else 0.0
                            move = -max(size, gap)
                        elif jt < n:
                            code, j, move = TARGET, jt, REWARD * size
                        else:
                            code, j = TIME, n
                            move = float(op[a + n] - e) * d - cost
                        if cost:
                            move -= SLIP + COMMISSION + (SLIP if code != TARGET else 0)
                            net[r, side, s, q] = move / size
                        else:
                            both += js == jt and js < n
                            gross[r, side, s, q] = move / size
                            how[r, side, s, q] = code
                            minutes[r, side, s, q] = j
    return Outcomes(k, dist, gross, net, how, minutes, both / max(how.size, 1))


def facing(x: pd.DataFrame, d: Array) -> pd.DataFrame:
    """The same measurements seen from a move in direction ``d`` (+1 or -1)."""
    out: dict[str, Array] = {}
    up = d > 0
    for name in x:
        v = x[name].to_numpy()
        if name in SIGNED:
            out[name] = v * d
        elif name == "close position":
            out[name] = np.where(up, v, 1 - v)
        elif name in PAIRED:
            other, ahead, behind = PAIRED[name]
            w = x[other].to_numpy()
            out[ahead], out[behind] = np.where(up, v, w), np.where(up, w, v)
        elif name not in {q[0] for q in PAIRED.values()}:
            out[name] = v
    return pd.DataFrame(out)


SIGNED = {
    "candle body",
    "move 1h",
    "move 4h",
    "move 1 day",
    "move 5 days",
    "change in speed",
    "candles in a row",
    "straightness 4h",
    "trend against 4h average",
}
PAIRED = {
    "upper wick": ("lower wick", "wick ahead", "wick behind"),
    "tests of day high": ("tests of day low", "tests ahead", "tests behind"),
    **{
        f"distance to {n} high": (
            f"distance to {n} low",
            f"room ahead, {n}",
            f"room behind, {n}",
        )
        for n in ("4h", "today's", "yesterday's", "20-day")
    },
}


def flat_minute(mk: Market, day: Array) -> Array:
    """First minute at or after 16:45 New York of each trading day."""
    at = day * 1440 + DAY_START + (FLAT_AT - DAY_START) % 1440
    return np.searchsorted(mk.wall, at)


def follow(
    mk: Market, i: int, flat: int, d: int, size: float, entry: float | None = None
) -> tuple[float, float, int, int]:
    """One trade from minute ``i``: result before and after costs in units of the
    stop, how it ended before costs, and its last minute."""
    e = float(mk.mid["open"][i]) if entry is None else entry
    hi, lo = mk.mid["high"][i:flat], mk.mid["low"][i:flat]
    fav, adv = (hi - e, e - lo) if d > 0 else (e - lo, hi - e)
    result = []
    for cost in (0.0, SPREAD):
        bad, good = adv >= size - cost, fav >= REWARD * size + cost
        js = int(np.argmax(bad)) if bad.any() else flat - i
        jt = int(np.argmax(good)) if good.any() else flat - i
        if js <= jt and js < flat - i:
            code, j = STOP, i + js
            gap = -(float(mk.mid["open"][j]) - e) * d + cost if js else 0.0
            move = -max(size, gap)
        elif jt < flat - i:
            code, j, move = TARGET, i + jt, REWARD * size
        else:
            code, j = TIME, flat
            move = (float(mk.mid["open"][flat]) - e) * d - cost
        if cost:
            move -= SLIP + COMMISSION + (SLIP if code != TARGET else 0)
        result.append((move / size, code, j))
    return result[0][0], result[1][0], result[0][1], result[0][2]


@dataclass(frozen=True)
class Events:
    """Moments when price had moved one hourly ATR since the event before."""

    start: Array  # minute the move began
    at: Array  # minute whose close completed it
    direction: Array
    atr: Array


def events(mk: Market) -> Events:
    day = (mk.wall - DAY_START) // 1440
    k = np.searchsorted(mk.c.wall + 15, mk.wall + 1, side="right") - 1
    atr_now = np.where(k >= 0, mk.atr1h[np.clip(k, 0, None)], np.nan)
    close = mk.mid["close"]
    first = np.r_[0, np.flatnonzero(np.diff(day)) + 1]
    last = np.r_[first[1:], len(day)]
    rows = []
    for a, b in zip(first, last, strict=True):
        anchor, j = float(mk.mid["open"][a]), int(a)
        start = int(a)
        while j < b:
            hit = np.abs(close[j:b] - anchor) >= atr_now[j:b]
            if not hit.any():
                break
            j += int(np.argmax(hit))
            rows.append((start, j, 1 if close[j] > anchor else -1, atr_now[j]))
            anchor, start = float(close[j]), j
            j += 1
    x = np.array(rows, dtype=float).reshape(-1, 4)
    return Events(
        x[:, 0].astype(int), x[:, 1].astype(int), x[:, 2].astype(int), x[:, 3]
    )


# ---------------------------------------------------------------- statistics
def groups(x: Array, n: int, edges: Array | None = None) -> tuple[Array, Array]:
    """Equal-sized groups 0..n-1 (-1 if unknown) and the edges used."""
    if edges is None:
        edges = np.unique(np.nanquantile(x, np.arange(1, n) / n))
    code = np.searchsorted(edges, x, side="right")
    return np.where(np.isfinite(x), code, -1), edges


def excess(y: Array, block: Array) -> Array:
    """Result minus the average of its comparison block (columns separately)."""
    n = np.maximum(np.bincount(block), 1)
    out = np.empty_like(y)
    for j in range(y.shape[1]):
        out[:, j] = y[:, j] - (np.bincount(block, y[:, j]) / n)[block]
    return out


def score(
    code: Array, cells: int, y: Array, day: Array, min_n: int, min_days: int
) -> tuple[Array, Array, Array, Array]:
    """Mean, t (days as independent units), moments and days of each cell."""
    ok = (code >= 0) & np.isfinite(y)
    days = int(day.max()) + 1
    key = day[ok] * cells + code[ok]
    n = np.bincount(key, minlength=days * cells).reshape(days, cells).astype(float)
    s = np.bincount(key, y[ok], minlength=days * cells).reshape(days, cells)
    total, count = s.sum(0), (n > 0).sum(0)
    moments = n.sum(0)
    mean = total / np.maximum(moments, 1)
    sd = np.sqrt(((s - mean * n) ** 2).sum(0))
    enough = (moments >= min_n) & (count >= min_days) & (sd > 0)
    t = np.where(enough, total / np.where(sd > 0, sd, 1), np.nan)
    return mean, t, moments, count
