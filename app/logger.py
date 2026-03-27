import logging
import sys

def get_logger(name: str) -> logging.Logger:
    """Configures and returns a dedicated logger for the module."""
    logger = logging.getLogger(name)
    
    # Only configure if no handlers are set to avoid duplicate logs
    if not logger.handlers:
        logger.setLevel(logging.DEBUG)
        
        # Create console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        
        # Create formatter and add it to the handler
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(formatter)
        
        # Add handler to the logger
        logger.addHandler(console_handler)
        
    return logger
