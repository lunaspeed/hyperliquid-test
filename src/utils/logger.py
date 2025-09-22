
import logging
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from datetime import datetime
import structlog

class LevelFilter(logging.Filter):
    def __init__(self, levels):
        super().__init__()
        self.levels = levels
    def filter(self, record):
        return record.levelno in self.levels

def setup_logging(bot_name: str, log_level: str = "INFO", filename: str | None = None) -> structlog.stdlib.BoundLogger:
    log_dir = Path("logs") / bot_name / datetime.now().strftime("%Y-%m-%d")
    log_dir.mkdir(parents=True, exist_ok=True)

    info_file = f"{filename}.log" if filename else "info.log"
    error_file = f"{filename}-error.log" if filename else "error.log"

    logger = logging.getLogger()
    logger.handlers.clear()
    logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    # Console
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logger.level)
    console_handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(console_handler)


    def rot(file, level, filt):
        fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
        h = logging.FileHandler(log_dir / file, encoding="utf-8")
        h.setLevel(level)
        h.setFormatter(fmt)
        h.addFilter(filt)
        logger.addHandler(h)
    
    rot(info_file, logging.INFO, LevelFilter([logging.INFO, logging.ERROR, logging.CRITICAL]))
    rot(error_file, logging.ERROR, LevelFilter([logging.ERROR, logging.CRITICAL]))

    structlog.configure(
        processors=[
            # structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    return structlog.get_logger().bind(bot=bot_name)
