import logging
import sys
from app.core.config import settings

def setup_logger() -> logging.Logger:
    """
    Initializes and configures a structured logger for the entire application.
    Adjusts the log level dynamically based on the current environment.
    """
    # Define log format containing timestamp, severity level, logger name, and message
    log_format = "%(asctime)s [%(levelname)s] %(name)s - %(filename)s:%(lineno)d - %(message)s"
    
    # Determine logging level based on the environment variable settings
    log_level = logging.DEBUG if settings.ENV == "development" else logging.INFO
    
    # Configure root logger
    logging.basicConfig(
        level=log_level,
        format=log_format,
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Set levels for noisy libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("googleapiclient").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING if settings.ENV != "development" else logging.INFO)
    
    # Retrieve the main application logger
    logger = logging.getLogger("app")
    logger.info(f"Logging initialized in {settings.ENV} mode (Level: {logging.getLevelName(log_level)})")
    
    return logger

# Export singleton logger instance
logger = setup_logger()
