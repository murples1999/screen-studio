"""Centralized file logging for Screen Studio (~/.local/state/screen-studio/studio.log)."""
from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
import pathlib

LOG_PATH = pathlib.Path.home() / ".local/state/screen-studio/studio.log"


def get_logger(name: str = "screen_studio") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(LOG_PATH, maxBytes=1_000_000, backupCount=2, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger
