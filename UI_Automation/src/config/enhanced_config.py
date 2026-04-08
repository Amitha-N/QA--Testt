"""
Enhanced Configuration for Logging and Error Handling.

This module provides centralized configuration for the enhanced
logging, debugging, and error handling features.
"""

import os
from dataclasses import dataclass
from typing import Dict, List, Optional
from enum import Enum


class LogLevel(Enum):
    """Logging levels."""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class RetryStrategy(Enum):
    """Retry strategies."""
    EXPONENTIAL = "exponential"
    LINEAR = "linear"
    FIXED = "fixed"


@dataclass
class EnhancedLoggingConfig:
    """Configuration for enhanced logging features."""
    
    # Log levels
    console_log_level: LogLevel = LogLevel.INFO
    file_log_level: LogLevel = LogLevel.DEBUG
    
    # Log formatting
    include_timestamps: bool = True
    include_function_names: bool = True
    include_line_numbers: bool = True
    
    # Log destinations
    log_to_console: bool = True
    log_to_file: bool = True
    log_directory: str = "logs"
    
    # Request/Response logging
    log_requests: bool = True
    log_responses: bool = True
    log_headers: bool = True
    log_request_body: bool = True
    log_response_body: bool = True
    mask_sensitive_data: bool = True
    
    # Performance logging
    log_slow_operations: bool = True
    slow_operation_threshold: float = 5.0
    
    # Test-specific logging
    log_test_steps: bool = True
    log_assertions: bool = True
    log_selenium_actions: bool = True
    
    # Debug features
    enable_debug_mode: bool = False
    verbose_selenium_logging: bool = False
    
    @classmethod
    def from_environment(cls) -> 'EnhancedLoggingConfig':
        """Create configuration from environment variables."""
        return cls(
            console_log_level=LogLevel(os.getenv('CONSOLE_LOG_LEVEL', 'INFO')),
            file_log_level=LogLevel(os.getenv('FILE_LOG_LEVEL', 'DEBUG')),
            log_to_console=os.getenv('LOG_TO_CONSOLE', 'true').lower() == 'true',
            log_to_file=os.getenv('LOG_TO_FILE', 'true').lower() == 'true',
            log_directory=os.getenv('LOG_DIRECTORY', 'logs'),
            log_requests=os.getenv('LOG_REQUESTS', 'true').lower() == 'true',
            log_responses=os.getenv('LOG_RESPONSES', 'true').lower() == 'true',
            mask_sensitive_data=os.getenv('MASK_SENSITIVE_DATA', 'true').lower() == 'true',
            slow_operation_threshold=float(os.getenv('SLOW_OPERATION_THRESHOLD', '5.0')),
            enable_debug_mode=os.getenv('ENABLE_DEBUG_MODE', 'false').lower() == 'true',
            verbose_selenium_logging=os.getenv('VERBOSE_SELENIUM_LOGGING', 'false').lower() == 'true'
        )


