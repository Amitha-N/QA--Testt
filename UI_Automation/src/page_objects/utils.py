from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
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
import traceback
from datetime import datetime, timedelta
from .base_page import UserProfile

logger = logging.getLogger(__name__)

class SeleniumHelpers(UserProfile):
    """Utility class containing generic Selenium actions and helper functions."""
    
    def __init__(self, driver, default_timeout=15):
        """Initialize the helper with a webdriver instance and default timeout.
        
        Args:
            driver: Selenium WebDriver instance
            default_timeout (int): Default timeout in seconds for wait operations
        """
        super().__init__(driver)  # Initialize UserProfile parent class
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
            # Wait for any loading overlays to disappear first
            self.wait_for_loading_overlay_to_disappear()
            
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
            self.click_element(item_locator, timeout, use_js=True)
            return True

        except Exception as e:
            logger.error(f"Failed to select dropdown item {item_text}: {str(e)}")
            return False

    def select_dropdown_item_by_text(self, trigger_xpath, item_text, dropdown_xpath=None, timeout=None):
        """Select an item from a dropdown using XPath strings.
        
        Args:
            trigger_xpath (str): XPath string for dropdown trigger element
            item_text (str): Text of item to select
            dropdown_xpath (str): Optional XPath string for dropdown container
            timeout (int): Optional timeout override
            
        Returns:
            bool: True if item selected successfully, False otherwise
        """
        try:
            trigger_locator = (By.XPATH, trigger_xpath)
            print(f"Looking for dropdown trigger: {trigger_xpath}")
            
            # Click trigger to open dropdown
            trigger_element = self.wait_for_element(trigger_locator, timeout)
            if not trigger_element:
                print(f"ERROR: Could not find dropdown trigger element: {trigger_xpath}")
                return False
            
            print(f"Found trigger element, clicking to open dropdown...")
            if not self.click_element(trigger_locator, timeout):
                print(f"ERROR: Failed to click dropdown trigger")
                return False
            
            print(f"Dropdown trigger clicked successfully")
            
            # Wait a moment for dropdown to open
            import time
            time.sleep(1)

            # Determine which XPath to use for finding dropdown options
            if dropdown_xpath:
                # Use the provided xpath directly - it should point to the option elements
                options_xpath = dropdown_xpath
                print(f"Using provided dropdown options XPath: {options_xpath}")
            else:
                # Find all visible elements on page if no specific dropdown xpath provided
                options_xpath = "//*"
                print(f"No dropdown xpath provided, searching all visible elements")

            # Get all dropdown options using find_elements
            print(f"Finding all dropdown options...")
            options = self.driver.find_elements(By.XPATH, options_xpath)
            print(f"Found {len(options)} total elements")
            
            # Iterate through options to find matching text
            matching_found = False
            for idx, option in enumerate(options):
                try:
                    option_text = option.text.strip()
                    if option_text:  # Only log non-empty text
                        print(f"  Option {idx}: '{option_text}'")
                    if option_text and item_text in option_text:
                        print(f"Found matching option at index {idx}: '{option_text}'")
                        # Click the matching option
                        option.click()
                        print(f"Successfully clicked option '{option_text}'")
                        matching_found = True
                        return True
                except Exception as e:
                    # Skip elements that can't be accessed
                    continue
            
            # If we get here, no match was found
            if not matching_found:
                print(f"ERROR: Could not find dropdown item with text '{item_text}'")
                print(f"Searched {len(options)} options")
            return False

        except Exception as e:
            print(f"Exception in select_dropdown_item_by_text: {str(e)}")
            logger.error(f"Failed to select dropdown item {item_text}: {str(e)}")
            return False

    def click_button(self, xpath, timeout=None):
        """Click a button using XPath string.
        
        Args:
            xpath (str): XPath string for button element
            timeout (int): Optional timeout override
            
        Returns:
            bool: True if click successful, False otherwise
        """
        button_locator = (By.XPATH, xpath)
        return self.click_element(button_locator, timeout)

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
    def validate_and_fill_field(self, locator, text):
        """
        Validate field by locator, check if editable and send text
        Args:
            locator: Tuple of (By, value)
            text: Text to enter in the field
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            field = self.wait.until(EC.presence_of_element_located(locator))
            
            # Check if field is enabled
            if not field.is_enabled():
                print(f"Field {locator} is not editable")
                return False
            
            # Wait for any loading overlays to disappear
            self.wait_for_loading_overlay_to_disappear()
                
            # Click the field to focus it
            field.click()
            field.clear()
            # Send new text
            field.send_keys(text)
            print(f"Successfully filled field {locator} with text: {text}")
            return True
            
        except Exception as e:
            print(f"Error handling field {locator}: {str(e)}")
            return False
            
    def wait_for_loading_overlay_to_disappear(self, timeout=10):
        """Wait for loading overlay to disappear"""
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.invisibility_of_element_located((By.XPATH, "//div[@class='loading']"))
            )
            return True
        except:
            return True  # Continue if no loading overlay found
    
    def _handle_save_modal_if_present(self, timeout=3):
        """
        Check if a modal with overlay appears after creating a new option,
        and click the Save button if present.
        
        Args:
            timeout: How long to wait for the modal to appear
        """
        try:
            # Check if overlay-background is present (indicates modal is open)
            print("Checking for modal/overlay...")
            overlay = WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ".overlay-background, div[class*='overlay']"))
            )
            print("Modal overlay detected, looking for Save button...")
            
            # Small wait for modal to fully render
            time.sleep(0.5)
            
            # Try to find and click the Save button with multiple selectors
            save_button_xpaths = [
                "//button[contains(text(), 'Save')]",
                "//button[contains(., 'Save')]",
                "//button[@type='submit']",
            ]
            
            for xpath in save_button_xpaths:
                try:
                    save_button = WebDriverWait(self.driver, 1).until(
                        EC.element_to_be_clickable((By.XPATH, xpath))
                    )
                    print(f"Found Save button, clicking...")
                    self.driver.execute_script("arguments[0].click();", save_button)
                    print("Clicked Save button")
                    
                    # Wait for modal to close
                    WebDriverWait(self.driver, 5).until(
                        EC.invisibility_of_element_located((By.CSS_SELECTOR, ".overlay-background"))
                    )
                    print("Modal closed successfully")
                    time.sleep(0.5)
                    return  # Success, exit method
                    
                except TimeoutException:
                    continue  # Try next selector
            
            # If no Save button worked, try Escape key
            print("No Save button found, trying Escape key...")
            from selenium.webdriver.common.keys import Keys
            self.driver.find_element(By.TAG_NAME, 'body').send_keys(Keys.ESCAPE)
            time.sleep(0.5)
            print("Sent Escape key")
                    
        except TimeoutException:
            # No modal appeared - this is normal for existing options
            print("No modal appeared (option likely already existed)")
        except Exception as e:
            print(f"Error handling modal: {e}")
        
    def create_option_in_dropdown(self, input_xpath, options_xpath, option_text: str) -> bool:
        """
        Select an option from a dropdown, or create it if it doesn't exist.
        Types text first, then checks if option exists or needs to be created.
        
        Args:
            input_xpath: XPath of the input field
            options_xpath: XPath of the dropdown options
            option_text: Text of the option to select or create
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Wait for any loading overlays to disappear first
            self.wait_for_loading_overlay_to_disappear()
            
            print(f"Attempting to interact with React Select control: {input_xpath}")
            
            # Find and click the React Select control
            input_locator = (By.XPATH, input_xpath)
            input_field = self.wait_for_element(input_locator, timeout=10)
            if not input_field:
                print(f"Could not find React Select control: {input_xpath}")
                return False
            
            print(f"Found React Select control, clicking and typing '{option_text}'...")
            
            # Click the control to focus it
            try:
                input_field.click()
                print(f"Successfully clicked React Select control")
            except Exception as click_err:
                print(f"Regular click failed, trying JavaScript click: {click_err}")
                self.driver.execute_script("arguments[0].click();", input_field)
                print(f"JavaScript click executed")
            
            # Wait a moment for the control to become ready
            time.sleep(0.5)
            
            # Find the actual input element within the React Select control
            print(f"Looking for input element inside React Select control...")
            actual_input = None
            
            try:
                # Try to find input within the control
                actual_input = input_field.find_element(By.XPATH, ".//input")
                print(f"Found input element within control")
            except:
                try:
                    # Alternative: find any visible input that's not hidden
                    actual_input = self.driver.find_element(By.XPATH, "//input[not(@type='hidden') and not(@disabled)]")
                    print(f"Found visible input element as fallback")
                except:
                    print(f"Could not find input element, using control element")
                    actual_input = input_field
            
            # Type the text to filter/search options
            print(f"Typing '{option_text}' into input element...")
            try:
                # Focus the input and type
                self.driver.execute_script("arguments[0].focus();", actual_input)
                actual_input.clear()
                actual_input.send_keys(option_text)
                print(f"Successfully typed '{option_text}'")
            except Exception as type_err:
                print(f"Error typing: {type_err}")
                # Fallback: try sending keys character by character
                try:
                    actual_input.clear()
                    for char in option_text:
                        actual_input.send_keys(char)
                        time.sleep(0.05)
                    print(f"Successfully typed '{option_text}' character by character")
                except Exception as char_err:
                    print(f"Character-by-character typing also failed: {char_err}")
                    return False
            
            # Wait for dropdown to appear
            print(f"Waiting for dropdown options to appear...")
            time.sleep(1)  # Wait for dropdown to populate
            
            # Check what options appeared
            try:
                options = self.driver.find_elements(By.XPATH, options_xpath)
                print(f"Found {len(options)} dropdown options after typing")
                
                for i, option in enumerate(options):
                    option_text_found = option.text.strip()
                    print(f"  Option {i+1}: '{option_text_found}'")
                    
                    # Check if this is an exact match (existing option)
                    if option_text_found.lower() == option_text.strip().lower():
                        print(f"Found exact match, selecting existing option...")
                        try:
                            option.click()
                        except Exception as click_err:
                            print(f"Regular option click failed, trying JavaScript: {click_err}")
                            self.driver.execute_script("arguments[0].click();", option)
                        print(f"Selected existing option: '{option_text}'")
                        return True
                    
                    # Check if this is a "Create" option (contains our text)
                    if "create" in option_text_found.lower() and option_text.lower() in option_text_found.lower():
                        print(f"Found 'Create' option, clicking to create new option...")
                        try:
                            option.click()
                        except Exception as click_err:
                            print(f"Regular create click failed, trying JavaScript: {click_err}")
                            self.driver.execute_script("arguments[0].click();", option)
                        print(f"Created new option via 'Create' button: '{option_text}'")
                        # Handle modal if it appears
                        self._handle_save_modal_if_present()
                        return True
                
                # If no exact match or create option found, press Enter to create
                print(f"No exact match or create option found, pressing Enter to create...")
                actual_input.send_keys(Keys.ENTER)
                time.sleep(0.5)
                print(f"Pressed Enter to create option: '{option_text}'")
                # Handle modal if it appears
                self._handle_save_modal_if_present()
                return True
                
            except Exception as e:
                print(f"Error accessing dropdown options: {e}")
                # Fallback: just press Enter
                print(f"Fallback: pressing Enter to create option...")
                if actual_input:
                    actual_input.send_keys(Keys.ENTER)
                else:
                    input_field.send_keys(Keys.ENTER)
                time.sleep(0.5)
                # Handle modal if it appears
                self._handle_save_modal_if_present()
                return True

        except Exception as e:
            logger.error(f"Failed to select/create dropdown option '{option_text}': {e}")
            return False
        

    def toggle_switch(self, toggle_name, enable=True, timeout=10):
        """
        Toggle a switch on or off.
        
        Args:
            toggle_name (str): Name of the toggle from toggle_locators
            enable (bool): True to enable, False to disable
            timeout (int): Maximum time to wait for elements
            
        Returns:
            bool: True if toggle was successful, False otherwise
        """
        try:
            if toggle_name not in self.toggle_locators:
                print(f"Toggle '{toggle_name}' not found in locators")
                return False
                
            toggle_locator = self.toggle_locators[toggle_name]
            
            # Wait for toggle element
            toggle_element = WebDriverWait(self.driver, timeout).until(
                EC.element_to_be_clickable(toggle_locator)
            )
            
            # Scroll element into view
            self.driver.execute_script("arguments[0].scrollIntoView(true);", toggle_element)
            time.sleep(0.5)
            
            # Check current state
            current_state = self._get_toggle_state(toggle_element)
            
            # Click only if state needs to change
            if current_state != enable:
                toggle_element.click()
                time.sleep(0.5)
                
                # Verify state changed
                new_state = self._get_toggle_state(toggle_element)
                if new_state == enable:
                    action = "enabled" if enable else "disabled"
                    print(f"Successfully {action} toggle: {toggle_name}")
                    return True
                else:
                    print(f"Failed to change toggle state for: {toggle_name}")
                    return False
            else:
                action = "enabled" if enable else "disabled"
                print(f"Toggle '{toggle_name}' already {action}")
                return True
                
        except TimeoutException:
            print(f"Timeout waiting for toggle '{toggle_name}'")
            return False
        except Exception as e:
            print(f"Error toggling switch: {str(e)}")
            return False

    def _get_toggle_state(self, toggle_element):
        """
        Get the current state of a toggle element.
        
        Args:
            toggle_element: WebElement of the toggle
            
        Returns:
            bool: True if toggle is on/enabled, False otherwise
        """
        try:
            # Check for different toggle implementations
            tag_name = toggle_element.tag_name.lower()
            
            if tag_name == 'input' and toggle_element.get_attribute('type') == 'checkbox':
                # Checkbox implementation
                return toggle_element.is_selected()
            elif 'toggle' in toggle_element.get_attribute('class', '') or tag_name == 'button':
                # Button/custom toggle implementation
                classes = toggle_element.get_attribute('class', '')
                # Common classes for enabled state: 'active', 'on', 'enabled', 'checked'
                return any(cls in classes.lower() for cls in ['active', 'on', 'enabled', 'checked'])
            else:
                # Try to check aria attributes
                aria_checked = toggle_element.get_attribute('aria-checked')
                if aria_checked:
                    return aria_checked.lower() == 'true'
                    
                # Fallback: check for data attributes
                data_checked = toggle_element.get_attribute('data-checked')
                if data_checked:
                    return data_checked.lower() == 'true'
                    
                # Default fallback
                return False
                
        except Exception as e:
            print(f"Error getting toggle state: {str(e)}")
            return False
    def verify_toggle_state(self, toggle_name, expected_state, timeout=5):
        """
        Verify that a toggle is in the expected state.
        
        Args:
            toggle_name (str): Name of the toggle
            expected_state (bool): Expected state (True=enabled, False=disabled)
            timeout (int): Maximum time to wait
            
        Returns:
            bool: True if verification passed, False otherwise
        """
        try:
            if toggle_name not in self.toggle_locators:
                return False
                
            toggle_locator = self.toggle_locators[toggle_name]
            toggle_element = WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located(toggle_locator)
            )
            
            current_state = self._get_toggle_state(toggle_element)
            return current_state == expected_state
            
        except Exception as e:
            print(f"Error verifying toggle state: {str(e)}")
            return False
    def verify_dropdown_options_list(self, dropdown_locator, option_locator, expected_options_list, timeout=10):
        """
        Verify that a dropdown contains all expected options.
        
        Args:
            dropdown_locator (tuple): Locator for the dropdown trigger element (By.XX, 'value')
            option_locator (tuple): Locator for the dropdown options (By.XX, 'value') 
            expected_options_list (list): List of expected option texts
            timeout (int): Maximum time to wait for elements
            
        Returns:
            bool: True if all expected options are found, False otherwise
        """
        method_name = "verify_dropdown_options_list"
        print(f"[{method_name}] Verifying dropdown options: {expected_options_list}")
        
        try:
            # Convert string locators to tuples if needed
            if isinstance(dropdown_locator, str):
                dropdown_locator = (By.XPATH, dropdown_locator)
            if isinstance(option_locator, str):
                option_locator = (By.XPATH, option_locator)
                
            # Wait for and click dropdown trigger
            dropdown_element = WebDriverWait(self.driver, timeout).until(
                EC.element_to_be_clickable(dropdown_locator)
            )
            
            # Scroll element into view
            self.driver.execute_script("arguments[0].scrollIntoView(true);", dropdown_element)
            time.sleep(0.5)
            
            dropdown_element.click()
            print(f"[{method_name}] Dropdown opened")
            
            # Wait for options to appear and get all option elements
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located(option_locator)
            )
            
            # Get all option elements
            option_elements = self.driver.find_elements(*option_locator)
            print(f"[{method_name}] Found {len(option_elements)} dropdown options")
            
            # Extract option texts
            actual_options = []
            for option in option_elements:
                try:
                    text = option.text.strip()
                    if text:  # Only add non-empty texts
                        actual_options.append(text)
                except StaleElementReferenceException:
                    continue
                except Exception as e:
                    print(f"[{method_name}] Error reading option text: {e}")
                    
            print(f"[{method_name}] Actual options: {actual_options}")
            
            # Close dropdown by clicking trigger again or pressing escape
            try:
                dropdown_element.click()
                print(f"[{method_name}] Dropdown closed")
            except Exception:
                # If dropdown click fails, try pressing escape
                from selenium.webdriver.common.keys import Keys
                try:
                    self.driver.find_element(By.TAG_NAME, 'body').send_keys(Keys.ESCAPE)
                    print(f"[{method_name}] Dropdown closed with ESC")
                except Exception:
                    print(f"[{method_name}] Could not close dropdown")
            
            # Verify all expected options are present
            missing_options = []
            for expected_option in expected_options_list:
                found = False
                for actual_option in actual_options:
                    if expected_option.lower().strip() in actual_option.lower().strip():
                        found = True
                        break
                if not found:
                    missing_options.append(expected_option)
            
            if missing_options:
                print(f"[{method_name}] Missing options: {missing_options}")
                return False
            else:
                print(f"[{method_name}] All expected options found!")
                return True
                
        except TimeoutException:
            print(f"[{method_name}] Timeout waiting for dropdown or options")
            return False
        except Exception as e:
            print(f"[{method_name}] Error verifying dropdown options: {str(e)}")
            return False

    def get_dropdown_options_list(self, dropdown_locator, option_locator, timeout=10):
        """
        Get all available options from a dropdown.
        
        Args:
            dropdown_locator (tuple): Locator for the dropdown trigger element
            option_locator (tuple): Locator for the dropdown options
            timeout (int): Maximum time to wait for elements
            
        Returns:
            list: List of option texts, empty list if error
        """
        method_name = "get_dropdown_options_list"
        
        try:
            # Convert string locators to tuples if needed
            if isinstance(dropdown_locator, str):
                dropdown_locator = (By.XPATH, dropdown_locator)
            if isinstance(option_locator, str):
                option_locator = (By.XPATH, option_locator)
                
            # Open dropdown
            dropdown_element = WebDriverWait(self.driver, timeout).until(
                EC.element_to_be_clickable(dropdown_locator)
            )
            dropdown_element.click()
            
            # Get all options
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located(option_locator)
            )
            
            option_elements = self.driver.find_elements(*option_locator)
            option_texts = []
            
            for option in option_elements:
                try:
                    text = option.text.strip()
                    if text:
                        option_texts.append(text)
                except Exception:
                    continue
            
            # Close dropdown
            try:
                dropdown_element.click()
            except Exception:
                from selenium.webdriver.common.keys import Keys
                self.driver.find_element(By.TAG_NAME, 'body').send_keys(Keys.ESCAPE)
            
            print(f"[{method_name}] Retrieved {len(option_texts)} options: {option_texts}")
            return option_texts
            
        except Exception as e:
            print(f"[{method_name}] Error getting dropdown options: {str(e)}")
            return []
    def validate_status_message(self, expected_message: str, timeout: int = 6, partial_match: bool = True) -> bool:
        try:
            print("Checking for 'Saving...' or 'Updating settings...' status...")
            WebDriverWait(self.driver, 2).until(
                EC.text_to_be_present_in_element(self.STATUS_MESSAGE_CONTAINER, "Saving..." or "Updating settings...")
            )
            print("'Saving...' detected.")
            WebDriverWait(self.driver, 4).until(
                EC.invisibility_of_element_located(self.STATUS_MESSAGE_CONTAINER)
            )
            print("'Saving...' or 'Updating settings...' disappeared.")
        except TimeoutException:
            print("'Saving...' or 'Updating settings...' status not found or disappeared too fast — continuing...")

        print(f"Waiting for final status message containing: '{expected_message}'")
        try:
            WebDriverWait(self.driver, timeout).until(
                lambda d: self.status_message_exists(expected_message, partial_match)
            )
            print("✅ Expected final status message found.")
            return True
        except TimeoutException:
            print(f"❌ Final status message not found within {timeout} seconds.")
            self.take_screenshot('validate_status_message_timeout.png')
            return False

    def status_message_exists(self, expected_message: str, partial_match: bool) -> bool:
        try:
            element = self.driver.find_element(*self.STATUS_MESSAGE_CONTAINER)
            text = element.text.strip()
            if expected_message in text if partial_match else expected_message == text:
                print(f"✅ Expected message found: '{expected_message}'")
                return True
            else: 
                print(f"❌ Expected message not found: '{expected_message}'")
                return False
        except NoSuchElementException:
            return False
        
    def search_profile(self, search_text: str, profile_name: str, timeout: int = 10) -> bool:
            """
            Search for a profile by name and open it.
            Returns True if the profile page is successfully opened, else False.
            """
            try:
                wait = WebDriverWait(self.driver, timeout)

                # Add small wait to ensure page is stable
                time.sleep(2)
                
                # Locate and enter text in search input
                search_field = wait.until(
                    EC.element_to_be_clickable((By.XPATH, "//*[@class='search-input-wrapper']/input | //*[@class='ai-notetaker-calls-list-filters-header-search']/input | //*[contains(@placeholder, 'Search jobs...')]"))
                )
                search_field.clear()
                search_field.send_keys(search_text)

                # Wait for the candidate name to appear and click it
                name_element = wait.until(
                    EC.element_to_be_clickable((By.XPATH, f"//*[contains(text(), '{profile_name}')]"))
                )
                # Use JavaScript click to avoid stale element issues
                self.driver.execute_script("arguments[0].click();", name_element)

                # Verify page title or header contains the profile name
                if wait.until(EC.title_contains(profile_name)):
                    print(f"Profile '{profile_name}' successfully opened.")
                    return True
                else:
                    print(f"Profile '{profile_name}' not found.")
                    return False

            except StaleElementReferenceException:
                print(f" Stale element encountered, retrying search for profile '{profile_name}'")
                # Retry once more
                try:
                    search_field = wait.until(
                        EC.visibility_of_element_located((By.XPATH, "//*[@class='search-input-wrapper']/input | //*[@class='ai-notetaker-calls-list-filters-header-search']/input | //*[contains(@placeholder, 'Search jobs...')]"))
                    )
                    search_field.clear()
                    search_field.send_keys(search_text)
                    
                    name_element = wait.until(
                        EC.visibility_of_element_located((By.XPATH, f"//*[contains(text(), '{profile_name}')]"), timeout=10))
                    self.driver.execute_script("arguments[0].click();", name_element)
                    
                    if wait.until(EC.title_contains(profile_name)):
                        print(f"Profile '{profile_name}' successfully opened on retry.")
                        return True
                    else:
                        return False
                except Exception as e:
                    print(f" Error on retry searching profile '{profile_name}': {str(e)}")
                    self.take_screenshot('search_profile_error.png')
                    return False
            except Exception as e:
                print(f" Error searching profile '{profile_name}': {str(e)}")
                self.take_screenshot('search_profile_error.png')
                return False
    def select_date(self, date_input_locator=None, timeout=10, offset_days: int = 0):
        """
        Select today's date (or a date offset by `offset_days`) in the date picker.
        Returns True if successful, False otherwise.
        """
        try:
            wait = WebDriverWait(self.driver, timeout)

            # Resolve locator
            locator = date_input_locator or (By.XPATH, "//input[@placeholder='Date']")

            # Get target date (today + offset)
            target_date = datetime.today() + timedelta(days=offset_days)
            target_str = target_date.strftime("%-d %b, %Y")  # e.g., "20 August, 2025"

            logger.info(f"📅 Selecting date using locator: {locator}, offset_days={offset_days}")

            # Click date input to open picker
            date_input = wait.until(EC.element_to_be_clickable(locator))
            date_input.click()
            wait.until(EC.visibility_of_element_located((By.CLASS_NAME, "react-datepicker")))

            # Click target day button
            day_button = wait.until(
                EC.element_to_be_clickable((By.XPATH, f"//div[contains(@class,'react-datepicker__day') and text()='{target_date.day}']"))
            )
            day_button.click()

            # Verify date (accept both ordinal and non-ordinal formats)
            input_value = (date_input.get_attribute("value") or "").strip()

            def _normalize_date(val: str) -> str:
                # Lowercase, drop commas, trim spaces
                cleaned = val.lower().replace(",", " ")
                # Remove ordinal suffixes from day numbers (st, nd, rd, th)
                cleaned = (
                    cleaned.replace("st ", " ")
                    .replace("nd ", " ")
                    .replace("rd ", " ")
                    .replace("th ", " ")
                )
                # Collapse multiple spaces
                cleaned = " ".join(cleaned.split())
                return cleaned

            expected_variants = [
                target_date.strftime("%-d %b, %Y"),
                target_date.strftime("%-d %b %Y"),
                target_date.strftime("%d %b, %Y"),
                target_date.strftime("%d %b %Y"),
            ]
            norm_actual = _normalize_date(input_value)
            norm_expected = {_normalize_date(v) for v in expected_variants}

            if norm_actual in norm_expected:
                logger.info(f"✅ Date field shows (accepted): {input_value}")
                return True

            # Final fallback: try parsing after normalization
            try:
                parsed = datetime.strptime(norm_actual, "%d %b %Y")
                parsed_expected = datetime.strptime(
                    _normalize_date(target_date.strftime("%d %b %Y")), "%d %b %Y"
                )
                if parsed.date() == parsed_expected.date():
                    logger.info(f"✅ Date field parsed correctly: {input_value}")
                    return True
            except Exception:
                pass

            logger.error(
                f"❌ Date mismatch. Expected one of {expected_variants}, got '{input_value}'"
            )
            return False

        except TimeoutException as te:
            logger.error(f"❌ Timeout selecting date: {str(te)}")
            self.take_screenshot('select_date_timeout.png')
        except NoSuchElementException as nse:
            logger.error(f"❌ Element not found: {str(nse)}")
            self.take_screenshot('select_date_element_not_found.png')
        except Exception as e:
            logger.error(f"❌ Unexpected error selecting date: {str(e)}")
            self.take_screenshot('select_date_unexpected_error.png')
        return False

    def select_time(self, timeout=10):
        """
        Select start time (now + 10 minutes).
        Verify end time auto-updates to start time + 60 minutes.
        If dropdown fails, fallback to manual entry with JS clearing.
        Returns True if successful, False otherwise.
        """
        try:
            wait = WebDriverWait(self.driver, timeout)
            today = datetime.today()
            
            # Calculate expected times
            expected_start = (today + timedelta(minutes=10)).strftime("%I:%M %p").lstrip("0")
            expected_end = (today + timedelta(minutes=70)).strftime("%I:%M %p").lstrip("0")
            
            # Click start time input
            time_input = wait.until(EC.element_to_be_clickable((By.XPATH, '//input[@placeholder="Start time"]')))
            time_input.click()
            
            time_selected = False
            try:
                wait.until(EC.visibility_of_element_located((By.CLASS_NAME, "react-datepicker__time-list")))
                time_options = self.driver.find_elements(By.XPATH, '//*[@class="react-datepicker__time-list"]/li')
                
                for option in time_options:
                    if expected_start in option.text:
                        option.click()
                        time_selected = True
                        print(f"✅ Selected start time from dropdown: {expected_start}")
                        break
            except TimeoutException:
                print("⚠ Time list not visible, falling back to manual entry")
            
            # Fallback: manual entry with JS clearing
            if not time_selected:
                time_input.click()  # Focus the input
                self.driver.execute_script("""
                    var input = arguments[0];
                    var length = input.value.length;
                    for (var i = 0; i < length; i++) {
                        input.value = input.value.slice(0, -1);  // remove last char
                        input.dispatchEvent(new KeyboardEvent('keydown', {key: 'Backspace', bubbles: true}));
                        input.dispatchEvent(new KeyboardEvent('keyup', {key: 'Backspace', bubbles: true}));
                        input.dispatchEvent(new Event('input', { bubbles: true }));
                    }
                    input.dispatchEvent(new Event('change', { bubbles: true }));
                """, time_input)
                time_input.send_keys(expected_start)
                print(f"✍️ Entered start time manually: {expected_start}")
            
            # Verify start time
            final_start = time_input.get_attribute("value").strip()
            if final_start == expected_start:
                print(f"✅ Final start time confirmed: {final_start}")
            else:
                print(f"⚠ Mismatch in start time. Expected '{expected_start}', got '{final_start}'")
            
            # Verify end time auto-update (+60 mins)
            end_time_input = wait.until(EC.visibility_of_element_located((By.XPATH, '//input[@placeholder="End time"]')))
            final_end = end_time_input.get_attribute("value").strip()
            
            if expected_end in final_end:
                print(f"✅ End time auto-updated correctly: {final_end}")
                return True
            else:
                print(f"❌ Expected end time '{expected_end}', but got '{final_end}'")
                return False
                
        except TimeoutException as te:
            print(f"❌ Timeout selecting time: {str(te)}")
            self.take_screenshot('select_time_timeout.png')
        except NoSuchElementException as nse:
            print(f"❌ Element not found: {str(nse)}")
            self.take_screenshot('select_time_element_not_found.png')
        except Exception as e:
            print(f"❌ Unexpected error selecting time: {str(e)}")
            self.take_screenshot('select_time_unexpected_error.png')
        return False

    def select_date_and_time(self, timeout=10):
        """
        Select today's date and a start time (now + 10 minutes).
        Verify end time auto-updates to start time + 60 minutes.
        This is a convenience method that calls select_date() and select_time().
        """
        if not self.select_date(timeout):
            return False
        return self.select_time(timeout)

            
    def perform_schedule_tab_actions(self, driver, candidate_page, schedule_title):
            """
            Perform actions on the Schedule tab.
            """
            print("\n--- Interacting with Schedule Tab ---")

            schedule_title_field = (By.XPATH, "//*[@class='title-input']")
            schedule_notes_iframe = (By.ID, "schedule-container_ifr")
            schedule_notes_body = (By.ID, "tinymce")

            candidate_page = CandidatesPage(driver)
            try:
                # Navigate to schedule tab
                assert candidate_page.click_and_validate_button(
                    candidate_page.SCHEDULE_TAB_BUTTON, 'Schedule', 'Schedule Tab Button'
                ), "Failed to navigate to schedule tab"

                # --- Robust schedule title handling ---
                for attempt in range(2):
                    if candidate_page.validate_and_fill_field(schedule_title_field, schedule_title):
                        entered_text = driver.find_element(*schedule_title_field).get_attribute("value").strip()
                        if entered_text == schedule_title.strip():
                            print(f"✅ Successfully filled {schedule_title_field} with: {entered_text}")
                            break
                        else:
                            print(f"⚠️ Title mismatch (got '{entered_text}'), retrying...")
                            time.sleep(1)
                    else:
                        print(f"⚠️ Attempt {attempt+1} to fill title failed")
                else:
                    raise Exception(f"Failed to reliably fill schedule title '{schedule_title}'")

                # Select date/time
                assert self.select_date_and_time(10), "Failed to select date and time"

                # Fill notes
                assert candidate_page.fill_text_area(
                    schedule_notes_iframe,
                    schedule_notes_body,
                    'Hi \n This is automated test schedule notes. \n Thanks'
                ), "Failed to fill schedule notes text area"

                # Save event
                assert candidate_page.click_and_validate_button(
                    candidate_page.SAVE_EVENT_BUTTON, 'Save event', 'Save Event Button'
                ), "Failed to save event"

                print("✅ Schedule event saved successfully.")
                time.sleep(4)  # wait for form reset
                print("⏳ Waiting for form to be in clean state after save...")

            except Exception as tab_e:
                print(f"❌ Error during Schedule Tab interaction: {tab_e}")
                candidate_page.take_screenshot('schedule_tab_interaction_error.png')
                assert False, f"Schedule tab failed: {str(tab_e)}"
            finally:
                try:
                    driver.switch_to.default_content()
                    print("↩️ Switched back to default content after Schedule tab.")
                except Exception:
                    print("⚠️ Could not switch back after Schedule tab (might be okay).")

    
    def _get_toggle_state(self, event_row, expected_status):
        """
        Determine toggle state robustly from data-toggle-enabled.
        """
        try:
            toggle_element = event_row.find_element(By.XPATH, ".//*[@data-toggle-enabled]")
            attr_value = toggle_element.get_attribute("data-toggle-enabled")
            if attr_value is not None:
                clean_value = attr_value.strip().lower()
                if clean_value in ["true", "false"]:
                    # Convert boolean expected_status to string for comparison
                    expected_str = str(expected_status).lower() if isinstance(expected_status, bool) else expected_status
                    attr_state = clean_value == expected_str
                    print(f"🔎 data-toggle-enabled = '{clean_value}', interpreted as {attr_state}")
                    return attr_state
                else:
                    print(f"⚠️ Unexpected data-toggle-enabled value: {attr_value}")
        except Exception as e:
            print(f"⚠️ data-toggle-enabled attribute not found: {e}")

        return None


    def validate_bot_joining_status(self, driver, title_text,expected_status, timeout=10):
        """
        Validate bot joining status toggle for a specific event title.
        """
        try:
            events = driver.find_elements(By.XPATH, "//*[@class='upcoming-meetings-list-item-event-title']")
            
            for event in events:
                if title_text in event.text.strip():
                    print(f"✅ Found event: {event.text}")

                    # Go up to the parent row container
                    event_row = event.find_element(
                        By.XPATH, "./ancestor::div[contains(@class,'upcoming-meetings-list-item')]"
                    )

                    actual_status = self._get_toggle_state(event_row, expected_status)

                    if actual_status is None:
                        print("❌ Could not determine toggle state!")
                        self.take_screenshot("bot_joining_status_not_determined.png")
                        return False

                    print(f"🔎 Toggle state = {actual_status} (expected {expected_status})")

                    if actual_status == expected_status:
                        print(f"✅ Toggle status matched expectation")
                        return True
                    else:
                        print(f"❌ Toggle mismatch! Expected {expected_status}, got {actual_status}")
                        self.take_screenshot("bot_joining_status_toggle_mismatch.png")
                        return False

            print(f"❌ No event found with title: {title_text}")
            self.take_screenshot("bot_joining_status_event_not_found.png")
            return False

        except Exception as e:
            print(f"❌ Error validating bot joining status: {str(e)}")
            self.take_screenshot("bot_joining_status_validation_error.png")
            return False
