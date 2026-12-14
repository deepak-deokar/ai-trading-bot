# Matching trends on 4h, 1h and 15m: test rules (written before any result)

Idea (from the user): the trend on a long timeframe also runs on the smaller ones, so
trade only when the 4-hour, 1-hour and 15-minute trends all point the same way.

## Data

XAUUSD 1-minute bid/ask bars. Step 1 on 2014-2020 only; 2021-2022 only for versions
that pass step 1; 2023-2024 once for one chosen version. 2025-2026 are not loaded.

## Trend of a timeframe (completed candles only)

- **ema**: up when EMA 20 > EMA 50 and the close is above EMA 50; down is the mirror.
- **swing**: up when the last two swing highs and the last two swing lows are both
  rising (a swing is a candle higher / lower than the 2 candles on each side, known
  only 2 candles later); down is the mirror.
- Otherwise no trend. 4-hour candles start at 17:00 New York, like MT5 charts.

## Question 1: does matching help at all? (no costs)

For every 15-minute close, the move of the mid price in the 15m trend's direction
over the next 1 hour, 4 hours and until 16:45, for: 15m trend alone, 1h agreeing, 4h + 1h
agreeing, and 1h agreeing but 4h opposite. Standard errors by trading day. Same entry
times as below. Also how often the timeframes agree.

## Question 2: can it be traded?

Entry at the next 15-minute open after a signal, 18:00 to 14:45 New York, so each trade
has at least 2 hours:

- **align**: the first close at which all required trends agree.
- **pullback**: all required trends agree and the 15m close crosses back over its EMA 20
  in the trend's direction (previous close on the other side).

Stops: **atr** = 1.5 x ATR(14) of 15m; **swing** = lowest low / highest high of the last
10 candles plus 0.1 ATR. Exits: 1.5R, 3R, or none (hold). Everything closes at 16:45.
Stops and targets fill on touch; if one minute touches both, the stop counts.
One position at a time; no new trades after losing $60 in a day. Risk $30.

Candidates: 2 trends x 2 entries x 2 stops x 3 exits = **24**, all needing 4h + 1h +
15m. The same 24 with "15m only", "1h + 15m" and "4h opposite" are comparisons
only and cannot pass.

Costs: Equiti cautious, Equiti 2x, raw account, none (as in the box study).

Random twins: same clock time on a random other day of the same year, same direction,
stop and target in the same ADR units, 200 runs. Their no-cost average must be near $0
(fairness check).

**Pass step 1:** at least 300 trades, profitable at Equiti cautious and at 2x, beats at
least 99% of twin runs. About 1 of 24 would beat 95% by luck. Step 2: profitable at
Equiti cautious and beats 95%. Step 3: as in the box study. Winners are reported against
the 50% goal.

## Expectation written down beforehand

The trends overlap: a 4-hour uptrend is built from the same rising 15-minute candles, so
agreement is common and partly automatic. It says what already happened. I expect an
edge well under the $0.55 per ounce cost, perhaps none.

## Amendment 1: one check on 2021-2022 at the lower costs (written before running it)

No version passed step 1 at Equiti costs, so this check was not due under the original
rules. At the lower costs a friend of the user reports ($0.35 per ounce, unconfirmed), one
lead stayed positive on 2014-2020: swing trends matching on 4h + 1h + 15m, pullback
entry, out at 16:45. It is run once on 2021-2022, unchanged, with both stops (ATR and swing).

**Keep or drop:** keep only if the ATR-stop version makes money at $0.35 **and** beats at least 95%
of random runs at that cost. Otherwise the idea is dropped. The swing stop is shown but
does not decide. About 90 trades are expected: enough to reject, not to prove.
