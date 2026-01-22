# Hyperliquid Leaderboard Dashboard

A high-performance analytics dashboard for tracking Hyperliquid traders.
Features:
- **Real-time Ingestion**: Tracks Fills, Funding, Ledger, and Snapshots updates.
- **Derived Metrics**: Calculates Daily PnL, Trades Volume, and Cashflow-Adjusted ROI.
- **Leaderboard**: Tanks traders based on 7-Day ROI and PnL.
- **Gating**: Ensures wallets are fully backfilled before appearing on Leaderboard.
- **Visualizations**: Interactive Equity and PnL charts.

## Setup

1. **Requirements**: Docker & Docker Compose.
2. **Configuration**:
   - `backend/app/config.py`: Adjust default throttles if needed. (Currently 30s for snapshots).
3. **Run**:
   ```bash
   docker-compose up -d --build
   ```
4. **Access**:
   - Dashboard: http://localhost:5173
   - API Docs: http://localhost:8000/docs

## Architecture

- **Backend (FastAPI)**:
  - `ingestion/worker.py`: Background worker consuming Hyperliquid API.
  - `services/metrics_service.py`: ROI and PnL calculation engine.
  - `api/`: REST Endpoints.
- **Database (PostgreSQL)**:
  - `tracked_wallets`: Config and State.
  - `raw_fills`, `raw_funding`, `raw_ledger`: Immutable event logs.
  - `derived_day_metrics`: Aggregated daily stats.
- **Frontend (React + Vite)**:
  - `Simple styling` (App.css).
  - `Recharts` for visualizations.

## Key Metrics Logic

- **ROI (Simple Cashflow-Adjusted)**:
  `(EquityEnd - EquityStart - NetFlows) / (EquityStart + Deposits)`
  where NetFlows = Deposits - Withdrawals.

- **PnL**:
  `EquityEnd - EquityStart - NetFlows` (if Equity available),
  fallback to `RealizedPnL + Funding - Fees` if Snapshots missing.

## License
MIT
