"""
Robust Error Handling and Retry Logic for Test Automation.

This module provides comprehensive exception handling, retry mechanisms,
and recovery strategies for flaky test scenarios.
"""

import time
import random
import inspect
from functools import wraps
from typing import Callable, Type, Union, List, Tuple, Any, Optional
from selenium.common.exceptions import (
    WebDriverException, TimeoutException, NoSuchElementException,
    StaleElementReferenceException, ElementNotInteractableException
)
import requests.exceptions as RequestExceptions
from .logging_config import TestLogger


class TestAutomationError(Exception):
    """Base exception for test automation framework."""
    
    def __init__(self, message: str, original_exception: Exception = None, context: dict = None):
        super().__init__(message)
        self.original_exception = original_exception
        self.context = context or {}
        self.timestamp = time.time()


class ElementNotFoundError(TestAutomationError):
    """Raised when an element cannot be found after retries."""
    pass


class ActionFailedError(TestAutomationError):
    """Raised when a UI action fails after retries."""
    pass


class APIRequestError(TestAutomationError):
    """Raised when an API request fails after retries."""
    pass


class RetryConfig:
    """Configuration for retry behavior."""
    
    def __init__(self,
                 max_attempts: int = 3,
                 initial_delay: float = 1.0,
                 max_delay: float = 30.0,
                 exponential_base: float = 2.0,
                 jitter: bool = True):
        """
        Initialize retry configuration.
        
        Args:
            max_attempts: Maximum number of retry attempts
            initial_delay: Initial delay between retries (seconds)
            max_delay: Maximum delay between retries (seconds)
            exponential_base: Base for exponential backoff
            jitter: Whether to add random jitter to delays
        """
        self.max_attempts = max_attempts
        self.initial_delay = initial_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.jitter = jitter


class RetryStrategy:
    """Implements various retry strategies."""
    
    @staticmethod
    def exponential_backoff(attempt: int, config: RetryConfig) -> float:
        """Calculate delay using exponential backoff."""
        delay = config.initial_delay * (config.exponential_base ** (attempt - 1))
        delay = min(delay, config.max_delay)
        
        if config.jitter:
            # Add ±25% jitter
            jitter_range = delay * 0.25
            delay += random.uniform(-jitter_range, jitter_range)
        
        return max(0, delay)
    
    @staticmethod
    def linear_backoff(attempt: int, config: RetryConfig) -> float:
        """Calculate delay using linear backoff."""
        delay = config.initial_delay * attempt
        delay = min(delay, config.max_delay)
        
        if config.jitter:
            jitter_range = config.initial_delay * 0.25
            delay += random.uniform(-jitter_range, jitter_range)
        
        return max(0, delay)
    
    @staticmethod
    def fixed_delay(attempt: int, config: RetryConfig) -> float:
        """Calculate delay using fixed intervals."""
        delay = config.initial_delay
        
        if config.jitter:
            jitter_range = delay * 0.25
            delay += random.uniform(-jitter_range, jitter_range)
        
        return max(0, delay)


def retry_on_exception(exceptions: Union[Type[Exception], Tuple[Type[Exception], ...]] = None,
                      config: RetryConfig = None,
                      strategy: str = "exponential",
                      logger: TestLogger = None):
    """
    Decorator for retrying function execution on specific exceptions.
    
    Args:
        exceptions: Exception types to retry on
        config: Retry configuration
        strategy: Retry strategy ("exponential", "linear", "fixed")
        logger: Logger instance for retry logging
    
    Usage:
        @retry_on_exception(
            exceptions=(TimeoutException, ElementNotInteractableException),
            config=RetryConfig(max_attempts=3, initial_delay=2.0)
        )
        def click_element(driver, locator):
            element = driver.find_element(*locator)
            element.click()
    """
    if exceptions is None:
        exceptions = (WebDriverException, RequestExceptions.RequestException)
    
    if config is None:
        config = RetryConfig()
    
    if logger is None:
        logger = TestLogger()
    
    # Get strategy function
    strategy_functions = {
        "exponential": RetryStrategy.exponential_backoff,
        "linear": RetryStrategy.linear_backoff,
        "fixed": RetryStrategy.fixed_delay
    }
    
    strategy_func = strategy_functions.get(strategy, RetryStrategy.exponential_backoff)
    
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(1, config.max_attempts + 1):
                try:
                    logger.debug(f"🔄 Attempting {func.__name__} (attempt {attempt}/{config.max_attempts})")
                    result = func(*args, **kwargs)
                    
                    if attempt > 1:
                        logger.info(f"✅ {func.__name__} succeeded on attempt {attempt}")
                    
                    return result
                    
                except exceptions as e:
                    last_exception = e
                    logger.warning(f"⚠️  {func.__name__} failed on attempt {attempt}: {str(e)}")
                    
                    if attempt < config.max_attempts:
                        delay = strategy_func(attempt, config)
                        logger.debug(f"⏳ Retrying in {delay:.2f} seconds...")
                        time.sleep(delay)
                    else:
                        logger.error(f"❌ {func.__name__} failed after {config.max_attempts} attempts")
                        raise TestAutomationError(
                            f"Function {func.__name__} failed after {config.max_attempts} attempts",
                            original_exception=last_exception,
                            context={
                                'function': func.__name__,
                                'attempts': config.max_attempts,
                                'args': str(args),
                                'kwargs': str(kwargs)
                            }
                        )
                
                except Exception as e:
                    # Don't retry on unexpected exceptions
                    logger.error(f"💥 Unexpected error in {func.__name__}: {str(e)}")
                    raise
            
            return None  # Should never reach here
        
        return wrapper
    return decorator


