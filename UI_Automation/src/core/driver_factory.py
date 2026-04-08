"""
WebDriver Factory for creating and managing browser instances.

This module provides a centralized way to create WebDriver instances
with consistent configuration and eliminates code duplication.
"""

import os
import tempfile
import shutil
import json
from typing import Optional, Dict, Any
from enum import Enum
import platform

from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.firefox.service import Service as FirefoxService
from selenium.common.exceptions import WebDriverException
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.firefox import GeckoDriverManager


class BrowserType(Enum):
    """Supported browser types."""
    CHROME = "chrome"
    FIREFOX = "firefox"
    EDGE = "edge"
    SAFARI = "safari"


def remove_beamer_elements(driver: webdriver.Remote):
    """
    Remove Beamer popup elements from the current page.
    Call this in tests before critical interactions if Beamer appears.
    
    Args:
        driver: WebDriver instance
        
    Returns:
        bool: True if successful, False otherwise
        
    Example:
        from src.core.driver_factory import remove_beamer_elements
        remove_beamer_elements(driver)
    """
    script = """
    try {
        document.querySelectorAll('#beamerAnnouncementPopup, .beamerAnnouncementPopup, iframe[src*="getbeamer"], [id*="beamer"]')
            .forEach(el => el.remove());
        return true;
    } catch(e) { return false; }
    """
    
    try:
        driver.execute_script(script)
        return True
    except Exception:
        return False


