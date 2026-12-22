# How gold behaves: the research engine

We do not start from a strategy. We look at every completed 15-minute candle, write down what the
market looked like, and measure what happened next. Rules below were fixed before any result was seen.

## Rules

**Moments.** Every 15-minute candle closing 18:15-12:45 New York, so each trade has at least 4 hours
before 16:45. Entry is the next minute's price. A buy and a sell are both measured each time.

**What we record** (only things known at that moment; sizes are in units of the 1-hour ATR):
candle body, close position, wicks, candle size, moves over 1h / 4h / 1 day / 5 days, change in
speed, candles in a row, straightness of the move, trend against the 4h average, volatility against
normal, squeeze, today's range used, activity (price updates) against normal for that time,
distance to the highs and lows of the last 4 hours, today, yesterday and 20 days, how often the day's
high and low were tested, whether moves tend to continue, spread against normal, session, weekday.
Activity is not real buying or selling volume.

**What happened next.** Stop 1, 1.5 or 2 times the 1-hour ATR, target always twice the stop, held up
to 4 hours or until 16:45: 6 versions. Main version: 1.5 ATR until 16:45. If stop and target fall in
the same minute, it counts as a stop. Costs $0.35 an ounce.

**Random baseline.** The average of all trades with the same direction, year and hour. Hours
themselves are compared with the average of the year.

**Search, 2014-2020 only.**
1. Each measurement alone, in five equal groups.
2. Every pair of measurements, in three by three groups, main version only.
3. AI (boosted trees) on all measurements, always trained on earlier years and tried on 2017-2020;
   it trades its best 10%, with the cut-off taken from an earlier year.

**Luck check.** The whole search is repeated with days shuffled inside each year, so any link between
conditions and results is broken. A finding must beat the best result of 95% of these shuffled
searches.

**A finding passes only if** it beats the luck check, makes money after costs, makes money in at
least 5 of 7 years (AI: 3 of 4), has at least 500 moments on 200 days, and makes money in at
least 4 of the 6 versions (single measurements and AI).

**Then** passed findings are checked once on 2021-2022, and only what still makes money is looked at
once on 2023-2024. 2025-2026 stays closed until the user agrees.

**Stop.** If nothing passes, there is no trading rule to build from these prices, and we do not
change the settings and search again.

## Result, 2014-2020 (22 December 2026)

**Nothing passed. 2021-2022 and later were not opened.**

133,555 moments on 1,785 days, 33 measurements, 330 single groups and 9,418 pair groups (buy and
sell counted separately). $ are for $30 risk, after $0.35 an ounce; middle stop size $3.90.

| What | Target before stop | $ per 10 trades | Shuffled searches it beat (needs 95%) |
|---|---:|---:|---:|
| Buying at every moment | 29% | -31 | - |
| Selling at every moment | 31% | -20 | - |
| Best single measurement: buy, middle distance from the 20-day high | 32% | -7 | 0% |
| Highest-scoring pair: sell, tight range and far above today's low | 37% | +11 | 81% |
| Most profitable pair: sell near or below the 20-day low, volatility low against normal | 40% | +35 | 78% |
| AI, its best 10% (2017-2020) | 34% | -17 | 35 of 40 AI runs |

- 27% of all trades reached neither stop nor target by 16:45; "target before stop" leaves them out.
- The most profitable pair looks good alone (6 of 7 years up), but 22% of searches on shuffled data
  found something at least as strong. Among 9,748 groups that is what luck produces.
- The AI made money in 1 of 4 years.
- High activity with a strong move, a slowing move, a strong candle, a tight range: all lost money
  in both directions (-$17 to -$42 per 10). No session or weekday made money.
- Limits: a small edge can hide here. A single group needed about $4 a trade over the baseline to be
  noticed. News times, other markets and real order flow are not in the data.

Code: `src/trading_bot/backtesting/behaviour.py`, `scripts/study_gold_behaviour.py`.
