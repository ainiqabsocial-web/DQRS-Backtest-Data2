# DQRS Fresh Recheck — 2026-12-20

Status: exploratory independent replay; NOT verified and NOT a live-trading recommendation.

## Data
- Source: `xauusd-M1-Data-2024-2026.csv`
- Rows parsed from MT5 tab-separated export: 100,230 M1 bars.
- 88 calendar dates with data.
- First bar: 2026-09-01 19:31; last bar: 2026-12-11 21:57 (timestamps as stored; timezone not confirmed).
- Median recorded spread: 240 points. For this exploratory calculation, 1 point was assumed to equal 0.001 XAUUSD price units.

## Rules replayed
- Previous available calendar-data-day high/low used as PDH/PDL.
- Breakout defined as an M1 candle close beyond PDH/PDL.
- After breakout, wait for first opposite-colour M1 candle.
- Only the immediately following M1 candle can break the signal candle extreme and trigger entry.
- Entry uses trigger price, adjusted to next-bar open if the market gaps beyond trigger.
- Initial SL at signal candle opposite extreme.
- Maximum one filled trade per data day.
- No fixed TP; exit at stop/trailing stop or end of day.
- This replay applies an estimated spread cost based on the average recorded entry/exit bar spread, converted at assumed 0.001 price units per point.

## Results
| Variant | Trades | Wins | Losses | Win rate | Net R | Profit factor | Max drawdown |
|---|---:|---:|---:|---:|---:|---:|---:|
| Initial SL, no trailing | 43 | 0 | 43 | 0.00% | -45.44R | 0.00 | 45.44R |
| Experimental trail: activate +1R, distance 0.5R | 43 | 23 | 20 | 53.49% | +3.42R | 1.16 | 4.35R |

## Critical comparison with earlier report
The earlier preliminary report recorded 68 trades and +17.47R for the same nominal +1R/0.5R trailing parameters. This fresh replay produced 43 trades and +3.42R. The mismatch is material: implementation details, trigger semantics, bar execution, and spread treatment are not yet reconciled. Neither result should be considered validated. The trailing parameters remain experimental, not a confirmed user instruction.

## Limitations
1. Dataset covers about 3.5 months, not 2024–2026 as the filename suggests.
2. Broker server timezone and daily candle boundary are unconfirmed; previous calendar data-day levels are only a proxy.
3. Spread points-to-price conversion is assumed, not confirmed against Exness symbol specification.
4. No commission, swap, slippage, latency, rejected orders, or MT5 tick-level fills.
5. OHLC bars cannot establish exact intrabar sequence. The trailing stop is only checked on subsequent bars after it is tightened.
6. This replay was an independent JavaScript calculation against the CSV, not a verified execution of `DQRS_Backtest_v2.py`.
7. The current v2 script is a recreated research implementation; unit tests and manual chart validation remain outstanding.

## Decision
Do NOT deploy the EA live. Obtain a longer MT5 M1 dataset, confirm server-time daily boundary and point size, reconcile the two implementations trade-by-trade, then perform tick/lower-timeframe or conservative execution validation and a chronological out-of-sample test.
