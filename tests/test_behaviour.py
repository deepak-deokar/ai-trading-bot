from __future__ import annotations

import numpy as np
import pytest

from trading_bot.backtesting import behaviour as H


def make_bars(days: int = 40, seed: int = 1) -> dict[str, np.ndarray]:
    start = 1388959200  # Sunday 5 January 2014, 17:00 New York
    m = start + 60 * np.arange(days * 1440)
    rng = np.random.default_rng(seed)
    close = 1300 + np.cumsum(rng.normal(0, 0.15, len(m)))
    open_ = np.r_[1300, close[:-1]]
    high = np.maximum(open_, close) + 0.05
    low = np.minimum(open_, close) - 0.05
    bars = {"minute_utc": m, "tick_count": rng.integers(1, 50, len(m))}
    for name, v in (("open", open_), ("high", high), ("low", low), ("close", close)):
        bars[f"bid_{name}"], bars[f"ask_{name}"] = v - 0.1, v + 0.1
    return bars


def spread(b: dict[str, np.ndarray]) -> np.ndarray:
    return b["ask_close"] - b["bid_close"]


def test_features_do_not_change_when_the_future_changes() -> None:
    bars = make_bars()
    mk = H.market(bars)
    k = 3000
    cut = int(mk.c.i1[k])
    other = {n: v.copy() for n, v in bars.items()}
    for n in other:
        if n.startswith(("bid", "ask")):
            other[n][cut:] += 50
    other["tick_count"][cut:] *= 9
    a = H.features(mk, spread(bars)).iloc[: k + 1]
    b = H.features(H.market(other), spread(other)).iloc[: k + 1]
    np.testing.assert_allclose(a.to_numpy(), b.to_numpy(), equal_nan=True)
    assert np.isfinite(a.iloc[k].to_numpy()).all()


def test_outcomes_match_a_plain_minute_by_minute_walk() -> None:
    mk = H.market(make_bars())
    out = H.outcomes(mk)
    op, hi, lo = (mk.mid[p] for p in ("open", "high", "low"))
    for r in range(500, len(out.k), 397):
        a = int(mk.c.i1[out.k[r]])
        for side, d in enumerate((1, -1)):
            size = out.dist[r, 1]
            entry = op[a] + d * 0.1
            gross = net = None
            for j in range(a, a + 240):
                worst, best = (lo[j], hi[j]) if d > 0 else (hi[j], lo[j])
                if gross is None:
                    if (op[a] - worst) * d >= size:
                        gross = -1.0
                    elif (best - op[a]) * d >= 2 * size:
                        gross = 2.0
                if net is None:
                    if (entry - (worst - d * 0.1)) * d >= size:
                        net = -1 - 0.15 / size
                    elif ((best - d * 0.1) - entry) * d >= 2 * size:
                        net = 2 - 0.10 / size
            end = op[a + 240]
            gross = (end - op[a]) * d / size if gross is None else gross
            net = ((end - op[a]) * d - 0.35) / size if net is None else net
            assert out.gross[r, side, 1, 0] == pytest.approx(gross, abs=1e-6)
            assert out.net[r, side, 1, 0] == pytest.approx(net, abs=1e-6)


def test_score_finds_a_planted_effect_and_counts_days() -> None:
    day = np.repeat(np.arange(300), 10)
    code = np.tile([0, 1], 1500)
    y = np.random.default_rng(3).normal(0, 1, 3000) + 0.3 * (code == 1)
    mean, t, n, days = H.score(code, 2, y, day, 100, 50)
    assert n.tolist() == [1500, 1500] and days.tolist() == [300, 300]
    assert t[1] > 5 and abs(t[0]) < 3 and mean[1] == pytest.approx(0.3, abs=0.1)


def test_facing_mirrors_a_falling_market() -> None:
    """Upside-down prices seen from a fall look like the original seen from a rise."""
    bars = make_bars()
    flipped = {k: v for k, v in bars.items() if not k.startswith(("bid", "ask"))}
    for side, other in (("bid", "ask"), ("ask", "bid")):
        for p, q in (
            ("open", "open"),
            ("close", "close"),
            ("high", "low"),
            ("low", "high"),
        ):
            flipped[f"{side}_{p}"] = 2600 - bars[f"{other}_{q}"]
    a = H.features(H.market(bars), spread(bars))
    b = H.features(H.market(flipped), spread(flipped))
    one = np.ones(len(a))
    x, y = H.facing(a, one), H.facing(b, -one)
    assert list(x) == list(y) and len(x.columns) == len(a.columns)
    np.testing.assert_allclose(x[3000:], y[3000:], atol=1e-6)


def test_follow_agrees_with_outcomes() -> None:
    mk = H.market(make_bars())
    out = H.outcomes(mk)
    flat = H.flat_minute(mk, mk.c.day[out.k])
    for r in range(300, len(out.k), 211):
        i = int(mk.c.i1[out.k[r]])
        for side, d in enumerate((1, -1)):
            gross, net, how, end = H.follow(mk, i, int(flat[r]), d, out.dist[r, 1])
            assert gross == pytest.approx(out.gross[r, side, 1, 1])
            assert net == pytest.approx(out.net[r, side, 1, 1])
            assert how == out.how[r, side, 1, 1]
            assert end - i == out.minutes[r, side, 1, 1]


def test_events_mark_one_atr_moves_and_ignore_the_future() -> None:
    bars = make_bars()
    mk = H.market(bars)
    ev = H.events(mk)
    assert len(ev.at) > 100
    close, open_ = mk.mid["close"], mk.mid["open"]
    day = (mk.wall - H.DAY_START) // 1440
    for a, j, d, size in zip(ev.start, ev.at, ev.direction, ev.atr, strict=True):
        new_day = a == 0 or day[a - 1] != day[a]
        anchor = open_[a] if new_day else close[a]
        assert (close[j] - anchor) * d >= size
        assert day[a] == day[j]
    cut = int(ev.at[60]) + 1
    short = H.events(H.market({k: v[:cut] for k, v in bars.items()}))
    np.testing.assert_array_equal(short.at, ev.at[:61])
