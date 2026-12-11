import numpy as np
import pytest

from trading_bot.backtesting import box_theory as B

DAY0 = 20_000 * 1440  # a trading day's midnight, in wall-clock minutes
START = DAY0 + 18 * 60  # 18:00 New York


def make_bars(
    rows: list[tuple[float, float, float, float, int]],
) -> tuple[dict, np.ndarray]:
    """One 1-minute bar per row (o, h, l, c, ticks) from 18:00, spread $0.20."""
    n = len(rows)
    a = np.array([r[:4] for r in rows], dtype=float)
    bars = {"minute_utc": np.arange(n, dtype=np.int64) * 60}
    for side, sign in (("bid", -1), ("ask", 1)):
        for j, part in enumerate(("open", "high", "low", "close")):
            bars[f"{side}_{part}"] = a[:, j] + sign * 0.10
    bars["tick_count"] = np.array([r[4] for r in rows])
    wall = START + np.arange(n, dtype=np.int64)
    return bars, wall


def ranging(n: int) -> list[tuple[float, float, float, float, int]]:
    out = []
    for i in range(n):
        if i % 2:
            out.append((100.9, 101.0, 100.0, 100.1, 100))
        else:
            out.append((100.1, 101.0, 100.0, 100.9, 100))
    return out


BREAKOUT = (100.95, 102.05, 100.9, 102.0, 1000)


def setup(after: list[tuple[float, float, float, float, int]]):
    rows = ranging(30) + [BREAKOUT] + after
    bars, wall = make_bars(rows)
    cd = B.build_candles(bars, 1, wall)
    trend = np.ones(len(cd), dtype=int)
    return bars, cd, trend


def test_box_and_breakout_found_from_past_candles_only() -> None:
    rising = [
        (102.0 + 0.1 * i, 102.2 + 0.1 * i, 101.9 + 0.1 * i, 102.1 + 0.1 * i, 100)
        for i in range(30)
    ]
    _, cd, trend = setup(rising)
    ev, stats = B.find_events(cd, trend)
    assert stats.boxes >= 1 and len(ev) == 1
    e = ev[0]
    assert e.k == 30 and e.direction == 1
    assert e.box_high == pytest.approx(101.0) and e.box_low == pytest.approx(100.0)
    assert e.atr == pytest.approx(1.0)
    assert e.vol_ok and e.body_ok and e.trend_ok
    # look-ahead: changing everything after the breakout leaves the event unchanged
    falling = [
        (101.0 - 0.3 * i, 101.1 - 0.3 * i, 100.0 - 0.3 * i, 100.2 - 0.3 * i, 5)
        for i in range(30)
    ]
    _, cd2, trend2 = setup(falling)
    ev2, _ = B.find_events(cd2, trend2)
    assert ev2[0].k == e.k and ev2[0].box_high == e.box_high and ev2[0].atr == e.atr
    assert ev2[0].vol_ok == e.vol_ok and ev2[0].body_ok == e.body_ok


def test_wide_or_untested_range_is_not_a_box() -> None:
    rows = [
        (100 + 0.3 * i, 100.2 + 0.3 * i, 99.9 + 0.3 * i, 100.1 + 0.3 * i, 100)
        for i in range(40)
    ]
    bars, wall = make_bars(rows)
    cd = B.build_candles(bars, 1, wall)
    ev, stats = B.find_events(cd, np.zeros(len(cd), dtype=int))
    assert stats.boxes == 0 and ev == []


def test_retest_detected_within_five_candles() -> None:
    after = [(102.0, 102.1, 101.6, 101.7, 100), (101.3, 101.9, 101.05, 101.5, 100)]
    after += [(101.5, 101.8, 101.4, 101.7, 100)] * 10
    _, cd, trend = setup(after)
    ev, _ = B.find_events(cd, trend)
    assert ev[0].retest_k == 32


def test_stop_fills_and_loss_is_about_the_risk() -> None:
    # after the breakout price falls straight through the box stop
    after = [(102.0, 102.0, 101.0, 101.2, 100), (101.2, 101.3, 99.0, 99.2, 100)]
    after += [(99.2, 99.3, 99.0, 99.1, 100)] * 5
    bars, cd, trend = setup(after)
    ev, _ = B.find_events(cd, trend)
    e = ev[0]
    px = B.Prices.scenario(bars, "none")
    entry_k = e.k + 1
    level = e.box_low - B.STOP_BUF_ATR * e.atr
    dist = cd.o[entry_k] - level
    f = B.simulate(cd, px, B.Plan(entry_k, 1, dist, 1.5, None, None, None))
    assert f is not None and f.reason == "stop"
    assert f.exit == pytest.approx(level)
    assert f.pnl == pytest.approx(-f.lots * 100 * dist)
    assert -15.0 <= f.pnl < -10.0


def test_false_breakout_exit_and_time_limit() -> None:
    after = [(102.0, 102.1, 100.8, 100.9, 100)] + [
        (100.9, 101.0, 100.8, 100.9, 100)
    ] * 30
    bars, cd, trend = setup(after)
    e = B.find_events(cd, trend)[0][0]
    px = B.Prices.scenario(bars, "none")
    f = B.simulate(cd, px, B.Plan(e.k + 1, 1, 5.0, 3.0, None, None, e.box_high))
    assert f is not None and f.reason == "false_breakout"
    f2 = B.simulate(cd, px, B.Plan(e.k + 1, 1, 5.0, 3.0, None, None, None))
    assert f2 is not None and f2.reason == "time"
    assert f2.exit_min == int(cd.i0[e.k + 1 + B.MAX_HOLD])


def test_costs_lower_the_result() -> None:
    after = [
        (102.0 + 0.2 * i, 102.3 + 0.2 * i, 101.9 + 0.2 * i, 102.2 + 0.2 * i, 100)
        for i in range(30)
    ]
    bars, cd, trend = setup(after)
    e = B.find_events(cd, trend)[0][0]
    plan = B.Plan(e.k + 1, 1, 1.5, 1.0, None, None, None)
    clean = B.simulate(cd, B.Prices.scenario(bars, "none"), plan)
    eq = B.simulate(cd, B.Prices.scenario(bars, "equiti"), plan)
    assert clean is not None and eq is not None
    assert clean.reason == "target" and eq.pnl < clean.pnl
