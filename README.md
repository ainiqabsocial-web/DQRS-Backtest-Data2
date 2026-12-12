# DQRS Backtest Project

Repository for the user's XAUUSD Daily-level Breakout & Reversal Strategy (DQRS).

## Files
- `xauusd-M1-Data-2024-2026.csv` — source M1 historical data. Treat as immutable; do not overwrite it with processed data.
- `DQRS-Strategy-Specification.md` — user-confirmed strategy rules and unresolved definitions.
- `DQRS_Backtest.py` — recreated baseline Python backtest script. It is **not** recovered original code and has not yet been certified by a full validation run.
- `BACKTEST-ASSUMPTIONS.md` — execution assumptions, known limitations, and validation checklist.

## Current workflow
1. Install Python 3 and pandas: `python -m pip install pandas`
2. Download/clone this repository or place the CSV and script in the same folder.
3. Run baseline: `python DQRS_Backtest.py --csv xauusd-M1-Data-2024-2026.csv --out DQRS-trades.csv`
4. Review the printed summary and exported trade log. Do not treat output as broker-realistic until spread, commission, slippage, timezone/day boundary, and fill assumptions are validated.
5. Keep each experiment reproducible: record code version, parameters, data period, and assumptions with its result.

Optional experimental R-based trailing (not user-confirmed baseline):
`python DQRS_Backtest.py --csv xauusd-M1-Data-2024-2026.csv --trail-start-r 2 --trail-distance-r 1`

Trailing is disabled by default. Do not interpret the example values as recommended settings.

## Important project rules
- Baseline stays faithful to the documented DQRS rules; no ATR or unrelated indicators.
- One filled trade maximum per trading day for the current backtest workflow.
- Hybrid SL and alternative trailing methods are separate experiments unless explicitly approved.
- Do not silently change strategy definitions. Update the specification and log each intentional code change.
- The original MT5 EA source is not currently stored in this GitHub repository. A separately saved Library copy was identified in ChatGPT; it must be exported/uploaded before claiming it is part of this repo.
