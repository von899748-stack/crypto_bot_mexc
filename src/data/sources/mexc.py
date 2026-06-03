# ════════════════════════════════════════════
# MEXC Exchange - Kết nối MEXC API + WebSocket
# ════════════════════════════════════════════
# Sử dụng ccxt library để kết nối MEXC

import asyncio
import ccxt.async_support as ccxt
from typing import Optional, List, Dict, Any
from datetime import datetime
import time

from src.data.sources.exchange import BaseExchange
from src.core.types import OHLCV
from src.core.logger import get_logger
from src.core.exceptions import ExchangeError

logger = get_logger("mexc")


class MEXCExchange(BaseExchange):
    """MEXC Exchange implementation"""
    
    def __init__(self, api_key: str, api_secret: str, testnet: bool = True):
        """Khởi tạo MEXC exchange
        
        Args:
            api_key: MEXC API key
            api_secret: MEXC API secret
            testnet: Sử dụng testnet
        """
        super().__init__(api_key, api_secret, testnet)
        
        # Tạo CCXT instance
        self.exchange = ccxt.mexc({
            'apiKey': api_key,
            'secret': api_secret,
            'sandbox': testnet,
            'enableRateLimit': True,
            'options': {
                'defaultType': 'spot',
            }
        })
        
        # WebSocket subscriptions
        self.ws_subscriptions: Dict[str, Any] = {}
        self.ws_running = False
        
        logger.info(f"✅ MEXC {('testnet' if testnet else 'live')} initialized")
    
    # ════════════════════════════════════════════
    # Market Data Methods
    # ════════════════════════════════════════════
    
    async def get_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        limit: int = 100,
        since: Optional[int] = None,
    ) -> List[OHLCV]:
        """Lấy dữ liệu OHLCV từ MEXC
        
        Args:
            symbol: Cặp giao dịch (ví dụ: BTC/USDT)
            timeframe: Khung thời gian (1m, 5m, 15m, ...)
            limit: Số nến lấy (max 1000)
            since: Timestamp bắt đầu (ms)
        
        Returns:
            List[OHLCV]: Danh sách nến
        """
        try:
            # Lấy dữ liệu từ CCXT
            ohlcv_data = await self.exchange.fetch_ohlcv(
                symbol,
                timeframe,
                since=since,
                limit=limit
            )
            
            # Convert thành OHLCV objects
            result = []
            for candle in ohlcv_data:
                timestamp, o, h, l, c, v = candle
                result.append(OHLCV(
                    timestamp=int(timestamp),
                    open_price=float(o),
                    high_price=float(h),
                    low_price=float(l),
                    close_price=float(c),
                    volume=float(v)
                ))
            
            logger.debug(f"📊 Fetched {len(result)} candles for {symbol} {timeframe}")
            return result
            
        except ccxt.NetworkError as e:
            logger.error(f"❌ Network error fetching {symbol}: {e}")
            raise ExchangeError(f"Network error: {e}")
        except ccxt.ExchangeError as e:
            logger.error(f"❌ Exchange error fetching {symbol}: {e}")
            raise ExchangeError(f"Exchange error: {e}")
        except Exception as e:
            logger.error(f"❌ Unexpected error fetching OHLCV: {e}")
            raise ExchangeError(f"Unexpected error: {e}")
    
    async def get_ticker(self, symbol: str) -> Dict[str, Any]:
        """Lấy ticker (giá hiện tại)
        
        Args:
            symbol: Cặp giao dịch
        
        Returns:
            Dict: Ticker data
        """
        try:
            ticker = await self.exchange.fetch_ticker(symbol)
            logger.debug(f"📈 {symbol}: ${ticker['last']:.2f}")
            return ticker
        except Exception as e:
            logger.error(f"❌ Error fetching ticker {symbol}: {e}")
            raise ExchangeError(f"Error fetching ticker: {e}")
    
    async def get_balance(self) -> Dict[str, float]:
        """Lấy số dư tài khoản
        
        Returns:
            Dict: {currency: available_amount}
        """
        try:
            balance = await self.exchange.fetch_balance()
            
            # Trích xuất available balances
            result = {}
            for currency in balance['free']:
                if balance['free'][currency] > 0:
                    result[currency] = balance['free'][currency]
            
            logger.debug(f"💰 Balance: {result}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error fetching balance: {e}")
            raise ExchangeError(f"Error fetching balance: {e}")
    
    # ════════════════════════════════════════════
    # Trading Methods
    # ════════════════════════════════════════════
    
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
        try:
            order = await self.exchange.create_order(
                symbol,
                order_type,
                side,
                quantity,
                price
            )
            
            logger.info(f"📌 Order created: {side.upper()} {quantity} {symbol} @ {price or 'market'}")
            return order
            
        except Exception as e:
            logger.error(f"❌ Error creating order: {e}")
            raise ExchangeError(f"Error creating order: {e}")
    
    async def cancel_order(self, symbol: str, order_id: str) -> Dict[str, Any]:
        """Hủy lệnh
        
        Args:
            symbol: Cặp giao dịch
            order_id: ID lệnh
        
        Returns:
            Dict: Order info
        """
        try:
            order = await self.exchange.cancel_order(order_id, symbol)
            logger.info(f"❌ Order cancelled: {order_id}")
            return order
        except Exception as e:
            logger.error(f"❌ Error cancelling order: {e}")
            raise ExchangeError(f"Error cancelling order: {e}")
    
    async def get_order(self, symbol: str, order_id: str) -> Dict[str, Any]:
        """Lấy thông tin lệnh
        
        Args:
            symbol: Cặp giao dịch
            order_id: ID lệnh
        
        Returns:
            Dict: Order info
        """
        try:
            order = await self.exchange.fetch_order(order_id, symbol)
            return order
        except Exception as e:
            logger.error(f"❌ Error fetching order: {e}")
            raise ExchangeError(f"Error fetching order: {e}")
    
    async def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """Lấy danh sách lệnh đang mở
        
        Args:
            symbol: Cặp giao dịch (None = tất cả)
        
        Returns:
            List[Dict]: Danh sách lệnh
        """
        try:
            orders = await self.exchange.fetch_open_orders(symbol)
            logger.debug(f"📋 Open orders: {len(orders)}")
            return orders
        except Exception as e:
            logger.error(f"❌ Error fetching open orders: {e}")
            raise ExchangeError(f"Error fetching open orders: {e}")
    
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
        try:
            orders = await self.exchange.fetch_closed_orders(symbol, limit=limit)
            logger.debug(f"✅ Closed orders: {len(orders)}")
            return orders
        except Exception as e:
            logger.error(f"❌ Error fetching closed orders: {e}")
            raise ExchangeError(f"Error fetching closed orders: {e}")
    
    # ════════════════════════════════════════════
    # WebSocket Methods (stub)
    # ════════════════════════════════════════════
    
    async def subscribe_ticker(self, symbol: str, callback) -> None:
        """Subscribe ticker realtime
        
        Note: CCXT async không hỗ trợ WS trực tiếp
        Có thể dùng websockets library riêng hoặc polling
        """
        logger.warning("⚠️ WebSocket ticker subscription not fully implemented")
        # TODO: Implement WebSocket subscription
    
    async def subscribe_ohlcv(self, symbol: str, timeframe: str, callback) -> None:
        """Subscribe OHLCV realtime
        
        Note: CCXT async không hỗ trợ WS trực tiếp
        """
        logger.warning("⚠️ WebSocket OHLCV subscription not fully implemented")
        # TODO: Implement WebSocket subscription
    
    async def disconnect(self) -> None:
        """Ngắt kết nối"""
        try:
            await self.exchange.close()
            logger.info("🔌 MEXC connection closed")
        except Exception as e:
            logger.error(f"❌ Error closing connection: {e}")
    
    # ════════════════════════════════════════════
    # Health Check
    # ════════════════════════════════════════════
    
    async def ping(self) -> bool:
        """Kiểm tra kết nối
        
        Returns:
            bool: True nếu kết nối tốt
        """
        try:
            await self.exchange.check_required_credentials()
            logger.debug("✅ MEXC API connection OK")
            return True
        except Exception as e:
            logger.error(f"❌ MEXC connection failed: {e}")
            return False


# ════════════════════════════════════════════
# Factory function
# ════════════════════════════════════════════

async def create_mexc_exchange(
    api_key: str,
    api_secret: str,
    testnet: bool = True,
) -> MEXCExchange:
    """Tạo MEXC exchange instance
    
    Args:
        api_key: MEXC API key
        api_secret: MEXC API secret
        testnet: Sử dụng testnet
    
    Returns:
        MEXCExchange: Exchange instance
    """
    exchange = MEXCExchange(api_key, api_secret, testnet)
    
    # Test connection
    if await exchange.ping():
        logger.info("✅ MEXC exchange ready")
        return exchange
    else:
        raise ExchangeError("Failed to connect to MEXC")
