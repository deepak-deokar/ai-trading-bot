"""Structure, zone and trade walk of the video's 15-minute plan."""

import numpy as np

from trading_bot.backtesting import zone_plan as Z
from trading_bot.backtesting.box_theory import (
    Candles,
    Prices,
    build_candles,
    ny_wall_minutes,
)
from trading_bot.backtesting.trend_align import atr


def bars_of(mid: np.ndarray) -> dict[str, np.ndarray]:
    out = {"minute_utc": 1_546_470_000 + 60 * np.arange(len(mid))}
    for side, s in (("bid", -0.1), ("ask", 0.1)):
        for p in ("open", "high", "low", "close"):
            out[f"{side}_{p}"] = mid + s
    return out


def candles(mid: np.ndarray) -> Candles:
    b = bars_of(mid)
    return build_candles(b, 15, ny_wall_minutes(b["minute_utc"]))


def path(points: list[float], steps: int = 4) -> np.ndarray:
    """Flat 15-minute candles moving in straight legs between the points."""
    legs = [
        np.linspace(a, b, steps, endpoint=False)
        for a, b in zip(points[:-1], points[1:], strict=True)
    ]
    return np.repeat(np.concatenate([*legs, points[-1:]]), 15)


def ranges(mid: np.ndarray, size: float | None = None) -> list[Z.Range]:
    c = candles(mid)
    return Z.find_ranges(c, atr(c) if size is None else np.full(len(c), size))


def test_real_high_is_the_highest_before_the_break() -> None:
    # falls to 90, a deep pullback with two inner turns peaking at 98, then breaks 90
    c = candles(path([100, 90, 96, 94, 98, 88, 89]))
    last = Z.find_ranges(c, np.ones(len(c)))[-1]
    assert last.direction == -1
    assert last.start == 98
    assert c.c[last.known] < 90


def test_small_pullback_only_extends_the_range() -> None:
    # 92 back to 94 is less than 3 ATR, so the real high stays at 100
    assert ranges(path([99, 100, 92, 94, 88, 89]), 1.0)[-1].start == 100


def test_close_beyond_the_high_turns_the_trend() -> None:
    last = ranges(path([100, 90, 96, 94, 98, 88, 99, 97]), 1.0)[-1]
    assert last.direction == 1 and last.shift
    assert last.start == 88


def test_ranges_do_not_use_later_prices_and_mirror() -> None:
    mid = 1500 + np.cumsum(np.random.default_rng(4).normal(0, 0.2, 60_000))
    other = mid.copy()
    other[45_000:] += np.linspace(0, 90, 15_000)
    cut = 45_000 // 15

    def known(x: np.ndarray) -> list[tuple[int, int, int, float]]:
        return [
            (r.direction, r.known, r.k_start, r.start)
            for r in ranges(x)
            if 50 < r.known < cut
        ]

    a = known(mid)
    assert len(a) > 30
    assert a == known(other)
    # the first range has an arbitrary direction, so compare once both have settled
    b = {(-d, k, j, round(3000 - p, 6)) for d, k, j, p in known(3000 - mid)}
    assert {(d, k, j, round(p, 6)) for d, k, j, p in a[5:]} <= b


def test_walk_prices_stop_target_and_costs() -> None:
    mid = np.array([100.0, 100.0, 99.0, 96.9, 96.9])
    px = Prices.fixed(bars_of(mid), 0.2, 5.0, 0.0)
    win = Z.walk(px, -1, 0, 4, 100.0, 101.0, 97.0, 30.0)
    assert win is not None and win.reason == "target"
    assert win.lots == 0.3
    assert abs(win.pnl - (3.0 * 30 - 1.5)) < 1e-9
    loss = Z.walk(px, 1, 1, 4, 100.1, 99.1, 103.1, 30.0)
    assert loss is not None and loss.reason == "stop"
    assert loss.exit <= 99.1 and loss.pnl < -30


def test_turn_needs_a_close_below_the_last_small_low() -> None:
    h = np.array([1, 2, 3, 4, 3.5, 3, 4, 5, 6, 5.5, 4.5, 2.4, 2.0])
    low = h - 0.5
    s = Z.Side(h, h, low, low + 0.1)
    small_low = np.zeros(len(h), dtype=bool)
    small_low[5] = True  # price 2.5, before the peak at candle 8
    assert Z.find_turn(s, small_low, 6, 12, 7.0, 6) == 11
    assert Z.find_turn(s, small_low, 6, 12, 5.8, 6) == -1  # real high broken first
    assert Z.find_turn(s, small_low, 6, 10, 7.0, 6) == -1  # too late
    assert Z.candle_turn(s, 7, 12, 7.0) == 9