class ErrorHandler:
    """Centralized error handling for test automation."""
    
    def __init__(self, logger: TestLogger = None):
        self.logger = logger or TestLogger()
        self.error_counts = {}
    
    def handle_selenium_error(self, error: WebDriverException, context: str = None) -> bool:
        """
        Handle Selenium WebDriver errors with appropriate recovery strategies.
        
        Args:
            error: The Selenium exception
            context: Additional context about when the error occurred
            
        Returns:
            bool: True if error was handled and recovery attempted, False otherwise
        """
        error_type = type(error).__name__
        self.error_counts[error_type] = self.error_counts.get(error_type, 0) + 1
        
        self.logger.log_exception(error, context)
        
        recovery_strategies = {
            'TimeoutException': self._handle_timeout_error,
            'NoSuchElementException': self._handle_element_not_found,
            'StaleElementReferenceException': self._handle_stale_element,
            'ElementNotInteractableException': self._handle_element_not_interactable,
            'WebDriverException': self._handle_general_webdriver_error
        }
        
        handler = recovery_strategies.get(error_type, self._handle_unknown_error)
        return handler(error, context)
    
    def _handle_timeout_error(self, error: TimeoutException, context: str) -> bool:
        """Handle timeout exceptions."""
        self.logger.warning(f"🕐 Timeout occurred: {context}")
        # Could implement page refresh, wait longer, etc.
        return True
    
    def _handle_element_not_found(self, error: NoSuchElementException, context: str) -> bool:
        """Handle element not found exceptions."""
        self.logger.warning(f"🔍 Element not found: {context}")
        # Could implement alternative locator strategies
        return True
    
    def _handle_stale_element(self, error: StaleElementReferenceException, context: str) -> bool:
        """Handle stale element reference exceptions."""
        self.logger.warning(f"📡 Stale element reference: {context}")
        # Element needs to be re-found
        return True
    
    def _handle_element_not_interactable(self, error: ElementNotInteractableException, context: str) -> bool:
        """Handle element not interactable exceptions."""
        self.logger.warning(f"🚫 Element not interactable: {context}")
        # Could implement scroll to element, wait for element to be clickable, etc.
        return True
    
    def _handle_general_webdriver_error(self, error: WebDriverException, context: str) -> bool:
        """Handle general WebDriver exceptions."""
        self.logger.warning(f"🌐 WebDriver error: {context}")
        return False
    
    def _handle_unknown_error(self, error: Exception, context: str) -> bool:
        """Handle unknown exceptions."""
        self.logger.error(f"❓ Unknown error: {context}")
        return False
    
    def get_error_summary(self) -> dict:
        """Get summary of handled errors."""
        return self.error_counts.copy()


# Predefined retry configurations for common scenarios
class RetryConfigs:
    """Predefined retry configurations for common test scenarios."""
    
    # Quick retries for transient issues
    QUICK = RetryConfig(max_attempts=3, initial_delay=0.5, max_delay=5.0)
    
    # Standard retries for most UI operations
    STANDARD = RetryConfig(max_attempts=3, initial_delay=1.0, max_delay=10.0)
    
    # Extended retries for slow operations
    EXTENDED = RetryConfig(max_attempts=5, initial_delay=2.0, max_delay=30.0)
    
    # Aggressive retries for very flaky operations
    AGGRESSIVE = RetryConfig(max_attempts=10, initial_delay=1.0, max_delay=60.0)


# Convenience decorators for common retry scenarios
def retry_on_selenium_error(config: RetryConfig = RetryConfigs.STANDARD):
    """Retry on common Selenium exceptions."""
    return retry_on_exception(
        exceptions=(
            TimeoutException,
            NoSuchElementException,
            StaleElementReferenceException,
            ElementNotInteractableException
        ),
        config=config
    )


def retry_on_request_error(config: RetryConfig = RetryConfigs.STANDARD):
    """Retry on HTTP request exceptions."""
    return retry_on_exception(
        exceptions=(
            RequestExceptions.RequestException,
            RequestExceptions.ConnectionError,
            RequestExceptions.Timeout,
            RequestExceptions.HTTPError
        ),
        config=config
    )


def retry_flaky_test(config: RetryConfig = RetryConfigs.QUICK):
    """Retry flaky test operations."""
    return retry_on_exception(
        exceptions=(AssertionError, TestAutomationError),
        config=config
    )


# Context manager for error handling
class ErrorContext:
    """Context manager for handling errors within a specific context."""
    
    def __init__(self, context_name: str, logger: TestLogger = None):
        self.context_name = context_name
        self.logger = logger or TestLogger()
        self.error_handler = ErrorHandler(logger)
    
    def __enter__(self):
        self.logger.debug(f"🔄 Entering error context: {self.context_name}")
        return self.error_handler
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.logger.error(f"💥 Error in context '{self.context_name}': {exc_val}")
            
            if issubclass(exc_type, WebDriverException):
                handled = self.error_handler.handle_selenium_error(exc_val, self.context_name)
                if handled:
                    self.logger.info(f"✅ Error handled in context: {self.context_name}")
        
        self.logger.debug(f"🔄 Exiting error context: {self.context_name}")
        return False  # Don't suppress exceptions