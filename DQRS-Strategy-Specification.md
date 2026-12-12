# DQRS — Strategy Specification

Status: documented from the user's confirmed strategy instructions and prior project decisions. This is a specification, NOT a claim that the strategy or backtest engine has been fully validated.

## Instrument and chart
- Market: XAUUSD (Gold).
- Signal timeframe: M1.
- Daily reference levels: Previous Day High (PDH) and Previous Day Low (PDL).
- Project name: DQRS — Previous Daily Candle Breakout & Reversal.

## SELL sequence
1. Price breaks above the previous day's high (PDH).
2. Price must sustain above the breakout level for one complete M1 candle.
3. Wait for the first bearish (red) M1 candle after that sustained breakout.
4. The immediately following M1 candle is the confirmation candle.
5. Trigger SELL as soon as the confirmation candle breaks the first bearish candle's low.
6. Initial stop-loss: high of the first bearish candle.

## BUY sequence (mirror of SELL)
1. Price breaks below the previous day's low (PDL).
2. Price must sustain below the breakout level for one complete M1 candle.
3. Wait for the first bullish (green) M1 candle after that sustained breakout.
4. The immediately following M1 candle is the confirmation candle.
5. Trigger BUY as soon as the confirmation candle breaks the first bullish candle's high.
6. Initial stop-loss: low of the first bullish candle.

## User-confirmed implementation preferences
- Keep the strategy pure to the user's logic. Do not add ATR or unrelated indicators/filters.
- One setup / one filled trade per day for the relevant backtest workflow.
- Include adjustable initial SL and trailing-SL settings as inputs where applicable.
- Trailing stop should follow a favorable move and protect open profit; exact formula/step must be confirmed or clearly labelled as an experiment, not guessed.
- Re-entry protection: after an SL or trailing SL is hit, do not take another entry from the same PDH/PDL level if price later breaks that same level again.
- User discussed hybrid SL and RR/risk-reward trailing behavior, including very large R multiples. Keep these as separate experiment variants, not silently merged into baseline.
- No trading session restriction has been confirmed.

## Backtest/data notes
- Intended data: XAUUSD M1 OHLC CSV covering 2024–2026, stored in this repository.
- Keep the original CSV unchanged. Store code, documentation, and results separately.
- A reproducible test must state spread, commission, slippage, timezone/day-boundary, position sizing, and intrabar fill assumptions.
- If one M1 candle touches multiple relevant prices (entry, stop, or trailing stop), define conservative ordering or use lower-timeframe/tick data.
- Do not report results as verified unless exact code version, parameters, data period, and execution assumptions are recorded.

## Open definitions — do not invent
- Exact mathematical definition of the one-complete-candle breakout sustain condition; current baseline interprets it as a full M1 candle closing beyond PDH/PDL.
- Whether a failed confirmation candle invalidates only that setup or resets the breakout state; current baseline requires the immediately following candle to trigger.
- Treatment of dojis and intervening opposite-colour candles.
- Exact trailing-SL formula, activation threshold, and step.
- Exact hybrid-SL formula and whether it belongs to baseline or a separate test.
- Exact daily reset/timezone and broker server-time mapping.
- Whether one-trade-per-day means one attempted setup or one filled trade; current script limits filled trades to one per day.

## Repository inventory
- `xauusd-M1-Data-2024-2026.csv` — historical data file.
- `DQRS_Backtest.py` — recreated baseline Python script, not recovered original source and not yet fully validated.
- `BACKTEST-ASSUMPTIONS.md` — execution assumptions and validation checklist.
- `README.md` — project usage.
- The user's MT5 EA V2.2 source was previously identified as saved separately in ChatGPT Library, but it is not currently present in this GitHub repository. Do not claim otherwise.
