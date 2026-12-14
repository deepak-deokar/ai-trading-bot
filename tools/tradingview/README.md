# TradingView scripts (free account)

- [day_trend.pine](day_trend.pine): 15m chart, trend from HH / HL / LH / LL and BOS, zones fresh
  each day, 4h sideways rule. Rules: [plan](../../docs/xauusd-day-trend-plan.md), result:
  [2014-2020](../../docs/xauusd-day-trend.md) (loses). Logic checked bar by bar against the Python
  study for 2014-2016; not yet compiled in TradingView.
- [zone_wait.pine](zone_wait.pine): the earlier 4h + 1h version, described below.

# Run the zone strategy in TradingView

[zone_wait.pine](zone_wait.pine) has the same rules as
[docs/xauusd-zone-wait-plan.md](../../docs/xauusd-zone-wait-plan.md). It needs no broker and
sends no real orders.

1. Open a chart of **OANDA:XAUUSD** and choose the **1h** timeframe (or 15m).
2. Open the **Pine Editor**, delete what is there, paste the whole script, save it.
3. Click **Add to chart**.
4. Open the **Strategy Tester** tab: profit, win rate and the list of trades.

On the chart: a shaded box is the zone, blue line is the waiting order, red is the stop,
green is the target. The small table shows the 4h, 1h and chart trend.

To see more trades, open the script's settings and switch off "Trade only when the 4h and 1h
trends agree" or the New York hours.

## Limits

- The free plan is reported to load about 5,000 candles: roughly 2.5 months on 15m, 10 months on 1h. In
  our 2014-2020 data the full rules gave about 2 trades in that many 15m candles and 5 on
  1h; with both filters off about 20-26 zones. Too few to prove anything.
- Costs are set to about $0.30-0.35 per ounce (commission 0.15 per side plus slippage).
  Slippage is counted in ticks: OANDA gold prices have three decimals, so $0.05 is 50 ticks. The
  first versions used 5 ticks, which was too little.
  The spread is not simulated separately.
- Inside one candle TradingView guesses the order of prices; our Python test uses real 1-minute prices.
- The candles shown are recent ones, from the period this project had kept unseen. Looking at
  them means they can no longer serve as a clean final check for this rule.
- The logic was compared with the Python code (639 of 639 ranges identical, 2014-2016). The
  script runs in TradingView (confirmed by the user, December 2026).
