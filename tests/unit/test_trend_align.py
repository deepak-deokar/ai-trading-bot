"""Matching-trend building blocks."""

import numpy as np

from trading_bot.backtesting import trend_align as T
from trading_bot.backtesting.box_theory import build_candles, ny_wall_minutes


def make_bars(mid: np.ndarray) -> dict[str, np.ndarray]:
    t0 = 1_546_470_000  # 2019-01-02 18:00 New York
    out = {"minute_utc": t0 + 60 * np.arange(len(mid))}
    for side, s in (("bid", -0.1), ("ask", 0.1)):
        for p in ("open", "high", "low", "close"):
            out[f"{side}_{p}"] = mid + s
    return out


def walk(n: int = 40_000) -> np.ndarray:
    return 1300 + np.cumsum(np.random.default_rng(1).normal(0, 0.2, n))


def states(mid: np.ndarray, trend: str) -> np.ndarray:
    bars = make_bars(mid)
    wall = ny_wall_minutes(bars["minute_utc"])
    base = build_candles(bars, 15, wall)
    rows = []
    for tf in (15, 60, 240):
        c = T.higher_candles(bars, tf, wall)
        rows.append(T.on_base(base, c, T.TRENDS[trend](c)))
    agreed = np.where((rows[0] == rows[1]) & (rows[1] == rows[2]), rows[0], 0)
    rows += [T.signals(base, agreed, k) for k in ("align", "pullback")]
    return np.array(rows)


def test_no_look_ahead() -> None:
    mid = walk()
    cut = 30_000  # a multiple of 15: the first 2000 candles are unchanged
    other = mid.copy()
    other[cut:] += np.linspace(0, 80, len(mid) - cut)
    for trend in T.TRENDS:
        a, b = states(mid, trend), states(other, trend)
        assert np.array_equal(a[:, : cut // 15], b[:, : cut // 15])
        assert not np.array_equal(a, b)
        assert (a[3] != 0).any() and (a[4] != 0).any()


def test_rising_and_falling_price() -> None:
    n = 40_000
    wave = 3 * np.sin(np.arange(n) / 250)
    up = states(1300 + 0.01 * np.arange(n) + wave, "ema")
    down = states(1800 - 0.01 * np.arange(n) + wave, "ema")
    assert (up[2, -500:] == 1).all()
    assert (down[2, -500:] == -1).all()


def test_swing_trend_waits_for_confirmation() -> None:
    # zigzag rising by 1 per cycle; swing highs at every 8th candle
    leg = np.array([0, 1, 2, 3, 4, 3, 2, 1.5])
    path = np.concatenate([leg + i for i in range(6)])
    bars = make_bars(np.repeat(1300 + path, 15))
    c = build_candles(bars, 15, ny_wall_minutes(bars["minute_utc"]))
    side = T.swing_trend(c)
    assert (side[:14] == 0).all()  # second high (candle 12) known at 14
    assert side[18:].min() == 1
