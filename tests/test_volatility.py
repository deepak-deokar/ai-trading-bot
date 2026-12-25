from __future__ import annotations

import numpy as np
import pytest
from test_behaviour import make_bars

from trading_bot.backtesting import behaviour as H
from trading_bot.backtesting import conditions as Q
from trading_bot.backtesting import volatility as V


def test_coin_flip_keeps_sizes_and_forgets_direction() -> None:
    bars = make_bars(20)
    flip = V.coin_flip(bars, np.random.default_rng(3))
    mid = (bars["bid_close"] + bars["ask_close"]) / 2
    np.testing.assert_allclose(
        np.abs(np.diff(flip["bid_close"])), np.abs(np.diff(mid)), atol=1e-9
    )
    size = (bars["bid_high"] + bars["ask_high"] - bars["bid_low"] - bars["ask_low"]) / 2
    np.testing.assert_allclose(flip["bid_high"] - flip["bid_low"], size, atol=1e-9)
    assert (flip["bid_high"] >= flip["bid_close"] - 1e-9).all()
    assert (flip["bid_low"] <= flip["bid_open"] + 1e-9).all()


def test_swings_on_a_drawn_path() -> None:
    mk = H.market(make_bars(2))
    n = len(mk.wall)
    path = np.interp(np.arange(n), [0, 10, 14, 20, 32, 40, n], [0, 5, 3.5, 7, 1, 4, 4])
    mk.mid["close"][:] = path
    t = V.swings(mk, np.full(n, 2.0), 1.0)
    first = t[t.confirmed < 1440]
    assert first.d.tolist()[:3] == [1, -1, 1]
    assert path[first.top.iloc[0]] == pytest.approx(7)
    assert path[first.top.iloc[1]] == pytest.approx(1)
    assert V.pullbacks(mk, first)[0] == pytest.approx(1.5, abs=0.01)
    assert path[first.confirmed.iloc[1]] <= 5


def test_random_walk_moves_go_on_as_theory_says() -> None:
    """A move confirmed by R goes another R before ending with chance 1/e."""
    mk = H.market(make_bars(120, seed=9))
    t = V.swings(mk, np.full(len(mk.wall), 2.0), 1.0)
    t = t[t.ended]
    x = mk.mid["close"]
    further = (x[t.top] - x[t.confirmed]) * t.d
    assert (further >= 2.0).mean() == pytest.approx(np.exp(-1), abs=0.05)


def test_states_do_not_use_the_future() -> None:
    bars = make_bars(60)
    whole = Q.Frame(H.market(bars))
    cut = int(whole.c.i1[4000])
    short = Q.Frame(H.market({k: v[:cut] for k, v in bars.items()}))
    for a, b in zip(V.states(whole), V.states(short), strict=True):
        np.testing.assert_array_equal(a[:4001], b[:4001])
