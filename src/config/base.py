# ════════════════════════════════════════════
# Config Loader - Tải cấu hình từ .env
# ════════════════════════════════════════════

import os
import logging
from pathlib import Path
from dotenv import load_dotenv
from pydantic_settings import BaseSettings
from .schema import (
    BotConfig, ExchangeConfig, TelegramConfig,
    DatabaseConfig, RabbitMQConfig, OllamaConfig,
    TradingConfig, AIConfig, ModeEnum
)

logger = logging.getLogger(__name__)

# ════════════════════════════════════════════
# Tải .env file
# ════════════════════════════════════════════
env_path = Path(__file__).parent.parent.parent / ".env"
if env_path.exists():
    load_dotenv(env_path)
    logger.info(f"✅ Loaded .env từ {env_path}")
else:
    logger.warning(f"⚠️ .env không tìm thấy tại {env_path}")


class Settings(BaseSettings):
    """Cấu hình từ Environment Variables"""
    
    # ════════════════════════════════════════════
    # Basic
    # ════════════════════════════════════════════
    mode: str = os.getenv("MODE", "paper")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    
    # ════════════════════════════════════════════
    # Exchange (MEXC)
    # ════════════════════════════════════════════
    mexc_api_key: str = os.getenv("MEXC_API_KEY", "")
    mexc_api_secret: str = os.getenv("MEXC_API_SECRET", "")
    mexc_testnet: bool = os.getenv("MEXC_TESTNET", "true").lower() == "true"
    
    # ════════════════════════════════════════════
    # Telegram
    # ════════════════════════════════════════════
    telegram_bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    telegram_chat_id: str = os.getenv("TELEGRAM_CHAT_ID", "")
    
    # ════════════════════════════════════════════
    # Database
    # ════════════════════════════════════════════
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./data/bot.db")
    timescaledb_url: str = os.getenv("TIMESCALEDB_URL", "")
    
    # ════════════════════════════════════════════
    # RabbitMQ
    # ════════════════════════════════════════════
    rabbitmq_url: str = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
    
    # ════════════════════════════════════════════
    # Ollama (LLM)
    # ════════════════════════════════════════════
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "phi:3-mini")
    
    # ════════════════════════════════════════════
    # Trading
    # ════════════════════════════════════════════
    initial_capital_btc: float = float(os.getenv("INITIAL_CAPITAL_BTC", 100))
    initial_capital_eth: float = float(os.getenv("INITIAL_CAPITAL_ETH", 100))
    
    paper_to_live_threshold: float = float(os.getenv("PAPER_TO_LIVE_THRESHOLD", 55))
    daily_loss_limit: float = float(os.getenv("DAILY_LOSS_LIMIT", 5))
    
    stop_loss_percent: float = float(os.getenv("STOP_LOSS_PERCENT", 1.5))
    take_profit_percent: float = float(os.getenv("TAKE_PROFIT_PERCENT", 0.8))
    
    # ════════════════════════════════════════════
    # Adaptive Optimizer
    # ════════════════════════════════════════════
    adaptive_optimizer_interval: int = int(os.getenv("ADAPTIVE_OPTIMIZER_INTERVAL", 21600))
    backtest_window: int = int(os.getenv("BACKTEST_WINDOW", 30))
    
    # ════════════════════════════════════════════
    # Monitoring
    # ════════════════════════════════════════════
    prometheus_port: int = int(os.getenv("PROMETHEUS_PORT", 8000))
    health_check_interval: int = int(os.getenv("HEALTH_CHECK_INTERVAL", 30))
    
    class Config:
        case_sensitive = False
        env_file = ".env"


def build_bot_config() -> BotConfig:
    """
    Build BotConfig hoàn chỉnh từ settings
    
    Returns:
        BotConfig: Cấu hình bot đã validate
    """
    settings = Settings()
    
    logger.info(f"🔧 Cấu hình Mode: {settings.mode}")
    
    # Build sub-configs
    exchange_config = ExchangeConfig(
        api_key=settings.mexc_api_key,
        api_secret=settings.mexc_api_secret,
        testnet=settings.mexc_testnet,
    )
    
    telegram_config = TelegramConfig(
        bot_token=settings.telegram_bot_token,
        chat_id=int(settings.telegram_chat_id) if settings.telegram_chat_id else 0,
        enabled=bool(settings.telegram_bot_token),
    )
    
    # Chọn DB mode dựa trên database URL
    db_mode = "timescaledb" if "postgresql" in settings.database_url else "sqlite"
    database_config = DatabaseConfig(
        mode=db_mode,
        sqlite_path=settings.database_url.replace("sqlite:///", "") if "sqlite" in settings.database_url else "./data/bot.db",
        timescaledb_url=settings.timescaledb_url,
    )
    
    rabbitmq_config = RabbitMQConfig(
        url=settings.rabbitmq_url,
        enabled=True,
    )
    
    ollama_config = OllamaConfig(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model,
    )
    
    trading_config = TradingConfig(
        initial_capital_btc=settings.initial_capital_btc,
        initial_capital_eth=settings.initial_capital_eth,
        stop_loss_percent=settings.stop_loss_percent,
        take_profit_percent=settings.take_profit_percent,
        daily_loss_limit=settings.daily_loss_limit,
        paper_to_live_threshold=settings.paper_to_live_threshold,
        adaptive_optimizer_interval=settings.adaptive_optimizer_interval,
        backtest_window=settings.backtest_window,
    )
    
    ai_config = AIConfig()  # Default values
    
    # Build main config
    bot_config = BotConfig(
        mode=ModeEnum(settings.mode),
        log_level=settings.log_level,
        exchange=exchange_config,
        telegram=telegram_config,
        database=database_config,
        rabbitmq=rabbitmq_config,
        ollama=ollama_config,
        trading=trading_config,
        ai=ai_config,
        prometheus_port=settings.prometheus_port,
        health_check_interval=settings.health_check_interval,
    )
    
    logger.info("✅ BotConfig build thành công")
    return bot_config


# ════════════════════════════════════════════
# Singleton global config
# ════════════════════════════════════════════
_config: BotConfig | None = None


def get_config() -> BotConfig:
    """Lấy singleton config"""
    global _config
    if _config is None:
        _config = build_bot_config()
    return _config


def reload_config() -> BotConfig:
    """Reload config (dùng khi .env thay đổi)"""
    global _config
    _config = build_bot_config()
    return _config


if __name__ == "__main__":
    # Test config loading
    config = get_config()
    print(f"✅ Config loaded successfully")
    print(f"   Mode: {config.mode}")
    print(f"   Exchange: {config.exchange.api_key[:10]}...")
    print(f"   Database: {config.database.mode}")