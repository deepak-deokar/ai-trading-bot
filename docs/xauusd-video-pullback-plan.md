# Video setup: 4h trend, deep pullback, 15m turn (rules written before any result)

Source chosen by the user: "How to Start Day Trading in 2026" (The Trading Geek),
2:27:37-2:56:00, https://www.youtube.com/watch?v=1F7rFzRSsqY. The example there is EUR/JPY
and held for days; here it is gold and same-day only.

Data: XAUUSD 1-minute bid/ask. Step 1 on 2014-2020; 2021-2022 only for a version that
passes; 2023-2024 once for one chosen version; 2025-2026 not loaded.

## Setup (buys; sells are the exact mirror)

Swing = a candle higher / lower than the 2 candles on each side, used only once those
2 later candles have closed. 4h candles start at 17:00 New York, as on MT5 charts.

1. **4h uptrend leg.** The newest 4h swing high H is above the swing high before it, and
   the last 4h swing low L before H is above the swing low before that. The leg ends
   when price goes above H or below L, or a newer 4h swing high is known.
2. **Discount.** The lowest price since H (the pullback low P) is below the halfway
   point of L and H.
3. **Market shift.** A 15m candle closes above the last 15m swing high made between H
   and P. A new lower P cancels it and the wait starts again.
4. **Higher low.** The first 15m swing low after the shift that stays above P, within
   96 candles of the shift.
5. **Entry** at the next 15m open once that low is known, 18:00-14:45 New York (if the
   low is known outside those hours, the next higher low counts). One trade per P, one
   position at a time, no new trade after losing $60 in a day.
6. Skipped if the target is less than 1x the risk away.

## Versions (12)

- Entry and stop: **higher low, stop 0.1 ATR below the higher low** (the video's);
  higher low with the stop below P; at the shift candle with the stop below P.
- Target: **H** (the video's), or 2R.
- Demand zone: **off**, or on = P lies inside a 1h down candle between L and H whose low is
  in the lower half, and after which a close within 3 candles is at least 1 ATR(1h)
  above its high.

The main version is the first choice in each line. Everything closes at 16:45. Stop and
target on touch; stop first if one minute touches both. Risk $30. Costs: Equiti
cautious, 2x, raw, none, as in the earlier studies.

## Judging

- Random twins: same clock time on another day of the same year, same direction, stop and
  target in the same ADR units, 200 runs.
- **Pass step 1:** at least 150 trades, profitable at Equiti cautious and at 2x, beats at
  least 99% of twin runs. Then 2021-2022 must be profitable and beat 95%.
- For information only, no costs, no version can pass on it: if trades were simply left
  open (up to 10 trading days), how often is H reached before the stop, against the
  1 / (1 + target R) that pure chance gives? This shows whether the video's idea has
  something that the same-day rule cuts off. It is not a proposal to hold overnight.

## Expectation written down beforehand

The target is far away compared with a same-day move, so many trades will end at 16:45.
The similar swing-pullback test broke even at best. I expect a small edge before costs at
most, and no pass.
