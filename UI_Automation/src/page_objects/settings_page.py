from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import (
    TimeoutException, NoSuchElementException, ElementClickInterceptedException,
    ElementNotInteractableException, StaleElementReferenceException
)
import time
import traceback
import logging
from typing import Optional, List, Dict, Union
from functools import wraps
from selenium.webdriver import ActionChains
from .base_page import UserProfile
from ..utils.locator_utils import CommonLocators
import re  # Added missing import for regular expressions
from urllib.parse import urlparse


class SettingsPageConfig:
    """Configuration constants for Settings Page - Optimized for speed"""
    # Timeouts - aggressively optimized for performance
    DEFAULT_TIMEOUT = 3  # Reduced from 8 to 5 seconds
    SHORT_TIMEOUT = 2   # Reduced from 3 to 2 seconds
    LONG_TIMEOUT = 4
    DRAG_DROP_TIMEOUT = 4  # Reduced from 10 to 6 seconds
    FORM_TIMEOUT = 3    # New: specific timeout for form operations
    
    # Retry settings
    MAX_RETRIES = 1  # Reduced from 2 to 1 for faster execution
    
    # Wait times - minimized
    ANIMATION_WAIT = 0.04
    FORM_SETTLE_WAIT = 0.02
    CLICK_DELAY = 0.1  # New: minimal delay between clicks
    
    # Valid entity tabs
    VALID_ENTITY_TABS = ['Candidate', 'Job', 'Contact', 'Company', 'Deal', 'Placement', 'Job Candidate']
    
    # Success messages
    SUCCESS_MESSAGES = [
        'Successfully updated',
        'Custom field created successfully',
        'Custom field saved successfully',
        'Custom field deleted successfully',
        'Category deleted successfully',
        'Field created successfully',
        'Field saved successfully',
        'Custom fields rank updated successfully',
        'Field moved successfully',
        'Custom field moved successfully',
        'Category renamed successfully'
    ]


def retry_on_failure(max_attempts=3, exceptions=(StaleElementReferenceException, ElementClickInterceptedException)):
    """Decorator for retry logic on specific exceptions."""
    def decorator(func):
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            for attempt in range(max_attempts):
                try:
                    return func(self, *args, **kwargs)
                except exceptions as e:
                    if attempt == max_attempts - 1:
                        self.logger.error(f"Failed after {max_attempts} attempts in {func.__name__}: {e}")
                        raise
                    self.logger.warning(f"Attempt {attempt + 1} failed in {func.__name__}: {e}")
                    time.sleep(1)  # Brief pause before retry
            return None
        return wrapper
    return decorator


