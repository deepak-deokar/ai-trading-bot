# Box-theory scalping on XAUUSD (2014-2020)

Rules: `docs/xauusd-box-theory-plan.md` (written before running, amendment 1). $3,000 account, $15 risk (0.5%) per trade, one position at a time, at most 10 trades and -$60 a day, nothing overnight. Equiti cautious = recorded spread + $10/lot + $0.05 slippage per fill; 2x doubles all three; raw account = $0.15 spread + $7/lot + $0.05. Twins: same day, random candle, same stop/target in $, 200 runs, priced at Equiti cautious. 2025-2026 not loaded.

Step 1 passed: **0 of 432**. Variants with twins (300+ trades): 252; beat the twins' 95th percentile: 11 (about 12.6 expected by luck).

## Boxes found (2014-2020)

| Timeframe / boxes | Boxes | Expired | Breakouts | Pass volume + body |
| --- | ---: | ---: | ---: | ---: |
| 1m_box | 10176 | 336 | 9840 | 1944 |
| 1m_plain | 253375 | 34191 | 219184 | 58063 |
| 3m_box | 3712 | 196 | 3516 | 805 |
| 3m_plain | 77862 | 12291 | 65571 | 18357 |
| 5m_box | 2363 | 190 | 2173 | 580 |
| 5m_plain | 45551 | 7682 | 37869 | 11375 |

## Spec comparisons (entry A, box stop, 1.5R, no false exit, no trend)

| Variant | Trades | Median stop $ | Win % no costs | R/trade no costs | Win % Equiti | $/trade Equiti | Net Equiti | Net 2x | $/trade raw acct | Beats twins |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1m / entry A / stop box / exit 1.5R | 1857 | 0.92 | 45% | +0.010 | 23% | -9.36 | -17390 | -32786 | -5.23 | 50.0% |
| 3m / entry A / stop box / exit 1.5R | 796 | 1.81 | 49% | +0.065 | 36% | -4.00 | -3181 | -6612 | -1.84 | 66.0% |
| 5m / entry A / stop box / exit 1.5R | 572 | 2.46 | 46% | +0.027 | 38% | -3.34 | -1910 | -3639 | -1.72 | 8.5% |
| 1m / entry A / stop box / exit 1.5R / PLAIN RANGE | 13746 | 1.35 | 46% | -0.001 | 22% | -6.52 | -89679 | -171574 | -3.69 | 2.0% |
| 1m / entry A / stop box / exit 1.5R / NO VOLUME | 6635 | 0.93 | 47% | +0.021 | 24% | -8.92 | -59211 | -112432 | -4.95 | 85.0% |
| 3m / entry A / stop box / exit 1.5R / PLAIN RANGE | 10748 | 2.85 | 46% | +0.000 | 33% | -3.09 | -33212 | -64235 | -1.74 | 0.0% |
| 3m / entry A / stop box / exit 1.5R / NO VOLUME | 2703 | 1.73 | 48% | +0.060 | 34% | -4.26 | -11529 | -23725 | -2.00 | 90.5% |
| 5m / entry A / stop box / exit 1.5R / PLAIN RANGE | 6806 | 3.64 | 46% | -0.006 | 36% | -2.41 | -16432 | -31596 | -1.39 | 0.0% |
| 5m / entry A / stop box / exit 1.5R / NO VOLUME | 1662 | 2.29 | 46% | +0.004 | 35% | -3.58 | -5959 | -11329 | -2.04 | 2.0% |

## Best 25 by $/trade at Equiti cautious

