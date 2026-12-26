# Gold market behaviour: reference

Consolidated 26 December 2026 from saved results, then updated with the [validation on 2021-2023](gold-validation.md). Where an older page says something
different, **this page is right**; section 7 lists what changed. Times are New York, $ are per ounce, years 2014-2020 unless stated.

**How sure are we?** Every finding carries one label.

| Label | Meaning |
|---|---|
| **Confirmed** | Predictable, and held again on 2021-2023 under rules fixed beforehand |
| **Predictable** | Known beforehand, clear statistics, same direction in at least 6 of 7 years; not rechecked later |
| **Description** | True of moves that already happened; says nothing about the next one |
| **Unverified** | Looks real in 2014-2020 but is a lead, or passed only there |
| **Not established** | Tested, evidence too weak either way |
| **Rejected** | Tested, and explained by chance, distance or volatility, or failed on later years |

**Five findings were rechecked on 2021-2023:** three hold clearly, one weakly, one was not reproduced. Those years had been used by other studies, but not for these findings.
Everything else on this page has only been seen in 2014-2020.

## 1. The short version

**Confirmed on 2021-2023: when and how much gold moves.**
- 08:00-11:00 is the most active time, every year.
- Volatility continues, and quiet continues. Busy periods fade over about 3 hours but stay above normal for a day or more.
- After high volatility the next hour is bigger in *both* directions by the same factor (about 1.3; 1.75 after two high hours).

**Not established: which way.**
- After strong moves, breakouts, busy runs, near the day's high or low, in any session: no condition gave a usable direction.
- Seven of the best direction findings were tried on 2021-2022, AI included. None passed.

**Leads, not to be relied on:**
- A strong move that closes at the very end of its candle steps back more *often* (38% against 30% that go on, after an hour). Held on 2021-2023, but only just; not clear there at
  15 and 30 minutes. The average change is small.
- After two high hours a new move covers less distance than volatility alone would give: -0.13 ATR in 2014-2020, only -0.04 (-0.18 to +0.10) in 2021-2023. **Not reproduced.**
- Gold goes back and forth slightly more than random directions would. Seen only in 2014-2020.

## 2. Data

HistData XAUUSD ticks, January 2014 to October 2026, built into 1-minute bid/ask bars, mid price used. 2014-2020: about 1,800 trading days.
Bars are in `~/TradingData/xauusd/`; build with `scripts/fetch_xauusd_history.py` and `scripts/build_xauusd_bars.py`.

| Years | Role | What has already seen it |
|---|---|---|
| 2014-2020 | Find | Everything. Searched many times, so results here are optimistic |
| 2021-2022 | Check | Seven direction checks (section 5), the validation of five findings, older trading and AI studies. **Not unseen** |
| 2023 | Check | The validation of five findings (123 complete days); older trading, news and AI studies |
| 2024 | Final check, once, only for something exceptional | Older trading, news and AI studies; February-July also in an early market-state study |
| 2025-2026 | **Never opened** | Our own scripts tested no rule on them. But one old study showed 2025's usual range in five half-hour windows, the data-quality report covers both years, and in TradingView the zone rules were run on 31 August-14 December 2026 (40 trades, -$26) and a built-in strategy on recent months. Those months are not unseen |

**Quality.** February-July 2023 has only 66-84% of normal minutes (551 unexplained gaps in 2023, 9-15 in other years to 2022): only 123 days have complete data and complete history before them.
Quoted spreads were almost fixed in 2014-2018. "Activity" or "volume" is the number of price updates, not real buying or selling.

| | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Usual daily range, $ | 14.45 | 14.63 | 15.88 | 11.92 | 11.29 | 13.31 | 25.08 |
| Usual hourly ATR, $ | 2.80 | 2.73 | 3.16 | 2.25 | 2.18 | 2.45 | 5.38 |

Dollar sizes belong to those years. Use ATR or usual ranges, not dollars, for any other period.

## 3. Definitions

