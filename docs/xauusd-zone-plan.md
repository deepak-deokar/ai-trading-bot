# The video's simple 15-minute plan on gold (2014-2020)

Rules: [xauusd-zone-plan-plan.md](xauusd-zone-plan-plan.md).

**0 of 8 versions pass**; 0 more would need the friend's costs. The first row is his plan as he draws it. 1,577 trend ranges found.

## $ per 10 trades ($30 risk)

| zone | hours | liquidity rules | trades | no costs | $0.25/oz | $0.35/oz | ~$0.55/oz | wins | avg win | avg loss | random trades at $0.35 | better than random |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| whole pause | his | yes | 139 | -1.51 | -26.36 | -34.87 | -75.51 | 29% | 60 | -29 | -41.34 | 57% of runs |
| whole pause | his | no | 262 | -20.06 | -46.33 | -56.43 | -89.71 | 28% | 55 | -29 | -40.69 | 28% of runs |
| whole pause | longer | yes | 208 | -34.35 | -55.81 | -71.19 | -102.30 | 27% | 51 | -29 | -39.88 | 10% of runs |
| whole pause | longer | no | 410 | -54.13 | -75.46 | -87.52 | -112.68 | 25% | 50 | -29 | -40.48 | 0% of runs |
| one candle | his | yes | 142 | -0.10 | -24.24 | -32.59 | -73.83 | 29% | 59 | -29 | -37.81 | 57% of runs |
| one candle | his | no | 271 | -26.15 | -47.02 | -57.60 | -93.84 | 28% | 53 | -29 | -40.05 | 24% of runs |
| one candle | longer | yes | 202 | -27.30 | -48.40 | -56.55 | -89.51 | 28% | 51 | -28 | -38.88 | 25% of runs |
| one candle | longer | no | 411 | -55.29 | -73.98 | -82.50 | -108.90 | 26% | 48 | -28 | -39.12 | 2% of runs |

## Was the target reached before the stop more often than chance? (no costs)

| zone | hours | liquidity rules | target | stop | 16:45 | target first | chance |
|---|---|---|---:|---:|---:|---:|---:|
| whole pause | his | yes | 27 | 92 | 19 | 22.7% | 25% |
| whole pause | his | no | 43 | 175 | 42 | 19.7% | 25% |
| whole pause | longer | yes | 32 | 139 | 38 | 18.7% | 25% |
| whole pause | longer | no | 52 | 282 | 78 | 15.6% | 25% |
| one candle | his | yes | 27 | 93 | 21 | 22.5% | 25% |
| one candle | his | no | 42 | 178 | 48 | 19.1% | 25% |
| one candle | longer | yes | 30 | 130 | 40 | 18.8% | 25% |
| one candle | longer | no | 50 | 274 | 83 | 15.4% | 25% |

## Detail at $0.35/oz

| zone | hours | liquidity rules | total $ | t | median stop $ | longest losing run | without best 5 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| whole pause | his | yes | -485 | -0.9 | 2.30 | 12 | -914 | -25 | -14 | -184 | -35 | -308 | 52 | 30 |
| whole pause | his | no | -1,478 | -2.2 | 2.21 | 18 | -1,908 | -131 | -201 | -442 | -304 | -541 | -58 | 198 |
| whole pause | longer | yes | -1,481 | -2.6 | 2.34 | 19 | -1,911 | -49 | -131 | -209 | -420 | -485 | -158 | -29 |
| whole pause | longer | no | -3,588 | -4.7 | 2.29 | 25 | -4,019 | -440 | -488 | -377 | -844 | -1,054 | -580 | 195 |
| one candle | his | yes | -463 | -0.9 | 2.40 | 9 | -891 | -25 | -55 | -153 | -9 | -252 | 50 | -19 |
| one candle | his | no | -1,561 | -2.3 | 2.28 | 15 | -1,992 | 43 | -264 | -474 | -329 | -570 | -80 | 113 |
| one candle | longer | yes | -1,142 | -2.0 | 2.62 | 14 | -1,571 | -71 | -172 | -165 | -281 | -400 | -43 | -11 |
| one candle | longer | no | -3,391 | -4.4 | 2.40 | 21 | -3,823 | -273 | -598 | -497 | -827 | -1,017 | -437 | 258 |

## Reading the result (written after the run)

- His plan as drawn: 139 trades in 7 years, 29% made money, -$485 at $0.35 per ounce. Without any costs it ends at about zero (-$21). It has fewer than the 150 trades asked for, but it would not have passed with more: random trades did as well or better in 43% of runs.
- The target came before the stop 22.7% of the time; chance gives 25%.
- The liquidity rules did help compared with leaving them out (-$35 against -$56 per 10 trades), but only back up to chance.
- More trading hours and no liquidity rules made it clearly worse: those versions lose even without costs (t -2.8). Price reaching the zone tended to go through it.
- A separate check with its own code, starting from the mid price after the entry minute, found no direction in the next 15 minutes, hour or 4 hours in any of the four whole-pause versions (|t| under 1), so the result does not come from the order simulation. In that check a 1:1 target won 58.7% of 138 trades in the main version; costs need about 58%, and it was one of several numbers looked at afterwards, so it is not evidence.
- Limits: zones, real highs and sweeps follow fixed rules here; he adjusts them by eye. He trades currency pairs, not gold.
