# Box theory on XAUUSD, 15m/30m/60m candles (2014-2020)

Rules: `docs/xauusd-box-theory-plan.md` (written before running, amendment 1). $3,000 account, $30 risk per trade, one position at a time, at most 10 trades and -$60 a day, nothing overnight. Equiti cautious = recorded spread + $10/lot + $0.05 slippage per fill; 2x doubles all three; raw account = $0.15 spread + $7/lot + $0.05. Twins (amendment 3): same clock time on a random other day of the same year, same direction, stop and target in the same ADR units, 200 runs, priced at Equiti cautious. 2025-2026 not loaded. Amendment 2: boxes may use earlier days' candles; trend EMA on 4x candles.

Step 1 passed: **0 of 432**. Variants with twins (100+ trades): 108; beat the twins' 95th percentile: 10 (about 5.4 expected by luck).

## Boxes found (2014-2020)

| Timeframe / boxes | Boxes | Expired | Breakouts | Pass volume + body |
| --- | ---: | ---: | ---: | ---: |
| 15m_box | 837 | 105 | 732 | 280 |
| 15m_plain | 16720 | 3285 | 13435 | 4735 |
| 30m_box | 442 | 94 | 348 | 164 |
| 30m_plain | 8416 | 2471 | 5945 | 2369 |
| 60m_box | 186 | 67 | 119 | 48 |
| 60m_plain | 5053 | 1749 | 3304 | 1159 |

## Spec comparisons (entry A, box stop, 1.5R, no false exit, no trend)

| Variant | Trades | Median stop $ | Win % no costs | R/trade no costs | Win % Equiti | $/trade Equiti | Net Equiti | Net 2x | $/trade raw acct | Beats twins |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 15m / entry A / stop box / exit 1.5R | 276 | 4.46 | 48% | +0.051 | 44% | -1.99 | -549 | -1626 | -0.50 | 85.5% |
| 30m / entry A / stop box / exit 1.5R | 157 | 6.41 | 49% | +0.020 | 39% | -2.60 | -409 | -811 | -1.08 | 56.5% |
| 60m / entry A / stop box / exit 1.5R | 47 | 8.87 | 64% | +0.067 | 45% | -0.30 | -14 | -112 | +0.78 | - |
| 15m / entry A / stop box / exit 1.5R / PLAIN RANGE | 2859 | 6.75 | 49% | +0.007 | 43% | -2.35 | -6704 | -13701 | -1.25 | 63.0% |
| 15m / entry A / stop box / exit 1.5R / NO VOLUME | 560 | 4.16 | 44% | -0.021 | 38% | -4.25 | -2381 | -4631 | -2.65 | 33.5% |
| 30m / entry A / stop box / exit 1.5R / PLAIN RANGE | 1379 | 11.18 | 49% | +0.022 | 45% | -1.00 | -1379 | -3450 | -0.21 | 89.0% |
| 30m / entry A / stop box / exit 1.5R / NO VOLUME | 260 | 6.21 | 50% | +0.028 | 42% | -2.18 | -568 | -1276 | -0.81 | 72.5% |
| 60m / entry A / stop box / exit 1.5R / PLAIN RANGE | 714 | 15.19 | 50% | +0.020 | 45% | -0.72 | -516 | -1350 | -0.07 | 78.0% |
| 60m / entry A / stop box / exit 1.5R / NO VOLUME | 91 | 9.03 | 49% | -0.044 | 40% | -2.90 | -264 | -465 | -1.88 | - |

Fairness check, no costs: 15m / entry A / stop box / exit 1.5R: real +1.47, random +0.29 $/trade, beats 80%; 30m / entry A / stop box / exit 1.5R: real +0.68, random +0.13 $/trade, beats 63%; 15m / entry A / stop box / exit 1.5R / PLAIN RANGE: real +0.16, random +0.06 $/trade, beats 61%; 15m / entry A / stop box / exit 1.5R / NO VOLUME: real -0.50, random +0.24 $/trade, beats 23%; 30m / entry A / stop box / exit 1.5R / PLAIN RANGE: real +0.52, random +0.11 $/trade, beats 82%; 30m / entry A / stop box / exit 1.5R / NO VOLUME: real +0.82, random +0.16 $/trade, beats 70%; 60m / entry A / stop box / exit 1.5R / PLAIN RANGE: real +0.42, random +0.10 $/trade, beats 76%.

## Best 25 by $/trade at Equiti cautious

