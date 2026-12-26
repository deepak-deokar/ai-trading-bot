# How gold behaves: the research engine

**Read [gold-reference.md](gold-reference.md) first.** It holds the final numbers; some below were corrected later.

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

## How gold moves, 2014-2020

A description, not a trade test. "Normal day" is the average high-low range of the last 20 days.
Times are New York. From `scripts/describe_gold_behaviour.py`.

**When.** The three hours from 08:00 each move about a third of a normal day; most other hours
11-20%. The high of the day is made in 08:00-12:00 on 30% of days, the low on 32%.

**How far from any moment** (% of a normal day):

| Next | Usual furthest move one way | 1 time in 5 it is more than | Usual move against a buy |
|---|---:|---:|---:|
| 1 hour | 12 | 21 | 7 |
| 2 hours | 17 | 30 | 10 |
| 4 hours | 26 | 44 | 15 |

After a busy last hour the next 4 hours usually move 33%, after a quiet one 22%.

**After a one-hour move** of half an hourly ATR or more, the next hour turns back 53% of the time
(52-55% in every year). But the average result of betting on it is $0.01 an ounce before costs:
when the move goes on, it goes on further than it turns back.

**After a strong 4-hour move**, it goes half as far again before giving half back 51% of the time
(chance 50%). Once half has been given back: 37% make a new high or low that day, 39% give all of
it back, 24% neither.

**Quiet and wild days.** 21% of days are wild (1.3 times normal). After a wild day 25%, after a quiet
day 19%. After a busy Asian session the rest of the day usually moves 92% of normal, otherwise 78-79%.

**A 1:2 trade from any moment**, stop 1.5 hourly ATR, until 16:45: buys reach the target 21%, the stop
52%, neither 27%. The target usually takes 5 h 45 min, the stop 3 h 40 min.

**In short:** when and how far gold moves has patterns. Which way it moves is close to 50/50.

## Second question: what separates moves that go on from moves that turn back?

Rules fixed on 22 December 2026 before any result was seen.

Every moment now has a direction: that of the last hour. All measurements are turned to face it
(room ahead, wick against the move, and so on), and the two trades are **with** and **against** the
move. Same moments, stops, 1:2 target, costs and random baseline as above; holds of 1, 2 and 4 hours
and until 16:45 (12 versions). Main version unchanged: 1.5 ATR until 16:45. Trades that reach neither
line count at their real result.

1. **Compare the groups** (2014-2020). After one-hour moves of at least half an hourly ATR: those that
   went on in the next hour against those that turned back; and those that ran 2 ATR further before
   1 ATR back within the day against the rest. A difference counts at |t| of 3.3 or more, days as units.
2. **Search** (2014-2020) singles, pairs and AI, with the shuffled-days luck check as before.
3. **Check on unseen years.** The luck check is strict and can miss a real effect, so the five
   strongest findings that make money after costs in at least 5 of 7 years go to 2021-2022 even if
   they fail it, leaving out any that share more than half their moments with a stronger one. The best
   pair of the first search goes too. Six checks, once.
4. **It counts as repeatable** only if in 2021-2022 it makes money after costs and beats the random
   baseline with t of 2.4 or more (5% chance of any false alarm among six). Then 2023-2024, once.
5. If none does, these measurements do not tell us the direction, and this search is finished.

**Added after the 2014-2020 search and the six checks, before the AI was tried on 2021-2022.** The AI
passed the luck check (99%) and made money in 3 of 4 years, so under the first rules it earns the
unseen check, which the list of six left out. Same settings, trained again at the start of each year
on earlier years only, cut-off from the year before. In 2021-2022 it must make money after costs:
t of 2.4 or more counts as repeatable; t of 1.65-2.4 as promising, and then 2023-2024 is opened once
and all of 2021-2024 must reach 2.4; anything less and it is dropped. We also report it taking one
trade at a time.

### Result (22 December 2026)

**Nothing was repeatable on 2021-2022. 2023 and later were not opened. This search is finished.**

**The two groups were almost the same beforehand.** 49,731 strong one-hour moves, 46.9% went on.
Chance of going on, lowest fifth to highest fifth of each measurement:

