# How gold moves inside quiet and volatile periods, 2014-2020

Final numbers and corrections: [gold-reference.md](gold-reference.md).

Everything above "Results" was saved to git before any result was seen (24 December 2026). No trades. 2021 and
later stay closed.

## Already known, not repeated

[gold-behaviour.md](gold-behaviour.md): how long high volatility lasts; busy hours are one-directional while they
happen (52% against 30%), the hour after is not (29%), and goes the same way 47% of the time.
[gold-conditions.md](gold-conditions.md): busy candles in the same or mixed directions make no clear
difference. New here: swings, pullbacks inside moves, survival, one-sided against two-sided size, and a
comparison with random directions.

## Definitions

Mid prices, trading day 17:00-17:00 New York. ATR as before (14 completed one-hour true ranges).

**State**, known at a 15-minute close: the range of the last hour divided by the average range of that same
clock hour on the 20 days before. **Quiet** 0.7 or less, **normal** 0.7 to 1.5, **high** 1.5 or more, **sustained high**: high
now and also in the hour before it ("high" then means newly high). Separately, the number of **busy candles in
a row** (0, 1, 2, 3, 4 or more).

**The next window** (1 hour is main; also 2 and 4), starting on each full hour:
- *range* and *net move* against U, the usual range of that clock window over 20 days;
- *directionality*: net move, either way, divided by range (1 = straight line, 0 = ended where it began);
- *bigger side* and *smaller side*: furthest up and furthest down from the start, larger and smaller of the two;
- *two-way*: went at least 0.25 U both above and below the start; *turns*: swings of 0.5 ATR completed.

**Swings.** On 1-minute closes, a move ends when price comes back a set distance R from its furthest point; the next
move is then *confirmed*, in the other direction. R is 1 ATR (main) and 0.5 ATR, fixed at the previous confirmation.
Swings restart each day. At the confirmation, with the state known then:
- *goes on 1 R / 2 R*: price goes that much past the confirmation price before the move ends (day end: no);
- *minutes to the furthest point*, *still alive after 15, 30, 60, 120, 240 minutes* (only with that much day left);
- *further distance* in ATR and $.
- *Pullback inside a move*: the largest step back between a move's start and its furthest point, in ATR and as a share of the
  whole move, for moves that had a full end before the day closed.

**Coin-flip gold.** Every 1-minute bar keeps its size but gets a random direction (the bar is mirrored). This keeps when
and how much gold moves, and removes any memory of direction. All measurements, ATR and states are recomputed on 20
such series. If real gold equals coin-flip gold, a pattern comes from volatility alone.

**Predictive or descriptive.** Predictive: the state is known before the window or the rest of the move begins. Descriptive:
the state and the movement are the same hour, or the move had to be complete to be measured (pullbacks).

## Hypotheses: 16 main tests

- A (3). Directionality of the next hour: quiet, high, sustained high, each against normal.
- B (4). Directionality of the next hour against coin-flip gold, for each state.
- C (3). A confirmed 1 ATR move goes on 1 R: quiet, high, sustained high, each against normal.
- D (4). The same against coin-flip gold, for each state.
- E (2). After 3 or more busy candles in a row against none: directionality of the next hour; a confirmed move going on 1 R.

A, C and E hold clock hour and year equal; days are the independent unit; B and D add the uncertainty of the 20 series.
*Supported*: passes 5% corrected for all 16 (Holm) with the same sign in at least 6 of 7 years. *Weak*: |t| of 2 or more, 5
years. Otherwise *insufficient evidence*. Everything else is description, with 95% ranges.

## Results (24 December 2026)

38,995 hours on 1,782 days and 16,251 confirmed moves of 1 ATR (9 a day). Of the 16 main tests, 5 are supported, 2
weak, 9 insufficient.