| Term | Definition |
|---|---|
| Trading day | 17:00 to 17:00; no window crosses it |
| True range | max(high, previous close) - min(low, previous close) |
| **ATR** | Simple average of the last 14 *completed* 1-hour true ranges |
| Normal day | Average daily range of the 20 days before |
| **U**, usual range | Average range of the same clock window on the 20 days before |
| Usual / middle | The median, unless "average" is written |
| Closing position | Rise: (close - low) / (high - low). Fall: (high - close) / (high - low). 1 = the very end |
| Thirds | Rank among *earlier* events only; the first 200 events only serve to rank |
| Directionality | Net change, either way, divided by range |
| **Swing** | On 1-minute closes, a move ends when price comes back 1 ATR from its furthest point; the next move is then *confirmed*. Distance fixed at confirmation, restarts daily. The true start is only known at confirmation |
| **Coin-flip gold** | Every real 1-minute bar with its size and time, direction random. Keeps volatility and sessions, removes memory of direction |
| Points | Percentage points |

**Same word, different definition.** Check which one a result uses.

| Word | Versions |
|---|---|
| Strong move | (a) 1 h change of 0.5 ATR or more, every 15 minutes: [behaviour](gold-behaviour.md) "second question". (b) 1 ATR or more in 1 h, or 2 in 4 h: [statistics](gold-statistics-by-year.md). (c) as (b), at least 1 h (4 h) apart: [conditions](gold-conditions.md) |
| Continues | (a) ends the next equal period further on, two outcomes. (b) at least 0.25 U further, with "neither" as third outcome. (c) half the first move further before half is given back |
| Quiet | (a) range in the lowest fifth for that clock time. (b) an hour or more inside 20% of a normal day, which happens 8 times a day. (c) last hour 0.7 U or less |
| Busy / high | Range 1.5 times the 20-day average of that clock time: for a 15-minute candle, a clock hour, or the last hour ("high"). Sustained high: also the hour before |
| Breakout failed | Touches the far side of the quiet range within 4 h, counting the breakout candle (statistics) or not (conditions) |

## 4. Findings

### Timing and size

**P1, P2, P3 and P5 are confirmed on 2021-2023** (same size: 2.31 times other hours; 22.4 points; 10, 27, 37, 51%; 1.34 / 1.32 and 1.65 / 1.62). P4, P6 and P7 are predictable but not rechecked.

| # | Finding | Numbers | Years | Source |
|---|---|---|---:|---|
| P1 | 08:00-11:00 is most active | Usual hourly range $4.72, 4.56, 4.23 at 08, 09, 10; 11:00 $3.30, the rest $1.45-2.86 | 7 of 7 | [by year](gold-statistics-by-year.md) 1 |
| P2 | A busy hour is followed by busy hours | Next hour busy 33% (25-49% by year) against 11% after other hours (n 5,346 / 33,657). Range against average 121, 111, 106, 101, 98% after 1, 2, 3, 8, 24 h; a typical hour is about 84% | 7 of 7 for 1 h; after a day mainly 2016, 2019, 2020 | by year 5 |
| P3 | Busy candles build up | Next 15-min candle busy after 0, 1, 2, 3, 4, 5 in a row: 10, 29, 41, 50, 62, 67% (n 138,558 to 501) | 7 of 7 up to three; every step 5 of 7 | by year 5b |
| P4 | Wide periods lead to big moves, quiet ones do not | Move over 1.5 times usual in the next hour: 39% after a wide hour (32-53%), 11% after a quiet one (8-14%); 39% and 10% without overlap | 7 of 7 | by year 4 |
| P5 | Volatility stretches both sides equally | Next hour against normal: net move 1.30, smaller side 1.30, range 1.31 after high; 1.75, 1.74, 1.78 after sustained high (n 3,699 / 1,644 hours) | 7 of 7 | [volatility](gold-volatility.md) |
| P6 | More movement after a strong hour | Furthest move against the same clock time and year: +20, 17, 13, 9, 5, 3% over 15 min to 8 h | 7 of 7 for 1 h (+9 to +15%) | by year 2 |
| P7 | Bigger moves are followed by bigger moves, both ways | After 0.5-1, 1-2, 2-3, 3+ ATR: average continuation 0.60, 0.79, 0.99, 1.40 ATR; reversal 0.55, 0.65, 0.83, 1.04 | 7 of 7; reversal 6 of 7 | by year 3 |

**How far, any moment** (furthest point from the price now): usual $0.89, 1.29, 1.88, 2.78, 4.19, 6.50 over 15 min, 30 min, 1, 2, 4, 8 h; one time
in five more than $1.72, 2.47, 3.57, 5.22, 7.68, 11.37. Up and down are equal (1 h: $1.02 and $1.03).