| Measurement | Lowest | Highest |
|---|---:|---:|
| Last candle's strength in the move's direction | 49.3% | 46.2% |
| Closed near the end of its candle | 48.7% | 45.3% |
| Distance behind, to the 20-day extreme | 45.3% | 49.5% |
| Last 2 hours' range against the last day's | 45.9% | 48.9% |
| Trend in the same direction | 44.6% | 47.9% |
| Activity | 47.0% | 46.5% |
| Change in speed | 47.4% | 47.3% |

The first five differences are real by the |t| 3.3 rule, but no group reached 50%, and none was worth
more than $0.15 an ounce against costs of $0.35. The biggest gap was the first session (18:15-20:00):
41.9% went on, about $0.26 an ounce in favour of turning back, still below costs.

**What looked best on 2014-2020, then on unseen 2021-2022** ($ per 10 trades, after costs):

| Finding | 2014-2020 | 2021-2022 | t (needs 2.4) |
|---|---:|---:|---:|
| With the move: range already wide, little of today's range used | +19 | +11 | 1.5 |
| With the move: middle distance to today's and 20-day extremes ahead | +9 | -25 | -0.7 |
| With the move: far from the 20-day extreme behind, it was not tested | +15 | -14 | 0.2 |
| With the move: range already wide, early sessions | +11 | -3 | 0.6 |
| With the move: middle trend, some room behind today | +4 | -26 | -1.0 |
| First search: sell near the 20-day low in low volatility | +35 | +9 | 0.2 |
| AI, its best 10% (found on 2017-2020) | +16 | -39 | -1.1 |

- Random trades made -$23 (with) and -$29 (against) per 10 on 2014-2020, -$14 and -$12 on 2021-2022.
- One pair beat the luck check (wide range and many tests of the extreme ahead, with the move) but made
  only +$2 per 10 and had 4 good years of 7, so it was not among the checks.
- The AI beat 99% of shuffled runs on 2017-2020, then lost. One trade at a time it made -$81 in
  2017-2020 and -$1,665 in 2021-2022.
- 2021-2022 has now been used and is no longer unseen.

Code: `scripts/study_gold_moves.py`.

## Third question: do paths, changes and timing tell us more than single moments?

Agreed with the user on 22 December 2026 and fixed before any result was seen.

**Years.** 2014-2020 to find, 2021-2023 to check, 2024 once and only for an exceptional result.
2025-2026 are never opened. (2021-2022 was used once above; some older tests used 2023-2024.)

**Trades.** Stop 1.5 hourly ATR, target twice that, out at 16:45, $0.35 an ounce. Entries 18:15-12:45
New York. A trade that reaches neither line counts at its real result.

**Event clock.** An event is price moving one hourly ATR from the last event (or from the day's
start), checked every minute. Its direction is the direction of that move.

**Eight comparisons, no others.** The score is the "with" trade minus the "against" trade, before costs.

1. *Path of the event*, each against all other events of that year:
   - sudden after quiet: at least two thirds of an ATR in the last 15 minutes, after 2 hours whose
     whole range was at most 1.25 ATR;
   - steady: not sudden, and straighter than the middle event (net move over the sum of 5-minute moves);
   - choppy: not sudden, and less straight than the middle event.
2. *Change of state*, at 15-minute closes, first moment only, each against the same setting without the change:
   - sideways to trending: 1-hour ADX reaches 25 after being under 20 (direction of the last 4 hours),
     against hours when it has been 25 or more for at least 12 hours;
   - tight to wide: a close outside the last 4 hours' range when that range was in its lowest quarter,
     against the same breakouts from other ranges;
   - strong to slowing: 2 ATR or more in 3 hours, then under 0.25 ATR further in the next hour, against
     the same moves that made 0.5 ATR or more in that hour.
3. *Timing*, all events, with the move, a missed trade counting as zero: entering a third of an ATR
   better on a pullback within 2 hours, and entering a third of an ATR later on confirmation within 2
   hours, each against entering at once.

We also report how often the direction was right at 16:45, ignoring stops.

**To pass on 2014-2020:** a score stronger than the best of eight in 95% of runs with each day's sign
flipped at random, money after costs for the better side, and money in at least 5 of 7 years.
**On 2021-2023:** the same side makes at least $30 per 10 trades ($30 risk), in each of the three
years, with t of 2.4 or more. Only that counts as exceptional and earns the one look at 2024.
**If nothing passes,** we stop looking for direction in gold's price history. No adjusted versions.

