# ════════════════════════════════════════════
# Crypto Trading Bot - MEXC
# ════════════════════════════════════════════
# Package init

__version__ = "1.0.0"
__author__ = "Trading Bot"
__license__ = "MIT"

# ════════════════════════════════════════════
# Imports gốc
# ════════════════════════════════════════════
import asyncio
import logging

# Cấu hình logging cơ bản
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# ════════════════════════════════════════════
# Exports công khai
# ════════════════════════════════════════════
__all__ = [
    'logger',
    'asyncio',
]