class SettingsPage(UserProfile):

    def __init__(self, driver):
        super().__init__(driver)
        self.config = SettingsPageConfig()
        self.logger = logging.getLogger(self.__class__.__name__)

    # Standardized wait methods
    def _wait_for_element(self, locator, timeout: Optional[int] = None, condition=EC.element_to_be_clickable, description: str = ""):
        """Standardized wait for a single element with configurable condition."""
        timeout = timeout or self.config.DEFAULT_TIMEOUT
        try:
            element = WebDriverWait(self.driver, timeout).until(condition(locator))
            self.logger.debug(f"Found element: {description or locator}")
            return element
        except TimeoutException:
            self.logger.error(f"Element not found within {timeout}s: {description or locator}")
            self.take_screenshot(f"element_not_found_{description or 'unknown'}.png")
            raise

    def _wait_for_elements(self, locator, timeout: Optional[int] = None, description: str = ""):
        """Wait for multiple elements with DOM refresh awareness."""
        timeout = timeout or self.config.DEFAULT_TIMEOUT
        try:
            elements = WebDriverWait(self.driver, timeout).until(
                EC.presence_of_all_elements_located(locator)
            )
            self.logger.debug(f"Found {len(elements)} elements: {description or locator}")
            return elements
        except TimeoutException:
            self.logger.error(f"Elements not found within {timeout}s: {description or locator}")
            self.take_screenshot(f"elements_not_found_{description or 'unknown'}.png")
            raise

    def _wait_for_dom_stability(self, timeout: int = 1):  # Reduced from 3 to 1 second
        """Wait for DOM to stabilize after dynamic updates."""
        import time
        start_time = time.time()
        last_count = 0
        stable_checks = 0
        
        while time.time() - start_time < timeout:
            try:
                # Count elements that indicate page is loaded
                current_count = len(self.driver.find_elements(By.XPATH, "//*[@class='rf-cf-name' or @class='rf-category-title']"))
                if current_count > 0 and current_count == last_count:
                    stable_checks += 1
                    # Only need 2 consecutive stable checks instead of continuous waiting
                    if stable_checks >= 2:
                        return True
                else:
                    stable_checks = 0  # Reset counter if count changes
                
                last_count = current_count
                time.sleep(0.1)  # Reduced polling interval from 0.2 to 0.1
            except:
                pass
        return False

    def _refresh_page_context(self):
        """Smart page refresh - only when needed for DOM stability."""
        try:
            # First try to wait for DOM stability
            if self._wait_for_dom_stability(1):
                return True
            
            # If DOM not stable, do a targeted refresh
            self.logger.debug("DOM unstable, performing targeted refresh")
            current_url = self.driver.current_url
            self.driver.get(current_url)
            return self._wait_for_dom_stability(3)
        except Exception as e:
            self.logger.warning(f"Refresh context failed: {e}")
            return False

    def _wait_for_text_in_element(self, locator, text: str, timeout: Optional[int] = None, description: str = ""):
        """Wait for specific text to appear in an element."""
        timeout = timeout or self.config.DEFAULT_TIMEOUT
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.text_to_be_present_in_element(locator, text)
            )
            self.logger.debug(f"Text '{text}' found in element: {description or locator}")
            return True
        except TimeoutException:
            self.logger.error(f"Text '{text}' not found in element within {timeout}s: {description or locator}")
            return False

    @retry_on_failure(max_attempts=2)  # Reduced max attempts for faster execution
    def _safe_click(self, element, description: str = "element"):
        """Safe click with multiple strategies and retry logic."""
        try:
            # Ensure element is in view and clickable
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
            # Minimal wait - only if element needs to settle
            if not element.is_enabled():
                time.sleep(self.config.FORM_SETTLE_WAIT)
            
            element.click()
            self.logger.debug(f"Successfully clicked {description}")
            
        except ElementClickInterceptedException:
            self.logger.debug(f"Click intercepted for {description}, trying JavaScript click")
            self.driver.execute_script("arguments[0].click();", element)
            
        except Exception as e:
            self.logger.error(f"Failed to click {description}: {e}")
            raise

    def _safe_send_keys(self, element, text: str, description: str = "element", clear_first: bool = True):
        """Safe text input with error handling."""
        try:
            if clear_first:
                element.clear()
            element.send_keys(text)
            self.logger.debug(f"Successfully sent keys '{text}' to {description}")
        except Exception as e:
            self.logger.error(f"Failed to send keys to {description}: {e}")
            raise

    def refresh_and_navigate_to_custom_fields(self):
        """Refresh the page and navigate back to custom fields section."""
        try:
            self.logger.debug("Refreshing page and navigating to custom fields")
            self.driver.refresh()
            # Wait for page to be ready instead of fixed sleep
            WebDriverWait(self.driver, self.config.DEFAULT_TIMEOUT).until(
                lambda driver: driver.execute_script("return document.readyState") == "complete"
            )
            self._navigate_to_custom_fields()
            return True
        except Exception as e:
            self.logger.error(f"Failed to refresh and navigate: {e}")
            return False

    # Locators
    Custom_fields_BUTTON = (By.XPATH, "//*[@id='main-content-wrapper-id']/div/div/div[1]/ul/li[15]")
    # Rare fallback when base URL cannot be parsed; must be a plain (By, str) for _wait_for_element
    SETTINGS_BUTTON = (By.CSS_SELECTOR, "a[data-testid='settings'], a[href*='settings']")
    candidate_tab = (
        By.XPATH,
        "//div[contains(@class,'rf-custom-fields-tabs-container')]"
        "//div[contains(@class,'tabs-name-wrapper')][normalize-space()='Candidate']",
    )
    job_tab = (By.XPATH, "//div[contains(text(),'Job')]")
    contact_tab = (By.XPATH, "//div[contains(text(),'Contact')]")
    company_tab = (By.XPATH, "//div[contains(text(),'Company')]")
    deal_tab = (By.XPATH, "//div[contains(text(),'Deal')]")
    placement_tab = (By.XPATH, "//div[contains(text(),'Placement')]")
    job_candidate_tab = (
        By.XPATH,
        "//div[contains(@class,'rf-custom-fields-tabs-container')]"
        "//div[contains(@class,'tabs-name-wrapper')][normalize-space()='Job Candidate']",
    )
    name_input = (By.CSS_SELECTOR, "input[placeholder='Enter a field name']")
    field_type_dropdown = (By.XPATH, "//*[@id='rfCustomFieldEditMode']/div/div[1]/div[2]/div/div/div[2]/div")
    field_type_option = lambda self, text: (By.XPATH, f"//div[@id='react-select-4-listbox']//div[contains(text(),'{text}')]")
    save_button = (By.XPATH, "//button[contains(text(),'Save')]")
    # Add/edit custom field footer (Button text may live in a child node).
    CUSTOM_FIELD_FORM_SAVE = (
        By.XPATH,
        "//div[@id='rfCustomFieldEditMode']//button[@data-testid='save-button']",
    )
    CUSTOM_FIELD_FORM_SAVE_ALT = (
        By.XPATH,
        "//div[@data-testid='rf-add-edit-custom-field-container']//button[@data-testid='save-button']",
    )
    STATUS_MESSAGE_CONTAINER = (By.XPATH, "//*[contains(@class, 'status-container')]/p")

    # Updated locators for single/multi-select input
    single_multi_input = (By.CSS_SELECTOR, ".rf-custom-field-edit-options-container input[id^='react-select-'][id$='-input']")
    add_parent_child_btn = (By.XPATH, "//*[contains(@class,'add-new-parent-child-field')]")
    parent_inputs = (By.XPATH, "//input[@placeholder='Parent Name']")
    child_inputs = (By.XPATH, "//div[contains(@class,'parent-child')]//input[contains(@id,'react-select')]")

    def get_create_button_locator(self, entity_tab: str):
        """Get the create button locator based on entity tab."""
        button_text = f"{entity_tab} field"
        return (By.XPATH, f"//button[contains(text(),'{button_text}')]")

    def safe_wait_clickable(self, locator, desc: str):
        """Legacy method - use _wait_for_element instead for new code."""
        return self._wait_for_element(locator, timeout=self.config.SHORT_TIMEOUT, description=desc)
    
    def _fast_click_if_available(self, locator, description: str, fallback_timeout: int = None) -> bool:
        """Try to click element immediately if available, otherwise wait with fallback timeout."""
        try:
            # First try to find and click immediately (0.1s timeout)
            element = WebDriverWait(self.driver, 0.1).until(
                EC.element_to_be_clickable(locator)
            )
            self._safe_click(element, description)
            self.logger.debug(f"Fast click successful for {description}")
            return True
        except TimeoutException:
            # Element not immediately available, use standard wait
            if fallback_timeout is None:
                fallback_timeout = self.config.SHORT_TIMEOUT
            self.logger.debug(f"Fast click failed for {description}, using standard wait")
            element = self._wait_for_element(locator, timeout=fallback_timeout, description=description)
            self._safe_click(element, description)
            return True

    def _try_click_by_locator(
        self, locator, description: str, timeout: Optional[int] = None
    ) -> bool:
        timeout = timeout or self.config.LONG_TIMEOUT
        try:
            el = WebDriverWait(self.driver, timeout).until(
                EC.element_to_be_clickable(locator)
            )
            self._safe_click(el, description)
            return True
        except Exception:
            try:
                el = WebDriverWait(self.driver, min(timeout, 8)).until(
                    EC.presence_of_element_located(locator)
                )
                self.driver.execute_script(
                    "arguments[0].scrollIntoView({block:'center'});", el
                )
                self.driver.execute_script("arguments[0].click();", el)
                return True
            except Exception:
                return False

    def _parse_base_url(self) -> Optional[str]:
        u = self.driver.current_url
        if u and "://" in u:
            return u.split("/")[0] + "//" + u.split("/")[2]
        return None

    def _open_custom_fields_sidebar(self) -> bool:
        """Settings left nav: Custom fields is a <button> under ``nav[data-testid=rf-settings-nav]`` (not an <a>)."""
        try:
            li = WebDriverWait(self.driver, 9).until(
                EC.presence_of_element_located(
                    (
                        By.CSS_SELECTOR,
                        "nav[data-testid='rf-settings-nav'] li[data-settings-tab-key='custom-fields']",
                    )
                )
            )
            self.driver.execute_script(
                "arguments[0].scrollIntoView({block:'center'});", li
            )
            time.sleep(self.config.FORM_SETTLE_WAIT)
        except Exception:
            pass

        try:
            label = self.driver.find_element(
                By.XPATH,
                "//nav[@data-testid='rf-settings-nav']//span[contains(@class,'rf-settings-tab__label')][normalize-space()='Custom fields']",
            )
            self.driver.execute_script(
                "arguments[0].scrollIntoView({block:'center'});", label
            )
            time.sleep(self.config.FORM_SETTLE_WAIT)
        except Exception:
            pass

        locators = (
            (
                By.XPATH,
                "//nav[@data-testid='rf-settings-nav']//span[contains(@class,'rf-settings-tab__label')][normalize-space()='Custom fields']/ancestor::button[1]",
            ),
            (
                By.XPATH,
                "//span[contains(@class,'rf-settings-tab__label')][normalize-space()='Custom fields']/ancestor::button[1]",
            ),
            (
                By.CSS_SELECTOR,
                "nav[data-testid='rf-settings-nav'] li[data-settings-tab-key='custom-fields'] button",
            ),
            (
                By.XPATH,
                "//nav[@data-testid='rf-settings-nav']//li[@data-settings-tab-key='custom-fields']//button",
            ),
            (
                By.XPATH,
                "//nav[@data-testid='rf-settings-nav']//button[.//span[contains(normalize-space(.),'Custom fields')]]",
            ),
        )
        for loc in locators:
            if self._try_click_by_locator(loc, "custom fields sidebar", timeout=12):
                return True

        try:
            el = CommonLocators.CUSTOM_FIELDS_BUTTON.find_element(self.driver, timeout=8)
            self._safe_click(el, "custom fields (SmartLocator)")
            return True
        except Exception as exc:
            self.logger.debug("SmartLocator custom fields failed: %s", exc)

        for loc in (
            (By.CSS_SELECTOR, "a[data-testid='custom-fields']"),
            (By.CSS_SELECTOR, "a[href*='custom-fields']"),
            (By.XPATH, "//a[contains(@href,'custom-fields')]"),
            (By.XPATH, "//nav//a[normalize-space()='Custom fields']"),
            (By.XPATH, "//ul//li//a[contains(normalize-space(.),'Custom fields')]"),
            self.Custom_fields_BUTTON,
        ):
            if self._try_click_by_locator(loc, "custom fields sidebar", timeout=10):
                return True
        return False

    def _open_settings_from_shell(self) -> bool:
        """Header / nav settings entry (SmartLocator + explicit locators)."""
        try:
            el = CommonLocators.SETTINGS_BUTTON.find_element(self.driver, timeout=8)
            self._safe_click(el, "open settings (SmartLocator)")
            return True
        except Exception as exc:
            self.logger.debug("SmartLocator settings failed: %s", exc)

        locators = (
            (By.CSS_SELECTOR, "a.settings-icon"),
            (By.XPATH, "//a[contains(@class,'settings-icon')]"),
            (By.XPATH, "//a[@href='/settings']"),
            (By.XPATH, "//header//a[contains(@href,'/settings')][not(contains(@href,'custom-fields'))]"),
            CommonLocators.SETTINGS_GEAR_CLICKABLE,
            self.SETTINGS_BUTTON,
        )
        for loc in locators:
            if self._try_click_by_locator(loc, "open settings", timeout=8):
                return True
        return False

    def _navigate_to_custom_fields(self):
        """Navigate to the custom fields section if not already there (sidebar XPath, no URL jump)."""
        try:
            current_url = self.driver.current_url
            self.logger.info(f"Starting navigation from: {current_url}")

            if "/settings" in current_url and "custom-fields" in current_url:
                self.logger.info("Already on custom fields page")
                return

            if "/settings" not in current_url:
                self.logger.info("Opening Settings from app shell via XPath")
                if self._open_settings_from_shell():
                    WebDriverWait(self.driver, 12).until(
                        lambda d: "/settings" in d.current_url
                    )
                else:
                    base_url = self._parse_base_url()
                    if not base_url:
                        raise TimeoutException(
                            "Could not open Settings (no shell match, no base URL)"
                        )
                    self.logger.warning(
                        "Settings header click failed; opening %s/settings#custom-fields",
                        base_url,
                    )
                    self.driver.get(f"{base_url}/settings#custom-fields")
                    WebDriverWait(self.driver, 12).until(
                        lambda d: d.execute_script("return document.readyState")
                        == "complete"
                    )
            else:
                self.logger.info("Already on settings URL")

            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "nav[data-testid='rf-settings-nav']")
                )
            )

            if "custom-fields" not in self.driver.current_url:
                self.logger.info("Opening Custom fields via XPath")
                if not self._open_custom_fields_sidebar():
                    base_url = self._parse_base_url()
                    if base_url:
                        self.logger.warning(
                            "Custom fields sidebar click failed; opening %s/settings#custom-fields",
                            base_url,
                        )
                        self.driver.get(f"{base_url}/settings#custom-fields")
                        WebDriverWait(self.driver, 10).until(
                            lambda d: d.execute_script("return document.readyState")
                            == "complete"
                        )
                    if "custom-fields" not in self.driver.current_url:
                        raise TimeoutException(
                            "Could not open Custom fields (sidebar and URL fallback)"
                        )

            wait_timeout = max(self.config.LONG_TIMEOUT, 8)
            WebDriverWait(self.driver, wait_timeout).until(
                lambda driver: "custom-fields" in driver.current_url
                or len(
                    driver.find_elements(
                        By.CSS_SELECTOR,
                        "[data-testid*='custom-field'], .custom-field",
                    )
                )
                > 0
            )

        except Exception as e:
            self.logger.error(f"Navigation to custom fields failed: {e}")
            raise

    def _select_entity_tab(self, entity_tab: str):
        """Select the appropriate entity tab."""
        # Get the correct tab locator based on entity_tab
        tab_locator = getattr(self, f"{entity_tab.lower().replace(' ', '_')}_tab")
        
        try:
            # Try fast check for already selected tab first
            try:
                tab_elem = self.driver.find_element(*tab_locator)
                if "active" in tab_elem.get_attribute("class") or "selected" in tab_elem.get_attribute("class"):
                    self.logger.debug(f"Tab '{entity_tab}' is already selected, skipping click.")
                    return True
            except NoSuchElementException:
                pass  # Element not found immediately, will use fast click method
            
            # Use fast click method for tab selection
            self._fast_click_if_available(tab_locator, f"{entity_tab} tab")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to select entity tab '{entity_tab}': {e}")
            return False

    def _ensure_clean_state(self):
        """Ensure the page is in a clean state for field creation."""
        try:
            # Check if we're in any modal/form state and escape
            modals = self.driver.find_elements(By.XPATH, "//div[contains(@class, 'modal') or contains(@class, 'dialog')]")
            if modals:
                self.logger.debug("Found modal, attempting to close")
                # Try to close with escape key
                self.driver.find_element(By.TAG_NAME, 'body').send_keys(Keys.ESCAPE)
                time.sleep(self.config.ANIMATION_WAIT)
            
            # Look for any cancel/close buttons and click them
            close_buttons = self.driver.find_elements(By.XPATH, "//button[contains(text(), 'Cancel') or contains(text(), 'Close') or contains(@class, 'close')]")
            for btn in close_buttons[:1]:  # Only click the first one
                try:
                    if btn.is_displayed():
                        btn.click()
                        time.sleep(self.config.ANIMATION_WAIT)
                        break
                except:
                    continue
                    
            # Small wait to let any state changes settle
            time.sleep(self.config.FORM_SETTLE_WAIT)
            
        except Exception as e:
            self.logger.debug(f"State cleanup completed with minor issues: {e}")

    def _close_existing_forms(self):
        """Close any existing open forms."""
        try:
            close_button = WebDriverWait(self.driver, self.config.SHORT_TIMEOUT).until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Cancel')]"))
            )
            close_button.click()
            self.logger.debug("Closed existing form")
        except TimeoutException:
            self.logger.debug("No existing form to close")

    def _fill_field_name(self, field_name: Optional[str]):
        """Fill the field name input."""
        name_input = self.safe_wait_clickable(self.name_input, "Field name input")
        if field_name is not None:
            name_input.clear()
            name_input.send_keys(field_name)
        else:
            name_input.click()
            name_input.send_keys(Keys.TAB)  # trigger blur
            self.logger.debug("Field name is None, simulated blur to trigger validation")

    def _select_field_type(self, field_type: str):
        """Select field type from dropdown."""
        dropdown = self.safe_wait_clickable(self.field_type_dropdown, "Field type dropdown")
        try:
            dropdown.click()
        except ElementClickInterceptedException:
            self.logger.warning("Dropdown click was intercepted. Falling back to JavaScript click…")
            self.driver.execute_script("arguments[0].click();", dropdown)

        # Load & choose the requested field type
        options_xpath = "//div[contains(@class, '-option')]"
        options_list = []
        for _attempt in range(2):
            try:
                options_list = WebDriverWait(self.driver, self.config.DEFAULT_TIMEOUT).until(
                    EC.presence_of_all_elements_located((By.XPATH, options_xpath))
                )
                if options_list:
                    break
            except TimeoutException:
                self.logger.warning("Field-type options did not load, retrying click …")
                dropdown.click()

        if not options_list:
            self.logger.error("Field type options failed to load after retries.")
            return False

        # Select requested option
        for opt in options_list:
            if opt.text.strip() == field_type:
                opt.click()
                self.logger.debug(f"Selected field type: {field_type}")
                return True
        
        self.logger.error(f"Field type option '{field_type}' not found in available options!")
        return False

    def _handle_field_options(self, field_type: str, options: Optional[Union[List[str], Dict[str, List[str]]]]):
        """Handle field options based on field type."""
        self.logger.debug(f"Handling field options for type: '{field_type}', options: {options}")
        
        # Field types that require options input
        if field_type in ["Single-select", "Multi-select"] and options is not None:
            self.logger.debug(f"Processing {field_type} options")
            return self.enter_single_multi_options(options)
        elif field_type == "Parent-Child" and options is not None:
            self.logger.debug("Processing Parent-Child options")
            return self.enter_parent_child_options(options)
        
        # Field types that don't require options but need form settling time
        elif field_type in [
            "Text", "Number", "Date", "User", "Profile", "Phone", "Long Text",
            "Money", "Money Range", "Yes/No", "Date", "Short Text", "Rich Text"
        ]:
            self.logger.debug(f"Field type '{field_type}' selected, allowing form to settle")
            time.sleep(self.config.FORM_SETTLE_WAIT)  # Allow any UI changes to complete
            return True
        
        # Unknown field type - log warning but continue
        else:
            self.logger.warning(f"Unknown field type '{field_type}' - proceeding without special handling")
            time.sleep(self.config.FORM_SETTLE_WAIT)  # Safety wait
            return True

    def _click_custom_field_form_save(self) -> bool:
        """
        Click Save on the settings custom-field add/edit form.

        The app uses ``data-testid='save-button'`` inside ``#rfCustomFieldEditMode``.
        A global ``//button[contains(text(),'Save')]`` can miss the control (nested
        text) or click the wrong Save elsewhere on the page.
        """
        try:
            root = WebDriverWait(self.driver, self.config.LONG_TIMEOUT).until(
                EC.presence_of_element_located((By.ID, "rfCustomFieldEditMode"))
            )
            self.driver.execute_script(
                "arguments[0].scrollIntoView({block: 'end'});", root
            )
        except TimeoutException:
            self.logger.debug("rfCustomFieldEditMode not present; will still try save locators.")

        locators = (
            self.CUSTOM_FIELD_FORM_SAVE,
            self.CUSTOM_FIELD_FORM_SAVE_ALT,
            (
                By.XPATH,
                "//div[@id='rfCustomFieldEditMode']//button[contains(@class,'custom-field-save-btn')]",
            ),
            (
                By.XPATH,
                "//div[@id='rfCustomFieldEditMode']//button[.//text()[normalize-space()='Save']]",
            ),
        )
        for loc in locators:
            try:
                btn = WebDriverWait(self.driver, self.config.FORM_TIMEOUT).until(
                    EC.element_to_be_clickable(loc)
                )
                self.driver.execute_script(
                    "arguments[0].scrollIntoView({block: 'center'});", btn
                )
                try:
                    btn.click()
                except Exception:
                    self.driver.execute_script("arguments[0].click();", btn)
                self.logger.debug("Clicked custom-field form save: %s", loc)
                return True
            except TimeoutException:
                continue
        return False

    def _submit_form_and_validate(self, expected_error_message: Optional[str], field_name: Optional[str]) -> bool:
        """Submit the form and validate the result."""
        self.logger.debug("Attempting to click save button...")
        try:
            if not self._click_custom_field_form_save():
                self._fast_click_if_available(
                    self.save_button, "save button (global fallback)", self.config.FORM_TIMEOUT
                )

            self.logger.debug("Save button clicked successfully")
            
            # Wait for any "Saving..." or "Processing..." message to disappear
            try:
                WebDriverWait(self.driver, self.config.DEFAULT_TIMEOUT).until_not(
                    EC.text_to_be_present_in_element(
                        self.STATUS_MESSAGE_CONTAINER,
                        'Saving'
                    )
                )
            except TimeoutException:
                self.logger.debug("No 'Saving' message detected or it disappeared quickly")
            
        except Exception as e:
            self.logger.error(f"Failed to click save button: {str(e)}")
            self.take_screenshot("save_button_click_failed.png")
            return False

        # Check for expected error message (inline or global)
        if expected_error_message:
            return self._validate_expected_error(expected_error_message)
        
        # Wait for success message
        return self._validate_success_message(field_name)

    def _validate_expected_error(self, expected_error_message: str) -> bool:
        """Validate that expected error message appears."""
        try:
            # Wait for the status element that contains validation / error messages
            message_status = WebDriverWait(self.driver, self.config.DEFAULT_TIMEOUT).until(
                EC.presence_of_element_located(self.STATUS_MESSAGE_CONTAINER)
            )
            if message_status.text.strip() == expected_error_message:
                self.logger.info(f"Expected message found: '{expected_error_message}'")
                
                # Attempt to close the form if a Cancel button is still visible
                try:
                    cancel_button = WebDriverWait(self.driver, self.config.DEFAULT_TIMEOUT).until(
                        EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Cancel')]"))
                    )
                    cancel_button.click()
                    self.logger.debug("Cancel button clicked.")
                except TimeoutException:
                    self.logger.debug("Cancel button not present – assuming form already closed.")
                return True
            else:
                self.logger.debug(f"Actual status message text: '{message_status.text.strip()}' (expected '{expected_error_message}')")
                return False
          
        except TimeoutException:
            self.logger.error("Expected message NOT found when it should appear.")
            return False

    def _validate_success_message(self, field_name: Optional[str]) -> bool:
        """Validate that success message appears and handle cleanup."""
        # Multiple possible success messages for field creation
        success_messages = [
            'Successfully updated',
            'Custom field created successfully',
            'Custom field saved successfully', 
            'Field created successfully',
            'Successfully created',
            'Field saved successfully'
        ]
        
        # Try multiple times with different approaches
        for attempt in range(self.config.MAX_RETRIES):
            try:
                # First, try to find any status message
                status_elem = WebDriverWait(self.driver, self.config.LONG_TIMEOUT).until(
                    EC.presence_of_element_located(self.STATUS_MESSAGE_CONTAINER)
                )
                status_text = status_elem.text.strip()
                self.logger.debug(f"Attempt {attempt + 1}: Found status message: '{status_text}'")
                
                # Check if any success message pattern matches (case-insensitive)
                if any(msg.lower() in status_text.lower() for msg in success_messages):
                    self.logger.info(f"Custom field '{field_name}' created successfully.")
                    # Wait for DOM to stabilize after field creation
                    self._wait_for_dom_stability(1)
                    self._cleanup_after_success()
                    return True
                    
                # Check for generic "success" indicators
                if any(word in status_text.lower() for word in ['success', 'created', 'saved', 'updated']):
                    self.logger.info(f"Custom field '{field_name}' operation completed successfully (generic success detected).")
                    self._cleanup_after_success()
                    return True
                    
                # If no success detected, wait briefly and try again
                time.sleep(0.04)
                
            except TimeoutException:
                self.logger.debug(f"Attempt {attempt + 1}: No status message found, retrying...")
                # Try waiting briefly for slow operations
                time.sleep(0.03)
                continue

        # Toast text varies; list view + add CTA are reliable after save.
        if self._custom_field_save_success_dom_fallback(field_name):
            self._cleanup_after_success()
            return True

        self.logger.error(
            f"Success message not found after creating field '{field_name}' "
            f"despite {self.config.MAX_RETRIES} attempts"
        )
        return False

    def _custom_field_save_success_dom_fallback(self, field_name: Optional[str]) -> bool:
        """
        When status toasts are missed (timing/selector), infer success from the
        settings custom-fields UI: new field row and/or add-CTA with edit form closed.

        Modern UI uses ``button.rf-add-new-custom-field-button`` (e.g. "Candidate field"),
        not the legacy "Create custom field" label.
        """
        try:
            if field_name:
                try:
                    WebDriverWait(self.driver, 4).until(
                        lambda d: any(
                            e.is_displayed()
                            for e in d.find_elements(
                                By.XPATH,
                                f"//p[contains(@class,'rf-cf-name')][normalize-space()=\"{field_name}\"]",
                            )
                        )
                    )
                    self.logger.info(
                        "Custom field %r visible in settings list (DOM success).",
                        field_name,
                    )
                    return True
                except TimeoutException:
                    pass
        except Exception:
            pass

        try:
            add_ctas = self.driver.find_elements(
                By.CSS_SELECTOR, "button.rf-add-new-custom-field-button"
            )
            edit_shell = self.driver.find_elements(By.ID, "rfCustomFieldEditMode")
            edit_open = any(e.is_displayed() for e in edit_shell)
            if add_ctas and any(b.is_displayed() for b in add_ctas) and not edit_open:
                self.logger.info(
                    "Add-field CTA visible and add/edit form closed (DOM success)."
                )
                return True
        except Exception:
            pass

        try:
            legacy = self.driver.find_elements(
                By.XPATH, "//button[contains(text(), 'Create custom field')]"
            )
            if legacy and any(b.is_displayed() for b in legacy):
                self.logger.info("Legacy 'Create custom field' button visible (DOM success).")
                return True
        except Exception:
            pass

        return False

    def _cleanup_after_success(self):
        """Clean up form state after successful field creation."""
        try:
            # Try to close any open modals or forms gently
            close_buttons = self.driver.find_elements(By.XPATH, "//button[contains(@class, 'close') or contains(text(), '\u00d7') or contains(text(), 'Close') or contains(@class, 'cancel')]")
            for btn in close_buttons:
                try:
                    if btn.is_displayed() and btn.is_enabled():
                        btn.click()
                        self.logger.debug("Closed modal/form")
                        # Brief wait for modal close animation
                        time.sleep(self.config.ANIMATION_WAIT)
                        break  # Only close one modal at a time
                except Exception:
                    continue
            
            # Wait for DOM to properly reset after field creation
            WebDriverWait(self.driver, self.config.SHORT_TIMEOUT).until(
                lambda d: len(d.find_elements(By.CSS_SELECTOR, "button.rf-add-new-custom-field-button")) > 0
                or len(
                    d.find_elements(By.XPATH, "//button[contains(text(), 'Create custom field')]")
                )
                > 0
                or d.execute_script("return document.readyState") == "complete"
            )

            # Check if we're still in a form state and try to get back to main view
            try:
                create_buttons = self.driver.find_elements(
                    By.CSS_SELECTOR, "button.rf-add-new-custom-field-button"
                ) + self.driver.find_elements(
                    By.XPATH, "//button[contains(text(), 'Create custom field')]"
                )
                if not create_buttons:
                    # We might still be in form view, try to escape
                    try:
                        cancel_btn = self.driver.find_element(By.XPATH, "//button[contains(text(), 'Cancel')]")
                        if cancel_btn.is_displayed():
                            cancel_btn.click()
                            self.logger.debug("Clicked cancel to return to main view")
                    except:
                        # Try pressing Escape key as last resort
                        try:
                            self.driver.find_element(By.TAG_NAME, 'body').send_keys(Keys.ESCAPE)
                            self.logger.debug("Pressed Escape key to close form")
                        except:
                            pass
            except Exception:
                pass
                        
        except Exception as reset_error:
            self.logger.warning(f"Form reset error (non-critical): {reset_error}")

    def create_custom_field(
        self, 
        field_name: Optional[str], 
        field_type: Optional[str], 
        entity_tab: str, 
        options: Optional[Union[List[str], Dict[str, List[str]]]] = None, 
        category_name: Optional[str] = None, 
        expected_error_message: Optional[str] = None
    ) -> bool:
        self.logger.info(f"Creating custom field: {field_name} | Type: {field_type} | Tab: {entity_tab}")

        try:
            # Ensure clean state before starting
            self._ensure_clean_state()
            
            self._navigate_to_custom_fields()
           
            # Get the correct tab locator based on entity_tab
            self._select_entity_tab(entity_tab)
           
            # Close any existing form
            self._close_existing_forms()

            # Get the create button locator based on entity tab - optimized with fast click
            create_btn_locator = self.get_create_button_locator(entity_tab)
            self._fast_click_if_available(create_btn_locator, "Create custom field button")
            self._fill_field_name(field_name)

            # Determine if we need to interact with the field-type dropdown
            needs_type_selection = field_type is not None and str(field_type).strip() != ""

            if needs_type_selection:
                self._select_field_type(field_type)

                # Handle additional option inputs for specific field types
                if not self._handle_field_options(field_type, options):
                    # If the main goal is to surface a validation error (e.g. duplicate name),
                    # we can tolerate option-entry failure and still try to submit the form.
                    if expected_error_message:
                        self.logger.warning("Option entry failed but an error message is expected – continuing.")
                    else:
                        return False
            else:
                self.logger.debug("Field type is blank/None – skipping dropdown interaction.")

            # ---- end field type handling ----

            # Simple overlay handling - just remove it if it exists
            try:
                overlay = self.driver.find_element(By.CSS_SELECTOR, ".css-1kfdb0e")
                self.driver.execute_script("arguments[0].remove();", overlay)
            except:
                pass

            # Only create/select category if category_name is not None AND we don't expect an error
            if category_name is not None:
                assert self.create_custom_field_category(category_name), f"Failed to create category: {category_name}"
            else:
                    self.logger.debug("Category name is None, skipping category selection/creation")

            # Enhanced save button handling
            return self._submit_form_and_validate(expected_error_message, field_name)

        except Exception as e:
            self.logger.error(f"Error creating field '{field_name}': {e}")
            self.logger.error(f"Exception type: {type(e).__name__}")
            traceback.print_exc()
            return False

    def enter_single_multi_options(self, option_list: List[str]) -> bool:
        self.logger.debug(f"Adding options: {option_list}")

        if option_list is None:
            self.logger.debug("Option list is None, skipping input")
            return False

        for option_text in option_list:
            try:
                # Wait for the input element to be present and clickable
                option_input = WebDriverWait(self.driver, self.config.SHORT_TIMEOUT).until(
                    EC.element_to_be_clickable(self.single_multi_input)
                )
                option_input.send_keys(option_text)
                option_input.send_keys(Keys.ENTER)
                self.logger.debug(f"Added option: {option_text}")
            except Exception as e:
                self.logger.error(f"Failed to add option '{option_text}': {e}")
                self.logger.error(f"Exception type: {type(e).__name__}")
                traceback.print_exc()
                self.take_screenshot("enter_single_multi_options_failed.png")
                return False

        return True

    def enter_parent_child_options(self, parent_child_dict: Union[Dict[str, List[str]], str]) -> bool:
        """Add parent-child options for a custom field.
        
        Args:
            parent_child_dict: Dictionary where keys are parent names 
                            and values are lists of child names, or string for validation tests
            Example: {"Colors": ["Red", "Blue"], "Sizes": ["Small", "Large"]}
        """
        try:
            # Handle validation cases where a string is passed instead of dict
            if isinstance(parent_child_dict, str):
                self.logger.warning(f"Invalid parent_child_dict type: expected dict, got string '{parent_child_dict}'")
                return False
                
            if not isinstance(parent_child_dict, dict):
                self.logger.error(f"Invalid parent_child_dict type: expected dict, got {type(parent_child_dict)}")
                return False
                
            for idx, (parent, children) in enumerate(parent_child_dict.items()):
                # For first parent-child set, use existing fields
                if idx > 0:
                    # Click "Add" button for subsequent parent-child sets
                    add_btn = WebDriverWait(self.driver, 10).until(
                        EC.element_to_be_clickable(self.add_parent_child_btn)
                    )
                    try:
                        add_btn.click()
                    except ElementClickInterceptedException:
                        self.driver.execute_script("arguments[0].click();", add_btn)
                    time.sleep(0.5)  # Wait for new fields to be added
                
                # Get all parent input fields
                parent_fields = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_all_elements_located(self.parent_inputs)
                )
                
                # Use the last parent field (most recently added)
                parent_field = parent_fields[idx]
                parent_field.clear()
                parent_field.send_keys(parent)
                time.sleep(0.2)  # Small wait between parent and child inputs
                
                # Get all child input fields
                child_fields = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_all_elements_located(self.child_inputs)
                )
                
                # Use the corresponding child field
                child_field = child_fields[idx]
                
                # Enter each child option
                for child in children:
                    try:
                        # Clear any existing text
                        child_field.clear()
                        # Send the child option text
                        child_field.send_keys(child)
                        time.sleep(0.2)  # Wait briefly before Enter
                        child_field.send_keys(Keys.ENTER)
                        time.sleep(0.2)  # Wait for option to be accepted
                    except (StaleElementReferenceException, ElementNotInteractableException):
                        # If element becomes stale, refresh our reference
                        child_fields = WebDriverWait(self.driver, 10).until(
                            EC.presence_of_all_elements_located(self.child_inputs)
                        )
                        child_field = child_fields[idx]
                        child_field.send_keys(child)
                        child_field.send_keys(Keys.ENTER)
                
                self.logger.info(f"Added parent '{parent}' with children: {', '.join(children)}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to add parent-child options: {str(e)}")
            traceback.print_exc()
            self.take_screenshot("parent_child_options_error.png")
            return False
    
 
    def _dismiss_overlay(self):
            """Removes common blocking overlay if present."""
            try:
                overlay = self.driver.find_element(By.CSS_SELECTOR, ".css-1kfdb0e")
                self.driver.execute_script("arguments[0].remove();", overlay)
                self.logger.debug("Overlay removed.")
            except Exception:
                pass

    def delete_custom_field(self, field_name: str, category_name: str) -> bool:
        """Delete a custom field from a specific category."""
        self.logger.info(f"Deleting custom field '{field_name}' from category '{category_name}'")
        expected_success_message = 'Custom field deleted successfully'

        # Use a finite retry count to avoid an infinite loop
        for attempt in range(self.config.MAX_RETRIES):
            try:
                # Select the category
                category_elements = self._wait_for_elements(
                    (By.XPATH, "//*[@class='rf-category-title']"),
                    description="category titles"
                )
                
                target_category = None
                for category in category_elements:
                    if category.text.strip() == category_name:
                        target_category = category
                        break
                        
                if not target_category:
                    self.logger.warning(f"[Attempt {attempt+1}] Category '{category_name}' not found.")
                    return False
                
                # Check if category is already expanded by looking for visible wrappers
                parent_container = target_category.find_element(By.XPATH, "./ancestor::div[contains(@class, 'parent-container')]")
                try:
                    # Check if wrappers are already visible
                    visible_wrappers = parent_container.find_elements(By.XPATH, ".//div[contains(@class,'child-item-content-wrapper')]")
                    is_expanded = len(visible_wrappers) > 0
                except:
                    is_expanded = False
                
                # Only click if not already expanded (to avoid toggling/collapsing)
                if not is_expanded:
                    self.logger.debug(f"Category '{category_name}' is collapsed, expanding...")
                    self._dismiss_overlay()
                    self._safe_click(target_category, f"category '{category_name}'")
                    time.sleep(0.5)  # Wait for expand animation
                else:
                    self.logger.debug(f"Category '{category_name}' is already expanded, skipping click")

                # Wait for field wrappers with multiple selector strategies
                wrappers = []
                wrapper_selectors = [
                    # Primary selector
                    "//*[@class='child-item-content-wrapper default-border default-border-top']",
                    # Fallback selectors for different DOM states
                    "//*[contains(@class,'child-item-content-wrapper')]",
                    "//*[contains(@class,'rf-cf-name')]//ancestor::*[contains(@class,'wrapper')]",
                    # Last resort - any field container
                    "//*[contains(@class,'rf-cf-name')]//ancestor::div[contains(@class,'child')]"
                ]
                
                for wrapper_attempt in range(3):
                    for selector_idx, selector in enumerate(wrapper_selectors):
                        try:
                            self.logger.debug(f"Wrapper attempt {wrapper_attempt + 1}, selector {selector_idx + 1}")
                            wrappers = self._wait_for_elements(
                                (By.XPATH, selector),
                                timeout=self.config.SHORT_TIMEOUT,  # Shorter timeout per selector
                                description=f"field wrappers (selector {selector_idx + 1})"
                            )
                            if wrappers:
                                self.logger.debug(f"Found {len(wrappers)} wrappers with selector {selector_idx + 1}")
                                break
                        except TimeoutException:
                            continue
                    
                    if wrappers:
                        break
                        
                    if wrapper_attempt < 2:  # Don't refresh on last attempt
                        self.logger.warning(f"Wrapper attempt {wrapper_attempt + 1} failed, trying smart refresh...")
                        # Try smart refresh first
                        if not self._refresh_page_context():
                            # Fallback to full refresh if smart refresh fails
                            self.logger.debug("Smart refresh failed, using full refresh")
                            self.driver.refresh()
                            time.sleep(1)
                        # Re-navigate to custom fields
                        self._navigate_to_custom_fields()
                        # Re-click the category
                        category_elements = self._wait_for_elements(
                            (By.XPATH, "//*[@class='rf-category-title']"),
                            description="category titles"
                        )
                        for category in category_elements:
                            if category.text.strip() == category_name:
                                self._safe_click(category, f"category '{category_name}' (retry)")
                                break
                        
                if not wrappers:
                    self.logger.error("No field wrappers found after all retry attempts")
                    continue  # Continue to next main attempt

                field_found = False
                for wrapper in wrappers:
                    try:
                        label = wrapper.find_element(By.XPATH, ".//*[@class='rf-cf-name']")
                        # More precise field matching
                        if field_name.strip().lower() == label.text.strip().lower():
                            self.logger.info(f"[Attempt {attempt+1}] Found exact field match '{field_name}', proceeding to delete.")
                            field_found = True
                            # Scroll wrapper into view
                            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", wrapper)
                            time.sleep(self.config.FORM_SETTLE_WAIT)
                            
                            delete_icon = wrapper.find_element(By.CLASS_NAME, "custom-field-delete-icon")
                            self._safe_click(delete_icon, f"delete icon for field '{field_name}'")

                            # Confirm delete popup
                            popup_input = self._wait_for_element(
                                (By.XPATH, "//*[@id='main-content-wrapper-id']//input"),
                                timeout=self.config.LONG_TIMEOUT,
                                description="delete confirmation input"
                            )
                            popup_input.click()
                            self.driver.execute_script("arguments[0].focus();", popup_input)
                            popup_input.clear()
                            popup_input.send_keys("delete")
                            popup_input.send_keys(Keys.ENTER)

                            # Click delete button
                            delete_button = self._wait_for_element(
                                (By.XPATH, "//button[contains(text(),'Delete')]"),
                                timeout=self.config.LONG_TIMEOUT,
                                description="delete button"
                            )
                            delete_button.click()

                            # Smart delete verification - wait for DOM to update
                            self._wait_for_dom_stability(1)
                            
                            try:
                                # Quick check: is field gone from DOM? (reduced timeout)
                                WebDriverWait(self.driver, self.config.SHORT_TIMEOUT).until_not(
                                    EC.presence_of_element_located((By.XPATH, f".//*[@class='rf-cf-name' and contains(text(), '{field_name}')]")))
                                self.logger.info(f"[Attempt {attempt+1}] Field '{field_name}' is no longer present in the DOM. Assuming delete succeeded.")
                                return True
                            except TimeoutException:
                                # If not gone, check for success message quickly
                                try:
                                    WebDriverWait(self.driver, 1).until(
                                        EC.presence_of_element_located((By.XPATH, f"//*[contains(text(), '{expected_success_message}')]"))
                                    )
                                    self.logger.info(f"[Attempt {attempt+1}] Field '{field_name}' deleted successfully (success message found).")
                                    return True
                                except TimeoutException:
                                    self.logger.debug(f"[Attempt {attempt+1}] Delete verification failed, will retry if attempts remain.")
                            
                            # If we successfully deleted, exit the wrapper loop
                            break

                    except StaleElementReferenceException:
                        self.logger.warning(f"[Attempt {attempt+1}] Stale element detected inside wrapper. Retrying...")
                        break  # Break inner loop to retry outer loop
                    except Exception as inner_e:
                        self.logger.error(f"[Attempt {attempt+1}] Unexpected error in wrapper: {inner_e}")
                        self.take_screenshot("delete_block_error.png")
                        traceback.print_exc()
                        return False

                # Check if field was found and processed
                if not field_found:
                    # Log available fields for debugging
                    available_fields = []
                    for wrapper in wrappers:
                        try:
                            label = wrapper.find_element(By.XPATH, ".//*[@class='rf-cf-name']")
                            available_fields.append(label.text.strip())
                        except:
                            pass
                    self.logger.warning(f"[Attempt {attempt+1}] Field '{field_name}' not found. Available fields: {available_fields}")
                    
                    # If this is the last attempt of the main loop, return False
                    if attempt == self.config.MAX_RETRIES - 1:
                        return False
                    # Otherwise continue to next attempt
                    continue

            except StaleElementReferenceException:
                self.logger.warning(f"[Attempt {attempt+1}] StaleElementReferenceException caught at category level. Retrying...")
                time.sleep(1)
                continue
            except Exception as e:
                self.logger.error(f"[Attempt {attempt+1}] Error deleting field '{field_name}': {e}")
                traceback.print_exc()
                self.take_screenshot("delete_custom_field_exception.png")
                return False

        self.logger.error(f"Failed to delete field '{field_name}' after {self.config.MAX_RETRIES} retries.")
        return False


    def create_custom_field_category(self, category_name: str) -> bool:
        """
        Create or select a custom field category by name.
        - If category exists, select it
        - If not, create it by pressing Enter
        """
        if not category_name or not isinstance(category_name, str):
            self.logger.error(f"Invalid category_name: {category_name}")
            self.take_screenshot("invalid_category_name.png")
            return False

        self.logger.info(f"Creating or selecting category: '{category_name}'")
        input_xpaths = (
            "//*[@data-testid='category-select']//input",
            "//*[@data-testid='category-select']//input[@role='combobox']",
            "//div[contains(@class, 'rf-custom-field-category-input')]//input",
            "//div[contains(@class, 'rf-custom-field-category-input')]//input[@role='combobox']",
        )
        options_xpath = "//*[contains(@id, 'react-select') and @role='listbox']/div"

        try:
            try:
                form = self.driver.find_element(By.ID, "rfCustomFieldEditMode")
                self.driver.execute_script(
                    "arguments[0].scrollIntoView({block: 'end'});", form
                )
            except NoSuchElementException:
                pass

            # Focus category control so the creatable combobox input mounts / is clickable.
            for focus_loc in (
                (By.XPATH, "//*[@data-testid='category-select']"),
                (
                    By.XPATH,
                    "//div[contains(@class,'rf-custom-field-edit-categories-container')]",
                ),
            ):
                try:
                    el = WebDriverWait(self.driver, 2).until(
                        EC.element_to_be_clickable(focus_loc)
                    )
                    self.driver.execute_script(
                        "arguments[0].scrollIntoView({block: 'center'});", el
                    )
                    try:
                        el.click()
                    except Exception:
                        self.driver.execute_script("arguments[0].click();", el)
                    time.sleep(0.04)
                    break
                except TimeoutException:
                    continue

            category_input = None
            for input_xpath in input_xpaths:
                try:
                    category_input = WebDriverWait(
                        self.driver, self.config.LONG_TIMEOUT
                    ).until(EC.element_to_be_clickable((By.XPATH, input_xpath)))
                    break
                except TimeoutException:
                    continue
            if category_input is None:
                self.logger.error("Category combobox input not found with any known locator.")
                return False
            try:
                category_input.click()
            except Exception:
                self.driver.execute_script("arguments[0].click();", category_input)

            # Try to find existing options
            try:
                options = self._wait_for_elements(
                    (By.XPATH, options_xpath),
                    timeout=self.config.SHORT_TIMEOUT,
                    description="category options",
                )
            except TimeoutException:
                options = []

            # Check if category already exists
            for option in options:
                try:
                    if option.text.strip().lower() == category_name.strip().lower():
                        option.click()
                        self.logger.info(f"Selected existing category: '{category_name}'")
                        return True
                except StaleElementReferenceException:
                    continue

            # If not found, create new category
            self._safe_send_keys(category_input, category_name, "category input", clear_first=True)
            time.sleep(self.config.ANIMATION_WAIT)
            category_input.send_keys(Keys.ENTER)
            time.sleep(self.config.ANIMATION_WAIT)

            # Creatable menu: pick explicit option if Enter did not commit
            try:
                for opt in self.driver.find_elements(By.XPATH, options_xpath):
                    try:
                        t = opt.text.strip()
                        if not t:
                            continue
                        if category_name.lower() in t.lower() and (
                            "create" in t.lower() or t.lower() == category_name.lower()
                        ):
                            opt.click()
                            self.logger.info(f"Selected creatable category option: {t!r}")
                            time.sleep(self.config.ANIMATION_WAIT)
                            break
                    except StaleElementReferenceException:
                        continue
            except Exception:
                pass

            # Verify category was created/selected (react-select often clears input value)
            current_value = ""
            try:
                current_value = category_input.get_attribute("value") or ""
            except (StaleElementReferenceException, NoSuchElementException, AttributeError) as attr_err:
                self.logger.warning(f"Could not fetch category input value reliably: {attr_err}")

            if current_value.strip().lower() == category_name.strip().lower():
                self.logger.info(f"Category '{category_name}' created or selected.")
            else:
                try:
                    single_labels = self.driver.find_elements(
                        By.XPATH,
                        "//*[@data-testid='category-select']//div[contains(@class,'single-value')]",
                    )
                    for el in single_labels:
                        if el.is_displayed() and el.text.strip().lower() == category_name.strip().lower():
                            current_value = el.text.strip()
                            self.logger.info(f"Category '{category_name}' shown in single-value control.")
                            break
                except Exception:
                    pass
                if current_value.strip().lower() != category_name.strip().lower():
                    self.logger.warning(
                        f"Category field value {current_value!r} does not match expected {category_name!r}."
                    )

            # Wait for category to appear in DOM
            try:
                WebDriverWait(self.driver, self.config.DEFAULT_TIMEOUT).until(
                    EC.presence_of_element_located((By.XPATH, f"//span[@class='rf-category-title' and text()='{category_name}']"))
                )
                self.logger.info(f"Category '{category_name}' is now present in the DOM.")
            except TimeoutException:
                self.logger.warning(f"Category '{category_name}' did not appear in the DOM after creation. Proceeding anyway.")

            return True

        except Exception as e:
            self.logger.error(f"Failed to create/select category '{category_name}': {e}")
            traceback.print_exc()
            self.take_screenshot("create_custom_field_category_error.png")
            return False

            
    def drag_and_drop_field(self, field_name: str, source_category: str, target_category: str) -> bool:
        """
        Drag a custom field from source_category to target_category using ActionChains.
        Preserves all original XPath selectors while improving reliability.
        
        Args:
            field_name: Name of the field to drag (case insensitive partial match)
            source_category: Exact name of source category
            target_category: Exact name of target category
            
        Returns:
            bool: True if operation succeeded, False otherwise
        """
        try:
            self.logger.info(f"Dragging field '{field_name}' from '{source_category}' to '{target_category}'")
            
            # Store both categories before taking any actions
            category_titles = self._wait_for_elements(
                (By.XPATH, "//*[@class='rf-category-title']"),
                timeout=self.config.DRAG_DROP_TIMEOUT,
                description="category titles"
            )
            self.logger.debug(f"Categories detected: {[cat.text.strip() for cat in category_titles]}")
            
            # Open source category
            source_cat = None
            for cat in category_titles:
                if cat.text.strip() == source_category:
                    source_cat = cat
                    self.logger.debug(f"Clicking source category: '{source_category}'")
                    try:
                        self._safe_click(source_cat, f"source category '{source_category}'")
                    except StaleElementReferenceException:
                        # Re-locate and click once more if stale
                        cat = self.driver.find_element(By.XPATH, f"//*[@class='rf-category-title' and normalize-space(text())='{source_category}']")
                        self._safe_click(cat, f"source category '{source_category}' (re-located)")
                    break
            
            if not source_cat:
                self.logger.error(f"Source category '{source_category}' not found.")
                return False

            # Find field wrapper and drag handle (original XPath preserved)
            self.logger.debug("Fetching field wrappers within source category …")
            wrappers = self._wait_for_elements(
                (By.XPATH, "//div[contains(@class,'child-item-content-wrapper')]"),
                timeout=self.config.DEFAULT_TIMEOUT,
                description="field wrappers"
            )
            self.logger.debug(f"Number of wrappers found: {len(wrappers)}")
            
            drag_handle = None
            for wrapper in wrappers:
                try:
                    field_label = wrapper.find_element(By.XPATH, ".//*[@class='rf-cf-name']")
                    if field_name.strip().lower() in field_label.text.strip().lower():
                        self.logger.debug(f"Located wrapper for field '{field_name}': {field_label.text.strip()}")
                        # Locate drag handle and ensure it is interactable
                        drag_handle = wrapper.find_element(By.XPATH, ".//div[@class='rf-drag-handle']")
                        try:
                            WebDriverWait(self.driver, self.config.DEFAULT_TIMEOUT).until(
                                lambda d: drag_handle.is_displayed() and drag_handle.is_enabled()
                            )
                            self.logger.debug("Drag handle is displayed & enabled.")
                        except TimeoutException:
                            self.logger.warning("Drag handle found but not interactable within timeout.")
                        break
                except Exception:
                    continue
                    
            if not drag_handle:
                self.logger.error(f"Field '{field_name}' not found in source category.")
                return False

            # Open target category
            self.logger.debug(f"Clicking target category: '{target_category}'")
            try:
                target_cat = self.driver.find_element(By.XPATH, f"//*[@class='rf-category-title' and normalize-space(text())='{target_category}']")
                self._safe_click(target_cat, f"target category '{target_category}'")
                drop_target = target_cat
            except Exception as e:
                self.logger.error(f"Target category '{target_category}' not found or not clickable: {e}")
                return False
                
            # Ensure both elements are within view
            try:
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", drag_handle)
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", drop_target)
                time.sleep(self.config.ANIMATION_WAIT)  # Allow scrolling to settle
            except Exception:
                pass

            # Additional checks for interactability
            WebDriverWait(self.driver, self.config.DEFAULT_TIMEOUT).until(
                lambda d: drag_handle.is_displayed() and drag_handle.is_enabled()
            )
            WebDriverWait(self.driver, self.config.DEFAULT_TIMEOUT).until(
                lambda d: drop_target.is_displayed() and drop_target.is_enabled()
            )

            # Enhanced drag-and-drop action with better timing
            self.logger.debug("Performing drag-and-drop action …")
            try:
                actions = ActionChains(self.driver)
                (actions
                .move_to_element(drag_handle)
                .pause(0.3)
                .click_and_hold()
                .pause(0.5)
                .move_to_element(drop_target)
                .pause(0.5)
                .move_by_offset(10, 10)  # Small offset to ensure drop
                .pause(0.3)
                .release()
                .perform())
                
                # Wait for success message with robust detection
                success_messages = [
                    'Custom fields rank updated successfully',
                    'Field moved successfully',
                    'Custom field moved successfully',
                    'Successfully updated',
                    'Field dragged successfully',
                    'Position updated'
                ]
                
                # Extended retry logic with optimized timeout for drag operations
                for attempt in range(self.config.MAX_RETRIES + 1):  # Reduced extra attempts
                    try:
                        status_elem = WebDriverWait(self.driver, self.config.DRAG_DROP_TIMEOUT).until(
                            EC.presence_of_element_located(self.STATUS_MESSAGE_CONTAINER)
                        )
                        status_text = status_elem.text.strip()
                        self.logger.debug(f"Drag attempt {attempt + 1}: Found status message: '{status_text}'")
                        
                        # Check for specific success messages
                        if any(msg.lower() in status_text.lower() for msg in success_messages):
                            self.logger.info(f"Field '{field_name}' moved from '{source_category}' to '{target_category}'")
                            return True
                            
                        # Check for generic success indicators
                        if any(word in status_text.lower() for word in ['success', 'updated', 'moved', 'rank']):
                            self.logger.info(f"Field '{field_name}' drag operation completed successfully (generic success detected).")
                            return True
                            
                        time.sleep(2)  # Longer wait for drag operations
                    except TimeoutException:
                        self.logger.debug(f"Drag attempt {attempt + 1}: No status message found, retrying...")
                        time.sleep(1)
                        continue
                
                # Final fallback: check if field actually moved by verifying its new location
                try:
                    time.sleep(2)  # Allow DOM to settle
                    # Check if field is now in target category
                    target_fields = self.driver.find_elements(
                        By.XPATH, 
                        f"//span[@class='rf-category-title' and text()='{target_category}']/following-sibling::div//span[@class='rf-cf-name' and contains(text(), '{field_name}')]"
                    )
                    if target_fields:
                        self.logger.info(f"Field '{field_name}' successfully moved to '{target_category}' (verified by position).")
                        return True
                except Exception:
                    pass
                
                self.logger.error("Success message not detected after multiple attempts")
                self.take_screenshot("drag_and_drop_success_message_missing.png")
                return False

            except Exception as e:
                self.logger.error(f"Drag-and-drop action failed: {str(e)}")
                self.take_screenshot("drag_and_drop_action_failed.png")
                return False

        except Exception as e:
            self.logger.error(f"drag_and_drop_field failed: {str(e)}")
            traceback.print_exc()
            self.take_screenshot("drag_and_drop_general_failure.png")
            return False
        
    def check_the_field_is_present_in_the_category_and_its_options(self, field_name, category_name, options=None):
        """
        Verify that a custom field exists inside a specific category and, if requested,
        confirm that the provided options are present for that field.

        Args:
            field_name (str): Name of the custom field to search for.
            category_name (str): Name of the category in which the field should reside.
            options (list | dict | None): Expected options for the field.
                - For single/multi-select fields, pass a list of option labels.
                - For parent-child  fields, pass a dict mapping parent → list[children].

        Returns:
            bool: True if the field (and its options, if supplied) are present; False otherwise.
        """
        for attempt in range(3):
            try:
                print(f"[STEP] Attempt {attempt+1}: Opening category '{category_name}' …")
                # Step 1: Locate and open the category panel
                categories = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_all_elements_located((By.XPATH, "//*[@class='rf-category-title']"))
                )
                print(f"[DEBUG] Categories visible: {[c.text.strip() for c in categories]}")
                category_elem = next((c for c in categories if c.text.strip() == category_name), None)

                if not category_elem:
                    print(f"[Attempt {attempt + 1}] Category '{category_name}' not found.")
                    if attempt < 2:
                        time.sleep(1)
                        self.driver.refresh()
                        continue
                    return False

                self._dismiss_overlay()
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", category_elem)
                try:
                    category_elem.click()
                except ElementClickInterceptedException:
                    self.driver.execute_script("arguments[0].click();", category_elem)

                # Step 2: Find the field wrapper inside the category
                try:
                    wrappers = WebDriverWait(self.driver, 10).until(
                        EC.presence_of_all_elements_located((By.XPATH, "//div[contains(@class,'child-item-content-wrapper')]"))
                    )
                except TimeoutException:
                    print("[ERROR] Wrapper elements did not load within 10 s after clicking category.")
                    # Try clicking the category again and wait for wrappers
                    try:
                        print("[INFO] Re-clicking category and checking for wrappers...")
                        self._dismiss_overlay()
                        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", category_elem)
                        time.sleep(0.5)
                        self.driver.execute_script("arguments[0].click();", category_elem)
                        time.sleep(1)
                        wrappers = WebDriverWait(self.driver, 10).until(
                            EC.presence_of_all_elements_located((By.XPATH, "//div[contains(@class,'child-item-content-wrapper')]"))
                        )
                    except TimeoutException:
                        print("[ERROR] Still no wrappers found after re-clicking category")
                        wrappers = []

                print(f"[DEBUG] Found {len(wrappers)} wrappers; scanning for field '{field_name}' …")
                field_wrapper = None
                for wrapper in wrappers:
                    try:
                        label = wrapper.find_element(By.XPATH, ".//*[@class='rf-cf-name']")
                        if field_name.strip().lower() in label.text.strip().lower():
                            field_wrapper = wrapper
                            print(f"[DEBUG] Field '{field_name}' found in wrapper: {field_wrapper.text}")
                            break
                    except StaleElementReferenceException:
                        continue

                if not field_wrapper:
                    print(f"[ERROR] Field '{field_name}' not found in any wrapper")
                    if attempt < 2:  # If not the last attempt
                        print("[INFO] Refreshing page and retrying...")
                        self.driver.refresh()
                        time.sleep(2)
                        continue
                    return False

                # If the caller does not care about options, we are done.
                if not options:
                    return True

                # Step 3: Determine field type from the UI
                try:
                    field_type_elem = field_wrapper.find_element(By.XPATH, ".//span[@class='rf-custom-field-type-name']")
                    field_type = field_type_elem.text.strip()
                    print(f"[DEBUG] Field type: {field_type}")
                except Exception:
                    field_type = ""

                # Step 4: Validate options based on field type
                if field_type in ("Single-select", "Multi-select"):
                    # First ensure the field wrapper is in view and wait for any animations
                    self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", field_wrapper)
                    time.sleep(0.5)  # Allow animations to settle
                    
                    # Try to reveal the edit icon by hovering
                    try:
                        ActionChains(self.driver).move_to_element(field_wrapper).perform()
                        time.sleep(0.2)  # Short wait for hover effect
                    except Exception as e:
                        print(f"[WARN] Hover failed (non-critical): {e}")

                    # Find and click edit button with retries
                    edit_success = False
                    for edit_attempt in range(3):
                        try:
                            # First try to find the edit button
                            edit_btn = field_wrapper.find_element(By.XPATH, ".//div[contains(@class,'custom-field-edit-icon')]")
                            
                            # Make sure it's visible
                            self.driver.execute_script("""
                                arguments[0].style.display = 'block';
                                arguments[0].style.visibility = 'visible';
                                arguments[0].style.opacity = '1';
                            """, edit_btn)
                            
                            # Try different click methods
                            try:
                                edit_btn.click()
                            except:
                                try:
                                    ActionChains(self.driver).move_to_element(edit_btn).click().perform()
                                except:
                                    self.driver.execute_script("arguments[0].click();", edit_btn)
                            
                            # Verify edit modal opened by checking for options
                            try:
                                WebDriverWait(self.driver, 5).until(
                                    EC.presence_of_element_located((By.XPATH, "//div[contains(@class, 'css-nii492')]"))
                                )
                                edit_success = True
                                print("[DEBUG] Successfully opened edit modal")
                                break
                            except TimeoutException:
                                print(f"[WARN] Edit attempt {edit_attempt + 1}: Modal did not open, retrying...")
                                continue
                                
                        except Exception as e:
                            print(f"[WARN] Edit attempt {edit_attempt + 1} failed: {e}")
                            if edit_attempt < 2:
                                time.sleep(1)
                                continue
                    
                    if not edit_success:
                        print("[ERROR] Failed to open edit modal after all attempts")
                        continue  # Try next main attempt

                    # Validate options in the modal with increased timeout
                    try:
                        time.sleep(3)
                        option_elems = WebDriverWait(self.driver, 15).until(
                            EC.presence_of_all_elements_located((By.XPATH, "//div[contains(@class, 'css-nii492')]"))
                        )
                        found_options = {el.text.strip().lower() for el in option_elems}
                        expected_options = {opt.strip().lower() for opt in options}
                        
                        print(f"[DEBUG] Found options: {found_options}")
                        print(f"[DEBUG] Expected options: {expected_options}")
                        
                        if expected_options.issubset(found_options):
                            print("[SUCCESS] All expected options found")
                            return True
                        else:
                            missing = expected_options - found_options
                            print(f"[ERROR] Missing options for '{field_name}': {missing}")
                            return False
                    finally:
                        # Always try to close the modal
                        try:
                            # First try to dismiss any overlay
                            self._dismiss_overlay()
                            # Then try to click the cancel button
                            cancel_btn = WebDriverWait(self.driver, 5).until(
                                EC.element_to_be_clickable((By.XPATH, "//button[text()='Cancel']"))
                            )
                            time.sleep(3)
                            self.driver.execute_script("arguments[0].click();", cancel_btn)
                        except Exception as e:
                            print(f"[WARN] Could not close modal (non-critical): {e}")

                elif field_type == "Parent-Child":
                    try:
                        table = field_wrapper.find_element(
                            By.XPATH,
                            ".//div[contains(@class,'rf-custom-field-parent-child-view-container')]//table",
                        )
                        rows = table.find_elements(By.XPATH, ".//tbody/tr")
                        parent_child_map = {
                            row.find_element(By.XPATH, "./td[1]/span").text.strip().lower(): [
                                ch.strip().lower()
                                for ch in row.find_element(By.XPATH, "./td[2]/span").text.split(",")
                            ]
                            for row in rows
                        }
                        for parent, children in options.items():
                            parent_key = parent.strip().lower()
                            if parent_key not in parent_child_map:
                                print(f"[ERROR] Parent '{parent}' not found.")
                                return False
                            if not {c.strip().lower() for c in children}.issubset(parent_child_map[parent_key]):
                                print(f"[ERROR] Missing children for parent '{parent}'.")
                                return False
                        return True
                    except Exception as e:
                        print(f"[Attempt {attempt + 1}] Error verifying parent-child options: {e}")
                        traceback.print_exc()
                        return False

                # For other field types or if option validation is not required
                return True

            except Exception as e:
                print(f"[Attempt {attempt + 1}] Unexpected error: {e}")
                traceback.print_exc()
                time.sleep(1)

        # All attempts exhausted
        print(f"[FAIL] Could not verify presence of field '{field_name}' after 3 attempts.")
        self.take_screenshot("check_field_presence_failed.png")
        return False

    def delete_custom_field_category(self, category_name, new_category_name):
        """
        Delete a custom field category by name, reassigning fields if necessary.
        
        Args:
            category_name: Name of the category to delete
            new_category_name: Name of category to move fields to before deletion
        """
        print(f"\n[DEBUG] Starting deletion of category '{category_name}' with reassignment to '{new_category_name}'")
        try:
            print("[DEBUG] Waiting for category headers to load...")
            category_headers = WebDriverWait(self.driver, 10).until(
                EC.presence_of_all_elements_located((By.XPATH, "//*[@class='rf-category-title']"))
            )
            print(f"[DEBUG] Found {len(category_headers)} category headers")

            for header in category_headers:
                header_text = header.text.strip()
                print(f"[DEBUG] Checking header: '{header_text}'")
                
                if category_name.strip().lower() in header_text.lower():
                    print(f"[DEBUG] Found matching category: '{header_text}'")
                    
                    # Find the field count
                    print("[DEBUG] Looking for field count element...")
                    try:
                        category_field_count = WebDriverWait(self.driver, 10).until(
                            EC.visibility_of_element_located((By.CSS_SELECTOR, '.rf-category-desc'))
                        )
                        count_text = category_field_count.text
                        print(f"[DEBUG] Found field count element with text: '{count_text}'")
                        
                        match = re.search(r'\d+', count_text)
                        field_count = int(match.group(0)) if match else 0
                        print(f"[DEBUG] Extracted field count: {field_count}")
                    except Exception as e:
                        print(f"[WARN] Error getting field count: {e}")
                        field_count = 0

                    # Try to locate the delete icon
                    print("[DEBUG] Attempting to locate delete icon...")
                    delete_icon = None
                    try:
                        xpath = (
                             f"//div[./div[@class='parent-container-header']//span[@class='rf-category-title' and normalize-space(.)='{category_name}']]//div[@class='rf-category-header-action-button-container']/div[@class='rf-category-delete-icon-container']"
                        )
                        print(f"[DEBUG] Using delete icon xpath: {xpath}")
                        delete_icon = self.driver.find_element(By.XPATH, xpath)
                        
                        if not delete_icon or not delete_icon.is_displayed():
                            print("[ERROR] Delete icon found but not displayed")
                            delete_icon = None
                            print("[ERROR] Could not find category delete icon.")
                            self.take_screenshot("category_delete_icon_not_found.png")
                            return False
                        else:
                            print("[DEBUG] Delete icon found and is displayed")
                    except Exception as e:
                        print(f"[ERROR] Failed to find delete icon: {e}")
                        delete_icon = None

                    # Click delete icon (common to both flows)
                    if delete_icon:
                        print("[DEBUG] Attempting to click delete icon...")
                        try:
                            delete_icon.click()
                            print("[DEBUG] Successfully clicked delete icon")
                        except Exception as e:
                            print(f"[ERROR] Failed to click delete icon: {e}")
                            try:
                                print("[DEBUG] Trying JavaScript click...")
                                self.driver.execute_script("arguments[0].click();", delete_icon)
                                print("[DEBUG] JavaScript click successful")
                            except Exception as js_e:
                                print(f"[ERROR] JavaScript click also failed: {js_e}")
                                return False

                    # If no fields, directly delete
                    if field_count == 0:
                        print("[DEBUG] Category is empty, proceeding with direct deletion")
                        try:
                            print("[DEBUG] Waiting for confirmation input...")
                            popup_input = WebDriverWait(self.driver, 15).until(
                                EC.element_to_be_clickable(
                                    (By.XPATH, "//*[@id='main-content-wrapper-id']//input")
                                )
                            )
                            print("[DEBUG] Found confirmation input, entering confirmation text...")
                            popup_input.click()
                            self.driver.execute_script("arguments[0].focus();", popup_input)
                            popup_input.clear()
                            popup_input.send_keys(category_name.upper())
                            popup_input.send_keys(Keys.ENTER)

                            print("[DEBUG] Waiting for delete button...")
                            delete_button = WebDriverWait(self.driver, 15).until(
                                EC.element_to_be_clickable(
                                    (By.XPATH, "//button[contains(text(),'Delete')]")
                                )
                            )
                            print("[DEBUG] Clicking delete button...")
                            delete_button.click()
                            print("[SUCCESS] Delete button clicked for empty category.")
                            return True

                        except Exception as e:
                            print(f"[ERROR] Failed during empty category deletion: {e}")
                            return False
                    else:
                        print(f"[DEBUG] Category has {field_count} fields, initiating reassignment process")
                        return self.Change_custom_field_category_ondelete(
                            category_name, new_category_name, field_count
                        )

                       # Category not found - this is expected during cleanup, no screenshot needed
            print(f"[ERROR] Category '{category_name}' not found in {[h.text for h in category_headers]}")
            return False

        except TimeoutException as e:
            # Timeout errors indicate an actual problem, take screenshot
            print(f"[ERROR] Timeout while trying to delete category '{category_name}': {e}")
            traceback.print_exc()
            self.take_screenshot("delete_custom_field_category_timeout.png")
            return False
        except Exception as e:
            # Log other unexpected errors but don't take screenshot if it's just element not found
            print(f"[ERROR] Failed to delete category '{category_name}': {e}")
            # Only take screenshot for unexpected errors, not for "not found" scenarios
            if "no such element" not in str(e).lower() and "not found" not in str(e).lower():
                traceback.print_exc()
                self.take_screenshot("delete_custom_field_category_error.png")
            return False

    def Change_custom_field_category_ondelete(self, category_name: str, new_category_name: str, field_count: int):
        """Reassigns all fields in a non-empty category to a new category and then deletes it.

        Args:
            category_name: Name of the category being deleted
            new_category_name: Destination category for the existing fields
            field_count: Number of fields that need to be reassigned
        """
        print(f"\n[DEBUG] Starting category change for deletion. From: {category_name}, To: {new_category_name}, Fields: {field_count}")
        try:
            # Wait for dropdown wrappers in the modal
            print("[DEBUG] Waiting for dropdown wrappers...")
            dropdown_wrappers = WebDriverWait(self.driver, 15).until(  # Increased timeout from 5 to 15 seconds
                EC.presence_of_all_elements_located(
                    (By.XPATH, "//*[@class='rf-delete-category-field-dropdown-wrapper']")
                )
            )
            print(f"[DEBUG] Found {len(dropdown_wrappers)} dropdowns for reassignment")

            # Process dropdowns if found
            if len(dropdown_wrappers) > 0:
                for idx, wrapper in enumerate(dropdown_wrappers):
                    try:
                        print(f"[DEBUG] Processing dropdown {idx + 1}/{field_count}")
                        
                        # Click to open dropdown
                        print("[DEBUG] Clicking dropdown control...")
                        dropdown_control = wrapper.find_element(By.TAG_NAME, "div")
                        try:
                            dropdown_control.click()
                        except Exception as e:
                            print(f"[WARN] Normal click failed: {e}, trying JavaScript click")
                            self.driver.execute_script("arguments[0].click();", dropdown_control)
                        
                        # Wait for and find options
                        print("[DEBUG] Waiting for options list...")
                        options = WebDriverWait(self.driver, 10).until(
                            EC.presence_of_all_elements_located(
                                (By.XPATH, "//div[contains(@class, 'custom-single-select-option')]")
                            )
                        )
                        print(f"[DEBUG] Found {len(options)} options")
                        
                        # Print all available options for debugging
                        option_texts = [opt.text.strip() for opt in options]
                        print(f"[DEBUG] Available options: {option_texts}")

                        matched = False
                        for option in options:
                            option_text = option.text.strip()
                            # Case-insensitive comparison
                            if option_text.lower() == new_category_name.strip().lower():
                                print(f"[DEBUG] Found matching option: {option_text}")
                                try:
                                    option.click()
                                    matched = True
                                    print("[DEBUG] Successfully selected option")
                                    break
                                except Exception as e:
                                    print(f"[WARN] Click failed: {e}, trying JavaScript")
                                    self.driver.execute_script("arguments[0].click();", option)
                                    matched = True
                                    break

                        if not matched:
                            print(f"[ERROR] Category '{new_category_name}' not found in dropdown options: {option_texts}")
                            return False

                    except Exception as e:
                        print(f"[ERROR] Failed to process dropdown {idx + 1}: {e}")
                        return False

            # Type confirmation keyword and delete
            try:
                print("[DEBUG] Looking for confirmation input...")
                confirmation_input = WebDriverWait(self.driver, 10).until(
                    EC.visibility_of_element_located(
                        (By.XPATH, "//input[@class='rf-delete-category-confirm-input']")
                    )
                )
                print("[DEBUG] Entering confirmation text...")
                confirmation_input.clear()
                confirmation_input.send_keys(category_name.upper())

                print("[DEBUG] Looking for delete button...")
                delete_button = WebDriverWait(self.driver, 10).until(
                    EC.element_to_be_clickable(
                        (By.XPATH, "//button[contains(text(), 'Delete') or contains(text(), 'Reassign & Delete')]")
                    )
                )
                print("[DEBUG] Clicking delete button...")
                delete_button.click()

                # Wait for success message
                print("[DEBUG] Waiting for success message...")
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located(
                        (By.XPATH, "//*[contains(text(),'Category deleted successfully')]")
                    )
                )
                print("[SUCCESS] Category successfully deleted")
                return True

            except Exception as e:
                print(f"[ERROR] Failed during deletion step: {e}")
                return False

        except Exception as e:
            print(f"[ERROR] Category change failed: {e}")
            traceback.print_exc()
            self.take_screenshot("change_custom_field_category_ondelete_error.png")
            return False
        
    def update_category(self, category_name: str, new_category_name: str, message_text: str) -> bool:
        """
        Update the category name.
        """
        self.logger.info(f"Starting category update. From: {category_name}, To: {new_category_name}")
        try:
            # Find and click category title
            category_title = self._wait_for_element(
                (By.XPATH, f"//*[@class='rf-category-title' and contains(text(), '{category_name}')]"),
                timeout=self.config.DEFAULT_TIMEOUT,
                description=f"category title '{category_name}'"
            )
            self.logger.debug(f"Found category: {category_title.text}")
            
            # Find parent container and scroll into view
            parent = category_title.find_element(By.XPATH, "./ancestor::div[contains(@class, 'parent-container-header')]")
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", parent)
            time.sleep(self.config.ANIMATION_WAIT)  # Allow animations to settle
            
            # Hover to reveal edit icon and click it
            ActionChains(self.driver).move_to_element(parent).perform()
            edit_icon = self._wait_for_element(
                (By.CSS_SELECTOR, ".rf-category-edit-icon-container"),
                timeout=self.config.DEFAULT_TIMEOUT,
                description="edit icon"
            )
            self._safe_click(edit_icon, "edit icon")
            self.logger.debug("Clicked edit icon")
            
            # Enter new category name
            input_field = self._wait_for_element(
                (By.CSS_SELECTOR, "input.parent-container-header-editing-input"),
                timeout=self.config.DEFAULT_TIMEOUT,
                description="category name input"
            )
            if new_category_name:  # Only send keys if not empty
                self._safe_send_keys(input_field, new_category_name, "category name input")
            else:
                input_field.clear()
            self.logger.debug(f"Entered new name: {new_category_name}")
            
            # Click save button
            save_button = self._wait_for_element(
                (By.XPATH, "//*[contains(@class,'parent-container-header-editing-action-button editing-save-button')]"),
                timeout=self.config.DEFAULT_TIMEOUT,
                description="save button"
            )
            self._safe_click(save_button, "save button")
            self.logger.debug("Clicked save button")
            
            # Wait for status message
            try:
                status_elem = self._wait_for_element(
                    (By.XPATH, "//*[contains(@class, 'status-container')]/p"),
                    timeout=self.config.DEFAULT_TIMEOUT,
                    description="status message"
                )
                found_message = status_elem.text.strip()
                self.logger.debug(f"Found status message: '{found_message}'")
                
                if found_message == message_text:
                    self.logger.debug("Status message matched expected message")
                    return True
                else:
                    self.logger.warning(f"Status message mismatch. Expected: '{message_text}', Got: '{found_message}'")
                    return False
                    
            except TimeoutException:
                self.logger.warning("Status message not found")
                return False

        except Exception as e:
            self.logger.error(f"Failed to update category '{category_name}': {e}")
            traceback.print_exc()
            self.take_screenshot("category_update_error.png")
            return False


    def check_category_exists(self, category_name: str) -> bool:
        """
        Quick check to see if a category exists without triggering errors.
        
        Args:
            category_name: Name of the category to check
            
        Returns:
            bool: True if category exists, False otherwise
        """
        try:
            # Look for category headers without waiting long
            category_headers = self.driver.find_elements(By.XPATH, "//*[@class='rf-category-title']")
            
            for header in category_headers:
                if header.text.strip().lower() == category_name.strip().lower():
                    self.logger.debug(f"Category '{category_name}' found")
                    return True
            
            self.logger.debug(f"Category '{category_name}' not found")
            return False
            
        except Exception as e:
            self.logger.debug(f"Error checking category existence: {e}")
            return False

    def verify_and_cleanup_custom_fields(self, field_names=None, categories=None, entity_tab='Candidate'):
        """
        Simple and robust cleanup that removes test custom fields and categories.
        
        Args:
            field_names: List of field names to delete (optional)
            categories: List of categories to check (optional)
            entity_tab: Entity tab to check for fields (default: 'Candidate')
        
        Returns:
            bool: True if cleanup completed (even if nothing to clean)
        """
        self.logger.info("🔍 Starting cleanup...")
        
        try:
            # Navigate to custom fields page
            current_url = self.driver.current_url
            if 'custom-fields' not in current_url:
                self.logger.info("   Navigating to custom fields...")
                # Simple navigation: go to settings page
                if 'settings' not in current_url:
                    base_url = current_url.split('/candidates')[0] if '/candidates' in current_url else current_url.rsplit('/', 1)[0]
                    self.driver.get(f"{base_url}/settings#custom-fields")
                else:
                    self.driver.get(f"{current_url.split('#')[0]}#custom-fields")
                time.sleep(2)
            
            # Default cleanup targets
            if field_names is None:
                field_names = ['Auto_Single-select', 'Auto_Multi-select', 'Auto_Parent-Child',
                              'Auto_Short Text', 'Auto_Department', 'Auto_Single-select1',
                              'Auto_Multi-select1', 'Auto_Parent-Child1', 'Auto_Short Text1']
            
            if categories is None:
                categories = ['Uncategorized', 'Automated_test', 'Automated_test1', 
                            'Automated_test2', 'newAutomated_test']
            
            # Select entity tab if available
            try:
                tabs = self.driver.find_elements(By.XPATH, "//div[contains(@class, 'rf-entity-tabs')]//div[@role='tab']")
                if tabs:
                    self._select_entity_tab(entity_tab)
                    time.sleep(0.5)
            except:
                pass
            
            # Clean up fields
            deleted_fields = 0
            self.logger.info("📋 Checking for test fields...")
            
            for category in categories:
                for field_name in field_names:
                    try:
                        if self.check_field_exists(field_name, category):
                            self.logger.info(f"   🗑️  Deleting: {field_name} from {category}")
                            if self.delete_custom_field(field_name, category):
                                deleted_fields += 1
                                self.driver.refresh()
                                time.sleep(0.5)
                    except:
                        pass  # Skip on any error
            
            # Clean up categories
            deleted_categories = 0
            self.logger.info("🧹 Checking for test categories...")
            test_categories = ['Automated_test', 'Automated_test1', 'Automated_test2', 'newAutomated_test']
            
            for category in test_categories:
                try:
                    # Only attempt deletion if category exists
                    if self.check_category_exists(category):
                        self.logger.info(f"   🗑️  Deleting category: {category}")
                        self.driver.refresh()
                        time.sleep(0.5)
                        if self.delete_custom_field_category(category, 'Uncategorized'):
                            deleted_categories += 1
                except:
                    pass  # Skip on any error
            
            # Summary
            if deleted_fields > 0 or deleted_categories > 0:
                self.logger.info(f"✅ Cleanup completed: {deleted_fields} fields, {deleted_categories} categories removed")
            else:
                self.logger.info("✅ Cleanup completed: Nothing to clean")
            
            # Navigate back to candidates
            try:
                base_url = self.driver.current_url.split('/settings')[0] if '/settings' in self.driver.current_url else self.driver.current_url.rsplit('/', 1)[0]
                self.driver.get(f"{base_url}/candidates")
                time.sleep(2)
                self.logger.info("   ✓ Returned to candidates page")
            except:
                pass
            
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Cleanup error: {str(e)}")
            return False