### Direction: small effects

| # | Finding | Numbers | Label |
|---|---|---|---|
| D1 | A strong move whose last candle closes near its end steps back more often | Continues / reverses after 1 h 30 / 38% against 32 / 32% for mid-candle closes: -8.7 points (-12.9 to -4.4), 7 of 7 years, n 3,064 / 2,708. -11.1 at 15 and 30 min, -4.0 at 4 h. Passes correction for 210 comparisons up to 60 min | **Held weakly on 2021-2023:** -8.2 (-15.0 to -1.3), but -5.5 and -5.8 at 15 and 30 min, not clear. Median -$0.26, average -$0.08 (-0.19 to +0.04) at 1 h. About a quarter is an instant snap back; from 2 minutes later it no longer passes. Also present, at half the size, after ordinary hours |
| D2 | Gold goes back and forth slightly more than random | Next hour's directionality 0.43-0.44 against 0.47 for coin-flip gold in all four states, 7 of 7 years | **Unverified.** Part is flicker inside 15 minutes; 0.434 against 0.453 with 15-minute blocks |
| D3 | Moves stall after sustained high volatility | From confirmation: 0.87 against 1.00 ATR further (difference -0.13, -0.20 to -0.06); goes on 1 ATR 30.2 against 35.8% (-5.6, -8.5 to -2.7); 7 of 7 years; n 872 on 448 days | **Not reproduced on 2021-2023:** -0.04 ATR (-0.18 to +0.10), n 235. Distance only: no reversal (1 ATR on first 40%, back first 42%). They do not end sooner (86 against 77 min). Not clear against normal hours directly (-2.6, -5.7 to +0.5) |

### Descriptions

- **After strong moves** (n 8,777): one third continue, one third reverse, one third neither, at every horizon: 31 / 35 / 34% after 1 h, against 30 / 33 / 37% for all moments.
- **Pullback inside a 1 ATR swing**: usual $1.26 or 0.52 ATR, one in five over 0.79 ATR (cannot exceed 1); 29, 26, 18% of the move for moves of 1-2, 2-3, 3+ ATR (medians).
- **Swings**: about 9 a day. From confirmation the furthest point comes after 30 min in the middle case; 61% alive after 1 h, 37% after 2 h.
- **Quiet stretches** (version b): usual length 105 min, one in five over 195; at any point about half last another hour; 90% end the same day.
- **Wild days** (1.3 times the 20-day average): 21% of days.

## 5. Rejected and not established

### Rejected

| Idea | Why |
|---|---|
| Long quiet leads to a big move | The opposite (P4). Length of quiet does not change how far a breakout goes ($2.55-3.06 in 4 h) |
| Long quiet, strong breakout candles or the Asian session make breakouts last | Random moments with the same distances to both edges fail as often: 39.1% real, 39.4% random (n 10,770). Beyond chance: length +2.3 points (-2.5 to +7.0), Asia +1.4 (-2.4 to +5.1) |
| Busy hours are specially directional | 52% one-directional against 30% in normal hours, but coin-flip gold gives 58%. A one-way hour is wide by itself. The hour after is not directional (29%) |
| Moves after sustained volatility end sooner, or reverse | They live as long and only cover less distance (D3) |
| Path of a move, change of state, entry timing | None of eight comparisons passed on 16,410 events. Price ended on the event's side 48.8% of the time |
| 33 measurements, 9,418 pairs and AI for a 1:2 move | Nothing beat shuffled data and costs. AI's best 10%: +$16 per 10 trades on 2017-2020, -$39 on 2021-2022 |
| Wild days predict wild days | 27 against 20%, but mostly 2020; reversed in 2017 |

**The seven checks on 2021-2022** ($ per 10 trades at $30 risk, found / checked): wide range with little of the day used +19 / +11; middle distance to
the extremes ahead +9 / -25; far from the 20-day extreme behind +15 / -14; wide range in early sessions +11 / -3; middle trend +4 / -26; sell near the 20-day low in low
volatility +35 / +9; AI +16 / -39. Best t 1.5; 2.4 was needed.

### Not established (difference in continues minus reverses, points, 95% range)