@dataclass
class ErrorHandlingConfig:
    """Configuration for error handling and retry logic."""
    
    # General retry settings
    default_max_attempts: int = 3
    default_initial_delay: float = 1.0
    default_max_delay: float = 30.0
    default_exponential_base: float = 2.0
    default_jitter: bool = True
    default_strategy: RetryStrategy = RetryStrategy.EXPONENTIAL
    
    # Selenium-specific retries
    selenium_max_attempts: int = 3
    selenium_initial_delay: float = 1.0
    selenium_max_delay: float = 10.0
    
    # API request retries
    api_max_attempts: int = 3
    api_initial_delay: float = 2.0
    api_max_delay: float = 30.0
    
    # Flaky test retries
    flaky_test_max_attempts: int = 3
    flaky_test_delay: float = 1.0
    
    # Error handling features
    take_screenshot_on_error: bool = True
    screenshot_directory: str = "logs/screenshots"
    save_page_source_on_error: bool = True
    page_source_directory: str = "logs/page_sources"
    
    # Exception handling
    handle_timeout_exceptions: bool = True
    handle_element_not_found: bool = True
    handle_stale_element: bool = True
    handle_element_not_interactable: bool = True
    
    # Recovery strategies
    enable_error_recovery: bool = True
    retry_after_page_refresh: bool = False
    retry_after_wait: bool = True
    
    @classmethod
    def from_environment(cls) -> 'ErrorHandlingConfig':
        """Create configuration from environment variables."""
        return cls(
            default_max_attempts=int(os.getenv('DEFAULT_MAX_ATTEMPTS', '3')),
            default_initial_delay=float(os.getenv('DEFAULT_INITIAL_DELAY', '1.0')),
            selenium_max_attempts=int(os.getenv('SELENIUM_MAX_ATTEMPTS', '3')),
            api_max_attempts=int(os.getenv('API_MAX_ATTEMPTS', '3')),
            flaky_test_max_attempts=int(os.getenv('FLAKY_TEST_MAX_ATTEMPTS', '3')),
            take_screenshot_on_error=os.getenv('TAKE_SCREENSHOT_ON_ERROR', 'true').lower() == 'true',
            screenshot_directory=os.getenv('SCREENSHOT_DIRECTORY', 'logs/screenshots'),
            save_page_source_on_error=os.getenv('SAVE_PAGE_SOURCE_ON_ERROR', 'true').lower() == 'true',
            enable_error_recovery=os.getenv('ENABLE_ERROR_RECOVERY', 'true').lower() == 'true'
        )


@dataclass
class DebuggingConfig:
    """Configuration for debugging features."""
    
    # Debug mode settings
    enable_verbose_logging: bool = False
    log_method_calls: bool = False
    log_variable_values: bool = False
    
    # Performance monitoring
    monitor_performance: bool = True
    performance_threshold: float = 5.0
    log_memory_usage: bool = False
    
    # Test debugging
    pause_on_failure: bool = False
    interactive_debugging: bool = False
    save_debug_artifacts: bool = True
    
    # Browser debugging
    keep_browser_open_on_failure: bool = False
    highlight_elements: bool = False
    slow_down_actions: bool = False
    action_delay: float = 0.5
    
    @classmethod
    def from_environment(cls) -> 'DebuggingConfig':
        """Create configuration from environment variables."""
        return cls(
            enable_verbose_logging=os.getenv('ENABLE_VERBOSE_LOGGING', 'false').lower() == 'true',
            log_method_calls=os.getenv('LOG_METHOD_CALLS', 'false').lower() == 'true',
            monitor_performance=os.getenv('MONITOR_PERFORMANCE', 'true').lower() == 'true',
            performance_threshold=float(os.getenv('PERFORMANCE_THRESHOLD', '5.0')),
            pause_on_failure=os.getenv('PAUSE_ON_FAILURE', 'false').lower() == 'true',
            keep_browser_open_on_failure=os.getenv('KEEP_BROWSER_ON_FAILURE', 'false').lower() == 'true',
            highlight_elements=os.getenv('HIGHLIGHT_ELEMENTS', 'false').lower() == 'true',
            slow_down_actions=os.getenv('SLOW_DOWN_ACTIONS', 'false').lower() == 'true',
            action_delay=float(os.getenv('ACTION_DELAY', '0.5'))
        )


