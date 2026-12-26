# Other markets and gold: what free intraday data exists

Survey of 26 December 2026. Only public pages were read; **no price file was downloaded and nothing was analysed**. "Listed" means the source offers it;
quality is only known after opening files.

## Sources

| Source | Cost and access | Resolution | Clock |
|---|---|---|---|
| [HistData](https://www.histdata.com/download-free-forex-historical-data/) | Free, no account. Our gold comes from here | Ticks with bid and ask; 1-minute (bid) | Stated as fixed EST. In practice it follows US summer time to 2018 and UK from 2019; our loader corrects this and [another project](https://github.com/engraamirkhan/goldbot/pull/453) found the same |
| [Dukascopy](https://www.dukascopy-node.app/) | Free | Ticks | UTC |
| [Alpaca](https://docs.alpaca.markets/docs/about-market-data-api) | Free plan, needs an account the user opens | 1-minute, US-listed funds, since 2016 | UTC |

## By market

| Market | Best free choice | Listed | Covers 2014-2020 | Main risk |
|---|---|---|---|---|
| Silver | HistData XAGUSD | 2009-2026 | Yes | Same feed holes as gold in 2023 possible |
| US dollar | **Built from HistData EURUSD, USDJPY, GBPUSD, USDCAD, USDSEK, USDCHF** (the index's six currencies) | 2014-2026 checked | Yes | Needs all six at each minute; EURUSD alone is 58% |
| Dollar index file | HistData UDXUSD | 2010-2026 | **Do not trust** | Reported to hold the *Dow Jones* until 2018 and the dollar from 2019 |
| S&P 500, Nasdaq 100 | HistData SPXUSD, NSXUSD | 2010-2026 | Yes | Broker prices, not the exchange; check for frozen prices overnight |
| Crude oil | HistData WTIUSD (or BCOUSD) | 2010-2026 on the site; others report no WTI from 2024 | Yes | Contract changes; April 2020 |
| Treasury yields | No free yields inside the day. Funds TLT, IEF (Alpaca) | 2016 on | **2016-2020 only** | Funds, not yields; 04:00-20:00 New York, thin before 09:30. Dukascopy's US bond starts December 2018 |
| VIX | No free VIX inside the day. Fund VIXY (Alpaca) | 2016 on | **2016-2020 only** | Follows VIX futures, not VIX. Dukascopy's VIX starts October 2022 |

Daily closes of the dollar, 10-year, 3-month, S&P 500 and VIX for 2013-2024 are already here, but cannot show which market moves first during the day.

## Checks before any research

1. Price level against known values: is each file the market it claims to be, in every year?
2. Minutes present by year and clock hour; frozen prices; jumps.
3. Clock: the 08:30 US releases must hit every market in the same minute, in summer and winter.
4. Only days on which gold and the other market are both complete.

## Proposed approach (for discussion; rules will be fixed before running)

**Question:** after another market moves, does gold move in the next minutes *beyond what gold's own last moves already say*?

1. **Both ways.** Test X before gold and gold before X. Only a clear difference is a lead.
2. **Few lags, fixed first:** 1, 5, 15, 30 and 60 minutes.
3. **The false-lead trap.** If one feed updates later, the other seems to lead. So the same source for all, prices only when both are fresh, and every result repeated with
   an extra minute of delay. A lead that disappears with one minute's delay is not usable for us.
4. **Chance:** the same market from another day at the same clock time.
5. **Size:** a lead must be reported in dollars an ounce. Below about $0.35, a real lead would still not cover costs.
6. **Years:** 2014-2020 to find, 2021-2023 to check (complete days only), 2024 closed.
7. **Order:** dollar, silver, S&P 500, oil. Treasuries and VIX second, for 2016-2020.

**Expectation.** Large markets react to each other within seconds, so many links will be same-minute only. [One study](https://arxiv.org/pdf/1504.06235) of gold and silver
futures found a lead of roughly 5-10 minutes, but no fixed leader.
