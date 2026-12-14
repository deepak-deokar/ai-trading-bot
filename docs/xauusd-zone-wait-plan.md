# Order waiting at the zone, 4h trend first: rules (written before any result)

The user's correction of the turn version (in tag before-cleanup-2026-12-14): that test entered at
the next candle's price after the turn, far above the zone, and it wanted the 15m trend to
agree at the very moment of a pullback, although a pullback on a big chart is an opposite trend on a small one.

Buys are described; sells are the mirror.

1. **4h first: up, down or sideways.** Up needs a higher high **and** a higher low: after the
   trend turned up, at least one more break upward by candle close. A turn without a second break
   is **sideways: no trade**. Structure rule as before (a pullback of 3 ATR makes a finished point).
2. **1h** structure must point the same way.
3. **Zone** in the trend's direction, at the real low of the newest up range (whole pause,
   edge in the cheap half), marked on either
   - **1h (main):** the 15m may be falling into it, as any pullback does; or
   - **15m:** the 15m structure is up too.
4. **Entry at the zone's price, never at the next candle:**
   - **waiting (main):** a buy limit at the zone's edge, filled when price pulls back to it;
   - **come back:** price touches the zone, a 5m shift shows the turn, then a buy limit at
     the same zone edge for 4 hours. If price does not come back, no trade.
5. **Stop** behind the zone: 0.1 ATR (of the zone's timeframe) below the real low.
6. **Target** 3x the risk (main, the video's) or 1x the risk. Out at 16:45 New York.
7. First pullback to each zone only, 02:00-12:00 New York, risk $30, at least $1 stop, one
   position, no new trade after 3 losses in a day. A limit fills only if price trades
   $0.05 through it.

Versions: 2 zone charts x 2 entries x 2 targets = **8**. For comparison only: the same 8
when the 4h is sideways or opposite.

Costs, random trades and the pass rule as before (150 trades, profitable at $0.35 and
~$0.55, better than 99% of random runs). A version that is profitable at $0.35 and better than
95% of random runs is also run once on 2021-2022, as a check and not as a pass. This is
the fourth look at 2014-2020 with this family of rules, so one good row out of 8 proves little.
Before results, a few 2014 setups are drawn to check that entries sit at the zone.