### Result (22 December 2026)

**None of the eight passed on 2014-2020, so this test did not open 2021-2023 or 2024.** As agreed, we
stop looking for direction in gold's price history.

16,410 events on 1,805 days. $ per 10 trades after costs, for the better side. "Target first" leaves
out trades closed at 16:45; chance is 33%.

| Comparison | Cases | Better side | Target first | $ per 10 | Good years | Beat luck (needs 95%) |
|---|---:|---|---:|---:|---:|---:|
| Sudden after quiet | 1,729 | against | 31% | -28 | 0 of 7 | 0% |
| Steady | 7,340 | with | 32% | -19 | 0 of 7 | 2% |
| Choppy | 7,341 | against | 29% | -29 | 0 of 7 | 0% |
| Sideways to trending | 355 | with | 30% | -12 | 3 of 7 | 0% |
| Tight to wide | 3,854 | against | 31% | -18 | 0 of 7 | 0% |
| Strong to slowing | 3,312 | against | 27% | -32 | 0 of 7 | 0% |
| Entry on a pullback | 13,226 of 16,410 filled | with | 32% | -21 | 0 of 7 | 0% |
| Entry on confirmation | 12,398 of 16,410 filled | with | 33% | -13 | 1 of 7 | 99.8% |

- "Better side" is the side the comparison pointed to; it can still make less than the other side.
- **Direction or timing?** Direction. Ignoring stops, price was on the event's side at 16:45 in 48.8%
  of cases. Entering at once lost $21 per 10. A pullback entry changed nothing. Waiting for
  confirmation helped a little and reliably, but only brought the target up to chance, not above it.
- After the first run the price of entries that jumped past their level was corrected; confirmation went from
  -$12 to -$13 and no conclusion changed.

Code: `scripts/study_gold_paths.py` (refuses 2024 and later).

## Statistics of how gold moves, 2014-2020 (22 December 2026)

No trades. Real dollars an ounce, New York time. From `scripts/gold_statistics.py`; run it for every number.

**Definitions.** *Furthest movement*: from the price now to the highest or lowest price inside the window,
whichever is further. *Usual*: the median, half of cases are bigger. *1 in 5*: one case in five is bigger.
*Hourly ATR*: simple average of the last 14 completed one-hour true ranges, max(high, previous close) - min(low, previous close) (median $2.72). *Strong move*: 1 ATR or more in 1
hour, 2 or more in 4 hours. *Continues / reverses*: price ends the next window of equal length further on
/ back. *Quiet*: range in the lowest fifth for that clock time. *Quiet stretch*: 1 hour or more inside
20% of a normal day. *Busy hour*: range 1.5 times the average of that clock hour over 20 days. *Wild
day*: 1.3 times the average range of the last 20 days.

**How far**

| Window | Usual | 1 in 5 | Up, usual / 1 in 5 | Down, usual / 1 in 5 | 2017 usual | 2020 usual | Usual, % of price | After a strong hour |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 15 min | 0.89 | 1.72 | 0.48 / 1.15 | 0.48 / 1.15 | 0.71 | 1.76 | 0.07 | 1.37 |
| 30 min | 1.29 | 2.47 | 0.70 / 1.66 | 0.70 / 1.67 | 1.01 | 2.49 | 0.10 | 1.89 |
| 1 h | 1.88 | 3.57 | 1.02 / 2.39 | 1.03 / 2.43 | 1.47 | 3.57 | 0.14 | 2.63 |
| 2 h | 2.78 | 5.22 | 1.53 / 3.50 | 1.54 / 3.56 | 2.17 | 5.20 | 0.21 | 3.61 |
| 4 h | 4.19 | 7.68 | 2.31 / 5.17 | 2.34 / 5.30 | 3.23 | 7.78 | 0.32 | 5.02 |
| 8 h | 6.50 | 11.37 | 3.57 / 7.88 | 3.69 / 7.95 | 4.96 | 11.71 | 0.49 | 7.57 |

**After a large move** (next window of equal length; average sizes)

