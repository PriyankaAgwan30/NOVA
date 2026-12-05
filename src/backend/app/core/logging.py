import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from app.core.config import settings

LOG_DIR = settings.rag_data_dir / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)

formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")

application_handler = RotatingFileHandler(LOG_DIR / "application.log", maxBytes=5_000_000, backupCount=5)
application_handler.setFormatter(formatter)
application_handler.setLevel(getattr(logging, settings.log_level.upper(), logging.INFO))

error_handler = RotatingFileHandler(LOG_DIR / "error.log", maxBytes=5_000_000, backupCount=5)
error_handler.setFormatter(formatter)
error_handler.setLevel(logging.ERROR)

logger = logging.getLogger("nova")
logger.setLevel(getattr(logging, settings.log_level.upper(), logging.INFO))
logger.addHandler(application_handler)
logger.addHandler(error_handler)
logger.propagate = False
