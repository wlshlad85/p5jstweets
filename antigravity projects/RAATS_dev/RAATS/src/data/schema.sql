-- RAATS Database Schema
-- SQLite schema for portfolio state, trade logs, and regime history

-- Portfolio snapshots over time
CREATE TABLE IF NOT EXISTS portfolio_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    equity REAL NOT NULL,
    cash REAL NOT NULL,
    position_count INTEGER NOT NULL,
    total_exposure REAL NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_portfolio_timestamp ON portfolio_snapshots(timestamp);

-- Trade execution log
CREATE TABLE IF NOT EXISTS trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL CHECK(side IN ('BUY', 'SELL')),
    regime TEXT NOT NULL CHECK(regime IN ('QUIET_TREND', 'VOLATILE_TREND', 'QUIET_RANGE', 'NOISE')),
    strategy TEXT NOT NULL,
    size REAL NOT NULL,
    price REAL NOT NULL,
    stop_loss REAL,
    take_profit REAL,
    pnl REAL,
    regime_multiplier REAL,
    correlation_check BOOLEAN DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_trades_timestamp ON trades(timestamp);
CREATE INDEX idx_trades_symbol ON trades(symbol);
CREATE INDEX idx_trades_regime ON trades(regime);

-- Regime detection history
CREATE TABLE IF NOT EXISTS regime_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    symbol TEXT NOT NULL,
    regime TEXT NOT NULL CHECK(regime IN ('QUIET_TREND', 'VOLATILE_TREND', 'QUIET_RANGE', 'NOISE')),
    hurst REAL NOT NULL,
    adx REAL NOT NULL,
    volatility_ratio REAL NOT NULL,
    previous_regime TEXT,
    warm_up_period BOOLEAN DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_regime_timestamp ON regime_log(timestamp);
CREATE INDEX idx_regime_symbol ON regime_log(symbol);
