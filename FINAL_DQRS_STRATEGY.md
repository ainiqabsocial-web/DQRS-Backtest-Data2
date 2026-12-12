# DQRS — Final Strategy Rules (User-Confirmed Core)

**Strategy name:** DQRS — Previous Daily Candle Breakout & Reversal  
**Market:** XAUUSD (Gold)  
**Signal timeframe:** M1  
**Reference levels:** Previous Daily Candle High (PDH) and Low (PDL)

> This file consolidates the user's confirmed trading logic. The entry sequence and initial stop-loss rules below are the core strategy. Trailing-stop and hybrid-stop formulas are intentionally left configurable/unfinalized where the user has not confirmed an exact formula. This document is not evidence of profitability or a verified backtest.

## 1. Daily reference levels
At the start of each trading day, identify the previous completed daily candle's:
- High = PDH
- Low = PDL

Use the broker/data-source daily candle boundary consistently. The exact broker timezone/day-boundary must be specified before a production backtest or live automation.

## 2. SELL setup — breakout above PDH, then reversal
1. Price breaks above PDH.
2. Price sustains above PDH for one complete M1 candle.
3. After that sustain condition, wait for the first bearish (red) M1 candle.
4. The immediately following M1 candle is the confirmation candle.
5. Enter SELL as soon as that confirmation candle breaks the first bearish candle's low.
6. Initial stop-loss (SL) is the high of the first bearish candle.

## 3. BUY setup — breakout below PDL, then reversal
1. Price breaks below PDL.
2. Price sustains below PDL for one complete M1 candle.
3. After that sustain condition, wait for the first bullish (green) M1 candle.
4. The immediately following M1 candle is the confirmation candle.
5. Enter BUY as soon as that confirmation candle breaks the first bullish candle's high.
6. Initial stop-loss (SL) is the low of the first bullish candle.

## 4. Trade-frequency and re-entry rules
- Maximum one filled trade per trading day in the current agreed backtest version.
- Once a trade from a given daily level has been stopped out by the initial SL or trailing SL, do not take another entry from that same PDH/PDL level if price breaks it again later.
- The same-level lockout is intended to prevent repeated entries after a stopped trade.
- Do not add extra indicators, ATR, or unrelated filters. Keep the baseline faithful to the user's price-action logic.

## 5. Stop management
### Initial SL
Use the candle-based initial SL defined in the BUY/SELL rules above.

### Trailing SL
- A trailing stop is desired to protect open profit and allow large winning moves to continue.
- Trailing-stop settings should be exposed as adjustable inputs when implemented.
- The exact activation condition, distance/step, and update formula have not yet been unambiguously confirmed. Do not silently choose values and call them the user's final settings.
- Any R-multiple or other trailing method must be labelled as a separate test variant until explicitly approved.

### Hybrid SL
- Hybrid SL has been discussed as an experiment.
- Its exact formula and relationship to the initial candle-based SL have not been confirmed.
- Keep it separate from the core baseline until the user approves its precise rules.

## 6. Baseline implementation constraints
- No ATR or additional indicators.
- No unapproved trend, session, volatility, or news filters.
- No arbitrary take-profit target is specified in the confirmed core rules; trailing-stop management is intended to manage extended moves.
- Use one consistent daily candle boundary and record the broker/server timezone.
- Backtests must record spread, commission, slippage, position sizing, and intrabar fill assumptions.
- If a single M1 candle could touch both entry and stop (or multiple stop levels), use a documented conservative fill rule or finer-grained data.
- Do not describe performance as verified unless the exact script version, dataset, parameters, and execution assumptions have actually been run and checked.

## 7. Items still requiring exact settings before claiming a fully parameterized final EA
These are deliberately not guessed:
1. Trailing SL activation point, distance/step, and update rule.
2. Hybrid SL mathematical formula, if it is to be included.
3. Broker server timezone and exact daily reset boundary.
4. Doji and interrupted/opposite-colour candle handling.
5. Whether a failed confirmation invalidates only that setup or resets the breakout sequence.

## 8. Project data and code
The repository's historical XAUUSD M1 CSV is source data and must remain unchanged. Keep strategy documentation, backtest code, and result files separate from the raw CSV.

The Python backtest in this repository is a recreated baseline and must not be represented as the recovered original EA source or as fully validated until tested.
