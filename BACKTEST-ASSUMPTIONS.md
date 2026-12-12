# DQRS Backtest — Assumptions & Validation Checklist

## Current script behavior (implementation assumptions)
- Trading day is derived from CSV timestamps, shifted by --day-start-minutes; default is midnight in the timestamps' existing timezone.
- Previous-day high/low are calculated from all rows assigned to the immediately preceding calendar trading date present in the file.
- A breakout is considered sustained when an M1 candle closes beyond PDH/PDL.
- The first qualifying bearish/bullish candle after that close becomes the signal candle.
- The immediately following candle must cross the signal candle's low/high to trigger entry.
- Maximum one filled trade is recorded per day.
- No profit target is imposed; positions exit at stop/trailing stop or at the final available bar of that day.
- Trailing is disabled by default. Optional R-distance trailing is experimental and is not the user's confirmed final trailing formula.
- Performance is reported in R multiples, not dollars or account currency.

## Execution assumptions and limitations
- OHLC bars do not reveal the exact order of intrabar price movement.
- The current implementation uses bar highs/lows to determine trigger and stop touches; it cannot reproduce tick-level fills.
- Spread input is a simplified price adjustment, not a full bid/ask execution model. Commission, swap, slippage, and broker-specific contract specifications are not modelled.
- Same-bar entry/stop ambiguity and trailing-stop sequencing require explicit conservative handling and validation.
- The daily boundary must be aligned to intended broker/server timezone before interpreting PDH/PDL.
- Missing M1 candles, weekends, holidays, daylight-saving changes, duplicate timestamps, and malformed CSV rows can affect results.
- The current baseline does not implement the user's same-level re-entry lockout after stop/trailing-stop. This is required before calling the engine a complete DQRS implementation.
- The current baseline does not implement the user's exact hybrid-SL logic. Keep hybrid SL as a separate pending experiment until its formula is known.

## Required validation before trusting results
- [ ] Confirm CSV headers, timestamp timezone, date coverage, duplicate/missing bars, and OHLC integrity.
- [ ] Confirm daily session boundary against Exness server time and intended PDH/PDL definition.
- [ ] Confirm breakout sustain semantics with the user.
- [ ] Confirm doji and failed-confirmation handling.
- [ ] Implement and test same-PDH/PDL re-entry lockout.
- [ ] Define conservative same-bar entry/stop and trailing-stop ordering, or use tick data.
- [ ] Validate spread, commission, slippage, and XAUUSD contract/lot sizing.
- [ ] Add unit tests for buy, sell, stop, daily limit, and re-entry cases.
- [ ] Compare selected trades manually against chart data.
- [ ] Save each run's code version, parameters, assumptions, and trade log.
- [ ] Only then label a result verified.

## Parameter discipline
Do not optimize many parameters on the full 2024–2026 sample and report the best in-sample result as expected performance. Keep a chronological out-of-sample period and record every tested variant. Baseline, hybrid SL, and each trailing method should have separate result files.
