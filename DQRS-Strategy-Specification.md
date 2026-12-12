# DQRS — Strategy Specification

Status: documented from the user's confirmed strategy instructions and prior project decisions. This is a specification, NOT an executable/verified source-code file or a completed backtest report.

## Instrument and chart
- Market: XAUUSD (Gold).
- Signal timeframe: M1.
- Daily reference levels: Previous Day High (PDH) and Previous Day Low (PDL).
- Project name: DQRS — Previous Daily Candle Breakout & Reversal.

## SELL sequence
1. Price breaks above the previous day's high (PDH).
2. Price must sustain above the breakout level for one complete M1 candle.
3. Wait for the first bearish (red) M1 candle after that sustained breakout.
4. The immediately following M1 candle is the second red/confirmation candle.
5. Trigger SELL as soon as the second red candle breaks the first red candle's low.
6. Initial stop-loss: high of the first red candle.

## BUY sequence (mirror of SELL)
1. Price breaks below the previous day's low (PDL).
2. Price must sustain below the breakout level for one complete M1 candle.
3. Wait for the first bullish (green) M1 candle after that sustained breakout.
4. The immediately following M1 candle is the second bullish/confirmation candle.
5. Trigger BUY as soon as the second bullish candle breaks the first bullish candle's high.
6. Initial stop-loss: low of the first bullish candle.

## User-confirmed implementation preferences
- Keep the strategy pure to the user's logic. Do not add ATR or unrelated indicators/filters.
- User requested one setup / one trade per day for the relevant backtest workflow.
- Include adjustable initial SL and trailing-SL settings as inputs.
- Trailing stop should be able to follow a favorable move and protect open profit; exact trailing formula/step must be taken from the agreed code or explicitly confirmed, not guessed.
- Re-entry protection: after an SL or trailing SL is hit, do not take another entry from the same PDH/PDL level if price later breaks that same level again.
- User discussed testing hybrid SL and trailing/risk-reward trailing behavior; preserve those as experiment variants, not as silently merged baseline rules.
- No trading session restriction has been confirmed.

## Backtest/data notes
- Intended data: XAUUSD M1 OHLC CSV covering 2024–2026, stored in this repository.
- Keep the CSV unchanged. Store code, documentation, and result files separately.
- A reproducible test must state spread, commission, slippage, timezone/day-boundary, position sizing, and intrabar fill assumptions.
- If a single M1 candle touches both entry trigger and invalidation/SL levels, define a conservative execution rule or use lower-timeframe/tick data.
- Do not report results as verified unless the exact code, input settings, data period, and execution assumptions are recorded.

## Open definitions (do not invent)
- Exact mathematical definition of the required one-candle breakout "sustain" condition, if different from simply completing a full M1 candle beyond PDH/PDL.
- Whether the two setup candles must be consecutive and how dojis/other-colour candles are handled.
- Exact trailing-SL formula, activation threshold, and step.
- Exact hybrid-SL formula and whether it belongs to the baseline or a separate test.
- Exact daily reset/timezone and broker server-time mapping.

## Repository status at time of documentation
- The repository contains the XAUUSD M1 CSV and README.
- No existing EA/algo source file was found in the repository listing.
- The original complete source code from earlier chats is not available in the current working context, so no code has been fabricated or represented as saved.
