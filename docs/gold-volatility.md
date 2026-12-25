# How gold moves inside quiet and volatile periods, 2014-2020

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
