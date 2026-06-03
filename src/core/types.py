# ════════════════════════════════════════════
# Type Definitions - Các kiểu dữ liệu tùy chỉnh
# ════════════════════════════════════════════

from typing import TypedDict, Literal
from dataclasses import dataclass
from datetime import datetime


@dataclass
class OHLCV:
    """Dữ liệu nến (Open, High, Low, Close, Volume)"""
    timestamp: int
    open_price: float
    high_price: float
    low_price: float
    close_price: float
    volume: float
    
    def __repr__(self):
        return (
            f"OHLCV(t={datetime.fromtimestamp(self.timestamp/1000).strftime('%Y-%m-%d %H:%M')}, "
            f"o={self.open_price:.2f}, h={self.high_price:.2f}, "
            f"l={self.low_price:.2f}, c={self.close_price:.2f}, v={self.volume:.2f})"
        )


@dataclass
class IndicatorValues:
    """Giá trị các chỉ báo kỹ thuật"""
    rsi: float | None = None
    macd: float | None = None
    macd_signal: float | None = None
    macd_histogram: float | None = None
    ema_12: float | None = None
    ema_26: float | None = None
    bb_upper: float | None = None
    bb_middle: float | None = None
    bb_lower: float | None = None
    bb_width: float | None = None
    bb_position: float | None = None  # 0-1
    atr: float | None = None
    adx: float | None = None
    obv: float | None = None
    volume_sma: float | None = None
    
    def __repr__(self):
        return f"IndicatorValues(rsi={self.rsi:.2f}, macd={self.macd:.6f}, atr={self.atr:.2f})"


class MarketRegime(TypedDict, total=False):
    """Chế độ thị trường"""
    regime: Literal["trending_up", "trending_down", "sideways", "volatile"]
    strength: float  # 0-1
    direction: Literal["up", "down", "neutral"]


class OrderSpec:
    """Đặc tả lệnh giao dịch"""
    def __init__(
        self,
        symbol: str,
        side: Literal["buy", "sell"],
        order_type: Literal["market", "limit"],
        quantity: float,
        price: float | None = None,
        stop_loss: float | None = None,
        take_profit: float | None = None,
    ):
        self.symbol = symbol
        self.side = side
        self.order_type = order_type
        self.quantity = quantity
        self.price = price
        self.stop_loss = stop_loss
        self.take_profit = take_profit


class PortfolioState(TypedDict, total=False):
    """Trạng thái portfolio"""
    balance_usdt: float
    positions: dict  # {symbol: quantity}
    open_orders: list
    total_pnl: float
    today_pnl: float