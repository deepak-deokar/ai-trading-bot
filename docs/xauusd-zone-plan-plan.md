# The video's simple 15-minute plan on gold: test rules (written before any result)

Source: the simplified plan at 8:12 of https://www.youtube.com/watch?v=1F7rFzRSsqY, notes in
[trading-basics-from-video.md](trading-basics-from-video.md). Data: XAUUSD 1-minute bid/ask.
Step 1 on 2014-2020; 2021-2022 only for a version that passes; 2023-2024 once for one
chosen version; 2025-2026 not loaded.

Sells are described; buys are the exact mirror. All signals use completed 15m candles.

## Structure

- A downtrend range has a **real high H** and a **low L** (the lowest price since H).
- While price has not climbed back to halfway between H and L, new lows only extend the
  range. Once it has, L is a finished swing low.
- **Break of structure:** a 15m candle closes below a finished L. The new H is the highest
  price between that L and the break. A wick below does not count.
- **Shift:** a 15m candle closes above H. The trend turns up, and the lowest price since H
  becomes the real low.

The halfway line as the test of a "significant pullback" is my choice; he leaves it to the
eye. It is the same line his plan uses for premium / discount.

## The sell zone, at the top of the range

- **Whole pause (main):** from H down to the lowest low of the candles from the high until
  the drop starts. The drop starts with the first candle closing more than 1 ATR(14) below H.
- **One candle:** from H down to the low of the last up candle at or before the high.
- The lower edge must be above halfway.

## Liquidity (both needed in the main versions)

- **Zone swept a high when made:** a 15m swing high (2 candles each side) in the 96 candles
  before H, not passed until the last 4 candles before H, that price closed back below
  within 4 candles after H.
- **Inner high to run:** a 15m swing high between H and L, below the zone's edge.

## Order

- Sell limit at the zone's lower edge, live once the break has closed. It fills only if the
  bid goes at least $0.05 past it. If price reaches the edge outside trading hours, the zone
  counts as used. One trade per range, one position at a time.
- **Stop** 0.1 ATR above H. **Target 3x the risk.** Nothing is moved. Out at 16:45 New York.
- Skipped if the stop is less than $1 away. Risk $30. No new trade after 3 losses in a day.
- **Hours:** his (06:00-09:00 and 11:00-14:00 UTC), or longer (02:00-12:00 New York).

Versions: 2 zones x 2 hours x liquidity needed / not needed = **8**. Main: whole pause, his
hours, liquidity needed.

## Costs

$0.35 per ounce (2-pip spread and $5 per lot, reported by the user's friend, not yet
confirmed), $0.25, and my cautious ~$0.55 (recorded spread, $10 per lot). Slippage $0.05 on
stops and time exits, and on entry too, to keep the totals comparable.

## Judging

- Random trades: same clock time (UTC) on another day of the same year, same direction,
  stop and target in the same average-daily-range units, 200 runs.
- **Pass:** at least 150 trades, profitable at $0.35 and at ~$0.55, and better than 99% of
  random runs at $0.35. A version that is profitable only at $0.35 is reported as "needs the
  friend's costs", not as a pass.
- Also reported: how often the target came before the stop, without costs, against the 25%
  that chance gives.
- Before the run, a few setups from 2014 are drawn and compared with the video by eye, to
  check the drawing, without looking at total results.

## Expectation written down beforehand

Similar "price returns to a level" ideas matched chance on gold. I expect about 25% winners
and a loss about equal to the costs. With the liquidity rules there may be few trades.

## Amendment 1 (before any gold data was used)

On made-up price paths the halfway rule gave only 3 breaks in 3,000 candles: after a long
move nothing counts as a pullback, so the range keeps growing. His charts show new
breaks about every day, and in his second example (8:24) a bounce of roughly 3-4 candle
heights already makes a finished low. New rule: L is a **finished swing low once price has
climbed at least 3 ATR(14) above it**. The zone's edge must still be above halfway.
