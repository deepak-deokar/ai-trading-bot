"""The video's pullback setup: order of events, mirror symmetry, no look-ahead."""

import numpy as np

from trading_bot.backtesting import trend_align as T
from trading_bot.backtesting import video_pullback as V
from trading_bot.backtesting.box_theory import build_candles, ny_wall_minutes


def setups(mid: np.ndarray) -> list[V.Setup]:
    t0 = 1_546_470_000  # 2019-01-02 18:00 New York
    bars = {"minute_utc": t0 + 60 * np.arange(len(mid))}
    for side, s in (("bid", -0.1), ("ask", 0.1)):
        for p in ("open", "high", "low", "close"):
            bars[f"{side}_{p}"] = mid + s
    wall = ny_wall_minutes(bars["minute_utc"])
    base = build_candles(bars, 15, wall)
    h1, h4 = (T.higher_candles(bars, tf, wall) for tf in (60, 240))
    return V.find_setups(base, h1, h4, np.ones(len(base), dtype=bool))[0]


def walk(n: int = 120_000, seed: int = 3) -> np.ndarray:
    return 1500 + np.cumsum(np.random.default_rng(seed).normal(0, 0.2, n))


def test_levels_are_in_order() -> None:
    got = setups(walk())
    assert {s.kind for s in got} == {"shift", "higher_low"}
    assert {s.direction for s in got} == {1, -1}
    for s in got:
        d = s.direction
        half = (s.leg_start + s.leg_end) / 2
        assert s.leg_start * d <= s.pull_low * d < half * d < s.leg_end * d
        assert s.k_high < s.k_pull < s.k_shift <= s.k
        assert (s.leg_end > s.leg_start) == (d > 0)
        if s.kind == "higher_low":
            assert s.pull_low * d < s.turn_low * d
            assert s.k_shift < s.k_turn == s.k - 2


def test_sells_mirror_buys() -> None:
    mid = walk()
    a, b = setups(mid), setups(3000 - mid)
    left = sorted((s.k, s.kind, s.direction, s.in_zone) for s in a)
    right = sorted((s.k, s.kind, -s.direction, s.in_zone) for s in b)
    assert left == right


def test_no_look_ahead() -> None:
    mid = walk()
    cut = 90_000
    other = mid.copy()
    other[cut:] += np.linspace(0, 150, len(mid) - cut)
    last = cut // 15
    a = [s for s in setups(mid) if s.k < last]
    b = [s for s in setups(other) if s.k < last]
    assert len(a) > 20
    assert a == b
