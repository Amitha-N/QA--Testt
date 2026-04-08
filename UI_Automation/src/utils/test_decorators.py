"""
Custom decorators for test automation with integrated logging and error handling.

This module provides easy-to-use decorators that combine logging,
error handling, and retry logic for robust test automation.
"""

import time
import functools
from typing import Any, Callable, Optional
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.common.exceptions import WebDriverException

from ..core.logging_config import TestLogger
from ..core.error_handling import (
    retry_on_selenium_error, retry_on_request_error, 
    RetryConfigs, ErrorContext, TestAutomationError
)


def logged_test_method(logger: TestLogger = None):
    """
    Decorator that adds comprehensive logging to test methods.
    
    Args:
        logger: Optional logger instance
        
    Usage:
        @logged_test_method()
        def test_login(self):
            # Test implementation
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            test_logger = logger or TestLogger()
            test_name = func.__name__
            
            start_time = time.time()
            
            try:
                test_logger.log_test_start(test_name)
                result = func(*args, **kwargs)
                
                end_time = time.time()
                duration = end_time - start_time
                test_logger.log_test_end(test_name, "PASSED", duration)
                
                return result
                
            except Exception as e:
                end_time = time.time()
                duration = end_time - start_time
                test_logger.log_test_end(test_name, "FAILED", duration)
                test_logger.log_exception(e, f"Test method: {test_name}")
                raise
                
        return wrapper
    return decorator


def logged_action(action_description: str = None, logger: TestLogger = None):
    """
    Decorator that logs UI actions with detailed information.
    
    Args:
        action_description: Description of the action being performed
        logger: Optional logger instance
        
    Usage:
        @logged_action("Click login button")
        def click_login_button(self, driver):
            # Action implementation
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            action_logger = logger or TestLogger()
            description = action_description or func.__name__
            
            # Extract element information if available
            element_info = None
            if 'locator' in kwargs:
                element_info = str(kwargs['locator'])
            elif len(args) > 1 and hasattr(args[1], 'tag_name'):
                element_info = f"{args[1].tag_name}"
            
            try:
                action_logger.log_action(description, element_info)
                result = func(*args, **kwargs)
                action_logger.debug(f"✅ Action completed: {description}")
                return result
                
            except Exception as e:
                action_logger.error(f"❌ Action failed: {description} - {str(e)}")
                raise
                
        return wrapper
    return decorator


def robust_selenium_action(retry_config=RetryConfigs.STANDARD, 
                          logger: TestLogger = None,
                          screenshot_on_failure: bool = True):
    """
    Decorator that combines retry logic, error handling, and logging for Selenium actions.
    
    Args:
        retry_config: Retry configuration to use
        logger: Optional logger instance
        screenshot_on_failure: Whether to take screenshot on failure
        
    Usage:
        @robust_selenium_action(retry_config=RetryConfigs.AGGRESSIVE)
        def click_element(self, driver, locator):
            element = driver.find_element(*locator)
            element.click()
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        @retry_on_selenium_error(config=retry_config)
        def wrapper(*args, **kwargs):
            action_logger = logger or TestLogger()
            
            # Find WebDriver instance in arguments
            driver = None
            for arg in args:
                if isinstance(arg, WebDriver):
                    driver = arg
                    break
            
            try:
                with ErrorContext(f"Selenium action: {func.__name__}", action_logger):
                    result = func(*args, **kwargs)
                    return result
                    
            except Exception as e:
                if screenshot_on_failure and driver:
                    try:
                        screenshot_path = _take_error_screenshot(driver, func.__name__)
                        action_logger.error(f"Screenshot saved: {screenshot_path}")
                    except Exception as screenshot_error:
                        action_logger.warning(f"Failed to take screenshot: {screenshot_error}")
                raise
                
        return wrapper
    return decorator


def api_request_with_retry(retry_config=RetryConfigs.STANDARD, 
                          logger: TestLogger = None):
    """
    Decorator for API requests with retry logic and comprehensive logging.
    
    Args:
        retry_config: Retry configuration to use
        logger: Optional logger instance
        
    Usage:
        @api_request_with_retry()
        def get_user_data(self, user_id):
            response = requests.get(f"/api/users/{user_id}")
            return response.json()
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        @retry_on_request_error(config=retry_config)
        def wrapper(*args, **kwargs):
            api_logger = logger or TestLogger()
            
            start_time = time.time()
            
            try:
                # Log request details if available
                if 'url' in kwargs or 'method' in kwargs:
                    method = kwargs.get('method', 'GET')
                    url = kwargs.get('url', 'Unknown URL')
                    headers = kwargs.get('headers')
                    data = kwargs.get('data') or kwargs.get('json')
                    
                    api_logger.log_request(method, url, headers, data)
                
                result = func(*args, **kwargs)
                
                # Log response if it's a requests Response object
                if hasattr(result, 'status_code'):
                    duration = time.time() - start_time
                    api_logger.log_response(
                        result.status_code,
                        dict(result.headers) if hasattr(result, 'headers') else None,
                        result.text if hasattr(result, 'text') else None,
                        duration
                    )
                
                return result
                
            except Exception as e:
                duration = time.time() - start_time
                api_logger.error(f"API request failed after {duration:.3f}s: {str(e)}")
                raise
                
        return wrapper
    return decorator