class EnhancedFrameworkConfig:
    """Main configuration class for enhanced framework features."""
    
    def __init__(self):
        """Initialize configuration from environment variables."""
        self.logging = EnhancedLoggingConfig.from_environment()
        self.error_handling = ErrorHandlingConfig.from_environment()
        self.debugging = DebuggingConfig.from_environment()
        
        # Create necessary directories
        self._create_directories()
    
    def _create_directories(self):
        """Create necessary directories for logs, screenshots, etc."""
        import os
        from pathlib import Path
        
        directories = [
            self.logging.log_directory,
            self.error_handling.screenshot_directory,
            self.error_handling.page_source_directory
        ]
        
        for directory in directories:
            Path(directory).mkdir(parents=True, exist_ok=True)
    
    def get_sensitive_data_patterns(self) -> List[str]:
        """Get patterns for sensitive data masking."""
        return [
            'password', 'passwd', 'pwd',
            'token', 'auth', 'authorization',
            'secret', 'key', 'api_key',
            'cookie', 'session',
            'ssn', 'social_security',
            'credit_card', 'card_number'
        ]
    
    def get_retry_config_by_type(self, operation_type: str) -> Dict:
        """Get retry configuration for specific operation types."""
        configs = {
            'selenium': {
                'max_attempts': self.error_handling.selenium_max_attempts,
                'initial_delay': self.error_handling.selenium_initial_delay,
                'max_delay': self.error_handling.selenium_max_delay
            },
            'api': {
                'max_attempts': self.error_handling.api_max_attempts,
                'initial_delay': self.error_handling.api_initial_delay,
                'max_delay': self.error_handling.api_max_delay
            },
            'flaky_test': {
                'max_attempts': self.error_handling.flaky_test_max_attempts,
                'initial_delay': self.error_handling.flaky_test_delay,
                'max_delay': self.error_handling.flaky_test_delay * 3
            },
            'default': {
                'max_attempts': self.error_handling.default_max_attempts,
                'initial_delay': self.error_handling.default_initial_delay,
                'max_delay': self.error_handling.default_max_delay
            }
        }
        
        return configs.get(operation_type, configs['default'])
    
    def to_dict(self) -> Dict:
        """Convert configuration to dictionary."""
        return {
            'logging': self.logging.__dict__,
            'error_handling': self.error_handling.__dict__,
            'debugging': self.debugging.__dict__
        }
    
    def save_to_file(self, filepath: str):
        """Save configuration to JSON file."""
        import json
        with open(filepath, 'w') as f:
            json.dump(self.to_dict(), f, indent=2, default=str)
    
    @classmethod
    def load_from_file(cls, filepath: str) -> 'EnhancedFrameworkConfig':
        """Load configuration from JSON file."""
        import json
        
        config = cls()
        
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
                
            # Update configuration with loaded data
            for key, value in data.get('logging', {}).items():
                if hasattr(config.logging, key):
                    setattr(config.logging, key, value)
            
            for key, value in data.get('error_handling', {}).items():
                if hasattr(config.error_handling, key):
                    setattr(config.error_handling, key, value)
            
            for key, value in data.get('debugging', {}).items():
                if hasattr(config.debugging, key):
                    setattr(config.debugging, key, value)
                    
        except (FileNotFoundError, json.JSONDecodeError) as e:
            print(f"Warning: Could not load configuration from {filepath}: {e}")
        
        return config


# Global configuration instance
enhanced_config = EnhancedFrameworkConfig()


# Convenience functions for common configurations
def get_development_config() -> EnhancedFrameworkConfig:
    """Get configuration optimized for development."""
    config = EnhancedFrameworkConfig()
    
    # Development-friendly settings
    config.logging.console_log_level = LogLevel.DEBUG
    config.logging.enable_debug_mode = True
    config.debugging.enable_verbose_logging = True
    config.debugging.keep_browser_open_on_failure = True
    config.debugging.highlight_elements = True
    config.error_handling.take_screenshot_on_error = True
    
    return config


def get_ci_config() -> EnhancedFrameworkConfig:
    """Get configuration optimized for CI/CD environments."""
    config = EnhancedFrameworkConfig()
    
    # CI-friendly settings
    config.logging.console_log_level = LogLevel.WARNING
    config.logging.log_to_console = False
    config.debugging.enable_verbose_logging = False
    config.debugging.keep_browser_open_on_failure = False
    config.error_handling.take_screenshot_on_error = True
    config.error_handling.save_page_source_on_error = True
    
    return config


def get_production_config() -> EnhancedFrameworkConfig:
    """Get configuration optimized for production testing."""
    config = EnhancedFrameworkConfig()
    
    # Production-safe settings
    config.logging.console_log_level = LogLevel.ERROR
    config.logging.mask_sensitive_data = True
    config.logging.log_request_body = False
    config.logging.log_response_body = False
    config.debugging.enable_verbose_logging = False
    config.error_handling.retry_after_page_refresh = True
    
    return config