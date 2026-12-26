# Do the five main findings hold after 2020?

Everything above "Results" was saved to git on 26 December 2026 before any price behaviour of these years was looked at for these findings.
Definitions and thresholds are those of [gold-reference.md](gold-reference.md), unchanged. No trades. 2024-2026 stay closed.

## Data

**Completeness** (minutes present out of 1,380 a day; counted before writing the rules):

| | 2014-2020 | 2021 | 2022 | 2023 |
|---|---:|---:|---:|---:|
| Weekdays with 95% or more | 1,747 of 1,808 | 250 of 258 | 250 of 258 | **138 of 257** |

In 2023 whole hours are missing on nearly every day from March to July (and part of February), 08:00-12:00 included. So a day is used only if
it has 95% of its minutes **and** at least 15 of the 20 weekdays before it do too, because the usual ranges come from those days. The same rule applies to
2021 and 2022. 2014-2020 is shown as published. Results with all days are given beside it, but do not count.

**How untouched is it?**

| Years | Prices used before by | These five findings measured there before? |
|---|---|---|
| 2021, 2022 | Seven direction checks, older trading and AI studies | Trading hours: partly (an old study showed five half-hour windows for 2014-2024). The other four: no |
| 2023 | Older trading, news and AI studies | The same |

So this is a **first look at these findings, not untouched data**. No year in this project is fully untouched; 2024 is kept for later.

## The five findings and what counts

| # | Finding | Measure | Holds if, in the validation years together |
|---|---|---|---|
| V1 | 08:00-11:00 is most active | Usual range of each clock hour; middle range of 08, 09, 10 over the middle range of all other hours | Ratio above 1, and the three are the top three hours |
| V2 | Volatility persists | Next hour busy after a busy hour minus after other hours. Also next 15-min candle busy after 0, 1, 2, 3 busy in a row | Difference above 0; candles rise at every step |
| V3 | High volatility enlarges both sides alike | Next hour after high and after sustained high against normal: net move and smaller side, in usual ranges | Both ratios above 1 for both states. "Alike": the two ratios do not differ clearly |
| V4 | Closing at the end of the candle, more reversals | Strong moves, 60 min, continues minus reverses, high against low third, same hour, year and volatility | Below 0 |
| V5 | Moves stall after sustained high volatility | Further distance after confirmation, real minus 200 coin-flip series | Below 0 |

- **Holds**: the 95% range (days as units) of 2021-2023 together excludes no effect after correcting for five tests (Holm), and every year has the right sign.
- **Right direction, not proven**: right sign together and in at least two years, but the range includes no effect.
- **Does not hold**: anything else.

Each year alone is shown with its range. V4 and V5 have about 400 and 125 cases a year, so a single year cannot decide them: the expected 95% range is about 11 points for V4
and 0.18 ATR for V5, wider than the effects. Thirds for V4 continue to rank against all earlier events since 2014. 15 and 30 minutes (V4) and reaching 1 ATR (V5) are
shown for reading only.

## Results (26 December 2026, run once)

Usable days: 250, 250 and 123 (2023: January, part of February, and late August to December).

| # | Finding | 2014-2020 | 2021 | 2022 | 2023 | 2021-2023 together (95% range) | Verdict |
|---|---|---:|---:|---:|---:|---:|---|
| V1 | 08:00-11:00 against other hours | 2.05 | 2.40 | 2.19 | 2.40 | 2.31 (2.26 to 2.37) | **holds** |
| V2 | Next hour busy, after busy minus after other hours, points | 22.1 | 19.9 | 24.4 | 22.1 | 22.4 (19.3 to 25.5) | **holds** |
| V3 | After high: net move / smaller side against normal | 1.30 / 1.30 | 1.39 / 1.29 | 1.34 / 1.36 | 1.27 / 1.28 | 1.34 (1.24 to 1.45) / 1.32 (1.24 to 1.40) | **holds** |
| V3 | After sustained high: the same | 1.76 / 1.74 | 1.77 / 1.50 | 1.61 / 1.77 | 1.53 / 1.50 | 1.65 (1.42 to 1.86) / 1.62 (1.46 to 1.78) | **holds** |
| V4 | Near-end closes, 60 min, points | -8.7 | -4.0 | -6.7 | -18.1 | -8.2 (-15.0 to -1.3), p 0.020 | **holds by the rule, weakly** |
| V5 | Further distance after sustained high, real minus coin-flip, ATR | -0.13 | -0.00 | -0.01 | -0.15 | -0.04 (-0.18 to +0.10), p 0.59 | **right direction, not proven** |

- **V1.** 08, 09 and 10 were the three widest hours in every year. All five Holm-corrected p-values except V5 pass; V4 passes with little room (0.020 against 0.025).
- **V2.** Next 15-minute candle busy after 0, 1, 2, 3 in a row: 10, 27, 37, 51% (2014-2020: 10, 29, 41, 50%), rising in every year.
- **V3, alike.** Net ratio over smaller-side ratio: 1.02 (0.93 to 1.12) after high, 1.02 (0.90 to 1.13) after sustained high. One-directional hours stay at 31% after normal, high and
  sustained high.
- **V4 is fragile.** The middle result is the same size as before, but no year before 2023 is clear alone, and 2023 rests on 428 moves. At 15 and 30 minutes, where the
  effect was strongest in 2014-2020 (-11.1), it is half as large and not clear (-5.5, -12.3 to +1.3; -5.8, -12.5 to +1.0), and 2023 has the other sign at 15 minutes.
- **V5 was not reproduced.** The effect is about a third of the old size and close to nothing in 2021 and 2022. Only 235 moves were available, fewer than expected, so the range still
  includes both zero and the old value: not confirmed, not disproved. Going on 1 ATR: 31.5 against 35.0% (-3.6 points, -9.1 to +2.0).
- **All days instead of complete days** gives the same verdicts: V1 2.34, V2 21.9, V3 1.34 / 1.32, V4 -8.6, V5 -0.04.

**Checked separately:** own code from the 1-minute files gives the same usable days, V1 and V2 values, all 3,531 strong moves and 3,440 outcomes, and all 249 moves after sustained high
volatility.

**2021-2023 has now been used for these five findings** and cannot confirm them again. 2024 was not opened.

Files: [results.csv](gold-validation/results.csv), [details.csv](gold-validation/details.csv) (sample sizes, probabilities, sizes by period), [verdicts.csv](gold-validation/verdicts.csv).
Code: `scripts/validate_gold_findings.py` (committed before the run), `scripts/recheck_gold_validation.py`. Events: `~/TradingData/gold-validation/`.
