# XAUUSD box-theory scalping (rules written before running)

Source: the user's "Box Theory Scalping Strategy" specification (2026-12-11). This
file fixes how it is tested here, before any result is seen. Where the spec leaves a
choice open, the choice is written below.

## Data

* HistData XAUUSD 1-minute bid/ask bars. **Volume = tick count per minute** (the
  number of price updates). Spot gold has no exchange volume; MT5 shows this same
  tick volume.
* Candles of 1, 3 and 5 minutes are built from mid prices on the New York clock (a
  3- or 5-minute candle covers fixed clock slots, e.g. 09:00-09:04). Volume = summed
  ticks. The 15-minute trend candles are built the same way.
* Trading day 17:00-17:00 New York. No entries 16:30 or later; anything open is
  closed at 16:45. Nothing is held overnight. Candles never span the daily
  17:00-18:00 pause; boxes and indicators restart each day (no box uses the previous
  day's candles).
* Years: choose on 2014-2020, confirm on 2021-2022, look once at 2023-2024 only if
  something passes. 2025-2026 never loaded.

## Box (spec defaults)

At each completed candle t, from the 20 candles before it (t-20 .. t-1):
* box high / low = highest high / lowest low; range = high - low; ATR = average of
  the 14 true ranges ending at t-1;
* valid if range <= 3 x ATR, and at least 2 candles have a high within 0.2 x ATR of
  the box high with the first and last of them at least 2 candles apart, and the
  same for lows near the box low.

A valid box is frozen. It is checked from candle t on for 30 candles (expiry). Only
one box is active at a time; a new one is looked for after the active one breaks,
expires or its trade closes. One trade per box.

## Signals

Long breakout on a completed candle: close > box high + 0.1 x ATR; tick volume >
1.5 x the average of the 20 candles before it; body >= 50% of its high-low range;
close > open; optional trend filter: last completed 15-minute mid close above its
50-period EMA. Short mirrors it.

* **Entry A**: buy/sell at the next candle's open.
* **Entry B (retest)**: within the next 5 candles, a candle whose low comes within
  0.2 x ATR of the box high without going more than 0.2 x ATR below it, closing above
  the box high and above its open; enter at the next open. Otherwise cancelled.

## Stops and exits

* Stops: **box** (other side of the box -/+ 0.1 ATR), **mid** (box midpoint -/+ 0.1
  ATR), **atr** (entry -/+ 1.5 x ATR). ATR frozen at entry.
* Exits: target 1R / 1.5R / 2R / 3R; **measured move** (box range beyond the broken
  edge); **trail** (1.5 x ATR from the best close-side price, moved after each
  completed candle, never loosened).
* False-breakout exit (on/off): a completed candle closing back inside the box
  (long: close below box high) exits at the next open.
* Time exit after 20 candles; 16:45 exit.
* Stop and target are checked minute by minute on the 1-minute bid/ask bars; a
  minute touching both counts as the stop; a gap through the stop fills at the open.

## Money and costs

* $3,000 account, 0.5% risk ($15) per the spec, from the starting balance (no
  compounding, so years compare evenly). Lots rounded down to 0.01; skipped if 0.01
  lots risks more than $15.
* One position at a time; at most 10 trades a day; no new trade after the day's
  closed losses reach 2% ($60).
* Costs: **Equiti cautious** (recorded spread + $10/lot + $0.05 slippage per fill)
  and 2x. Also reported, not used to pass: **raw account** (fixed $0.15 spread + $7/lot
  + $0.05 slippage).
* "No costs" = fills at the mid price, no commission, no slippage.

## Variants (432)

Timeframe 1 / 3 / 5 min x entry A / B x stop box / mid / atr x exit 1R / 1.5R / 2R /
3R / measured / trail x false-breakout exit on / off x trend filter on / off.

Spec comparisons, on the default (entry A, box stop, 1.5R, false exit off, trend
off), each timeframe: (1) plain 20-candle range breakout with no width or touch rules,
(2) no volume rule, (3) the default itself. Each is reported with and without costs.

## Step 1: 2014-2020

For every variant: trades, win %, $ per trade and R per trade with no costs, at
Equiti cautious and at 2x, raw account, max drop, profit factor, longs vs shorts.

Random twins (200 runs) for every variant with at least 300 trades: each trade gets a
twin on the same day at a random candle open between 18:00 and 16:29, same direction,
same stop and target distance in $, the same 20-candle time limit (the trailing exit
trails by the same $; the false-breakout and measured-move rules become the plain
target and time limit). "Beats" = share of twin runs whose average net $ per trade is
below the real average. The number of variants beating the 95th percentile is
reported against 5% of the variants tested.

A variant passes step 1 if, on 2014-2020: at least 300 trades, profitable at Equiti
cautious **and** at 2x, beats >= 99% of twin runs.

## Step 2: 2021-2022

Passing variants are run once on 2021-2022: must be profitable at Equiti cautious and
beat >= 95% of twin runs. Of those, the one with the best 2014-2020 net $ per trade
whose neighbours (same settings, one step different in exit or stop) are also
profitable in 2014-2020 is chosen.

## Step 3: 2023-2024, once, only for the chosen variant

Profitable at Equiti cautious and at 2x, at least 100 trades, largest drop under
$600, beats >= 99% of twin runs. Win rate reported against the 50% goal.

## Left out on purpose

VWAP, minimum-ATR, spread, session filters and the parameter sweeps in section 14 of
the spec are not run in this round: with 432 variants already, more settings would
mostly find luck. They are tried only around a variant that passes step 2.

## Expectation written down beforehand

On 1-minute gold the ATR is roughly $0.5-1.5, so a box stop is about $1.5-4. Costs of
about $0.55-0.70 per ounce are then 15-40% of the risk on every trade, far more than
any breakout edge measured so far (about $0.25-0.45 per ounce). The 1-minute version
is expected to lose clearly after costs; 5-minute boxes have the best chance. If the
no-cost result is also flat, the box adds nothing over random entries.

## Amendment 1 (code built, full run not started; only 2019 looked at as a speed check)

1. **Box lifecycle.** A box ends at the first candle that closes beyond its buffer
   (or after 30 candles). The trade is taken only if that candle also passes the
   volume, body, direction and (if on) trend rules; otherwise the box is used up
   with no trade. The next box is searched from the following candle, whatever
   any trade is doing; while a trade is open, new signals are skipped (one position
   at a time). This keeps the boxes identical across all variants.
2. **Trend EMA** on 15-minute candles runs continuously across days (it uses past
   candles only); boxes, ATR and volume averages still restart each day.
3. **2x costs** doubles everything: the recorded spread, commission and slippage.
4. **Daily limits** (10 trades, -$60) pick the trades using the Equiti-cautious
   results; the same trades are then priced under every cost scenario, so the
   scenarios compare like with like.
5. Twins (200 runs) are priced at Equiti cautious.

## Amendment 2: slower candles (15-minute, 30-minute, 1-hour), written before running them

Asked for after the 1-5 minute result (0 of 432 profitable). Same rules as above
except:

1. **Timeframes** 15, 30 and 60 minutes (New York clock slots; hourly candles start
   on the hour).
2. **Boxes may use earlier days' candles.** Twenty 1-hour candles is most of a
   day, so the lookback, ATR and volume average run across days (still past
   candles only). The breakout and the trade must be on the same trading day;
   entries stop at 16:30 and everything closes at 16:45, so nothing is held
   overnight. The 20-candle time limit stays (on 1-hour candles 16:45 usually comes
   first).
3. **Trend filter** uses the EMA 50 on candles 4x the execution timeframe (1 h for
   15 m, 2 h for 30 m, 4 h for 1 h), so it stays a higher timeframe.
4. **Risk 1% ($30)** instead of 0.5%: with a 0.01-lot minimum, $15 cannot hold the
   $10-25 stops of hourly boxes. Results are also reported in R, which risk size
   does not change.
5. **Twins** for variants with at least 100 trades; step 1 needs at least 150
   trades (hourly boxes are rarer). Everything else in steps 1-3 is unchanged.

Variants: 3 timeframes x 144 = 432, plus the plain-range and no-volume comparisons.

## Amendment 3: the random twins were unfair (found after both runs, 2026-12-13)

The twins entered at a random candle of the **same day**, in the breakout's
direction. Many entered before the breakout, when nobody could know its direction,
so they gained from a move that had already been used to pick it. Proof: with no costs
random trades should average about $0, but averaged +$0.61 (standard error 0.11) for
the 5-minute plain range. The same flaw was fixed in the support/resistance study
(its amendment 1) and repeated here by mistake. Every "beats twins" figure in the
first version of both reports is therefore wrong, biased against the strategy. Net
results, which need no twins, are not affected.

New twins: the same clock time on a random other day of the same year, same
direction, stop / target / trail in the same ADR units, 200 runs. The no-cost average
of the twins is now reported as a fairness check. Pass rules are unchanged; both runs
are repeated in full. No other rule changes.
