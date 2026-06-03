# ════════════════════════════════════════════
# Logger - Logging system cho bot
# ════════════════════════════════════════════
# Cấu hình logging toàn cộng, rotation theo ngày

import logging
import logging.handlers
from pathlib import Path
from datetime import datetime
from pythonjsonlogger import jsonlogger
import sys


class BotLogger:
    """Logger singleton cho toàn bộ bot"""
    
    _instance = None
    _loggers = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_logger()
        return cls._instance
    
    def _init_logger(self):
        """Khởi tạo logger hệ thống"""
        # Tạo thư mục logs nếu chưa có
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        
        # Tạo root logger
        self.root_logger = logging.getLogger("crypto_bot")
        self.root_logger.setLevel(logging.DEBUG)
        
        # Xóa handlers cũ nếu có
        self.root_logger.handlers.clear()
        
        # ════════════════════════════════════════════
        # Console handler - INFO level
        # ════════════════════════════════════════════
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            '%(asctime)s [%(levelname)s] %(name)s: %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        self.root_logger.addHandler(console_handler)
        
        # ════════════════════════════════════════════
        # File handler - DEBUG level (mỗi ngày 1 file)
        # ════════════════════════════════════════════
        today = datetime.now().strftime("%Y%m%d")
        debug_file = log_dir / f"bot_{today}_debug.log"
        
        debug_handler = logging.handlers.RotatingFileHandler(
            debug_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=10
        )
        debug_handler.setLevel(logging.DEBUG)
        debug_formatter = logging.Formatter(
            '%(asctime)s [%(levelname)s] %(name)s:%(lineno)d - %(message)s'
        )
        debug_handler.setFormatter(debug_formatter)
        self.root_logger.addHandler(debug_handler)
        
        # ════════════════════════════════════════════
        # Error file handler
        # ════════════════════════════════════════════
        error_file = log_dir / f"bot_{today}_error.log"
        
        error_handler = logging.handlers.RotatingFileHandler(
            error_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5
        )
        error_handler.setLevel(logging.ERROR)
        error_formatter = logging.Formatter(
            '%(asctime)s [%(levelname)s] %(name)s:%(lineno)d - %(message)s\n%(exc_info)s'
        )
        error_handler.setFormatter(error_formatter)
        self.root_logger.addHandler(error_handler)
        
        self.root_logger.info("✅ Logger initialized")
    
    def get_logger(self, name: str) -> logging.Logger:
        """Lấy logger cho module cụ thể"""
        if name not in self._loggers:
            self._loggers[name] = logging.getLogger(f"crypto_bot.{name}")
        return self._loggers[name]


# ════════════════════════════════════════════
# Singleton logger
# ════════════════════════════════════════════
_bot_logger = BotLogger()


def get_logger(name: str) -> logging.Logger:
    """Lấy logger cho module
    
    Args:
        name: Tên module (ví dụ: "mexc", "ai.rl", "strategy")
    
    Returns:
        logging.Logger: Logger instance
    """
    return _bot_logger.get_logger(name)


if __name__ == "__main__":
    # Test logger
    logger = get_logger("test")
    logger.info("This is an info message")
    logger.warning("This is a warning")
    logger.error("This is an error")
    print("✅ Logger test completed")