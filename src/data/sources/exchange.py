# ════════════════════════════════════════════
# Base Exchange Class - Lớp cơ sở cho tất cả exchanges
# ════════════════════════════════════════════
# Định nghĩa interface cho exchange connections

from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
from datetime import datetime
from src.core.types import OHLCV
from src.core.logger import get_logger

logger = get_logger("exchange")


class BaseExchange(ABC):
    """Base class cho tất cả exchange integrations"""
    
    def __init__(self, api_key: str, api_secret: str, testnet: bool = True):
        """Khởi tạo exchange
        
        Args:
            api_key: API key
            api_secret: API secret
            testnet: Sử dụng testnet?
        """
        self.api_key = api_key
        self.api_secret = api_secret
        self.testnet = testnet
        self.name = self.__class__.__name__
        logger.info(f"🔌 Initialized {self.name} (testnet={testnet})")
    
    # ════════════════════════════════════════════
    # Market Data Methods
    # ════════════════════════════════════════════
    
    @abstractmethod
    async def get_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        limit: int = 100,
        since: Optional[int] = None,
    ) -> List[OHLCV]:
        """Lấy dữ liệu OHLCV
        
        Args:
            symbol: Cặp giao dịch (ví dụ: BTC/USDT)
            timeframe: Khung thời gian (1m, 5m, 15m, ...)
            limit: Số nến lấy
            since: Timestamp bắt đầu (ms)
        
        Returns:
            List[OHLCV]: Danh sách nến
        """
        pass
    
    @abstractmethod
    async def get_ticker(self, symbol: str) -> Dict[str, Any]:
        """Lấy ticker (giá hiện tại)
        
        Args:
            symbol: Cặp giao dịch
        
        Returns:
            Dict: Ticker data
        """
        pass
    
    @abstractmethod
    async def get_balance(self) -> Dict[str, float]:
        """Lấy số dư tài khoản
        
        Returns:
            Dict: {currency: amount}
        """
        pass
    
    # ════════════════════════════════════════════
    # Trading Methods
    # ════════════════════════════════════════════
    
    @abstractmethod
    async def create_order(
        self,
        symbol: str,
        order_type: str,
        side: str,
        quantity: float,
        price: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Tạo lệnh
        
        Args:
            symbol: Cặp giao dịch
            order_type: market / limit
            side: buy / sell
            quantity: Số lượng
            price: Giá (nếu limit)
        
        Returns:
            Dict: Order info
        """
        pass
    
    @abstractmethod
    async def cancel_order(self, symbol: str, order_id: str) -> Dict[str, Any]:
        """Hủy lệnh
        
        Args:
            symbol: Cặp giao dịch
            order_id: ID lệnh
        
        Returns:
            Dict: Order info
        """
        pass
    
    @abstractmethod
    async def get_order(self, symbol: str, order_id: str) -> Dict[str, Any]:
        """Lấy thông tin lệnh
        
        Args:
            symbol: Cặp giao dịch
            order_id: ID lệnh
        
        Returns:
            Dict: Order info
        """
        pass
    
    @abstractmethod
    async def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """Lấy danh sách lệnh đang mở
        
        Args:
            symbol: Cặp giao dịch (None = tất cả)
        
        Returns:
            List[Dict]: Danh sách lệnh
        """
        pass
    
    @abstractmethod
    async def get_closed_orders(
        self,
        symbol: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """Lấy danh sách lệnh đã đóng
        
        Args:
            symbol: Cặp giao dịch (None = tất cả)
            limit: Số lệnh lấy
        
        Returns:
            List[Dict]: Danh sách lệnh
        """
        pass
    
    # ════════════════════════════════════════════
    # WebSocket Methods
    # ════════════════════════════════════════════
    
    @abstractmethod
    async def subscribe_ticker(
        self,
        symbol: str,
        callback,
    ) -> None:
        """Subscribe ticker realtime
        
        Args:
            symbol: Cặp giao dịch
            callback: Function gọi khi có data mới
        """
        pass
    
    @abstractmethod
    async def subscribe_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        callback,
    ) -> None:
        """Subscribe OHLCV realtime
        
        Args:
            symbol: Cặp giao dịch
            timeframe: Khung thời gian
            callback: Function gọi khi có nến mới
        """
        pass
    
    @abstractmethod
    async def disconnect(self) -> None:
        """Ngắt kết nối WebSocket"""
        pass
    
    # ════════════════════════════════════════════
    # Health Check
    # ════════════════════════════════════════════
    
    @abstractmethod
    async def ping(self) -> bool:
        """Kiểm tra kết nối
        
        Returns:
            bool: True nếu kết nối tốt
        """
        pass
