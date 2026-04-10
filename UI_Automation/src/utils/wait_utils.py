"""
Smart waiting utilities for Selenium WebDriver.

This module provides intelligent waiting strategies that replace arbitrary 
time.sleep() calls with condition-based waits, reducing flakiness.
"""

import time
from typing import Callable, Any, Optional
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import TimeoutException, WebDriverException


class SmartWait:
    """Advanced waiting utilities for WebDriver operations."""
    
    def __init__(self, driver: WebDriver, default_timeout: int = 10):
        """
        Initialize SmartWait.
        
        Args:
            driver: WebDriver instance
            default_timeout: Default timeout for wait operations
        """
        self.driver = driver
        # Fast mode via env to accelerate waits in CI/local runs
        try:
            import os
            fast_env = os.getenv("FAST_E2E", "false").lower() in {"1", "true", "yes"}
        except Exception:
            fast_env = False
        self.default_timeout = min(default_timeout, 3) if fast_env else default_timeout
    
    def until_element_clickable(self, locator: tuple, timeout: Optional[int] = None) -> Any:
        """
        Wait until element is clickable.
        
        Args:
            locator: Element locator tuple (By.*, value)
            timeout: Maximum wait time
            
        Returns:
            WebElement when clickable
            
        Raises:
            TimeoutException: If element not clickable within timeout
        """
        timeout = timeout or self.default_timeout
        return WebDriverWait(self.driver, timeout).until(
            EC.element_to_be_clickable(locator)
        )
    
    def until_element_visible(self, locator: tuple, timeout: Optional[int] = None) -> Any:
        """
        Wait until element is visible.
        
        Args:
            locator: Element locator tuple
            timeout: Maximum wait time
            
        Returns:
            WebElement when visible
        """
        timeout = timeout or self.default_timeout
        return WebDriverWait(self.driver, timeout).until(
            EC.visibility_of_element_located(locator)
        )
    
    def until_element_present(self, locator: tuple, timeout: Optional[int] = None) -> Any:
        """
        Wait until element is present in DOM.
        
        Args:
            locator: Element locator tuple
            timeout: Maximum wait time
            
        Returns:
            WebElement when present
        """
        timeout = timeout or self.default_timeout
        return WebDriverWait(self.driver, timeout).until(
            EC.presence_of_element_located(locator)
        )
    
    def until_element_invisible(self, locator: tuple, timeout: Optional[int] = None) -> bool:
        """
        Wait until element is invisible or not present.
        
        Args:
            locator: Element locator tuple
            timeout: Maximum wait time
            
        Returns:
            True when element is invisible or gone
        """
        timeout = timeout or self.default_timeout
        return WebDriverWait(self.driver, timeout).until(
            EC.invisibility_of_element_located(locator)
        )
    
    def until_text_in_element(self, locator: tuple, text: str, timeout: Optional[int] = None) -> bool:
        """
        Wait until specific text appears in element.
        
        Args:
            locator: Element locator tuple
            text: Text to wait for
            timeout: Maximum wait time
            
        Returns:
            True when text is present
        """
        timeout = timeout or self.default_timeout
        return WebDriverWait(self.driver, timeout).until(
            EC.text_to_be_present_in_element(locator, text)
        )
    
    def until_title_contains(self, title_part: str, timeout: Optional[int] = None) -> bool:
        """
        Wait until page title contains specific text.
        
        Args:
            title_part: Text that should be in title
            timeout: Maximum wait time
            
        Returns:
            True when title contains text
        """
        timeout = timeout or self.default_timeout
        return WebDriverWait(self.driver, timeout).until(
            EC.title_contains(title_part)
        )
    
    def until_url_contains(self, url_part: str, timeout: Optional[int] = None) -> bool:
        """
        Wait until URL contains specific text.
        
        Args:
            url_part: Text that should be in URL
            timeout: Maximum wait time
            
        Returns:
            True when URL contains text
        """
        timeout = timeout or self.default_timeout
        return WebDriverWait(self.driver, timeout).until(
            EC.url_contains(url_part)
        )
    
    def wait_for_overlays_to_disappear(self, timeout: Optional[int] = None) -> bool:
        """
        Wait for common loading overlays/popups (e.g., 'Setting up', spinners) to disappear.
        """
        timeout = min(timeout or max(self.default_timeout, 10), 8)
        end_time = time.time() + timeout
        overlay_locators = [
            (By.CSS_SELECTOR, ".loading"),
            (By.XPATH, "//*[contains(@class,'loading')]")
        ]
        text_locators = [
            (By.XPATH, "//*[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'setting up')]")
        ]
        
        while time.time() < end_time:
            try:
                any_visible = False
                for locator in overlay_locators:
                    elements = self.driver.find_elements(*locator)
                    if any(getattr(e, 'is_displayed', lambda: False)() for e in elements):
                        any_visible = True
                        break
                if not any_visible:
                    # Also check for text overlays
                    for locator in text_locators:
                        elements = self.driver.find_elements(*locator)
                        if any(getattr(e, 'is_displayed', lambda: False)() for e in elements):
                            any_visible = True
                            break
                if not any_visible:
                    return True
            except Exception:
                # If querying fails, keep retrying briefly
                pass
            time.sleep(0.05)
        
        # As a last attempt, try to ensure the main known overlay is invisible
        try:
            self.until_element_invisible((By.CSS_SELECTOR, ".loading"), timeout=1)
            return True
        except Exception:
            raise TimeoutException("Loading overlay did not disappear in time")
    
    def until_element_stable(self, locator: tuple, stability_time: float = 0.5, timeout: Optional[int] = None) -> Any:
        """
        Wait until element is stable (not moving/changing) for specified time.
        
        Args:
            locator: Element locator tuple
            stability_time: Time element should be stable (seconds)
            timeout: Maximum wait time
            
        Returns:
            WebElement when stable
        """
        timeout = timeout or self.default_timeout
        end_time = time.time() + timeout
        
        while time.time() < end_time:
            try:
                element = self.driver.find_element(*locator)
                initial_location = element.location
                initial_size = element.size
                
                # Wait for stability period
                time.sleep(stability_time)
                
                # Check if element is still stable
                if (element.location == initial_location and 
                    element.size == initial_size and 
                    element.is_displayed()):
                    return element
                    
            except Exception:
                # Element not found or stale, continue waiting
                time.sleep(0.1)
        
        raise TimeoutException(f"Element {locator} did not become stable within {timeout}s")
    
    def until_page_loaded(self, timeout: Optional[int] = None) -> bool:
        """
        Wait until page is fully loaded.
        
        Args:
            timeout: Maximum wait time
            
        Returns:
            True when page is loaded
        """
        timeout = timeout or self.default_timeout
        
        def page_is_loaded(driver):
            return driver.execute_script("return document.readyState") == "complete"
        
        return WebDriverWait(self.driver, timeout).until(page_is_loaded)
    
    def until_ajax_complete(self, timeout: Optional[int] = None) -> bool:
        """
        Wait until all AJAX requests are complete (jQuery).
        
        Args:
            timeout: Maximum wait time
            
        Returns:
            True when all AJAX complete
        """
        timeout = timeout or self.default_timeout
        
        def ajax_is_complete(driver):
            try:
                return driver.execute_script("return jQuery.active == 0")
            except WebDriverException:
                # jQuery not present, assume no AJAX
                return True
        
        return WebDriverWait(self.driver, timeout).until(ajax_is_complete)
    
    def until_custom_condition(self, condition_func: Callable, timeout: Optional[int] = None, 
                             poll_frequency: float = 0.2) -> Any:
        """
        Wait until custom condition is met.
        
        Args:
            condition_func: Function that takes driver and returns truthy value when condition met
            timeout: Maximum wait time
            poll_frequency: How often to check condition
            
        Returns:
            Result of condition function when truthy
        """
        timeout = timeout or self.default_timeout
        wait = WebDriverWait(self.driver, timeout, poll_frequency)
        return wait.until(condition_func)
    
    def until_element_attribute_contains(self, locator: tuple, attribute: str, 
                                       value: str, timeout: Optional[int] = None) -> bool:
        """
        Wait until element attribute contains specific value.
        
        Args:
            locator: Element locator tuple
            attribute: Attribute name to check
            value: Value that should be in attribute
            timeout: Maximum wait time
            
        Returns:
            True when attribute contains value
        """
        timeout = timeout or self.default_timeout
        
        def attribute_contains_value(driver):
            try:
                element = driver.find_element(*locator)
                attr_value = element.get_attribute(attribute)
                return attr_value and value in attr_value
            except Exception:
                return False
        
        return WebDriverWait(self.driver, timeout).until(attribute_contains_value)
    
    def until_element_count(self, locator: tuple, count: int, timeout: Optional[int] = None) -> list:
        """
        Wait until specific number of elements are present.
        
        Args:
            locator: Element locator tuple
            count: Expected number of elements
            timeout: Maximum wait time
            
        Returns:
            List of elements when count matches
        """
        timeout = timeout or self.default_timeout
        
        def element_count_is(driver):
            elements = driver.find_elements(*locator)
            return elements if len(elements) == count else False
        
        return WebDriverWait(self.driver, timeout).until(element_count_is)