class DriverFactory:
    """Factory class for creating WebDriver instances."""
    
    def __init__(self):
        """Initialize the driver factory."""
        self._temp_dirs = []  # Track temp directories for cleanup
    
    def create_driver(self, 
                     browser_type: str = "chrome", 
                     headless: bool = False,
                     window_size: tuple = (1920, 1080),
                     **kwargs) -> webdriver.Remote:
        """
        Create a WebDriver instance with the specified configuration.
        
        Args:
            browser_type: Type of browser ('chrome', 'firefox', etc.)
            headless: Whether to run in headless mode
            window_size: Browser window size as (width, height)
            **kwargs: Additional browser-specific options
            
        Returns:
            WebDriver instance
            
        Raises:
            ValueError: If unsupported browser type
            WebDriverException: If driver creation fails
        """
        browser_type = browser_type.lower()
        
        if browser_type == BrowserType.CHROME.value:
            return self._create_chrome_driver(headless, window_size, **kwargs)
        elif browser_type == BrowserType.FIREFOX.value:
            return self._create_firefox_driver(headless, window_size, **kwargs)
        else:
            raise ValueError(f"Unsupported browser type: {browser_type}")
    
    def _create_chrome_driver(self, 
                             headless: bool, 
                             window_size: tuple,
                             **kwargs) -> webdriver.Chrome:
        """
        Create Chrome WebDriver instance with macOS compatibility fixes.
        
        Args:
            headless: Whether to run in headless mode
            window_size: Browser window size
            **kwargs: Additional Chrome options
            
        Returns:
            Chrome WebDriver instance
        """
        # Create unique temp directory for user data
        user_data_dir = tempfile.mkdtemp()
        self._temp_dirs.append(user_data_dir)
        
        # Configure Chrome options
        options = ChromeOptions()
        
        # Detect macOS for specific configurations
        is_macos = platform.system() == 'Darwin'
        
        # Build disabled features list to avoid conflicts
        disabled_features = ["TranslateUI"]
        
        # macOS specific disabled features
        if is_macos:
            disabled_features.append("VizDisplayCompositor")
        
        # Headless specific disabled features
        if headless and is_macos:
            disabled_features.append("BlinkGenPropertyTrees")
        
        # Basic options - optimized for macOS compatibility
        basic_options = [
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-extensions",
            "--disable-blink-features=AutomationControlled",
            "--disable-web-security",
            "--allow-running-insecure-content",
            "--disable-background-timer-throttling",
            "--disable-backgrounding-occluded-windows",
            "--disable-renderer-backgrounding",
            f"--disable-features={','.join(disabled_features)}",  # Single combined flag
            "--disable-background-networking",
            "--disable-default-apps",
            "--disable-hang-monitor",
            "--disable-prompt-on-repost",
            "--disable-sync",
            "--disable-translate",
            "--no-first-run",
            "--safebrowsing-disable-auto-update",
            "--password-store=basic",
            f"--window-size={window_size[0]},{window_size[1]}"
        ]
        
        # macOS specific options
        if is_macos:
            basic_options.append("--use-mock-keychain")
            
            # Use different remote debugging port to avoid conflicts
            import random
            debug_port = random.randint(9223, 9999)
            basic_options.append(f"--remote-debugging-port={debug_port}")
        else:
            basic_options.append("--remote-debugging-port=9222")
        
        # Headless configuration - improved for macOS
        if headless:
            if is_macos:
                # Use older headless mode for better compatibility on macOS
                basic_options.extend([
                    "--headless",
                    "--disable-gpu",
                    "--disable-software-rasterizer",
                    "--run-all-compositor-stages-before-draw"
                ])
            else:
                basic_options.extend([
                    "--headless=new",
                    "--disable-gpu"
                ])
        else:
            basic_options.append("--start-maximized")
        
        # Apply options
        for option in basic_options:
            options.add_argument(option)
        
        # Set preferences for performance optimization
        prefs = {
            "profile.managed_default_content_settings.javascript": 1,
            "profile.default_content_setting_values.notifications": 2,
        }
        
        # Performance optimizations - disable images by default in FAST_E2E or when requested
        if (os.getenv('FAST_E2E', 'false').lower() in {"1", "true", "yes"} or 
            kwargs.get('disable_images', False)):
            prefs.update({
                "profile.managed_default_content_settings.images": 2,
                "profile.default_content_setting_values.images": 2,
            })
        
        # Additional performance optimizations when requested
        if kwargs.get('disable_css', False):
            prefs.update({
                "profile.managed_default_content_settings.stylesheet": 2,
            })
        
        if kwargs.get('disable_plugins', True):  # Default to True for performance
            prefs.update({
                "profile.managed_default_content_settings.plugins": 2,
                "profile.default_content_setting_values.plugins": 2,
            })
        
        # Media and popup settings for performance
        prefs.update({
            "profile.default_content_setting_values.media_stream_mic": 2,
            "profile.default_content_setting_values.media_stream_camera": 2,
            "profile.default_content_setting_values.geolocation": 2,
            "profile.default_content_setting_values.popups": 2,
        })
        
        options.add_experimental_option("prefs", prefs)
        
        # Set user data directory for isolation
        if not kwargs.get('shared_session', False):
            options.add_argument(f"--user-data-dir={user_data_dir}")
        
        # Enable logging if requested (disabled by default for headless to reduce issues)
        if kwargs.get('enable_logging', not headless):
            options.set_capability('goog:loggingPrefs', {
                'performance': 'INFO', 
                'browser': 'INFO'
            })
        
        # Try multiple approaches to create the driver
        driver = None
        last_exception = None
        
        # Approach 1: Try with explicit driver path
        try:
            driver_path = self._get_chrome_driver_path()
            print(f"Attempting to create Chrome driver with explicit path: {driver_path}")
            
            driver = webdriver.Chrome(
                service=ChromeService(driver_path),
                options=options
            )
            print(f"✓ Successfully created Chrome driver with explicit path (headless={headless})")
            
        except Exception as e1:
            print(f"✗ Explicit path approach failed: {e1}")
            last_exception = e1
            
            # Approach 2: Try with Selenium Manager (no explicit service)
            try:
                print("Attempting Chrome driver creation via Selenium Manager...")
                driver = webdriver.Chrome(options=options)
                print(f"✓ Successfully created Chrome driver via Selenium Manager (headless={headless})")
                
            except Exception as e2:
                print(f"✗ Selenium Manager approach failed: {e2}")
                
                # Approach 3: Try with minimal options for maximum compatibility
                try:
                    print("Attempting Chrome driver with minimal options...")
                    minimal_options = ChromeOptions()
                    minimal_options.add_argument("--no-sandbox")
                    minimal_options.add_argument("--disable-dev-shm-usage")
                    
                    if headless:
                        if is_macos:
                            minimal_options.add_argument("--headless")
                        else:
                            minimal_options.add_argument("--headless=new")
                        minimal_options.add_argument("--disable-gpu")
                    
                    minimal_options.add_argument(f"--window-size={window_size[0]},{window_size[1]}")
                    
                    # Try with temp user data dir
                    if not kwargs.get('shared_session', False):
                        minimal_options.add_argument(f"--user-data-dir={user_data_dir}")
                    
                    driver = webdriver.Chrome(options=minimal_options)
                    print(f"✓ Successfully created Chrome driver with minimal options (headless={headless})")
                    
                except Exception as e3:
                    print(f"✗ Minimal options approach failed: {e3}")
                    
                    # Final approach: Try without user data directory
                    try:
                        print("Final attempt: Chrome driver without user data directory...")
                        final_options = ChromeOptions()
                        final_options.add_argument("--no-sandbox")
                        final_options.add_argument("--disable-dev-shm-usage")
                        
                        if headless:
                            if is_macos:
                                final_options.add_argument("--headless")
                            else:
                                final_options.add_argument("--headless=new")
                            final_options.add_argument("--disable-gpu")
                        
                        driver = webdriver.Chrome(options=final_options)
                        print(f"✓ Successfully created Chrome driver without user data dir (headless={headless})")
                        
                    except Exception as e4:
                        print(f"✗ Final approach failed: {e4}")
                        # Cleanup and raise comprehensive error
                        self._cleanup_temp_dir(user_data_dir)
                        
                        error_msg = (
                            f"Failed to create Chrome driver after trying multiple approaches.\n"
                            f"Approach 1 (explicit path): {e1}\n"
                            f"Approach 2 (Selenium Manager): {e2}\n"
                            f"Approach 3 (minimal options): {e3}\n"
                            f"Approach 4 (no user data): {e4}\n\n"
                            f"System: {platform.system()} {platform.release()}\n"
                            f"Headless mode: {headless}\n"
                            f"Suggestions:\n"
                            f"1. Update Chrome browser to latest version\n"
                            f"2. Try running with RUN_HEADLESS_BROWSER=false\n"
                            f"3. Check if Chrome is properly installed\n"
                            f"4. Try clearing webdriver cache: rm -rf ~/.wdm"
                        )
                        raise WebDriverException(error_msg) from e4
        
        # Configure the successfully created driver
        if driver:
            try:
                # Configure timeouts (faster in FAST_E2E)
                fast = os.getenv('FAST_E2E', 'false').lower() in {"1", "true", "yes"}
                driver.implicitly_wait(2 if fast else kwargs.get('implicit_wait', 15))
                driver.set_page_load_timeout(20 if fast else kwargs.get('page_load_timeout', 60))
                driver.set_script_timeout(20 if fast else kwargs.get('script_timeout', 60))

                # Block unwanted URLs if specified
                if kwargs.get('block_urls'):
                    self._configure_url_blocking(driver, kwargs['block_urls'])

                # Default URL blocking for Beamer (simple and comprehensive)
                default_blocked_urls = [
                    "*getbeamer.com*",  # Catch all Beamer domains with wildcard
                ]
                self._configure_url_blocking(driver, default_blocked_urls)
                
                # Add Beamer banner blocking (will inject on every new page)
                self._block_beamer_banner(driver)

                if not headless:
                    try:
                        driver.maximize_window()
                    except Exception as e:
                        print(f"Warning: Could not maximize window: {e}")

                return driver
                
            except Exception as config_error:
                print(f"Warning: Driver created but configuration failed: {config_error}")
                # Return driver anyway as basic functionality should work
                return driver
        
        # This should not be reached, but just in case
        raise WebDriverException("Unexpected error: driver creation failed")
    
    def _get_chrome_driver_path(self) -> str:
        """
        Get ChromeDriver path with error handling and fallbacks.
        
        Returns:
            Path to ChromeDriver executable
            
        Raises:
            Exception: If ChromeDriver cannot be found or made executable
        """
        try:
            # Clear cache if needed (for CI environments)
            if os.getenv('CLEAR_WEBDRIVER_CACHE', 'false').lower() == 'true':
                self._clear_webdriver_cache()
            
            # Get driver path
            chromedriver_path = ChromeDriverManager().install()
            print(f"ChromeDriverManager returned path: {chromedriver_path}")
            
            # Validate path
            if not os.path.isfile(chromedriver_path):
                raise Exception(f"ChromeDriver path is not a file: {chromedriver_path}")
            
            # Ensure executable permissions
            if not os.access(chromedriver_path, os.X_OK):
                try:
                    os.chmod(chromedriver_path, 0o755)
                    print(f"Made ChromeDriver executable: {chromedriver_path}")
                except Exception as chmod_err:
                    raise Exception(
                        f"ChromeDriver is not executable and can't be made executable: {chromedriver_path}"
                    ) from chmod_err
            
            # Handle license file issue
            if chromedriver_path.endswith('THIRD_PARTY_NOTICES.chromedriver'):
                chromedriver_path = self._find_actual_chromedriver(chromedriver_path)
            
            return chromedriver_path
            
        except Exception as e:
            print(f"ChromeDriverManager failed: {e}")
            print("This may indicate a network issue or Chrome version compatibility problem")
            raise
    
    def _find_actual_chromedriver(self, license_file_path: str) -> str:
        """
        Find actual chromedriver when license file is returned.
        
        Args:
            license_file_path: Path to license file
            
        Returns:
            Path to actual chromedriver executable
            
        Raises:
            Exception: If actual chromedriver not found
        """
        chromedriver_dir = os.path.dirname(license_file_path)
        actual_chromedriver = os.path.join(chromedriver_dir, 'chromedriver')
        
        if os.path.isfile(actual_chromedriver):
            # Make it executable if it's not already
            if not os.access(actual_chromedriver, os.X_OK):
                try:
                    os.chmod(actual_chromedriver, 0o755)
                    print(f"Made chromedriver executable: {actual_chromedriver}")
                except Exception as chmod_err:
                    print(f"Failed to make chromedriver executable: {chmod_err}")
            
            if os.access(actual_chromedriver, os.X_OK):
                print(f"Found actual chromedriver at: {actual_chromedriver}")
                return actual_chromedriver
        
        # Debug directory contents
        print(f"Directory contents of {chromedriver_dir}:")
        try:
            for item in os.listdir(chromedriver_dir):
                item_path = os.path.join(chromedriver_dir, item)
                executable = "executable" if os.access(item_path, os.X_OK) else "not executable"
                print(f"  {item} - {executable}")
        except Exception as list_err:
            print(f"Failed to list directory: {list_err}")
        
        raise Exception(f"Could not find executable chromedriver in {chromedriver_dir}")
    
    def _clear_webdriver_cache(self):
        """Clear webdriver manager cache."""
        try:
            wdm_cache_dir = os.path.expanduser("~/.wdm")
            if os.path.exists(wdm_cache_dir):
                print(f"Clearing webdriver-manager cache: {wdm_cache_dir}")
                shutil.rmtree(wdm_cache_dir)
        except Exception as e:
            print(f"Failed to clear webdriver-manager cache: {e}")
    
    def _configure_url_blocking(self, driver: webdriver.Remote, blocked_urls: list):
        """
        Configure URL blocking for the driver.
        
        Args:
            driver: WebDriver instance
            blocked_urls: List of URLs to block
        """
        try:
            driver.execute_cdp_cmd("Network.enable", {})
            driver.execute_cdp_cmd("Network.setBlockedURLs", {"urls": blocked_urls})
            print(f"Configured URL blocking for: {blocked_urls}")
        except Exception as e:
            print(f"Failed to configure URL blocking: {e}")
    
    def _block_beamer_banner(self, driver: webdriver.Remote):
        """
        Block Beamer banner - simple and robust approach.
        Only injects script for new documents, doesn't execute immediately.
        
        Args:
            driver: WebDriver instance
        """
        try:
            # Simple JavaScript to block Beamer on every page load
            beamer_blocker = """
            (function() {
                // Block Beamer initialization
                window.beamer_config = null;
                window.Beamer = null;
                
                // Remove Beamer elements (simple and non-intrusive)
                function removeBeamer() {
                    try {
                        const beamerIframe = document.querySelector('iframe[src*="getbeamer"]');
                        if (beamerIframe) beamerIframe.remove();
                        
                        const beamerPopup = document.getElementById('beamerAnnouncementPopup');
                        if (beamerPopup) beamerPopup.remove();
                    } catch(e) {}
                }
                
                // Run on page load
                if (document.readyState === 'loading') {
                    document.addEventListener('DOMContentLoaded', removeBeamer);
                } else {
                    removeBeamer();
                }
                
                // Check periodically (every 1 second for better coverage)
                setInterval(removeBeamer, 1000);
            })();
            """
            
            # Inject script for all new pages (safe, doesn't execute now)
            driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
                "source": beamer_blocker
            })
            
            print("✓ Beamer blocker injected (runs every 1s, non-intrusive)")
            
        except Exception as e:
            print(f"Warning: Beamer blocking setup failed: {e}")
    
    def _cleanup_temp_dir(self, temp_dir: str):
        """Clean up temporary directory."""
        try:
            shutil.rmtree(temp_dir, ignore_errors=True)
            if temp_dir in self._temp_dirs:
                self._temp_dirs.remove(temp_dir)
        except Exception as e:
            print(f"Failed to cleanup temp directory {temp_dir}: {e}")
    
    def cleanup(self):
        """Clean up all temporary directories created by this factory."""
        for temp_dir in self._temp_dirs.copy():
            self._cleanup_temp_dir(temp_dir)


class DriverManager:
    """Context manager for WebDriver lifecycle management."""
    
    def __init__(self, browser_type: str = "chrome", **kwargs):
        """
        Initialize driver manager.
        
        Args:
            browser_type: Type of browser to create
            **kwargs: Additional options for driver creation
        """
        self.browser_type = browser_type
        self.options = kwargs
        self.factory = DriverFactory()
        self.driver = None
    
    def __enter__(self):
        """Create and return driver instance."""
        self.driver = self.factory.create_driver(self.browser_type, **self.options)
        return self.driver
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Clean up driver and resources."""
        if self.driver:
            try:
                self.driver.quit()
            except Exception as e:
                print(f"Error during driver cleanup: {e}")
        
        self.factory.cleanup()


# Convenience function for backward compatibility
def create_driver(browser_type: str = "chrome", headless: bool = False, **kwargs):
    """
    Convenience function to create a driver instance.
    
    Args:
        browser_type: Type of browser
        headless: Whether to run headless
        **kwargs: Additional options
        
    Returns:
        WebDriver instance
    """
    factory = DriverFactory()
    return factory.create_driver(browser_type, headless, **kwargs)
    return factory.create_driver(browser_type, headless, **kwargs)