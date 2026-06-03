# ════════════════════════════════════════════
# Custom Exceptions - Ngoại lệ tùy chỉnh
# ════════════════════════════════════════════


class BotException(Exception):
    """Base exception cho tất cả bot errors"""
    pass


class ConfigError(BotException):
    """Lỗi cấu hình"""
    pass


class ExchangeError(BotException):
    """Lỗi kết nối hoặc API exchange"""
    pass


class DatabaseError(BotException):
    """Lỗi database"""
    pass


class StrategyError(BotException):
    """Lỗi chiến lược trading"""
    pass


class RiskError(BotException):
    """Lỗi quản lý rủi ro"""
    pass


class AIError(BotException):
    """Lỗi AI/ML model"""
    pass


class LLMError(BotException):
    """Lỗi LLM (Ollama)"""
    pass


class TelegramError(BotException):
    """Lỗi gửi Telegram"""
    pass


class CircuitBreakerOpenError(BotException):
    """Circuit breaker đang mở (dừng API calls)"""
    pass


class InsufficientBalanceError(RiskError):
    """Số dư không đủ"""
    pass


class InvalidOrderError(StrategyError):
    """Lệnh không hợp lệ"""
    pass