class WaitConditions:
    """Custom wait conditions for common scenarios."""
    
    @staticmethod
    def element_to_have_css_class(locator: tuple, css_class: str):
        """
        Wait condition for element to have specific CSS class.
        
        Args:
            locator: Element locator tuple
            css_class: CSS class to wait for
            
        Returns:
            Condition function for WebDriverWait
        """
        def condition(driver):
            try:
                element = driver.find_element(*locator)
                classes = element.get_attribute("class") or ""
                return css_class in classes.split()
            except Exception:
                return False
        
        return condition
    
    @staticmethod
    def element_to_be_selected(locator: tuple):
        """
        Wait condition for element to be selected (checkboxes, radio buttons).
        
        Args:
            locator: Element locator tuple
            
        Returns:
            Condition function for WebDriverWait
        """
        def condition(driver):
            try:
                element = driver.find_element(*locator)
                return element.is_selected()
            except Exception:
                return False
        
        return condition
    
    @staticmethod
    def alert_is_present():
        """
        Wait condition for alert to be present.
        
        Returns:
            Condition function for WebDriverWait
        """
        def condition(driver):
            try:
                alert = driver.switch_to.alert
                return alert
            except Exception:
                return False
        
        return condition


# Import legacy utilities for backward compatibility
class SeleniumHelpers:
    """Legacy Selenium utilities integrated into the new framework."""
    
    def __init__(self, driver: WebDriver, default_timeout: int = 15):
        """Initialize with WebDriver instance."""
        self.driver = driver
        self.default_timeout = default_timeout
        self.smart_wait = SmartWait(driver, default_timeout)
    
    def wait_for_element(self, locator: tuple, timeout: Optional[int] = None, condition=None):
        """Legacy wrapper for element waiting."""
        timeout = timeout or self.default_timeout
        if condition:
            return WebDriverWait(self.driver, timeout).until(condition(locator))
        return self.smart_wait.until_element_present(locator, timeout)
    
    def click_element(self, locator: tuple, timeout: Optional[int] = None, use_js: bool = False):
        """Enhanced click with fallback strategies."""
        try:
            element = self.smart_wait.until_element_clickable(locator, timeout)
            if use_js:
                self.driver.execute_script("arguments[0].click();", element)
            else:
                element.click()
            return True
        except Exception:
            return False
    
    def select_dropdown_item_by_text(self, trigger_xpath: str, item_text: str, 
                                   dropdown_xpath: Optional[str] = None, timeout: Optional[int] = None):
        """Select dropdown item with improved reliability."""
        try:
            # Use our robust locator system
            from utils.locator_utils import SmartLocator
            
            trigger_locator = SmartLocator(
                primary=(By.XPATH, trigger_xpath),
                fallbacks=[
                    (By.XPATH, trigger_xpath.replace("requistion", "requisition")),
                    (By.XPATH, f"//button[contains(text(), '{item_text}')]"),
                    (By.XPATH, f"//a[contains(text(), '{item_text}')]")
                ],
                description=f"Dropdown trigger for {item_text}"
            )
            
            # Click trigger
            trigger_element = trigger_locator.find_element(self.driver, timeout or self.default_timeout)
            trigger_element.click()
            
            # Wait and find item
            self.smart_wait.until_custom_condition(
                lambda d: len(d.find_elements(By.XPATH, f"//*[contains(text(), '{item_text}')]")) > 0,
                timeout=5
            )
            
            # Click item
            item_element = self.driver.find_element(By.XPATH, f"//*[contains(text(), '{item_text}')]")
            item_element.click()
            return True
            
        except Exception as e:
            print(f"Dropdown selection failed: {e}")
            return False
    
    def _handle_save_modal_if_present(self, timeout=3):
        """
        Check if a modal with overlay appears after creating a new option,
        and click the Save button if present.
        
        Args:
            timeout: How long to wait for the modal to appear
        """
        try:
            # Check if overlay-background is present (indicates modal is open)
            overlay = self.smart_wait.until_element_present(
                (By.CSS_SELECTOR, ".overlay-background, div[class*='overlay']"),
                timeout=timeout
            )
            if overlay:
                # If overlay is present, find and click the Save button
                try:
                    save_button = self.smart_wait.until_element_clickable(
                        (By.XPATH, "//*[contains(text(), 'Save') and (self::button or parent::button)]"),
                        timeout=2
                    )
                    if save_button:
                        try:
                            save_button.click()
                        except:
                            # Try JavaScript click if regular click fails
                            self.driver.execute_script("arguments[0].click();", save_button)
                        
                        # Wait for modal to close (overlay to disappear)
                        self.smart_wait.wait_for_overlays_to_disappear(timeout=5)
                        time.sleep(0.5)  # Brief pause for stability
                        
                except Exception as save_err:
                    pass  # No save button found or modal auto-closed
                    
        except Exception:
            pass  # No modal appeared - normal for existing options
    
    def create_option_in_dropdown(self, input_xpath: str, options_xpath: str, option_text: str):
        """Create/select option in a React Select control quickly and deterministically.
        Steps: click field -> type text -> wait for menu ->
        - if exact match present, click it
        - else if a 'Create …' option appears with the text, press Enter to create
        - else click first option or press Enter as fallback
        """
        try:
            # Keep overlay wait short to speed up
            self.smart_wait.wait_for_overlays_to_disappear(timeout=6)

            # Focus the container and ensure it is visible
            container_element = self.smart_wait.until_element_present((By.XPATH, input_xpath), timeout=8)
            try:
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", container_element)
            except Exception:
                pass
            try:
                container_element.click()
            except Exception:
                self.driver.execute_script("arguments[0].click();", container_element)

            # Prefer a nested input if present (React Select)
            try:
                text_input = container_element.find_element(By.XPATH, ".//input")
            except Exception:
                text_input = container_element

            # Clear then type the desired option text
            try:
                text_input.clear()
            except Exception:
                try:
                    text_input.send_keys(Keys.CONTROL + 'a')
                    text_input.send_keys(Keys.DELETE)
                except Exception:
                    pass
            text_input.send_keys(option_text)

            # Wait briefly for options to render
            try:
                self.smart_wait.until_custom_condition(
                    lambda d: len(d.find_elements(By.XPATH, options_xpath)) > 0,
                    timeout=3
                )
            except Exception:
                # If nothing rendered, press Enter to create and exit
                text_input.send_keys(Keys.ENTER)
                self._handle_save_modal_if_present()
                return True

            # Inspect options and choose the best candidate
            options = self.driver.find_elements(By.XPATH, options_xpath)
            normalized = option_text.strip().lower()
            exact_option = None
            create_option = None
            for opt in options:
                try:
                    label = (opt.text or "").strip().lower()
                except Exception:
                    continue
                if label == normalized:
                    exact_option = opt
                    break
                if "create" in label and normalized in label:
                    create_option = opt

            if exact_option is not None:
                exact_option.click()
                return True
            if create_option is not None:
                # Press Enter to create (consistent with React Select behavior)
                text_input.send_keys(Keys.ENTER)
                self._handle_save_modal_if_present()
                return True

            # Fallbacks: click first option if available, else Enter
            if options:
                try:
                    options[0].click()
                    return True
                except Exception:
                    pass
            text_input.send_keys(Keys.ENTER)
            self._handle_save_modal_if_present()
            return True

        except Exception as e:
            print(f"Failed to create dropdown option: {e}")
            return False
    
    def validate_and_fill_field(self, locator: tuple, text: str, timeout: Optional[int] = None) -> bool:
        """
        Validate field by locator, check if editable and send text.
        
        Args:
            locator: Tuple of (By, value)
            text: Text to enter in the field
            timeout: Optional timeout override
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            timeout = timeout or self.default_timeout
            attempts_remaining = 2
            last_error: Optional[Exception] = None
            while attempts_remaining > 0:
                attempts_remaining -= 1
                try:
                    # Wait for overlays like 'Setting up' to disappear before interacting
                    self.smart_wait.wait_for_overlays_to_disappear(timeout=min(max(12, timeout or 0), 12))
                    field = self.smart_wait.until_element_present(locator, timeout)
                    
                    # Check if field is enabled
                    if not field.is_enabled():
                        print(f"Field {locator} is not editable")
                        return False
                    
                    # Ensure clickable and bring into view
                    self.smart_wait.until_element_clickable(locator, timeout)
                    try:
                        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", field)
                    except Exception:
                        pass
                    
                    # Try clicking, retry if intercepted
                    try:
                        field.click()
                    except Exception as click_err:
                        # Wait overlays then JS-click
                        self.smart_wait.wait_for_overlays_to_disappear(timeout=10)
                        try:
                            self.driver.execute_script("arguments[0].click();", field)
                        except Exception:
                            last_error = click_err
                            continue
                    
                    # Wait for stability and input
                    self.smart_wait.until_element_stable(locator, stability_time=0.2)
                    try:
                        field.clear()
                    except Exception:
                        try:
                            field.send_keys(Keys.CONTROL + 'a')
                            field.send_keys(Keys.DELETE)
                        except Exception:
                            pass
                    try:
                        field.send_keys(text)
                    except Exception:
                        # Fast JS fallback
                        try:
                            self.driver.execute_script("arguments[0].value = arguments[1]; arguments[0].dispatchEvent(new Event('input', {bubbles: true}));", field, text)
                        except Exception:
                            raise
                    
                    # Verify value contains the typed text (best-effort)
                    try:
                        value = field.get_attribute('value') or ''
                        if text not in value:
                            # Try once more to set via JS
                            try:
                                self.driver.execute_script("arguments[0].value = arguments[1];", field, text)
                            except Exception:
                                pass
                    except Exception:
                        pass
                    
                    print(f"Successfully filled field {locator} with text: {text}")
                    return True
                except Exception as e:
                    last_error = e
                    # Short pause before retry
                    time.sleep(0.3)
                    continue
            
            if last_error:
                print(f"Error handling field {locator}: {str(last_error)}")
            return False
        except Exception as e:
            print(f"Error handling field {locator}: {str(e)}")
            return False
    
    def click_button(self, xpath: str, timeout: Optional[int] = None) -> bool:
        """
        Click button by xpath with enhanced reliability.
        
        Args:
            xpath: XPath of the button
            timeout: Optional timeout override
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            button_locator = (By.XPATH, xpath)
            return self.click_element(button_locator, timeout)
        except Exception as e:
            print(f"Failed to click button {xpath}: {e}")
            return False


# Convenience functions for backward compatibility
def wait_for_element_clickable(driver: WebDriver, locator: tuple, timeout: int = 10):
    """Convenience function for waiting for clickable element."""
    return SmartWait(driver, timeout).until_element_clickable(locator, timeout)


def wait_for_page_load(driver: WebDriver, timeout: int = 30):
    """Convenience function for waiting for page load."""
    return SmartWait(driver, timeout).until_page_loaded(timeout)


def replace_sleep_with_wait(driver: WebDriver, original_sleep_time: float = 1.0):
    """
    Replacement for time.sleep() calls - waits for page to be stable.
    
    Args:
        driver: WebDriver instance
        original_sleep_time: Original sleep time (for reference only)
        
    Note:
        This function provides a smarter alternative to time.sleep()
        by waiting for the page to be in a stable state.
    """
    smart_wait = SmartWait(driver)
    try:
        # Wait for page to be loaded and stable
        smart_wait.until_page_loaded(timeout=5)
        smart_wait.until_ajax_complete(timeout=5)
    except TimeoutException:
        # Fallback to minimal wait if conditions can't be verified
        time.sleep(min(original_sleep_time, 1.0))