| First move | Middle size | Continues | Size if it continues | Size if it reverses |
|---|---:|---:|---:|---:|
| 1 h, 0.5-1 ATR | 1.80 | 47% | 1.73 | 1.61 |
| 1 h, 1-2 ATR | 3.28 | 47% | 2.18 | 1.85 |
| 1 h, 2-3 ATR | 5.78 | 48% | 2.70 | 2.27 |
| 1 h, 3+ ATR | 9.40 | 51% | 3.74 | 2.90 |
| 4 h, 1-2 ATR | 3.43 | 50% | 3.79 | 3.47 |
| 4 h, 2-3 ATR | 5.88 | 49% | 4.05 | 3.61 |
| 4 h, 3-4 ATR | 8.70 | 49% | 4.71 | 4.10 |
| 4 h, 4+ ATR | 13.51 | 48% | 4.79 | 4.23 |

Followed until price gives half the first move back: after 1 h moves a continuation usually runs $3.02 in 45
minutes, a reversal $2.98 in 60; after 4 h moves $5.11 in 105 and $4.91 in 150.

**Quiet periods.** Next hour's range after a quiet 1 / 2 / 4 / 8 hours: 82 / 81 / 81 / 83% of usual, after wide
ones 127-130%. Big moves (1.5 times usual) in the next 4 hours: 13-16% after quiet, 30-31% after wide.
Quiet stretches last 105 minutes in the middle case, 1 in 5 over 195; about half end in any further
hour. Length does not matter: the next 4 hours go $2.55-3.06 past the edge whatever the length.
Price comes back through the whole range in 41% of cases after 60-90 minutes, 25% after 6 hours.

**High volatility.** 14% of hours are busy. After one, the next hour is busy 33% of the time (11%
after other hours), 25% after 4 hours, 21% after 24. Range against average: 121% after 1 hour, 106%
after 3, 101% after 8; other hours 83-86%. After 1 / 2 / 3 / 4 / 5 busy 15-minute candles in a row the
next is busy 29 / 41 / 50 / 62 / 67%. Next hour busy again by session: Asia 33%, London 27%, New York morning 33%,
afternoon 40%. Busy hours are one-directional 52% of the time (normal 30%, quiet 17%), up 50% of the time.
Wild days: 21%; the next day is wild 27% of the time (20% after other days); 78% stand alone.

### Checked year by year, without overlap (22 December 2026)

Every value for every year: [gold-statistics-by-year.md](gold-statistics-by-year.md). "No overlap" uses one
moment per window, on a fixed clock grid, or counts each run or stretch once.

| Finding | Result | Years |
|---|---|---:|
| Bigger first 1h move, bigger continuation (in ATR: 0.60, 0.79, 0.99, 1.40) | holds | 7 of 7 |
| Reversals grow too (0.55, 0.65, 0.83, 1.04) | holds | 6 of 7 |
| After 3+ ATR, continuations are bigger than reversals | holds | 7 of 7 |
| Longer quiet, fewer failed breakouts: 4-6h against 1-1.5h, and 6h+ against 1-1.5h | holds | 7 of 7 |
| Same with stretches inside 10% of a normal day: 2-3h (53%) against 1-1.5h (61%) | holds | 7 of 7 |
| More busy candles in a row, next more often busy, for 0 to 3 in a row | holds | 7 of 7 |
| The same for every step from 0 to 5 | holds | 5 of 7 |
| Busy hours more one-directional than normal and quiet hours (random directions give the same, see [gold-volatility.md](gold-volatility.md)) | holds | 7 of 7 |
| The hour after a busy hour is more one-directional | no: 29%, 29%, 30% after busy, normal, quiet | - |
| Big moves more common after wide than quiet periods | holds | 7 of 7 |
| Wild days follow wild days | clear only in 2016, 2019 and 2020; reversed in 2017 | 3 of 7 clearly |

**Later correction (24 December 2026):** random moments with the same distances to both edges fail about as
often, so fewer failures after long quiet are not a property of the quiet ([details](gold-conditions.md)).

Range width does not explain the failed breakouts: widths are 18-19% of a normal day at every length, and with
width and session held equal the failure rates are 40, 40, 39, 37, 34, 25%.

**Corrections.** (1) An hour after a strong hour moves 13% more than usual, not 40%: the rest was time of day and
year. (2) After 5 busy candles in a row the next is busy 67%, not 75%, when each run counts once. (3) Session
labels for busy hours were one hour off. (4) Wild-day persistence comes mostly from 2020.