| Variant | Trades | Median stop $ | Win % no costs | R/trade no costs | Win % Equiti | $/trade Equiti | Net Equiti | Net 2x | $/trade raw acct | Beats twins |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5m / entry A / stop box / exit 1.0R / false-exit / trend | 375 | 2.59 | 38% | +0.077 | 33% | -2.52 | -944 | -2154 | -1.00 | 20.5% |
| 5m / entry B / stop box / exit 2.0R / false-exit | 149 | 2.34 | 32% | +0.055 | 26% | -2.57 | -383 | -924 | -1.07 | - |
| 3m / entry B / stop box / exit 3.0R / trend | 101 | 1.83 | 48% | +0.129 | 38% | -2.58 | -261 | -707 | -0.75 | - |
| 5m / entry A / stop box / exit 1.0R / false-exit | 574 | 2.46 | 37% | +0.067 | 33% | -2.73 | -1565 | -3450 | -1.21 | 57.5% |
| 5m / entry A / stop box / exit 1.5R / false-exit / trend | 375 | 2.59 | 33% | +0.051 | 29% | -2.73 | -1023 | -2198 | -1.33 | 9.0% |
| 5m / entry B / stop box / exit measured / false-exit | 144 | 2.34 | 48% | +0.033 | 38% | -2.78 | -401 | -877 | -1.43 | - |
| 5m / entry A / stop box / exit 2.0R / false-exit / trend | 375 | 2.59 | 33% | +0.059 | 28% | -2.80 | -1049 | -2234 | -1.35 | 6.0% |
| 5m / entry B / stop box / exit 1.5R / false-exit | 149 | 2.34 | 33% | +0.051 | 26% | -2.80 | -417 | -919 | -1.33 | - |
| 5m / entry B / stop box / exit 1.0R / false-exit | 149 | 2.34 | 35% | +0.037 | 28% | -2.82 | -420 | -943 | -1.36 | - |
| 3m / entry B / stop box / exit 2.0R / trend | 101 | 1.83 | 48% | +0.108 | 39% | -2.84 | -287 | -755 | -1.04 | - |
| 3m / entry B / stop box / exit 1.5R / trend | 101 | 1.83 | 50% | +0.128 | 40% | -2.85 | -288 | -759 | -0.75 | - |
| 5m / entry A / stop box / exit 3.0R / false-exit / trend | 375 | 2.59 | 33% | +0.045 | 27% | -2.89 | -1084 | -2262 | -1.44 | 5.5% |
| 5m / entry A / stop box / exit 1.5R / false-exit | 574 | 2.46 | 32% | +0.042 | 28% | -3.00 | -1719 | -3571 | -1.53 | 29.5% |
| 3m / entry A / stop box / exit 3.0R / trend | 464 | 1.81 | 48% | +0.156 | 35% | -3.01 | -1398 | -3476 | -0.57 | 77.0% |
| 5m / entry A / stop box / exit 2.0R / false-exit | 574 | 2.46 | 31% | +0.043 | 27% | -3.05 | -1753 | -3643 | -1.53 | 21.0% |
| 3m / entry A / stop box / exit 3.0R / false-exit / trend | 467 | 1.82 | 32% | +0.138 | 27% | -3.06 | -1431 | -3439 | -0.89 | 76.5% |
| 5m / entry A / stop box / exit 1.0R / trend | 375 | 2.59 | 51% | +0.061 | 42% | -3.09 | -1159 | -2297 | -1.19 | 2.5% |
| 5m / entry A / stop box / exit trail / false-exit / trend | 375 | 2.59 | 39% | +0.031 | 20% | -3.11 | -1165 | -2411 | -1.47 | 62.0% |
| 5m / entry B / stop box / exit 3.0R / false-exit | 149 | 2.34 | 32% | +0.021 | 25% | -3.12 | -465 | -970 | -1.59 | - |
| 5m / entry A / stop box / exit trail / false-exit | 574 | 2.46 | 40% | +0.033 | 21% | -3.12 | -1793 | -3747 | -1.46 | 92.0% |
| 5m / entry A / stop box / exit 1.5R / trend | 374 | 2.58 | 47% | +0.041 | 38% | -3.13 | -1171 | -2294 | -1.39 | 3.0% |
| 5m / entry A / stop box / exit trail / trend | 375 | 2.59 | 40% | +0.026 | 20% | -3.15 | -1180 | -2409 | -1.50 | 58.0% |
| 5m / entry A / stop box / exit trail | 574 | 2.46 | 41% | +0.033 | 21% | -3.16 | -1811 | -3756 | -1.44 | 89.5% |
| 5m / entry B / stop box / exit trail / false-exit | 149 | 2.34 | 40% | +0.016 | 18% | -3.16 | -471 | -995 | -1.77 | - |
| 5m / entry B / stop box / exit trail | 149 | 2.34 | 43% | +0.019 | 18% | -3.17 | -473 | -998 | -1.78 | - |

## By timeframe (all variants with 100+ trades)

| Timeframe | Variants | Profitable at Equiti | Profitable with no costs | Median R/trade no costs | Median $/trade Equiti |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1m | 144 | 0 | 116 | +0.022 | -14.61 |
| 3m | 138 | 0 | 109 | +0.045 | -6.72 |
| 5m | 108 | 0 | 103 | +0.055 | -4.46 |

## 2021-2022 and 2023-2024

Not looked at: nothing passed step 1.

All trades of the spec default per timeframe (2014-2020) are in `docs/xauusd-box-theory-trades.csv`.