| Variant | Trades | Median stop $ | Win % no costs | R/trade no costs | Win % Equiti | $/trade Equiti | Net Equiti | Net 2x | $/trade raw acct | Beats twins |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 15m / entry A / stop mid / exit 3.0R / trend | 157 | 3.14 | 45% | +0.196 | 40% | -0.79 | -124 | -1447 | +1.57 | 90.5% |
| 15m / entry A / stop box / exit 3.0R | 276 | 4.46 | 47% | +0.092 | 43% | -0.93 | -257 | -1259 | +0.55 | 95.0% |
| 30m / entry A / stop mid / exit 1.0R | 162 | 4.27 | 57% | +0.139 | 49% | -1.00 | -162 | -1102 | +1.49 | 97.0% |
| 30m / entry A / stop box / exit measured / false-exit | 146 | 6.14 | 53% | +0.043 | 45% | -1.30 | -190 | -620 | -0.23 | 86.5% |
| 30m / entry A / stop box / exit 1.0R / false-exit | 159 | 6.34 | 40% | +0.050 | 35% | -1.38 | -219 | -743 | -0.18 | 72.0% |
| 30m / entry A / stop box / exit measured | 146 | 6.14 | 68% | +0.063 | 55% | -1.38 | -202 | -577 | -0.09 | 88.5% |
| 30m / entry A / stop box / exit 3.0R / false-exit | 159 | 6.34 | 36% | +0.063 | 31% | -1.41 | -223 | -652 | -0.02 | 76.5% |
| 15m / entry A / stop mid / exit 3.0R | 276 | 2.99 | 44% | +0.157 | 40% | -1.46 | -403 | -2294 | +0.85 | 97.5% |
| 15m / entry A / stop box / exit 2.0R | 276 | 4.46 | 48% | +0.091 | 43% | -1.47 | -407 | -1469 | +0.26 | 93.0% |
| 30m / entry A / stop box / exit trail | 159 | 6.34 | 40% | +0.039 | 33% | -1.51 | -241 | -677 | -0.55 | 82.0% |
| 30m / entry A / stop box / exit trail / false-exit | 159 | 6.34 | 37% | +0.028 | 31% | -1.74 | -277 | -695 | -0.70 | 78.5% |
| 30m / entry A / stop box / exit 1.0R | 157 | 6.41 | 52% | +0.034 | 44% | -1.76 | -277 | -749 | -0.35 | 73.5% |
| 30m / entry A / stop mid / exit 2.0R | 162 | 4.27 | 45% | +0.076 | 40% | -1.87 | -302 | -1229 | -0.03 | 85.0% |
| 15m / entry A / stop box / exit 3.0R / trend | 157 | 4.58 | 45% | +0.065 | 41% | -1.87 | -294 | -868 | -0.35 | 74.5% |
| 15m / entry A / stop box / exit 1.5R | 276 | 4.46 | 48% | +0.051 | 44% | -1.99 | -549 | -1626 | -0.50 | 85.5% |
| 15m / entry A / stop box / exit 3.0R / false-exit | 277 | 4.47 | 32% | +0.062 | 30% | -2.00 | -555 | -1566 | -0.37 | 77.0% |
| 30m / entry A / stop mid / exit 1.5R | 162 | 4.27 | 48% | +0.065 | 42% | -2.05 | -332 | -1221 | -0.29 | 88.5% |
| 15m / entry A / stop mid / exit measured / trend | 144 | 2.97 | 68% | +0.140 | 58% | -2.06 | -296 | -1509 | +0.68 | 98.0% |
| 15m / entry A / stop mid / exit measured | 257 | 2.88 | 67% | +0.134 | 57% | -2.15 | -552 | -2381 | +0.31 | 100.0% |
| 30m / entry A / stop mid / exit 1.0R / false-exit | 162 | 4.27 | 47% | +0.090 | 41% | -2.16 | -349 | -1275 | -0.03 | 92.0% |
| 15m / entry A / stop box / exit measured | 258 | 4.36 | 70% | +0.055 | 60% | -2.19 | -564 | -1597 | -0.74 | 96.5% |
| 15m / entry A / stop mid / exit 1.5R | 277 | 3.01 | 48% | +0.128 | 44% | -2.21 | -611 | -2649 | +0.23 | 97.0% |
| 15m / entry A / stop box / exit 3.0R / false-exit / trend | 157 | 4.58 | 33% | +0.062 | 30% | -2.21 | -347 | -942 | -0.49 | 76.0% |
| 15m / entry A / stop mid / exit 1.0R / trend | 158 | 3.16 | 55% | +0.133 | 51% | -2.25 | -355 | -1467 | +0.37 | 95.5% |
| 15m / entry A / stop mid / exit 1.5R / trend | 158 | 3.16 | 48% | +0.135 | 44% | -2.25 | -355 | -1696 | +0.21 | 94.5% |

## By timeframe (all variants with 100+ trades)

| Timeframe | Variants | Profitable at Equiti | Profitable with no costs | Median R/trade no costs | Median $/trade Equiti |
| --- | ---: | ---: | ---: | ---: | ---: |
| 15m | 72 | 0 | 56 | +0.035 | -4.15 |
| 30m | 36 | 0 | 36 | +0.042 | -3.00 |

## 2021-2022 and 2023-2024

Not looked at: nothing passed step 1.

All trades of the spec default per timeframe (2014-2020) are in `docs/xauusd-box-theory-slow-trades.csv`.
