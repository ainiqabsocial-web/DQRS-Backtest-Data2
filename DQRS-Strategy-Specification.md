# DQRS — Strategy Specification

Status: strategy rules documented from the user's latest confirmed instructions. This file is a rules/specification record, not a claim that a fully validated executable backtest or MT5 EA source is present.

## Market and timeframe
- Instrument: XAUUSD (Gold).
- Signal timeframe: M1.
- Reference levels: Previous Day High (PDH) and Previous Day Low (PDL).
- Strategy name: DQRS / Previous Daily Candle Breakout & Reversal.

## BUY setup
1. Price breaks below the Previous Day Low (PDL).
2. After the breakout, wait for a strong bullish (green) M1 candle. It may form anywhere after the breakout; the user has not specified a minimum candle-size threshold.
3. Only the immediately following M1 candle is eligible as confirmation.
4. Enter BUY when that next candle breaks the high of the bullish setup candle.
5. Stop-loss: the swing low of the bullish setup candle.
6. Take-profit reference: nearest swing high.

Cancellation: cancel the BUY setup if the confirmation candle breaks the bullish setup candle's low first, before breaking its high.

## SELL setup
1. Price breaks above the Previous Day High (PDH).
2. After the breakout, wait for a strong bearish (red) M1 candle. It may form anywhere after the breakout; the user has not specified a minimum candle-size threshold.
3. Only the immediately following M1 candle is eligible as confirmation.
4. Enter SELL when that next candle breaks the low of the bearish setup candle.
5. Stop-loss: the swing high of the bearish setup candle.
6. Take-profit reference: nearest swing low.

Cancellation: cancel the SELL setup if the confirmation candle breaks the bearish setup candle's high first, before breaking its low.

## Confirmed constraints
- Confirmation must be on the immediately next candle only. Do not allow a later candle to confirm the setup.
- The strong candle has no user-defined numerical size/body threshold yet.
- The breakout can occur at any point; no session restriction has been specified.
- The user previously requested one setup / one trade per day for the backtest workflow. Keep this as a test constraint unless the user changes it.
- Do not add ATR or unrelated indicators/filters unless the user explicitly asks.
- Preserve the original OHLC CSV data in the repository; do not overwrite or rename it.

## Still needs an explicit definition before an exact executable backtest can be considered faithful
- Mechanical definition of "strong" candle (currently discretionary).
- Mechanical swing-high / swing-low detection and the exact "nearest swing" target rule.
- Whether a trade may be entered if the confirmation candle touches both trigger and invalidation levels within the same M1 bar (requires tick data or a conservative bar-order rule).
- Position sizing, spread, commission, slippage, and precise daily reset/timezone rules for a reproducible performance test.

## Repository notes
- The repository currently contains the XAUUSD M1 CSV data file and README.
- No existing strategy source-code file was present in the repository when this specification was added.
- Do not represent this specification as a completed or verified backtest result.
