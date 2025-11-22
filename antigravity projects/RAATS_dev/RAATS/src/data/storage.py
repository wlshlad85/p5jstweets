"""RAATS SQLite Storage Layer

Persistent storage for trades, portfolio state, and regime history.
"""
import sqlite3
from pathlib import Path
from typing import List, Dict, Optional
import pandas as pd
from datetime import datetime


class SQLiteStorage:
    """SQLite database manager for RAATS data persistence."""
    
    def __init__(self, db_path: str = "data/raats.db"):
        """Initialize storage with database path.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()
        
    def _init_database(self) -> None:
        """Initialize database schema from schema.sql."""
        schema_path = Path(__file__).parent / "schema.sql"
        
        with open(schema_path, 'r') as f:
            schema_sql = f.read()
            
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript(schema_sql)
            
    def save_trade(self, trade: Dict) -> int:
        """Save a trade to the database.
        
        Args:
            trade: Dict with keys: timestamp, symbol, side, regime, strategy,
                   size, price, stop_loss, take_profit, pnl, regime_multiplier
                   
        Returns:
            Trade ID (auto-incremented)
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO trades (
                    timestamp, symbol, side, regime, strategy, size, price,
                    stop_loss, take_profit, pnl, regime_multiplier
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    trade['timestamp'],
                    trade['symbol'],
                    trade['side'],
                    trade['regime'],
                    trade['strategy'],
                    trade['size'],
                    trade['price'],
                    trade.get('stop_loss'),
                    trade.get('take_profit'),
                    trade.get('pnl'),
                    trade.get('regime_multiplier')
                )
            )
            return cursor.lastrowid
            
    def save_portfolio_snapshot(self, snapshot: Dict) -> int:
        """Save portfolio state snapshot.
        
        Args:
            snapshot: Dict with keys: timestamp, equity, cash, position_count, total_exposure
            
        Returns:
            Snapshot ID
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO portfolio_snapshots (
                    timestamp, equity, cash, position_count, total_exposure
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    snapshot['timestamp'],
                    snapshot['equity'],
                    snapshot['cash'],
                    snapshot['position_count'],
                    snapshot['total_exposure']
                )
            )
            return cursor.lastrowid
            
    def save_regime(self, regime_data: Dict) -> int:
        """Save regime detection result.
        
        Args:
            regime_data: Dict with keys: timestamp, symbol, regime, hurst, adx,
                        volatility_ratio, previous_regime, warm_up_period
                        
        Returns:
            Regime log ID
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO regime_log (
                    timestamp, symbol, regime, hurst, adx, volatility_ratio,
                    previous_regime, warm_up_period
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    regime_data['timestamp'],
                    regime_data['symbol'],
                    regime_data['regime'],
                    regime_data['hurst'],
                    regime_data['adx'],
                    regime_data['volatility_ratio'],
                    regime_data.get('previous_regime'),
                    regime_data.get('warm_up_period', False)
                )
            )
            return cursor.lastrowid
            
    def get_trades(
        self,
        symbol: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """Retrieve trades from database.
        
        Args:
            symbol: Filter by symbol (optional)
            start_date: Filter by start date (optional)
            end_date: Filter by end date (optional)
            
        Returns:
            DataFrame with trade history
        """
        query = "SELECT * FROM trades WHERE 1=1"
        params = []
        
        if symbol:
            query += " AND symbol = ?"
            params.append(symbol)
        if start_date:
            query += " AND timestamp >= ?"
            params.append(start_date)
        if end_date:
            query += " AND timestamp <= ?"
            params.append(end_date)
            
        query += " ORDER BY timestamp"
        
        with sqlite3.connect(self.db_path) as conn:
            return pd.read_sql_query(query, conn, params=params)
            
    def get_regime_history(
        self,
        symbol: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """Retrieve regime detection history.
        
        Args:
            symbol: Trading symbol
            start_date: Filter by start date (optional)
            end_date: Filter by end date (optional)
            
        Returns:
            DataFrame with regime history
        """
        query = "SELECT * FROM regime_log WHERE symbol = ?"
        params = [symbol]
        
        if start_date:
            query += " AND timestamp >= ?"
            params.append(start_date)
        if end_date:
            query += " AND timestamp <= ?"
            params.append(end_date)
            
        query += " ORDER BY timestamp"
        
        with sqlite3.connect(self.db_path) as conn:
            return pd.read_sql_query(query, conn, params=params)
