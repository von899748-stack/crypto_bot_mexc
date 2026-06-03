# ════════════════════════════════════════════
# Pydantic Schemas - Cấu hình Bot
# ════════════════════════════════════════════
# Định nghĩa các schema validate cấu hình

from pydantic import BaseModel, Field
from typing import Literal
from enum import Enum


class TradingPairEnum(str, Enum):
    """Cặp giao dịch hỗ trợ"""
    BTC_USDT = "BTC/USDT"
    ETH_USDT = "ETH/USDT"


class ModeEnum(str, Enum):
    """Chế độ chạy"""
    PAPER = "paper"
    LIVE = "live"
    BACKTEST = "backtest"


class TimeframeEnum(str, Enum):
    """Khung thời gian"""
    ONE_MIN = "1m"
    FIVE_MIN = "5m"
    FIFTEEN_MIN = "15m"


class RegimeEnum(str, Enum):
    """Chế độ thị trường"""
    TRENDING_UP = "trending_up"
    TRENDING_DOWN = "trending_down"
    SIDEWAYS = "sideways"
    VOLATILE = "volatile"


class SignalEnum(str, Enum):
    """Tín hiệu giao dịch"""
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"


class ExchangeConfig(BaseModel):
    """Cấu hình Exchange (MEXC)"""
    api_key: str = Field(..., description="API key MEXC")
    api_secret: str = Field(..., description="API secret MEXC")
    testnet: bool = Field(default=True, description="Sử dụng testnet")
    base_url: str = Field(default="https://api.mexc.com", description="Base URL")
    timeout: int = Field(default=30, description="Timeout API (giây)")


class TelegramConfig(BaseModel):
    """Cấu hình Telegram"""
    bot_token: str = Field(..., description="Token Telegram Bot")
    chat_id: int = Field(..., description="Chat ID nhận thông báo")
    enabled: bool = Field(default=True, description="Bật/tắt thông báo")


class DatabaseConfig(BaseModel):
    """Cấu hình Database"""
    mode: Literal["sqlite", "timescaledb"] = Field(default="sqlite")
    sqlite_path: str = Field(default="./data/bot.db")
    timescaledb_url: str = Field(default="postgresql://user:password@localhost:5432/crypto_bot")
    echo_sql: bool = Field(default=False, description="Log SQL queries")


class RabbitMQConfig(BaseModel):
    """Cấu hình RabbitMQ"""
    url: str = Field(default="amqp://guest:guest@localhost:5672/")
    enabled: bool = Field(default=False, description="Bật/tắt RabbitMQ")


class OllamaConfig(BaseModel):
    """Cấu hình Ollama LLM"""
    base_url: str = Field(default="http://localhost:11434")
    model: str = Field(default="phi:3-mini", description="Model sử dụng")
    enabled: bool = Field(default=True)
    timeout: int = Field(default=60, description="Timeout Ollama (giây)")


class TradingConfig(BaseModel):
    """Cấu hình Trading"""
    initial_capital_btc: float = Field(default=100, description="Vốn BTC (USD)")
    initial_capital_eth: float = Field(default=100, description="Vốn ETH (USD)")
    
    stop_loss_percent: float = Field(default=1.5, description="Stop Loss (%)")
    take_profit_percent: float = Field(default=0.8, description="Take Profit (%)")
    
    daily_loss_limit: float = Field(default=5.0, description="Giới hạn thua/ngày (%)")
    paper_to_live_threshold: float = Field(default=55.0, description="Win rate để promote (%)")
    
    # Adaptive parameters
    adaptive_optimizer_interval: int = Field(default=21600, description="Interval optimize (giây = 6h)")
    backtest_window: int = Field(default=30, description="Window backtest (ngày)")


class AIConfig(BaseModel):
    """Cấu hình AI Models"""
    # Q-Learning
    rl_enabled: bool = Field(default=True, description="Bật Q-Learning")
    rl_learning_rate: float = Field(default=0.1, description="Learning rate RL")
    rl_discount_factor: float = Field(default=0.95, description="Discount factor")
    rl_epsilon: float = Field(default=0.1, description="Epsilon exploration")
    
    # ML Models
    ml_enabled: bool = Field(default=True)
    xgboost_enabled: bool = Field(default=True)
    lightgbm_enabled: bool = Field(default=True)
    
    # LLM
    llm_enabled: bool = Field(default=True, description="Bật Ollama LLM")
    
    # Thresholds
    signal_score_threshold: float = Field(default=0.75, description="Điểm tín hiệu tối thiểu")


class BotConfig(BaseModel):
    """Cấu hình chính Bot"""
    mode: ModeEnum = Field(default=ModeEnum.PAPER)
    log_level: str = Field(default="INFO")
    
    # Sub-configs
    exchange: ExchangeConfig
    telegram: TelegramConfig
    database: DatabaseConfig
    rabbitmq: RabbitMQConfig
    ollama: OllamaConfig
    trading: TradingConfig
    ai: AIConfig
    
    # Monitoring
    prometheus_port: int = Field(default=8000)
    health_check_interval: int = Field(default=30, description="Health check interval (giây)")
    
    class Config:
        # Cho phép case-insensitive
        case_sensitive = False


class TradeSignal(BaseModel):
    """Tín hiệu giao dịch"""
    pair: TradingPairEnum
    signal: SignalEnum
    price: float = Field(..., description="Giá hiện tại")
    score: float = Field(..., description="Điểm tin cậy (0-1)")
    timestamp: int = Field(..., description="Unix timestamp")
    reason: str = Field(default="", description="Lý do vào lệnh")


class Trade(BaseModel):
    """Ghi chép một lệnh"""
    trade_id: str
    pair: TradingPairEnum
    side: SignalEnum  # buy, sell, hold
    entry_price: float
    exit_price: float | None = None
    quantity: float
    entry_time: int
    exit_time: int | None = None
    pnl: float | None = None
    pnl_percent: float | None = None
    status: str  # pending, open, closed
    reason: str = ""


class AccountState(BaseModel):
    """Trạng thái tài khoản"""
    balance_btc: float
    balance_eth: float
    balance_usdt: float
    total_pnl: float
    total_pnl_percent: float
    win_count: int
    loss_count: int
    win_rate: float
    daily_pnl: float
    timestamp: int