| Condition | Result |
|---|---|
| Strong move with volatility high against a normal day | -7.4 (-12.7 to -2.1), 6 of 7 years: weak |
| Strong move on the side of the 4-hour trend | +4.1 (+0.5 to +7.7), 6 of 7: weak |
| Strong 4 h rises against falls | +8.8 (+2.7 to +14.8), 6 of 7: weak, mostly 2018-2020 when gold rose |
| Strong 1 h rises against falls | +1.5 (-1.9 to +5.0) |
| Ending near the day's extreme against the middle | +3.0 (-0.5 to +6.6) |
| Much against little of the day's range used | +1.8 (-5.5 to +9.1) |
| 2 busy candles, same against mixed direction | +2.2 (-4.7 to +9.0) |
| 3 busy candles, same against mixed direction | +3.1 (-8.4 to +14.7) |
| Any session against the others, strong moves | largest -3.9 (-9.4 to +1.5), afternoon |
| Candle body, last 15 minutes' share, straightness, size, earlier 4 h and day, new 4 h extreme | all include zero |

*Noticed afterwards, so leads only:* after a swing of 3+ ATR the opposite swing goes on 1 ATR 32.6% of the time against 37.2% for coin-flip gold, 7 of 7 years. After a
1 h move over 3 ATR price drifted +0.20 ATR on (0.04 to 0.36), but +0.17 (-0.05 to +0.39) without overlap (n 161).

### Older trading, news and intermarket tests

These used stops, targets and costs. Reports are in the git tag `before-cleanup-2026-12-14` unless linked.

| Test | Result |
|---|---|
| Video zones, pullbacks, trend matching, box, breakouts, support and resistance, session windows, US news days | No reliable profit; see [SUMMARY.md](SUMMARY.md) |
| AI on the last 24 five-minute and 24 hourly candles | Direction 50-52% right on both 2021-2022 and 2023-2024 |
| **Dollar index, 10-year and 3-month yields, S&P 500, VIX and gold, at the previous US close**, for 08:00-12:00 direction, 2016-2024 (2,269 days) | **49.3% right**, 0 of 9 years up (`docs/xauusd-daily-model.md`) |
| World news and headlines (GDELT), same window | Direction 46-51% right on 2023-2024. *Size* of the move: rank correlation 0.16 without news, 0.30 with all inputs |
| Buying in Asian hours after a 20-day fall | About $25-45 a year, not significant |

## 6. Methods and limits

**In use:** definitions saved to git first; days as the unit of evidence because events overlap; correction for the number of tests (Holm);
same sign in 6 of 7 years; hour, year and volatility held equal; shuffled days, same-distance random moments and coin-flip gold as chance;
tests that later data cannot change earlier values; separate code that rebuilt events and outcomes (8,777 moves, 1,500 breakouts, 3,000 swings, 38,995 hours, no differences).

**Limits**
1. The same seven years were searched again and again. Corrections cover each study, not all of them together, so effects are probably smaller than shown.
2. 2020 weighs heavily: twice the usual range and the strongest volatility persistence.
3. Coin-flip gold is not a perfect twin: ATR $2.80 against 2.72, 9.4 against 9.0 swings a day. It loses gold's rise and any difference between rises and falls.
4. Same-distance moments are matched on hour, year and three volatility groups; differences of about 1 point can remain.
5. Durations from 15-minute candles come in steps of 15 minutes. After noon few 4-hour windows fit.
6. Prices come from one free feed. Other brokers differ, most of all in 1-minute detail (matters for D1 and D2).
7. "Not established" means not shown, not absent: effects of a few points can hide in the ranges given.

## 7. Corrections

| First said | Correct | Why |
|---|---|---|
| After a strong hour gold moves 40% more | 13% more | Time of day and year were mixed in |
| 75% busy after five or more busy candles | 67% after five | Long runs were counted many times |
| Longer quiet causes fewer failed breakouts | Explained by distance | Same-distance random moments |
| Busy hours are more directional | Random does the same | Coin-flip gold |
| Moves after sustained volatility die sooner; gap 6.4 points | They cover less distance; 5.6 points | Survival measured properly; 200 series instead of 20 |
| Next-hour-busy by session 34, 27, 29, 40% | 33, 27, 33, 40% (Asia, London, New York, afternoon) | Session labels one hour off |
| Wild days follow wild days | Mostly 2020 | Yearly values |
| ATR is the average high-low range | Average *true* range | Wording |
| 2023 onwards / 2025 never used | See section 2 | Older studies used 2021-2024; 2025 ranges were shown once |
| Confirmation entries -$12 per 10 trades | -$13 | Fill price when price jumped past the level |
| Volatility test on strong moves blank | -7.4 points | It was its own control |

