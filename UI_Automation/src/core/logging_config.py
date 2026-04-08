"""
Advanced Logging Configuration for Test Automation Framework.

This module provides comprehensive logging capabilities with structured
logging, request/response tracking, and configurable verbosity levels.
"""

import os
import sys
import json
import logging
import logging.config
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path
import inspect
from functools import wraps

# Create logs directory if it doesn't exist
LOGS_DIR = Path(__file__).parent.parent / "logs"
LOGS_DIR.mkdir(exist_ok=True)


class TestLogger:
    """Enhanced logger with test automation specific features."""
    
    def __init__(self, name: str = None):
        """
        Initialize the test logger.
        
        Args:
            name: Logger name (defaults to calling module name)
        """
        if name is None:
            frame = inspect.currentframe().f_back
            name = frame.f_globals.get('__name__', 'test_automation')
        
        self.logger = logging.getLogger(name)
        self._setup_logger()
    
    def _setup_logger(self):
        """Setup logger with appropriate handlers and formatters."""
        if self.logger.handlers:
            return  # Already configured
            
        # Set level from environment or default to INFO
        level = os.getenv('LOG_LEVEL', 'INFO').upper()
        self.logger.setLevel(getattr(logging, level, logging.INFO))
        
        # Create formatters
        detailed_formatter = logging.Formatter(
            '%(asctime)s | %(name)s | %(levelname)s | %(funcName)s:%(lineno)d | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        simple_formatter = logging.Formatter(
            '%(levelname)s | %(message)s'
        )
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(simple_formatter)
        
        # File handler
        log_file = LOGS_DIR / f"test_automation_{datetime.now().strftime('%Y%m%d')}.log"
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setFormatter(detailed_formatter)
        
        # Add handlers
        self.logger.addHandler(console_handler)
        self.logger.addHandler(file_handler)
        
        # Prevent propagation to root logger
        self.logger.propagate = False
    
    def debug(self, message: str, **kwargs):
        """Log debug message with optional context."""
        self._log_with_context(logging.DEBUG, message, **kwargs)
    
    def info(self, message: str, **kwargs):
        """Log info message with optional context."""
        self._log_with_context(logging.INFO, message, **kwargs)
    
    def warning(self, message: str, **kwargs):
        """Log warning message with optional context."""
        self._log_with_context(logging.WARNING, message, **kwargs)
    
    def error(self, message: str, **kwargs):
        """Log error message with optional context."""
        self._log_with_context(logging.ERROR, message, **kwargs)
    
    def critical(self, message: str, **kwargs):
        """Log critical message with optional context."""
        self._log_with_context(logging.CRITICAL, message, **kwargs)
    
    def _log_with_context(self, level: int, message: str, **kwargs):
        """Log message with additional context information."""
        if kwargs:
            context = " | ".join([f"{k}={v}" for k, v in kwargs.items()])
            message = f"{message} | Context: {context}"
        
        self.logger.log(level, message)
    
    def log_test_start(self, test_name: str, **context):
        """Log test start with context."""
        self.info(f"🚀 TEST STARTED: {test_name}", **context)
    
    def log_test_end(self, test_name: str, status: str, duration: float = None, **context):
        """Log test completion with results."""
        status_emoji = "✅" if status.upper() == "PASSED" else "❌"
        duration_str = f" | Duration: {duration:.2f}s" if duration else ""
        self.info(f"{status_emoji} TEST {status.upper()}: {test_name}{duration_str}", **context)
    
    def log_step(self, step_description: str, **context):
        """Log test step execution."""
        self.info(f"📋 STEP: {step_description}", **context)
    
    def log_action(self, action: str, element: str = None, **context):
        """Log UI action with element details."""
        element_info = f" on [{element}]" if element else ""
        self.info(f"🎯 ACTION: {action}{element_info}", **context)
    
    def log_assertion(self, assertion: str, result: bool, **context):
        """Log assertion with result."""
        result_emoji = "✅" if result else "❌"
        self.info(f"{result_emoji} ASSERTION: {assertion} = {result}", **context)
    
    def log_request(self, method: str, url: str, headers: Dict = None, body: Any = None):
        """Log HTTP request details."""
        self.debug(f"🌐 REQUEST: {method} {url}")
        
        if headers:
            # Mask sensitive headers
            safe_headers = self._mask_sensitive_data(headers)
            self.debug(f"📤 REQUEST HEADERS: {json.dumps(safe_headers, indent=2)}")
        
        if body:
            # Mask sensitive body data
            safe_body = self._mask_sensitive_data(body)
            self.debug(f"📤 REQUEST BODY: {json.dumps(safe_body, indent=2)}")
    
    def log_response(self, status_code: int, headers: Dict = None, body: Any = None, duration: float = None):
        """Log HTTP response details."""
        duration_str = f" | Duration: {duration:.3f}s" if duration else ""
        self.debug(f"🌐 RESPONSE: {status_code}{duration_str}")
        
        if headers:
            safe_headers = self._mask_sensitive_data(headers)
            self.debug(f"📥 RESPONSE HEADERS: {json.dumps(safe_headers, indent=2)}")
        
        if body:
            safe_body = self._mask_sensitive_data(body)
            self.debug(f"📥 RESPONSE BODY: {json.dumps(safe_body, indent=2)}")
    
    def log_exception(self, exception: Exception, context: str = None):
        """Log exception with full traceback."""
        context_str = f" | Context: {context}" if context else ""
        self.error(f"💥 EXCEPTION: {type(exception).__name__}: {str(exception)}{context_str}", 
                  exc_info=True)
    
    def _mask_sensitive_data(self, data: Any) -> Any:
        """Mask sensitive information in logs."""
        if isinstance(data, dict):
            masked = {}
            sensitive_keys = {'password', 'token', 'api_key', 'secret', 'authorization', 'cookie'}
            
            for key, value in data.items():
                if any(sensitive in key.lower() for sensitive in sensitive_keys):
                    masked[key] = "***MASKED***"
                else:
                    masked[key] = self._mask_sensitive_data(value)
            return masked
        
        elif isinstance(data, list):
            return [self._mask_sensitive_data(item) for item in data]
        
        elif isinstance(data, str) and len(data) > 50:
            # Truncate very long strings but preserve structure
            return data[:47] + "..."
        
        return data


