# ════════════════════════════════════════════
# SQLite Storage - Backend cho development
# ════════════════════════════════════════════
# Lưu trữ OHLCV, trades, signals vào SQLite

import sqlite3
import asyncio
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
import json

from src.core.types import OHLCV, Trade
from src.core.logger import get_logger
from src.core.exceptions import DatabaseError

logger = get_logger("sqlite")


class SQLiteStorage:
    """SQLite storage backend cho development/paper trading"""
    
    def __init__(self, db_path: str = "./data/bot.db"):
        """Khởi tạo SQLite storage
        
        Args:
            db_path: Đường dẫn file database
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create connection
        self.conn = None
        self.loop = None
        
        logger.info(f"📦 SQLite storage: {self.db_path}")
    
    # ════════════════════════════════════════════
    # Initialization
    # ════════════════════════════════════════════
    
    async def init(self) -> None:
        """Khởi tạo database và tables"""
        try:
            self.conn = sqlite3.connect(str(self.db_path))
            self.conn.row_factory = sqlite3.Row
            
            cursor = self.conn.cursor()
            
            # ════════════════════════════════════════════
            # OHLCV Tables
            # ════════════════════════════════════════════
            
            # 1m candles
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ohlcv_1m (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pair TEXT NOT NULL,
                    timestamp INTEGER NOT NULL UNIQUE,
                    open REAL NOT NULL,
                    high REAL NOT NULL,
                    low REAL NOT NULL,
                    close REAL NOT NULL,
                    volume REAL NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(pair, timestamp)
                )
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_ohlcv_1m_pair_ts ON ohlcv_1m(pair, timestamp DESC)")
            
            # 5m candles
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ohlcv_5m (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pair TEXT NOT NULL,
                    timestamp INTEGER NOT NULL,
                    open REAL NOT NULL,
                    high REAL NOT NULL,
                    low REAL NOT NULL,
                    close REAL NOT NULL,
                    volume REAL NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(pair, timestamp)
                )
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_ohlcv_5m_pair_ts ON ohlcv_5m(pair, timestamp DESC)")
            
            # 15m candles
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ohlcv_15m (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pair TEXT NOT NULL,
                    timestamp INTEGER NOT NULL,
                    open REAL NOT NULL,
                    high REAL NOT NULL,
                    low REAL NOT NULL,
                    close REAL NOT NULL,
                    volume REAL NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(pair, timestamp)
                )
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_ohlcv_15m_pair_ts ON ohlcv_15m(pair, timestamp DESC)")
            
            # ════════════════════════════════════════════
            # Trade History Table
            # ════════════════════════════════════════════
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS trade_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trade_id TEXT NOT NULL UNIQUE,
                    pair TEXT NOT NULL,
                    side TEXT NOT NULL,
                    entry_price REAL NOT NULL,
                    exit_price REAL,
                    quantity REAL NOT NULL,
                    entry_time INTEGER NOT NULL,
                    exit_time INTEGER,
                    pnl REAL,
                    pnl_percent REAL,
                    status TEXT DEFAULT 'pending',
                    reason TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_trades_pair_time ON trade_history(pair, entry_time DESC)")
            
            # ════════════════════════════════════════════
            # Signals Table
            # ════════════════════════════════════════════
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS signals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pair TEXT NOT NULL,
                    signal TEXT NOT NULL,
                    price REAL NOT NULL,
                    score REAL NOT NULL,
                    timestamp INTEGER NOT NULL,
                    reason TEXT,
                    indicators JSON,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_signals_pair_ts ON signals(pair, timestamp DESC)")
            
            # ════════════════════════════════════════════
            # Account State Table
            # ════════════════════════════════════════════
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS account_state (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp INTEGER NOT NULL,
                    balance_usdt REAL NOT NULL,
                    balance_btc REAL DEFAULT 0,
                    balance_eth REAL DEFAULT 0,
                    total_pnl REAL DEFAULT 0,
                    total_pnl_percent REAL DEFAULT 0,
                    win_count INTEGER DEFAULT 0,
                    loss_count INTEGER DEFAULT 0,
                    win_rate REAL DEFAULT 0,
                    daily_pnl REAL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(timestamp)
                )
            """)
            
            self.conn.commit()
            logger.info("✅ SQLite database initialized")
            
        except Exception as e:
            logger.error(f"❌ Error initializing SQLite: {e}")
            raise DatabaseError(f"SQLite init error: {e}")
    
    # ════════════════════════════════════════════
    # OHLCV Operations
    # ════════════════════════════════════════════
    
    async def save_ohlcv(
        self,
        pair: str,
        timeframe: str,
        candles: List[OHLCV],
    ) -> int:
        """Lưu OHLCV data
        
        Args:
            pair: Cặp giao dịch
            timeframe: Khung thời gian (1m, 5m, 15m)
            candles: Danh sách nến
        
        Returns:
            int: Số record được insert
        """
        try:
            table_name = f"ohlcv_{timeframe}"
            cursor = self.conn.cursor()
            
            inserted = 0
            for candle in candles:
                try:
                    cursor.execute(f"""
                        INSERT OR REPLACE INTO {table_name}
                        (pair, timestamp, open, high, low, close, volume)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        pair,
                        candle.timestamp,
                        candle.open_price,
                        candle.high_price,
                        candle.low_price,
                        candle.close_price,
                        candle.volume
                    ))
                    inserted += 1
                except sqlite3.IntegrityError:
                    pass  # Candle đã tồn tại
            
            self.conn.commit()
            logger.debug(f"📊 Saved {inserted} candles to {table_name} ({pair})")
            return inserted
            
        except Exception as e:
            logger.error(f"❌ Error saving OHLCV: {e}")
            raise DatabaseError(f"Error saving OHLCV: {e}")
    
    async def get_ohlcv(
        self,
        pair: str,
        timeframe: str,
        limit: int = 100,
    ) -> List[OHLCV]:
        """Lấy OHLCV data
        
        Args:
            pair: Cặp giao dịch
            timeframe: Khung thời gian
            limit: Số nến lấy
        
        Returns:
            List[OHLCV]: Danh sách nến
        """
        try:
            table_name = f"ohlcv_{timeframe}"
            cursor = self.conn.cursor()
            
            cursor.execute(f"""
                SELECT timestamp, open, high, low, close, volume
                FROM {table_name}
                WHERE pair = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (pair, limit))
            
            rows = cursor.fetchall()
            result = []
            
            for row in reversed(rows):  # Reverse để có order tăng dần
                result.append(OHLCV(
                    timestamp=row[0],
                    open_price=row[1],
                    high_price=row[2],
                    low_price=row[3],
                    close_price=row[4],
                    volume=row[5]
                ))
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Error getting OHLCV: {e}")
            raise DatabaseError(f"Error getting OHLCV: {e}")
    
    # ════════════════════════════════════════════
    # Trade Operations
    # ════════════════════════════════════════════
    
    async def save_trade(self, trade_data: Dict[str, Any]) -> None:
        """Lưu trade vào database
        
        Args:
            trade_data: Trade info
        """
        try:
            cursor = self.conn.cursor()
            
            cursor.execute("""
                INSERT OR REPLACE INTO trade_history
                (trade_id, pair, side, entry_price, exit_price, quantity,
                 entry_time, exit_time, pnl, pnl_percent, status, reason)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                trade_data.get('trade_id'),
                trade_data.get('pair'),
                trade_data.get('side'),
                trade_data.get('entry_price'),
                trade_data.get('exit_price'),
                trade_data.get('quantity'),
                trade_data.get('entry_time'),
                trade_data.get('exit_time'),
                trade_data.get('pnl'),
                trade_data.get('pnl_percent'),
                trade_data.get('status'),
                trade_data.get('reason')
            ))
            
            self.conn.commit()
            logger.debug(f"💾 Trade saved: {trade_data.get('trade_id')}")
            
        except Exception as e:
            logger.error(f"❌ Error saving trade: {e}")
            raise DatabaseError(f"Error saving trade: {e}")
    
    async def get_trades(
        self,
        pair: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """Lấy danh sách trades
        
        Args:
            pair: Cặp giao dịch (None = tất cả)
            limit: Số trades lấy
        
        Returns:
            List[Dict]: Danh sách trades
        """
        try:
            cursor = self.conn.cursor()
            
            if pair:
                cursor.execute("""
                    SELECT * FROM trade_history
                    WHERE pair = ?
                    ORDER BY entry_time DESC
                    LIMIT ?
                """, (pair, limit))
            else:
                cursor.execute("""
                    SELECT * FROM trade_history
                    ORDER BY entry_time DESC
                    LIMIT ?
                """, (limit,))
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
            
        except Exception as e:
            logger.error(f"❌ Error getting trades: {e}")
            raise DatabaseError(f"Error getting trades: {e}")
    
    # ════════════════════════════════════════════
    # Account State
    # ════════════════════════════════════════════
    
    async def save_account_state(self, state_data: Dict[str, Any]) -> None:
        """Lưu trạng thái tài khoản
        
        Args:
            state_data: Account state
        """
        try:
            cursor = self.conn.cursor()
            
            cursor.execute("""
                INSERT OR REPLACE INTO account_state
                (timestamp, balance_usdt, balance_btc, balance_eth, total_pnl,
                 total_pnl_percent, win_count, loss_count, win_rate, daily_pnl)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                state_data.get('timestamp'),
                state_data.get('balance_usdt'),
                state_data.get('balance_btc', 0),
                state_data.get('balance_eth', 0),
                state_data.get('total_pnl', 0),
                state_data.get('total_pnl_percent', 0),
                state_data.get('win_count', 0),
                state_data.get('loss_count', 0),
                state_data.get('win_rate', 0),
                state_data.get('daily_pnl', 0)
            ))
            
            self.conn.commit()
            logger.debug("💾 Account state saved")
            
        except Exception as e:
            logger.error(f"❌ Error saving account state: {e}")
            raise DatabaseError(f"Error saving account state: {e}")
    
    async def close(self) -> None:
        """Đóng database connection"""
        if self.conn:
            self.conn.close()
            logger.info("🔌 SQLite connection closed")
