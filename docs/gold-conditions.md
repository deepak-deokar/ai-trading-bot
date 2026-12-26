# When is gold's next move more predictable? 2014-2020

Final numbers and corrections: [gold-reference.md](gold-reference.md).

Everything above "Results" was written and saved to git before any result was seen (24 December 2026).
No trades, stops or profits. 2021 and later are not opened.

## What was already done and is not repeated

[gold-behaviour.md](gold-behaviour.md) already has: continuation by size of the first move, what
separated moves that went on (single moments, one horizon, no "neither"), quiet length against failed
breakouts, busy candles in a row, and tests with stops and targets. New here: a "neither" outcome, five
horizons, comparisons at the same hour, year and volatility, separated events, direction inside busy runs,
place in the day's range, rises against falls, and sessions.

## Measurements

Prices are mid prices, 15-minute candles, trading day 17:00-17:00 New York. Everything is known at the close
of the event's candle. Windows never cross the end of the trading day.

- **ATR**: simple average of the last 14 completed 1-hour true ranges.
- **Normal day**: average daily range of the 20 days before.
- **Usual range (U)**: for each horizon, the average high-low range of the same clock window on the 20
  trading days before. This accounts for time of day and recent volatility.
- **Horizons**: 15, 30, 60, 120, 240 minutes after the event.
- **Continues**: price at the horizon is at least 0.25 U further in the event's direction. **Reverses**: at least
  0.25 U the other way. **Neither**: in between. **Balance** = continues minus reverses, in points.
- **Furthest forward / back**: the best and worst price inside the window. **Duration**: minutes to the
  furthest forward point when it continues, to the furthest back point when it reverses.
- **Low, middle, high third**: the event's rank among all earlier events, so no later data is used. The first
  200 events only serve to rank the others.

**Events**
- *Strong move*: 1-hour price change of 1 ATR or more; the next event starts at least an hour later.
- *Strong 4-hour move*: 2 ATR or more; the next at least 4 hours later.
- *Breakout*: price stays an hour or more inside 20% of a normal day; the first candle that takes the range
  past 20% is the breakout, its direction the side it passed further. **Sustained** at the horizon: price is
  beyond the old edge and never touched the other side. **Failed**: it touched the other side. Neither: back
  inside. The breakout candle itself does not count as a touch.
- *Busy candle*: range 1.5 times the average of that clock time over 20 days. A run is measured when it
  reaches 2 and when it reaches 3 candles. Same direction: all candles closed the same way. The
  event's direction is the run's net move.

## Hypotheses: 42 main tests

Main horizon 60 minutes, except sustained/failed breakouts at 240 minutes (the earlier definition). The
main number is the difference in balance.

1. **Strong moves, 10**: high against low third of: last candle's body in the move's direction; where it closed in its
   range; share of the hour's move made in the last 15 minutes; straightness of the hour; size of the
   move; ATR against a normal day; the 4 hours before; the day before; and yes against no for:
   beyond the high/low of the 4 hours before; on the trend's side of the 4-hour 50-candle average.
2. **Breakouts, 14**: seven conditions, each on balance from the breakout candle's close (60 min) and
   on sustained minus failed (240 min): candle body; where it closed; candle size against normal; the 4 hours
   before the quiet stretch; side of the 4-hour average; width; duration.
   Body and close position push price away from the far side by themselves, so for them the first measure
   is the fair one.
3. **Busy runs, 4**: same against mixed direction, for runs of 2 and 3: balance, and range of the next hour
   against U. The size of the run's net move is an extra control.
4. **Place in the day, 3**: strong moves ending in the fifth of today's range they moved towards against the
   middle three fifths; ending in the opposite fifth against the middle; today's range so far against a normal day,
   high against low third.
5. **Rises against falls, 3**: strong moves, balance; strong moves, next hour's range against U; strong 4-hour moves,
   balance.
6. **Sessions, 8**: Asia 17-02, London 02-08, New York 08-12, afternoon 12-17, each against the others:
   strong moves (balance) and breakouts (sustained minus failed).

**Controls.** Each difference is estimated with the clock hour, year and volatility third held equal (question 6:
year and volatility; U already carries the clock time). Days are the independent unit, because events on
one day are related.

**Verdicts, fixed now**
- *Supported*: passes a 5% test corrected for all 42 (Holm), and has the same sign in at least 6 of 7 years.
- *Weak*: |t| of 2 or more and the same sign in at least 5 of 7 years. About 2 of 42 would do this by luck.
- *Insufficient evidence*: anything else. The 95% range shows how large an effect could still be hidden.