| Main test | Real | Compared with | Difference (95% range) | Years same sign | Verdict |
|---|---:|---:|---:|---:|---|
| A. Next hour's directionality, quiet v normal | 0.440 | 0.434 | +0.007 (+0.001 to +0.012) | 6 | weak |
| A. high v normal | 0.432 | 0.434 | -0.002 (-0.011 to +0.007) | 4 | insufficient |
| A. sustained high v normal | 0.429 | 0.434 | -0.003 (-0.015 to +0.010) | 4 | insufficient |
| B. quiet v coin-flip | 0.440 | 0.471 | -0.031 (-0.036 to -0.027) | 7 | supported |
| B. normal v coin-flip | 0.434 | 0.470 | -0.037 (-0.040 to -0.033) | 7 | supported |
| B. high v coin-flip | 0.432 | 0.472 | -0.040 (-0.048 to -0.032) | 7 | supported |
| B. sustained high v coin-flip | 0.429 | 0.470 | -0.041 (-0.053 to -0.029) | 7 | supported |
| C. 1 ATR move goes on, quiet v normal | 36.2% | 35.5% | +0.6 (-1.2 to +2.3) | 5 | insufficient |
| C. high v normal | 36.9% | 35.5% | +1.7 (-0.6 to +4.1) | 6 | insufficient |
| C. sustained high v normal | 30.2% | 35.5% | -2.6 (-5.7 to +0.5) | 6 | insufficient |
| D. quiet v coin-flip | 36.2% | 36.6% | -0.5 (-1.9 to +1.0) | 5 | insufficient |
| D. normal v coin-flip | 35.5% | 36.9% | -1.4 (-2.4 to -0.4) | 5 | weak |
| D. high v coin-flip | 36.9% | 38.3% | -1.4 (-3.5 to +0.7) | 5 | insufficient |
| D. sustained high v coin-flip (35.8% and -5.6 with 200 series, see below) | 30.2% | 36.5% | -6.4 (-9.4 to -3.4) | 7 | supported |
| E. 3+ busy candles v none, directionality | 0.437 | 0.435 | +0.003 (-0.013 to +0.018) | 4 | insufficient |
| E. 3+ busy candles v none, goes on | 33.1% | 35.6% | +1.5 (-1.9 to +5.0) | 4 | insufficient |

(A, C and E differences hold hour and year equal, so they are not simply the two averages subtracted.)

- **Volatility stretches both sides alike.** Against normal, the hour after a high hour has 1.30 times the net move, 1.30 times the
  smaller side and 1.31 times the range; after sustained high 1.75, 1.74 and 1.78.
- **Same hour, descriptive.** Hours that turn out busy are one-directional 52% of the time, but coin-flip gold gives 58%. That earlier
  finding is what randomness does: a one-way hour has a large range.
- **Pullbacks, descriptive.** In completed moves the largest step back is 0.52 ATR in the middle case ($1.26), 0.79 ATR one time in five;
  31%, 26% and 18% of the move for moves of 1-2, 2-3 and over 3 ATR (averages). Real pullbacks are 0.02 ATR deeper than coin-flip ones.
- **Survival.** From confirmation, the middle move makes its furthest point after 30 minutes (quiet 31, normal 33, high 21, sustained
  high 24) and 61% are alive after an hour, 37% after two, 17% after four.

**Added after the first run; no verdict was changed.**
- *Is it only price flicker?* Mirroring blocks of 5 and 15 minutes instead of single minutes, real gold is still less directional: 0.434
  against 0.465 and 0.453 in normal hours, 0.429 against 0.468 and 0.458 after sustained high. Part of the gap comes from inside
  15 minutes, the rest is back-and-forth over longer steps. Sustained high still goes on less often (30% against 35% and 36%).
- *After a big move* (3 ATR or more) the next, opposite move goes on 32.6% of the time, coin-flip 37.2%, lower in all 7 years. Noticed in
  the tables, so exploratory.

**Checked separately:** own code rebuilt 3,000 random moves and all 38,995 hours from the 1-minute files; no differences.

**Limits.** "Sustained high" has only 872 confirmed moves on 448 days, and it is clearly below coin-flip gold but not clearly below
normal hours. Coin-flip gold keeps the real size of every minute, including how sizes cluster. 11% of moves were cut off by the end
of the day and count as "did not go on"; the same rule applies to coin-flip gold. Pullback sizes are capped at 1 ATR by definition.
These years were used before; nothing here has been checked on unseen data.

Files: [tests.csv](gold-volatility/tests.csv), [groups.csv](gold-volatility/groups.csv) (every measure, by state and year, beside
coin-flip gold), [checks.csv](gold-volatility/checks.csv); raw rows in `~/TradingData/gold-volatility/`. Code:
`src/trading_bot/backtesting/volatility.py`, `scripts/study_gold_volatility.py`, `scripts/recheck_gold_volatility.py`.

## Verification of three points

Plan saved on 24 December 2026 before running. No new conditions, thresholds or years; only the results above are examined.

1. **Is coin-flip gold like real gold?** Real against 200 new coin-flip series: size of every minute, usual range by clock hour,
   how strongly 15-minute ranges follow each other (15 minutes, 1 hour, 1 day apart), busy hours after busy hours, share of time in each
   state, ATR, moves per day. And what it does not keep. **Are 20 series enough?** Error of the coin-flip average from 20 series against the
   uncertainty of the real number, and the key result repeated with 200.
