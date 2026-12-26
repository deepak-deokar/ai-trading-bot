# Gold trading project

**Start here: [what we tried and what we know](docs/SUMMARY.md).**

No strategy here makes reliable money. Nothing in this project places real orders.

## What's in the folder

| Folder | What it is |
|---|---|
| `docs/SUMMARY.md` | Trading ideas we tried |
| `docs/gold-reference.md` | How gold behaves: findings, definitions, limits, what is unverified |
| `docs/trading-basics-from-video.md` | Trading basics in simple words |
| `tools/tradingview/` | Two TradingView scripts and how to run them |
| `tools/replay/` | Practice page: trade old gold days with fake money |
| `scripts/` | Build the price data, test the zone rules |
| `src/trading_bot/` | The code behind the tests |

Price data is outside this folder, in `~/TradingData`.

The older part of the project, for Indian NSE stocks, is described in
[docs/platform.md](docs/platform.md). It is not used for gold.

## Getting old files back

Everything removed in the cleanup of 14 December 2026 is in the tag `before-cleanup-2026-12-14`:

```bash
git checkout before-cleanup-2026-12-14 -- docs/NAME-OF-FILE
```
