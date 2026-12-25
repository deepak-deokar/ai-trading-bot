# When is gold's next move more predictable? 2014-2020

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