## 8. Pending validations

Nothing here may be run without the user's go-ahead. Data: 2021-2023 (2021-2022 already used by other checks, 2023 thin from February to July). 2024 only once, for something exceptional. 2025-2026 never.
Rules: definitions of this page unchanged, thirds and averages from earlier data only, one run, result accepted.

| Finding | What must be seen again | Expected strength with 3 years* |
|---|---|---:|
| P1, P2, P3, P5, D1, D3 | **Done**, see [gold-validation.md](gold-validation.md). They cannot be confirmed again on 2021-2023 | - |
| P4, P6, P7 | Same direction in each year | high |
| D2 back and forth | Lower directionality than coin-flip gold with 15-minute blocks | high |
| Swing after 3+ ATR (lead) | Goes on less often | t about 3 |
| Weak: volatility, trend side, 4 h rises | Same sign | under 2: three years cannot settle them |

*Today's effect divided by today's uncertainty, widened for 3 instead of 7 years. Real effects are usually smaller than first found, so treat these as upper limits.

## 9. Starting point for intermarket research

1. **Already tried:** daily closes of the dollar, yields, S&P 500 and VIX for one morning window with a simple model (49.3%). Not tried: other markets *during* the day, whether they
   move before gold, what they add about size, periods when the link changes. Do not repeat the first.
2. **What must be beaten.** For direction: about 50%, or coin-flip gold. For size: what clock time and recent volatility already tell us (P1-P4), not a plain average.
3. **Known at the time.** Every outside value needs the moment it became available. Moving *together* with gold in the same hour is a description; only moving *before* it is a prediction.
4. **Data.** Free sources only. In hand: `~/TradingData/macro/daily_2013_2024.csv` (dollar, 10-year, 3-month, S&P 500, VIX; daily closes) and hourly GDELT news 2015-2024. No within-day data for other
   markets; downloading any needs the user's approval. Load 2014-2020 only.
5. **Hypotheses first**, few, each with a reason, in git before running.

## 10. Files

| Page and results | Script | What it holds |
|---|---|---|
| [gold-behaviour.md](gold-behaviour.md) | `study_gold_behaviour.py`, `study_gold_moves.py`, `study_gold_paths.py`, `describe_gold_behaviour.py` | Searches, group comparison, 2021-2022 checks, events |
| [gold-statistics-by-year.md](gold-statistics-by-year.md) | `gold_statistics.py` | Sizes, continuation, quiet, busy; every year |
| [gold-conditions.md](gold-conditions.md); [tests](gold-conditions/tests.csv), [groups](gold-conditions/groups.csv), [yearly](gold-conditions/yearly.csv), [checks](gold-conditions/checks.csv) | `study_gold_conditions.py`, `recheck_gold_conditions.py` | 42 tests, same-distance comparison |
| Same page, last part; [distributions](gold-conditions/close_distributions.csv), [follow-up](gold-conditions/close_follow_up.csv), [fairness](gold-conditions/breakout_fairness.csv), [match](gold-conditions/breakout_match.csv) | `study_candle_close.py` | Closing position, fairness of the breakout comparison |
| [gold-volatility.md](gold-volatility.md); [tests](gold-volatility/tests.csv), [groups](gold-volatility/groups.csv), [checks](gold-volatility/checks.csv), [verification](gold-volatility/verification.csv) | `study_gold_volatility.py`, `recheck_gold_volatility.py`, `verify_gold_volatility.py` | 16 tests, swings, coin-flip gold |
| [gold-validation.md](gold-validation.md); [results](gold-validation/results.csv), [details](gold-validation/details.csv), [verdicts](gold-validation/verdicts.csv) | `validate_gold_findings.py`, `recheck_gold_validation.py` | Five findings on 2021-2023 |
| [SUMMARY.md](SUMMARY.md) | zone and box scripts | Trading tests |

Scripts are in `scripts/`, shared code in `src/trading_bot/backtesting/` (`behaviour.py`, `conditions.py`, `volatility.py`), tests in `tests/`. Event tables:
`~/TradingData/gold-conditions/`, `~/TradingData/gold-volatility/` (not in git). Run with `PYTHONPATH=src .venv/bin/python scripts/NAME.py`.
