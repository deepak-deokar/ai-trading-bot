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
