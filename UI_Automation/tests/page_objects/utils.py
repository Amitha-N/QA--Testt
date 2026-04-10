from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.common.exceptions import (
    TimeoutException, 
    ElementNotInteractableException, 
    StaleElementReferenceException,
    NoSuchElementException,
    WebDriverException,
    ElementClickInterceptedException
)
import logging
import time

logger = logging.getLogger(__name__)

class SeleniumHelpers:
    """Utility class containing generic Selenium actions and helper functions."""
    
    def __init__(self, driver, default_timeout=15):
        """Initialize the helper with a webdriver instance and default timeout.
        
        Args:
            driver: Selenium WebDriver instance
            default_timeout (int): Default timeout in seconds for wait operations
        """
        self.driver = driver
        self.default_timeout = default_timeout
        self.wait = WebDriverWait(self.driver, self.default_timeout)

    def wait_for_element(self, locator, timeout=None, condition=EC.presence_of_element_located):
        """Wait for an element to be present/visible/clickable.
        
        Args:
            locator (tuple): Locator tuple (By.XX, 'value')
            timeout (int): Optional timeout override
            condition: Expected condition from selenium.webdriver.support.expected_conditions
            
        Returns:
            WebElement if found, None otherwise
        """
        timeout = timeout or self.default_timeout
        try:
            element = WebDriverWait(self.driver, timeout).until(condition(locator))
            return element
        except TimeoutException:
            logger.error(f"Timeout waiting for element: {locator}")
            return None

    def click_element(self, locator, timeout=None, use_js=False):
        """Click an element with various retry strategies.
        
        Args:
            locator (tuple): Locator tuple (By.XX, 'value')
            timeout (int): Optional timeout override
            use_js (bool): Whether to use JavaScript click as fallback
            
        Returns:
            bool: True if click successful, False otherwise
        """
        try:
            element = self.wait_for_element(locator, timeout, EC.element_to_be_clickable)
            if not element:
                return False

            if use_js:
                self.driver.execute_script("arguments[0].click();", element)
            else:
                try:
                    element.click()
                except (ElementClickInterceptedException, ElementNotInteractableException):
                    # Fallback to JS click if regular click fails
                    self.driver.execute_script("arguments[0].click();", element)
            
            return True
        except Exception as e:
            logger.error(f"Failed to click element {locator}: {str(e)}")
            return False

    def enter_text(self, locator, text, timeout=None, clear_first=True):
        """Enter text into an input field.
        
        Args:
            locator (tuple): Locator tuple (By.XX, 'value')
            text (str): Text to enter
            timeout (int): Optional timeout override
            clear_first (bool): Whether to clear field before entering text
            
        Returns:
            bool: True if text entered successfully, False otherwise
        """
        try:
            element = self.wait_for_element(locator, timeout)
            if not element:
                return False

            if clear_first:
                element.clear()
            element.send_keys(text)
            return True
        except Exception as e:
            logger.error(f"Failed to enter text in element {locator}: {str(e)}")
            return False

    def select_dropdown_item(self, trigger_locator, item_text, dropdown_locator=None, timeout=None):
        """Select an item from a dropdown list.
        
        Args:
            trigger_locator (tuple): Locator for dropdown trigger element
            item_text (str): Text of item to select
            dropdown_locator (tuple): Optional locator for dropdown container
            timeout (int): Optional timeout override
            
        Returns:
            bool: True if item selected successfully, False otherwise
        """
        try:
            # Click trigger to open dropdown
            if not self.click_element(trigger_locator, timeout):
                return False

            # Wait for dropdown if locator provided
            if dropdown_locator:
                if not self.wait_for_element(dropdown_locator, timeout):
                    return False

            # Find and click item by text
            item_xpath = f"//*[contains(text(), '{item_text}')]"
            item_locator = (By.XPATH, item_xpath)
            return self.click_element(item_locator, timeout, use_js=True)

        except Exception as e:
            logger.error(f"Failed to select dropdown item {item_text}: {str(e)}")
            return False

    def wait_for_text(self, locator, text, timeout=None):
        """Wait for element to contain specific text.
        
        Args:
            locator (tuple): Locator tuple (By.XX, 'value')
            text (str): Text to wait for
            timeout (int): Optional timeout override
            
        Returns:
            bool: True if text found, False otherwise
        """
        timeout = timeout or self.default_timeout
        try:
            return bool(WebDriverWait(self.driver, timeout).until(
                EC.text_to_be_present_in_element(locator, text)
            ))
        except TimeoutException:
            return False

    def is_element_present(self, locator, timeout=5):
        """Check if element is present in DOM.
        
        Args:
            locator (tuple): Locator tuple (By.XX, 'value')
            timeout (int): Optional timeout override
            
        Returns:
            bool: True if element is present, False otherwise
        """
        try:
            return bool(self.wait_for_element(locator, timeout))
        except:
            return False

    def wait_for_element_to_disappear(self, locator, timeout=None):
        """Wait for element to become invisible or be removed from DOM.
        
        Args:
            locator (tuple): Locator tuple (By.XX, 'value')
            timeout (int): Optional timeout override
            
        Returns:
            bool: True if element disappeared, False otherwise
        """
        timeout = timeout or self.default_timeout
        try:
            return bool(WebDriverWait(self.driver, timeout).until(
                EC.invisibility_of_element_located(locator)
            ))
        except TimeoutException:
            return False

    def switch_to_frame(self, frame_locator, timeout=None):
        """Switch to iframe safely.
        
        Args:
            frame_locator (tuple): Locator tuple (By.XX, 'value')
            timeout (int): Optional timeout override
            
        Returns:
            bool: True if switch successful, False otherwise
        """
        try:
            frame = self.wait_for_element(frame_locator, timeout)
            if not frame:
                return False
            self.driver.switch_to.frame(frame)
            return True
        except Exception as e:
            logger.error(f"Failed to switch to frame {frame_locator}: {str(e)}")
            return False

    def switch_to_default_content(self):
        """Switch back to default content from iframe."""
        try:
            self.driver.switch_to.default_content()
            return True
        except Exception as e:
            logger.error(f"Failed to switch to default content: {str(e)}")
            return False

    def scroll_into_view(self, element):
        """Scroll element into viewport.
        
        Args:
            element: WebElement to scroll into view
            
        Returns:
            bool: True if scroll successful, False otherwise
        """
        try:
            self.driver.execute_script("arguments[0].scrollIntoView(true);", element)
            return True
        except Exception as e:
            logger.error(f"Failed to scroll element into view: {str(e)}")
            return False

    def get_element_text(self, locator, timeout=None):
        """Get text of an element safely.
        
        Args:
            locator (tuple): Locator tuple (By.XX, 'value')
            timeout (int): Optional timeout override
            
        Returns:
            str: Element text if found, None otherwise
        """
        element = self.wait_for_element(locator, timeout)
        if element:
            return element.text.strip()
        return None

    def wait_for_page_load(self, timeout=None):
        """Wait for page load to complete.
        
        Args:
            timeout (int): Optional timeout override
            
        Returns:
            bool: True if page loaded, False otherwise
        """
        timeout = timeout or self.default_timeout
        try:
            return bool(WebDriverWait(self.driver, timeout).until(
                lambda driver: driver.execute_script("return document.readyState") == "complete"
            ))
        except TimeoutException:
            return False 