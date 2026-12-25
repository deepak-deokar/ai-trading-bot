from __future__ import annotations

import numpy as np
import pytest
from test_behaviour import make_bars

from trading_bot.backtesting import behaviour as H
from trading_bot.backtesting import conditions as Q


def known_columns(t):  # type: ignore[no-untyped-def]
    return [c for c in t.columns if not c[0].isdigit()]


def test_conditions_do_not_use_the_future() -> None:
    bars = make_bars(60)
    whole = Q.Frame(H.market(bars))
    cut = int(whole.c.i1[4000])
    other = {n: v.copy() for n, v in bars.items()}
    for n in other:
        if n.startswith(("bid", "ask")):
            other[n][cut:] += 40
    changed = Q.Frame(H.market(other))
    makers = (
        lambda f: Q.strong_moves(f, 4, 1.0),
        Q.breakouts,
        lambda f: Q.busy_runs(f, 2),
        Q.every_moment,
    )
    for make in makers:
        a, b = make(whole), make(changed)
        a, b = a[a.k <= 4000], b[b.k <= 4000]
        assert len(a) == len(b) > 5
        cols = known_columns(a)
        np.testing.assert_allclose(a[cols], b[cols], equal_nan=True)


def test_usual_range_is_known_before_the_window() -> None:
    f = Q.Frame(H.market(make_bars(60)))
    w = f.ahead[60]
    k = 4000
    same = np.flatnonzero((f.slot == f.slot[k]) & (np.arange(f.n) < k))[-20:]
    sizes = (w.high - w.low).to_numpy()[same]
    assert w.usual[k] == pytest.approx(np.nanmean(sizes))
    assert (same + 4).max() < k


def test_follow_matches_a_plain_look_ahead() -> None:
    f = Q.Frame(H.market(make_bars(60)))
    t = Q.strong_moves(f, 4, 1.0)
    assert (np.diff(t.k) >= 4).all()
    for r in t[t["60_state"].notna()].sample(40, random_state=2).itertuples():
        k, d = int(r.k), int(r.d)
        now = f.c.c[k]
        hi, lo = f.c.h[k + 1 : k + 5].max(), f.c.low[k + 1 : k + 5].min()
        move = (f.c.c[k + 4] - now) * d
        usual = f.ahead[60].usual[k]
        want = 1 if move >= 0.25 * usual else -1 if move <= -0.25 * usual else 0
        row = t[t.k == k].iloc[0]
        assert row["60_state"] == want
        assert row["60_forward"] == pytest.approx(
            max((hi - now) if d > 0 else now - lo, 0)
        )


def test_past_rank_ignores_later_values() -> None:
    x = np.random.default_rng(1).normal(size=400)
    r = Q.past_rank(x, 50)
    assert np.isnan(r[:50]).all()
    assert r[200] == pytest.approx((x[:200] < x[200]).mean())


def test_compare_recovers_an_effect_hidden_by_a_control() -> None:
    rng = np.random.default_rng(4)
    c = rng.integers(0, 3, 6000)
    g = (rng.random(6000) < 0.2 + 0.3 * c).astype(int)
    y = 0.2 * g - 0.5 * c + rng.normal(size=6000)
    b, se = Q.compare(y, g, np.arange(6000) // 5, [c])
    assert b == pytest.approx(0.2, abs=3 * se) and se < 0.05
