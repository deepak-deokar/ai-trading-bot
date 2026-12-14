# ruff: noqa: E501
"""Draw four random trades of the trend + pullback + turn version on real candles.

Usage: PYTHONPATH=src .venv/bin/python scripts/draw_xauusd_zone_turn.py
"""

from __future__ import annotations

import json
from pathlib import Path

import draw_xauusd_zone_plan as D
import numpy as np
import study_xauusd_zone_turn as T


def main() -> None:
    T.load(201401, 202012)
    got = T.trades(T.W, T.MAIN, "c35")
    short = [q for q in got if q[0].k - q[0].r.k_start < 150]
    rng = np.random.default_rng(7)
    pick = []
    for win in (True, False):
        some = [q for q in short if (q[1].pnl > 0) == win]
        pick += [some[i] for i in sorted(rng.choice(len(some), 2, replace=False))]
    wins = sum(t.pnl > 0 for _, t, _ in got)
    data = [D.item(T.W, s, t, True) for s, t, _ in pick]
    page = D.PAGE.replace("The video's 15-minute plan on real gold charts", "Big trend agrees, pullback, then enter on the turn")
    page = page.replace("(d.why=='target'?'Winner: hit the target':'Loser: stopped out')", "((d.pnl>0?'Winner: ':'Loser: ')+({target:'hit the target',stop:'stopped out'}[d.why]||'closed at 16:45'))")
    page = page.replace("the zone he trades from.", "the zone price must reach before it turns.")
    intro = f"15-minute candles, New York time. The 4h and 1h trends agree with each trade. Four trades picked at random, two that made money and two that lost. In the full test {wins} of {len(got)} made money and none reached the target."
    Path("docs/xauusd-zone-turn-examples.html").write_text(page.replace("__INTRO__", intro).replace("__DATA__", json.dumps(data)))


if __name__ == "__main__":
    main()