Definitions will not be changed after the run. Other horizons and tables are for reading, not for picking.

## Results (24 December 2026)

8,777 strong moves (1,776 days), 3,024 strong 4-hour moves, 12,908 breakouts, 4,079 runs of 2 and 1,633
runs of 3 busy candles. Strong moves: 1 in 3 continue, 1 in 3 reverse, 1 in 3 do neither, at every horizon.

Of the 42 main tests, 7 passed the fixed rule, 4 were weak and 31 insufficient.

| Main test | Difference in balance, points (95% range) | t | Years same sign | Verdict |
|---|---:|---:|---:|---|
| Strong moves: last candle closed near its end, high v low third | -8.7 (-12.9 to -4.4) | -4.0 | 7 | supported |
| Strong moves: ATR against a normal day, high v low third | -7.4 (-12.7 to -2.1) | -2.7 | 6 | weak |
| Strong moves: on the trend's side | +4.1 (+0.5 to +7.7) | +2.2 | 6 | weak |
| Strong 4h moves: rises v falls | +8.8 (+2.7 to +14.8) | +2.9 | 6 | weak |
| Breakouts, sustained minus failed: candle body | +36.3 | +16.2 | 7 | supported, explained by distance |
| Same: where the candle closed | +31.1 | +14.6 | 7 | supported, explained by distance |
| Same: candle size against normal | +11.3 | +4.9 | 7 | supported, explained by distance |
| Same: Asia / London / New York v others | +25.3 / -10.6 / -16.4 | 13.0 / -5.6 / -7.6 | 7 | supported, explained by how much gold moves then |
| Same: length of the quiet | +7.4 (+2.5 to +12.3) | +3.0 | 7 | weak, explained by distance |

The other 31 are in [tests.csv](gold-conditions/tests.csv).

**Added after the first run; no verdict was changed by these.**
- *One blank test repaired.* "ATR against a normal day" had itself as a control, so it could not be computed. That
  control was removed for that test only. The other 41 are identical before and after.
- *Chance comparison for breakouts.* Each breakout was compared with 40 random moments of the same hour, year and
  volatility, with both edges the same distance away in ATR. Against that, no breakout condition or session
  helped a breakout to last: length of quiet +2.3 points (-2.5 to +7.0), width +3.3 (-1.0 to +7.7), Asia
  +1.4 (-2.4 to +5.1), body -5.4 (-9.7 to -1.1), size -8.0 (-12.3 to -3.6). Bigger breakout candles did
  slightly worse than their distance suggests. All breakouts together: -0.7 points at 4 hours.

  | Failed within 4 hours | Real breakouts | Random moments, same distances |
  |---|---:|---:|
  | All | 39.2% | 39.2% |
  | Quiet 1-1.5 h / 2-3 h / 4-6 h / 6 h+ | 42 / 39 / 35 / 27% | 42 / 39 / 36 / 31% |
  | Asia / London / New York / afternoon | 29 / 43 / 47 / 34% | 29 / 44 / 48 / 32% |

- *Two minutes later.* Measured from two minutes after the close, the one supported strong-move result is -6.4
  points (-10.7 to -2.2), so about a quarter of it is an immediate snap back. It fades by 4 hours (-2.0).

**Correction to gold-behaviour.md:** longer quiet does go with fewer failed breakouts, but random moments with the
same distances do about the same, so it is not a property of long quiet.

**Checked separately:** new code that shares nothing with the engine rebuilt all 8,777 strong moves and 8,725
one-hour outcomes from the 1-minute files (all agree) and 1,500 random breakouts (no mismatch).

**Limits.** Thirds are ranked against earlier events only. 42 tests are corrected for each other but the same years
were used in earlier work. The high-low range is measured on 15-minute candles, so durations are in steps of
15 minutes, and usual durations sit near the end of each window. Only 16-20 strong moves ended at the opposite
end of the day's range: too few. After noon few 4-hour windows fit in the day. 2021 and later were not opened.

## Files

- [tests.csv](gold-conditions/tests.csv): every comparison at five horizons, with 95% range and each year.
- [groups.csv](gold-conditions/groups.csv): probabilities, sizes, durations and matched baseline for every group.
- [yearly.csv](gold-conditions/yearly.csv): the same probabilities for each year.
- [checks.csv](gold-conditions/checks.csv): the comparisons added afterwards.
- Every event with its conditions and outcomes: `~/TradingData/gold-conditions/` (not in git).
- Code: `src/trading_bot/backtesting/conditions.py`, `scripts/study_gold_conditions.py`,
  `scripts/recheck_gold_conditions.py` (the separate check).