class DebugMode:
    """Context manager for enabling detailed debug logging."""
    
    def __init__(self, logger: TestLogger):
        self.logger = logger
        self.original_level = None
    
    def __enter__(self):
        """Enable debug mode."""
        self.original_level = self.logger.logger.level
        self.logger.logger.setLevel(logging.DEBUG)
        self.logger.info("🔍 DEBUG MODE ENABLED")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Restore original logging level."""
        self.logger.logger.setLevel(self.original_level)
        self.logger.info("🔍 DEBUG MODE DISABLED")


def log_method_calls(logger: TestLogger = None):
    """Decorator to log method entry and exit."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            func_logger = logger or TestLogger()
            
            # Log method entry
            args_str = ", ".join([str(arg) for arg in args[1:]])  # Skip self
            kwargs_str = ", ".join([f"{k}={v}" for k, v in kwargs.items()])
            params = ", ".join(filter(None, [args_str, kwargs_str]))
            
            func_logger.debug(f"➡️  ENTER: {func.__name__}({params})")
            
            try:
                result = func(*args, **kwargs)
                func_logger.debug(f"⬅️  EXIT: {func.__name__} -> {type(result).__name__}")
                return result
            except Exception as e:
                func_logger.error(f"💥 ERROR in {func.__name__}: {str(e)}")
                raise
        
        return wrapper
    return decorator


def setup_logging_config():
    """Setup global logging configuration."""
    config = {
        'version': 1,
        'disable_existing_loggers': False,
        'formatters': {
            'detailed': {
                'format': '%(asctime)s | %(name)s | %(levelname)s | %(funcName)s:%(lineno)d | %(message)s',
                'datefmt': '%Y-%m-%d %H:%M:%S'
            },
            'simple': {
                'format': '%(levelname)s | %(message)s'
            }
        },
        'handlers': {
            'console': {
                'class': 'logging.StreamHandler',
                'level': 'INFO',
                'formatter': 'simple',
                'stream': 'ext://sys.stdout'
            },
            'file': {
                'class': 'logging.FileHandler',
                'level': 'DEBUG',
                'formatter': 'detailed',
                'filename': str(LOGS_DIR / f"automation_{datetime.now().strftime('%Y%m%d')}.log"),
                'encoding': 'utf-8'
            }
        },
        'loggers': {
            'selenium': {
                'level': 'WARNING',
                'handlers': ['console', 'file'],
                'propagate': False
            },
            'urllib3': {
                'level': 'WARNING',
                'handlers': ['console', 'file'],
                'propagate': False
            }
        },
        'root': {
            'level': os.getenv('LOG_LEVEL', 'INFO'),
            'handlers': ['console', 'file']
        }
    }
    
    logging.config.dictConfig(config)


# Initialize global logger
setup_logging_config()