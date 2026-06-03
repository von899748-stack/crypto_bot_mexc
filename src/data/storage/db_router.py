# ════════════════════════════════════════════
# DB Router - Tự chọn SQLite hoặc TimescaleDB
# ════════════════════════════════════════════
# Smart router chọn backend storage dựa trên config

from typing import Union
from src.core.logger import get_logger
from src.data.storage.sqlite import SQLiteStorage
from src.data.storage.timescaledb import TimescaleDBStorage
from src.core.exceptions import DatabaseError

logger = get_logger("db_router")


class DatabaseRouter:
    """Smart database router - chọn backend phù hợp"""
    
    def __init__(
        self,
        mode: str = "sqlite",
        sqlite_path: str = "./data/bot.db",
        timescaledb_url: str = None,
    ):
        """Khởi tạo router
        
        Args:
            mode: sqlite hoặc timescaledb
            sqlite_path: Đường dẫn SQLite file
            timescaledb_url: PostgreSQL connection URL
        """
        self.mode = mode
        self.storage = None
        
        if mode == "sqlite":
            self.storage = SQLiteStorage(sqlite_path)
            logger.info(f"📦 Database: SQLite ({sqlite_path})")
        
        elif mode == "timescaledb":
            if not timescaledb_url:
                raise DatabaseError("TimescaleDB URL required")
            self.storage = TimescaleDBStorage(timescaledb_url)
            logger.info(f"📦 Database: TimescaleDB")
        
        else:
            raise DatabaseError(f"Unknown database mode: {mode}")
    
    async def init(self) -> None:
        """Khởi tạo database"""
        if self.storage:
            await self.storage.init()
    
    async def close(self) -> None:
        """Đóng kết nối database"""
        if self.storage:
            await self.storage.close()
    
    # ════════════════════════════════════════════
    # Proxy methods
    # ════════════════════════════════════════════
    
    async def save_ohlcv(self, pair: str, timeframe: str, candles) -> int:
        """Proxy: Lưu OHLCV"""
        return await self.storage.save_ohlcv(pair, timeframe, candles)
    
    async def get_ohlcv(self, pair: str, timeframe: str, limit: int = 100):
        """Proxy: Lấy OHLCV"""
        return await self.storage.get_ohlcv(pair, timeframe, limit)
    
    async def save_trade(self, trade_data: dict) -> None:
        """Proxy: Lưu trade"""
        return await self.storage.save_trade(trade_data)
    
    async def get_trades(self, pair=None, limit=100):
        """Proxy: Lấy trades"""
        return await self.storage.get_trades(pair, limit)
    
    async def save_account_state(self, state_data: dict) -> None:
        """Proxy: Lưu account state"""
        return await self.storage.save_account_state(state_data)


# ════════════════════════════════════════════
# Singleton database router
# ════════════════════════════════════════════

_router: DatabaseRouter | None = None


def init_database(
    mode: str = "sqlite",
    sqlite_path: str = "./data/bot.db",
    timescaledb_url: str = None,
) -> DatabaseRouter:
    """Khởi tạo database router (singleton)
    
    Args:
        mode: sqlite hoặc timescaledb
        sqlite_path: SQLite path
        timescaledb_url: TimescaleDB URL
    
    Returns:
        DatabaseRouter: Router instance
    """
    global _router
    if _router is None:
        _router = DatabaseRouter(mode, sqlite_path, timescaledb_url)
    return _router


def get_database() -> DatabaseRouter:
    """Lấy database router singleton
    
    Returns:
        DatabaseRouter: Router instance
    """
    global _router
    if _router is None:
        raise DatabaseError("Database not initialized")
    return _router