2. **Are swings known in real time?** The data is cut at 300 random confirmations; everything known at the confirmation must be
   identical without the later data.
3. **Exhaustion after sustained high volatility**, real against the 200 series, from the confirmation on:
   (a) time: share still alive after 15 to 240 minutes and middle lifetime, treating the day's end as "not known" (Kaplan-Meier);
   (b) distance: average and middle further distance; (c) boundaries: share reaching 0.25, 0.5, 0.75, 1, 1.5 and 2 ATR further;
   (d) the change in price at 15, 30, 60 and 120 minutes whether or not the move ended, which is what a prediction would need;
   (e) a fair race, 1 ATR further against 1 ATR back from the confirmation price (coin-flip: equal).
   Then its strength: weeks instead of days as independent units, each year left out, and normal hours given the same clock
   hours as the sustained-high ones, to see why the comparison with normal hours was unclear.

### What the verification showed (24 December 2026)

**1. Coin-flip gold.** Every minute keeps its time and size, so sessions, busy and quiet days, news minutes and their order are all
kept. Real against the average of 200 series: 15-minute ranges follow each other 0.60 / 0.51 / 0.42 (15 minutes, 1 hour, 1 day
apart) against 0.60 / 0.51 / 0.42; a busy hour after a busy hour 33% against 32%; time in quiet / normal / high / sustained high 31 / 56 / 9 / 4%
against 29 / 58 / 9 / 4%. Slightly different: ATR $2.72 against $2.80 and 9.0 against 9.4 moves a day, because
random minutes cancel less. Not kept, on purpose: any link between one direction and the next. Also lost: gold's rise over
the years, any tendency for falls to be wilder than rises, and minute-to-minute bounce.

*20 or 200 series?* The error of the coin-flip average is 0.0034 with 20 series, against 0.015 for the real number, so 20 were enough for
the verdicts. They were not enough to be exact or to count rare outcomes: 20 gave 36.5%, 200 give 35.8%. The gap for sustained high
is therefore 5.6 points (2.7 to 8.5), not 6.4. None of 200 series was as low as real gold.

**2. Swings.** Confirmation, direction, stopping distance and state came out the same in 299 of 300 cases when all later data was
removed. The other one is a rounding tie: price stood exactly on the threshold. The *starting point* is only recognised at the
confirmation, about 1 ATR later. Results measured from the confirmation (goes on, further distance, survival) use only
known information as their condition; whole-move size, whole length and pullback need the finished move and are descriptions.

**3. Exhaustion after sustained high volatility** (872 moves, 448 days):

| From the confirmation | Real | Coin-flip (95% of series) |
|---|---:|---:|
| Middle lifetime | 86 min | 77 (69 to 86) |
| Alive after 60 minutes | 61% | 58% (54 to 61) |
| Average further distance, ATR | 0.87 | 1.00 (0.92 to 1.07) |
| Reaches 0.25 / 0.5 / 0.75 ATR further | 70 / 54 / 39% | 72 / 57 / 45% |
| Reaches 1 / 1.5 / 2 ATR further | 30 / 18 / 11% | 36 / 23 / 15% |
| Fair race: 1 ATR further first / back first / neither | 40 / 42 / 18% | 43 / 43 / 13% |
| Price change after 60 minutes, ATR | -0.05 (-0.11 to +0.01) | 0 |

- **They do not end sooner.** They live at least as long. They travel a shorter distance, and so reach every boundary from 0.75 ATR on
  less often. "Die sooner", as first described to the user, was wrong; "stall" is the right word.
- **It is not a reversal.** Neither the race (t -1.0) nor the price change at 60 minutes (t -1.7) differs clearly from zero.
- **Strength.** Further distance -0.13 ATR (-0.20 to -0.06), t -3.8 by days, -4.1 by weeks, -4.0 by months. Lower in each of
  7 years, though no single year is convincing alone; leaving any year out changes little (29.7 to 30.5%).
- **Why normal hours looked similar.** Sustained high volatility happens at other clock hours. At those hours normal moves go on 32.8%
  of the time (coin-flip 34.5%), sustained-high ones 30.2% (coin-flip 36.0%). So 1.7 points of the 5.8 are found in normal hours too.
- **Meaning.** Known beforehand and stable in these years, but it predicts *how far*, not *which way*. Not yet checked on unseen years.

File: [verification.csv](gold-volatility/verification.csv). Code: `scripts/verify_gold_volatility.py`.
