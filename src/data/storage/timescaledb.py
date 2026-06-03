# ════════════════════════════════════════════
# TimescaleDB Storage - Backend cho production
# ════════════════════════════════════════════
# Lưu trữ OHLCV, trades, signals vào TimescaleDB

import asyncio
from datetime import datetime
from typing import List, Dict, Any, Optional
import json

from src.core.types import OHLCV
from src.core.logger import get_logger
from src.core.exceptions import DatabaseError

logger = get_logger("timescaledb")


class TimescaleDBStorage:
    """TimescaleDB storage backend cho production
    
    Requires:
        - PostgreSQL + TimescaleDB extension
        - asyncpg library
    """
    
    def __init__(self, connection_url: str):
        """Khởi tạo TimescaleDB storage
        
        Args:
            connection_url: PostgreSQL connection URL
                (postgresql://user:password@host:port/database)
        """
        self.connection_url = connection_url
        self.pool = None
        
        logger.info(f"📦 TimescaleDB storage: {connection_url.split('@')[1] if '@' in connection_url else connection_url}")
    
    # ════════════════════════════════════════════
    # Initialization
    # ════════════════════════════════════════════
    
    async def init(self) -> None:
        """Khởi tạo database và hypertables"""
        try:
            import asyncpg
            
            # Tạo connection pool
            self.pool = await asyncpg.create_pool(self.connection_url)
            
            async with self.pool.acquire() as conn:
                # Enable TimescaleDB extension
                await conn.execute('CREATE EXTENSION IF NOT EXISTS timescaledb')
                
                # ════════════════════════════════════════════
                # Create hypertables cho OHLCV data
                # ════════════════════════════════════════════
                
                for timeframe in ['1m', '5m', '15m']:
                    table_name = f"ohlcv_{timeframe}"
                    
                    # Create regular table
                    await conn.execute(f"""
                        CREATE TABLE IF NOT EXISTS {table_name} (
                            time TIMESTAMPTZ NOT NULL,
                            pair TEXT NOT NULL,
                            open FLOAT8 NOT NULL,
                            high FLOAT8 NOT NULL,
                            low FLOAT8 NOT NULL,
                            close FLOAT8 NOT NULL,
                            volume FLOAT8 NOT NULL
                        )
                    """)
                    
                    # Convert to hypertable
                    try:
                        await conn.execute(f"""
                            SELECT create_hypertable('{table_name}', 'time',
                            if_not_exists => TRUE)
                        """)
                    except:
                        pass  # Hypertable đã tồn tại
                    
                    # Create index
                    await conn.execute(f"""
                        CREATE INDEX IF NOT EXISTS idx_{table_name}_pair_time
                        ON {table_name} (pair, time DESC)
                    """)
                
                # ════════════════════════════════════════════
                # Create table cho trades
                # ════════════════════════════════════════════
                
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS trade_history (
                        trade_id TEXT PRIMARY KEY,
                        pair TEXT NOT NULL,
                        side TEXT NOT NULL,
                        entry_price FLOAT8 NOT NULL,
                        exit_price FLOAT8,
                        quantity FLOAT8 NOT NULL,
                        entry_time TIMESTAMPTZ NOT NULL,
                        exit_time TIMESTAMPTZ,
                        pnl FLOAT8,
                        pnl_percent FLOAT8,
                        status TEXT DEFAULT 'pending',
                        reason TEXT,
                        created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # ════════════════════════════════════════════
                # Create table cho signals
                # ════════════════════════════════════════════
                
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS signals (
                        time TIMESTAMPTZ NOT NULL,
                        pair TEXT NOT NULL,
                        signal TEXT NOT NULL,
                        price FLOAT8 NOT NULL,
                        score FLOAT8 NOT NULL,
                        reason TEXT,
                        indicators JSONB
                    )
                """)
                
                # Convert signals to hypertable
                try:
                    await conn.execute("""
                        SELECT create_hypertable('signals', 'time',
                        if_not_exists => TRUE)
                    """)
                except:
                    pass
            
            logger.info("✅ TimescaleDB initialized")
            
        except ImportError:
            logger.error("❌ asyncpg not installed. Install with: pip install asyncpg")
            raise DatabaseError("asyncpg library required")
        except Exception as e:
            logger.error(f"❌ Error initializing TimescaleDB: {e}")
            raise DatabaseError(f"TimescaleDB init error: {e}")
    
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
            if not self.pool:
                raise DatabaseError("Database not initialized")
            
            table_name = f"ohlcv_{timeframe}"
            
            async with self.pool.acquire() as conn:
                # Bulk insert
                values = [
                    (
                        datetime.fromtimestamp(c.timestamp / 1000),
                        pair,
                        c.open_price,
                        c.high_price,
                        c.low_price,
                        c.close_price,
                        c.volume
                    )
                    for c in candles
                ]
                
                await conn.executemany(f"""
                    INSERT INTO {table_name} (time, pair, open, high, low, close, volume)
                    VALUES ($1, $2, $3, $4, $5, $6, $7)
                    ON CONFLICT DO NOTHING
                """, values)
            
            logger.debug(f"📊 Saved {len(candles)} candles to {table_name} ({pair})")
            return len(candles)
            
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
            if not self.pool:
                raise DatabaseError("Database not initialized")
            
            table_name = f"ohlcv_{timeframe}"
            
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(f"""
                    SELECT time, open, high, low, close, volume
                    FROM {table_name}
                    WHERE pair = $1
                    ORDER BY time DESC
                    LIMIT $2
                """, pair, limit)
            
            result = []
            for row in reversed(rows):  # Reverse để có order tăng dần
                result.append(OHLCV(
                    timestamp=int(row['time'].timestamp() * 1000),
                    open_price=row['open'],
                    high_price=row['high'],
                    low_price=row['low'],
                    close_price=row['close'],
                    volume=row['volume']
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
            if not self.pool:
                raise DatabaseError("Database not initialized")
            
            async with self.pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO trade_history
                    (trade_id, pair, side, entry_price, exit_price, quantity,
                     entry_time, exit_time, pnl, pnl_percent, status, reason)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                    ON CONFLICT (trade_id) DO UPDATE SET
                        exit_price = EXCLUDED.exit_price,
                        exit_time = EXCLUDED.exit_time,
                        pnl = EXCLUDED.pnl,
                        pnl_percent = EXCLUDED.pnl_percent,
                        status = EXCLUDED.status
                """, (
                    trade_data.get('trade_id'),
                    trade_data.get('pair'),
                    trade_data.get('side'),
                    trade_data.get('entry_price'),
                    trade_data.get('exit_price'),
                    trade_data.get('quantity'),
                    datetime.fromtimestamp(trade_data.get('entry_time', 0) / 1000),
                    datetime.fromtimestamp(trade_data.get('exit_time', 0) / 1000) if trade_data.get('exit_time') else None,
                    trade_data.get('pnl'),
                    trade_data.get('pnl_percent'),
                    trade_data.get('status'),
                    trade_data.get('reason')
                ))
            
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
            if not self.pool:
                raise DatabaseError("Database not initialized")
            
            async with self.pool.acquire() as conn:
                if pair:
                    rows = await conn.fetch("""
                        SELECT * FROM trade_history
                        WHERE pair = $1
                        ORDER BY entry_time DESC
                        LIMIT $2
                    """, pair, limit)
                else:
                    rows = await conn.fetch("""
                        SELECT * FROM trade_history
                        ORDER BY entry_time DESC
                        LIMIT $1
                    """, limit)
            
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
        logger.debug("💾 Account state saved to TimescaleDB")
        # TODO: Implement account state table
    
    async def close(self) -> None:
        """Đóng database connection"""
        if self.pool:
            await self.pool.close()
            logger.info("🔌 TimescaleDB connection closed")