def performance_monitor(threshold_seconds: float = 5.0, logger: TestLogger = None):
    """
    Decorator that monitors method performance and logs slow operations.
    
    Args:
        threshold_seconds: Time threshold to log as slow operation
        logger: Optional logger instance
        
    Usage:
        @performance_monitor(threshold_seconds=3.0)
        def slow_database_query(self):
            # Database operation
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            perf_logger = logger or TestLogger()
            
            start_time = time.time()
            result = func(*args, **kwargs)
            end_time = time.time()
            
            duration = end_time - start_time
            
            if duration > threshold_seconds:
                perf_logger.warning(f"🐌 SLOW OPERATION: {func.__name__} took {duration:.2f}s")
            else:
                perf_logger.debug(f"⚡ {func.__name__} completed in {duration:.3f}s")
            
            return result
            
        return wrapper
    return decorator


def flaky_test(max_retries: int = 3, delay: float = 1.0, logger: TestLogger = None):
    """
    Decorator specifically for handling flaky tests with controlled retries.
    
    Args:
        max_retries: Maximum number of test retries
        delay: Delay between retries
        logger: Optional logger instance
        
    Usage:
        @flaky_test(max_retries=5, delay=2.0)
        def test_flaky_feature(self):
            # Flaky test implementation
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            flaky_logger = logger or TestLogger()
            
            for attempt in range(1, max_retries + 1):
                try:
                    if attempt > 1:
                        flaky_logger.warning(f"🔄 Retrying flaky test {func.__name__} (attempt {attempt}/{max_retries})")
                    
                    result = func(*args, **kwargs)
                    
                    if attempt > 1:
                        flaky_logger.info(f"✅ Flaky test {func.__name__} succeeded on attempt {attempt}")
                    
                    return result
                    
                except (AssertionError, TestAutomationError) as e:
                    if attempt < max_retries:
                        flaky_logger.warning(f"⚠️  Flaky test {func.__name__} failed on attempt {attempt}: {str(e)}")
                        time.sleep(delay)
                    else:
                        flaky_logger.error(f"❌ Flaky test {func.__name__} failed after {max_retries} attempts")
                        raise
                        
                except Exception as e:
                    # Don't retry on unexpected exceptions
                    flaky_logger.error(f"💥 Unexpected error in flaky test {func.__name__}: {str(e)}")
                    raise
            
            return None
            
        return wrapper
    return decorator


def _take_error_screenshot(driver: WebDriver, context: str) -> str:
    """
    Take screenshot on error for debugging.
    Uses the standardized screenshot method from UserProfile.
    """
    try:
        # Import here to avoid circular dependency
        import sys
        import os
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
        from page_objects.base_page import UserProfile
        
        # Create a temporary UserProfile instance to use the standard screenshot method
        temp_page = UserProfile(driver)
        temp_page.take_screenshot(f"decorator_error_{context}.png")
        
        # Return the expected directory path for logging
        screenshot_dir = temp_page._determine_screenshot_dir()
        return screenshot_dir
    except Exception as e:
        print(f"Failed to take error screenshot: {e}")
        return ""


# Convenience function to combine multiple decorators
def robust_test_method(action_description: str = None,
                      retry_config=RetryConfigs.STANDARD,
                      performance_threshold: float = 10.0,
                      logger: TestLogger = None):
    """
    Combines multiple decorators for comprehensive test method enhancement.
    
    Args:
        action_description: Description of the test action
        retry_config: Retry configuration for flaky operations
        performance_threshold: Performance monitoring threshold
        logger: Optional logger instance
        
    Usage:
        @robust_test_method("User login flow", RetryConfigs.EXTENDED)
        def test_user_login(self):
            # Test implementation with full logging, retry, and monitoring
    """
    def decorator(func: Callable) -> Callable:
        # Apply decorators in reverse order (innermost first)
        decorated_func = func
        decorated_func = performance_monitor(performance_threshold, logger)(decorated_func)
        decorated_func = robust_selenium_action(retry_config, logger)(decorated_func)
        decorated_func = logged_action(action_description, logger)(decorated_func)
        decorated_func = logged_test_method(logger)(decorated_func)
        return decorated_func
    
    return decorator