## Follow-up on the closing position: exploratory

Written on 24 December 2026 before running, but **after** the finding above was known, on the same 2014-2020 data. It
describes the finding; it cannot confirm it. No threshold is changed and nothing after 2020 is opened.

- **Closing position** = (close - low) / (high - low) of the last 15-minute candle for a rise, (high - close) / (high -
  low) for a fall. 1 is the far end in the move's direction. Groups are the same thirds as before.
- **Move after h minutes**: price at h = 5, 15, 30, 60, 120, 240 minutes after the close minus the price at the close, plus
  when it goes on in the move's direction. Reported in $, and in ATR so years compare. Percentiles 5 to 95. 95% ranges
  for medians and averages come from drawing whole days again 1,000 times.
- **Continue / reverse at 5 minutes**: the same rule, 0.25 of the usual range of those 5 minutes.
- **Pullback or sustained**: average path of the near-end group minus the far-from-end group in the pieces 0-2, 2-15, 15-30,
  30-60, 60-120, 120-240 minutes; share of moves that go back 0.5 and 1 ATR at some point; and, for moves that had reversed at
  15 minutes, what they did from 15 to 60 minutes.
- **Splits**: rises and falls; size 1-1.5, 1.5-2, 2-3, over 3 ATR.
- **Is it special to strong moves?** The same comparison after hours that moved less than 1 ATR.
- **Significance**: p-values corrected for all 210 comparisons (42 tests at 5 horizons); repeated with only the first strong move of
  each day; and with moves at least 4 hours apart.
- **Fairness of the chance comparison**: (a) treat random moments as if they were breakouts, which must give about zero;
  (b) scale distances by the usual 4-hour range instead of ATR; (c) never draw from the breakout's own day or from within 4
  hours after another breakout; (d) compare hour, volatility and ATR of real and drawn moments.

### Follow-up results (24 December 2026, exploratory)

- **Where the thirds lie.** The cut-offs move slowly as events arrive: 0.67 / 0.85 at the end of 2014, 0.69 / 0.87 at the
  end of 2020. Middle positions of the groups: 0.52, 0.78 and 0.94, so "far from end" is about mid-candle.
- **How far.** Near-end moves, change from the close in the move's direction: median -$0.14, -0.20, -0.21, -0.26, -0.20,
  -0.15 after 5, 15, 30, 60, 120, 240 minutes; average -0.10, -0.10, -0.06, -0.08, -0.03, -0.04. The 95% range of the
  average includes zero from 30 minutes on, that of the median at 240 minutes.
- **More often, not further.** The middle outcome is a small step back, but the moves that go on are large enough to bring
  the average close to zero.
- **Quick, not sustained.** The difference in frequency is there within 5 minutes (-11.9 points) and gone by 4 hours (-4.0,
  -8.5 to +0.5). Near-end moves that had reversed at 15 minutes went no further by 60 minutes on average (+0.005 ATR).
- **Both directions at 15 and 60 minutes** (rises -9.1 and -7.5 points, falls -13.5 and -10.2). By size it is clear for
  1-1.5 and 1.5-2 ATR at 15 minutes, suggestive for 2-3 ATR, unknown over 3 ATR (78 against 59 moves).
- **Not special to strong moves.** Hours under 1 ATR show the same at about half the size (-6.0 points at 15 minutes).
- **Significance.** Corrected for all 210 earlier comparisons the frequency difference holds at 15 and 30 minutes (p under 0.001) and
  60 minutes (p = 0.018), not at 120 or 240. With one move a day: p = 0.0015, 0.0015, 0.022, before any correction. The
  difference in *average* move, and the version measured from two minutes later, do not survive the correction.
- **Chance comparison.** Random moments treated as breakouts gave -0.1 points (-1.0 to +0.9), so the method is not biased. Failures,
  real minus chance: -0.3 as published, -0.7 with distances in usual 4-hour ranges, +0.9 (-0.1 to +1.8) with drawn
  moments kept away from breakouts. The published chance rate was 39.2%; new random draws give 39.4%.

Files: [close_distributions.csv](gold-conditions/close_distributions.csv),
[close_follow_up.csv](gold-conditions/close_follow_up.csv),
[breakout_fairness.csv](gold-conditions/breakout_fairness.csv), [breakout_match.csv](gold-conditions/breakout_match.csv).
Code: `scripts/study_candle_close.py`.
