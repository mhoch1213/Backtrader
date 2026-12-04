# Trading System Augmentation & Multi-Asset Execution Suite

A Python-based quantitative research, backtesting, and decision-support suite built around **Backtrader** for systematic multi-chart scanning, playbook-to-regime matching, and automated trade execution modeling.

## Core Architecture & Modules

* **Multi-Chart Scanner & Regime Matching Engine:** Scans multiple instruments simultaneously across 5-minute timeframes to match the optimal playbook strategy with the current chart state/market regime.
* **Risk, Position Sizing & Margin Engine:** Calculates dynamic position sizing (capped at 3% risk per trade on a \$5,000 base model) alongside real-time margin requirement checks.
* **Price Action & Chart Annotation Tools:** Automated chart marking for key price action structures, technical indicators, entry triggers, stop-loss levels, and take-profit targets.
* **Market-Friction ("Cooling") Simulation Layer:** Realistic backtest execution modeling including volatility-scaled stop slippage, limit touch-through rules, volume participation caps, and simulated human execution skip rates.
* **UI Output Formatting & Telemetry Logging:** Structured console/UI trade plan readouts paired with persistent trade and performance data logging.

## Project Structure

```text
Backtrader/
├── tests/          # Unit and backtest validation suites
├── README.md       # System architecture and documentation
└── ...             # Core scanner, strategy playbook, risk engine, and logging modules
```

## Development Workflow

## Development Workflow

1. **Feature Branching:** Keep `main` locked to the verified baseline. Create a short-lived branch when testing new friction rules, playbook strategies, or regime filters (e.g., `git checkout -b feat/friction-cooling`).
2. **Validation & Unit Tests:** Run the `tests/` suite before committing to verify position sizing, margin math, and order execution logic remain intact.
3. **Controlled Backtest Runs:** Run multi-asset 5-minute backtests with market-friction ("cooling") parameters enabled and compare logged telemetry against the prior baseline before merging to `main`.
4. **Commit & Push:** Stage tested changes with clear, atomic commit messages (`git add . && git commit -m "..." && git push`).

