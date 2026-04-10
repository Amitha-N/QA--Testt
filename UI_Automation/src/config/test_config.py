"""
Test Configuration Management
Centralized configuration for test settings, timeouts, and environment-specific values
"""

import os
from dataclasses import dataclass, field
from typing import Dict, Any, Optional
from enum import Enum
import json
import logging

class Environment(Enum):
    """Test environment enumeration"""
    LOCAL = "local"
    STAGING = "staging"
    PRODUCTION = "production"
    CI = "ci"

class BrowserType(Enum):
    """Supported browser types"""
    CHROME = "chrome"
    FIREFOX = "firefox"
    SAFARI = "safari"
    EDGE = "edge"

@dataclass
class TimeoutConfig:
    """Timeout configuration for different operations"""
    page_load: int = 30
    element_wait: int = 10
    api_request: int = 15
    file_upload: int = 60
    form_submission: int = 20
    animation: int = 3

@dataclass
class RetryConfig:
    """Retry configuration for flaky operations"""
    max_attempts: int = 3
    delay_between_attempts: float = 1.0
    exponential_backoff: bool = True
    backoff_multiplier: float = 2.0

@dataclass
class ScreenshotConfig:
    """Screenshot configuration"""
    enabled: bool = True
    on_failure: bool = True
    on_success: bool = False
    directory: str = "screenshots"
    format: str = "png"
    timestamp_format: str = "%Y%m%d_%H%M%S"

@dataclass
class LoggingConfig:
    """Logging configuration"""
    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    file_enabled: bool = True
    console_enabled: bool = True
    log_directory: str = "logs"

@dataclass
class BrowserConfig:
    """Browser configuration"""
    browser_type: BrowserType = BrowserType.CHROME
    headless: bool = False
    window_size: tuple = (1920, 1080)
    implicit_wait: int = 10
    page_load_timeout: int = 30
    script_timeout: int = 30
    downloads_directory: Optional[str] = None
    
    # Chrome-specific options
    chrome_options: list = field(default_factory=lambda: [
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--disable-gpu",
        "--disable-web-security",
        "--allow-running-insecure-content"
    ])

@dataclass
class TestDataConfig:
    """Test data configuration"""
    use_faker: bool = True
    seed: Optional[int] = None
    locale: str = "en_US"
    data_directory: str = "test_data"
    cleanup_after_test: bool = True

class TestConfig:
    """Main test configuration class"""
    
    def __init__(self, environment: Environment = Environment.LOCAL):
        self.environment = environment
        self.timeouts = TimeoutConfig()
        self.retries = RetryConfig()
        self.screenshots = ScreenshotConfig()
        self.logging = LoggingConfig()
        self.browser = BrowserConfig()
        self.test_data = TestDataConfig()
        
        # Load environment-specific settings
        self._load_environment_config()
        self._load_from_env_vars()
        
    def _load_environment_config(self):
        """Load environment-specific configuration from JSON files"""
        config_file = f"tests/config/environments/{self.environment.value}.json"
        
        if os.path.exists(config_file):
            try:
                with open(config_file, 'r') as f:
                    env_config = json.load(f)
                    self._apply_config_dict(env_config)
            except (json.JSONDecodeError, FileNotFoundError) as e:
                logging.warning(f"Could not load environment config: {e}")
    
    def _load_from_env_vars(self):
        """Load configuration from environment variables"""
        env_mappings = {
            'TEST_BROWSER': ('browser', 'browser_type'),
            'TEST_HEADLESS': ('browser', 'headless'),
            'TEST_TIMEOUT': ('timeouts', 'element_wait'),
            'TEST_RETRY_ATTEMPTS': ('retries', 'max_attempts'),
            'SCREENSHOT_ENABLED': ('screenshots', 'enabled'),
            'LOG_LEVEL': ('logging', 'level'),
        }
        
        for env_var, (section, attribute) in env_mappings.items():
            value = os.getenv(env_var)
            if value is not None:
                self._set_nested_attribute(section, attribute, self._convert_env_value(value))
    
    def _convert_env_value(self, value: str) -> Any:
        """Convert environment variable string to appropriate type"""
        # Boolean conversion
        if value.lower() in ('true', 'false'):
            return value.lower() == 'true'
        
        # Integer conversion
        try:
            return int(value)
        except ValueError:
            pass
        
        # Float conversion
        try:
            return float(value)
        except ValueError:
            pass
        
        # Return as string if no conversion possible
        return value
    
    def _set_nested_attribute(self, section: str, attribute: str, value: Any):
        """Set nested attribute in configuration"""
        if hasattr(self, section):
            section_obj = getattr(self, section)
            if hasattr(section_obj, attribute):
                setattr(section_obj, attribute, value)
    
    def _apply_config_dict(self, config_dict: Dict[str, Any]):
        """Apply configuration from dictionary"""
        for section, values in config_dict.items():
            if hasattr(self, section) and isinstance(values, dict):
                section_obj = getattr(self, section)
                for key, value in values.items():
                    if hasattr(section_obj, key):
                        setattr(section_obj, key, value)
    
    def get_base_url(self) -> str:
        """Get base URL for the test environment"""
        urls = {
            Environment.LOCAL: "http://localhost:3000",
            Environment.STAGING: "https://staging.recruiterflow.com",
            Environment.PRODUCTION: "https://app.recruiterflow.com",
            Environment.CI: os.getenv("CI_BASE_URL", "http://localhost:3000")
        }
        return urls.get(self.environment, urls[Environment.LOCAL])
    
    def get_api_base_url(self) -> str:
        """Get API base URL for the test environment"""
        urls = {
            Environment.LOCAL: "http://localhost:8000/api",
            Environment.STAGING: "https://staging-api.recruiterflow.com/api",
            Environment.PRODUCTION: "https://api.recruiterflow.com/api",
            Environment.CI: os.getenv("CI_API_URL", "http://localhost:8000/api")
        }
        return urls.get(self.environment, urls[Environment.LOCAL])
    
    def is_debug_mode(self) -> bool:
        """Check if debug mode is enabled"""
        return self.environment in [Environment.LOCAL, Environment.CI] or os.getenv("DEBUG_MODE", "").lower() == "true"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary for logging/debugging"""
        return {
            "environment": self.environment.value,
            "timeouts": self.timeouts.__dict__,
            "retries": self.retries.__dict__,
            "screenshots": self.screenshots.__dict__,
            "logging": self.logging.__dict__,
            "browser": {k: v for k, v in self.browser.__dict__.items() if k != 'chrome_options'},
            "test_data": self.test_data.__dict__,
            "base_url": self.get_base_url(),
            "api_base_url": self.get_api_base_url()
        }

# Global configuration instance
_config_instance = None

def get_config(environment: Optional[Environment] = None) -> TestConfig:
    """Get global configuration instance (singleton pattern)"""
    global _config_instance
    
    if _config_instance is None or (environment and _config_instance.environment != environment):
        if environment is None:
            # Determine environment from environment variable
            env_str = os.getenv("TEST_ENV", "local").lower()
            try:
                environment = Environment(env_str)
            except ValueError:
                environment = Environment.LOCAL
        
        _config_instance = TestConfig(environment)
    
    return _config_instance

def reset_config():
    """Reset global configuration (useful for tests)"""
    global _config_instance
    _config_instance = None 