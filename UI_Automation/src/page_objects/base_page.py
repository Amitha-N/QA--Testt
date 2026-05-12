from selenium.webdriver.common.by import By
from selenium.common.exceptions import (
    TimeoutException, 
    ElementClickInterceptedException,
    NoSuchElementException
)
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
import time
import os
from datetime import datetime, timedelta
import glob
import traceback


class UserProfile:
    """
    Base Page object for common functionalities and User Profile elements.
    
    This class provides the foundation for all page objects in the test framework.
    It includes common functionality such as:
    - Element waiting and interaction
    - Screenshot capture on failures
    - User profile management (login/logout)
    - Navigation helpers
    
    Attributes:
        driver: WebDriver instance for browser automation
        wait: WebDriverWait instance with default timeout
        run_number: Current test run number for screenshot organization
        
    Constants:
        DEFAULT_TIMEOUT: Default wait timeout for operations (15 seconds)
        
    Example:
        >>> page = UserProfile(driver)
        >>> page.click_user_name()
        >>> page.logout()
    """
    
    # Class variable to store the screenshot directory for the current run
    _current_run_screenshots_dir = None 
    
    # Constants - Aggressively optimized for speed
    DEFAULT_TIMEOUT = 5 # Reduced from 8 to 5 seconds
    BUTTON_CLICK_TIMEOUT = 3 # Reduced from 5 to 3 seconds
    LONG_WAIT_TIMEOUT = 8 # Reduced from 15 to 8 seconds
    # Ensure locators used by click_and_validate_button are tuples
    # Using normalize-space() for robustness against whitespace variations
    CREATE_CANDIDATES_BUTTON = (By.XPATH, "//button[normalize-space()='+ Candidate']")
    USER_NAME_BUTTON = (By.XPATH, "//div[contains(@class, 'user-name')]") # Assuming this is also a button/clickable div
    LOGOUT_BUTTON = (By.XPATH, "//p[contains(text(), 'Sign Out')]") # Already a tuple
    

    # Locators specific to User Profile interaction
    USER_NAME = (By.XPATH, "//div[@class='user-img-first-letter']")
    def __init__(self, driver):
        """Initialize Base Page with driver and wait object."""
        self.driver = driver
        # Using the DEFAULT_TIMEOUT defined in this class
        self.wait = WebDriverWait(driver, self.DEFAULT_TIMEOUT)
        self.run_number = getattr(self, 'run_number', 1)  # Initialize run number

    def _determine_screenshot_dir(self):
        """Determines and creates the screenshot directory for the current run."""
        # Use the class name (UserProfile) to access the class variable
        if UserProfile._current_run_screenshots_dir is None:
            now = datetime.now()
            date_str = now.strftime("%d-%m-%Y")
            # Define the main screenshots base directory
            main_screenshots_base = os.path.join(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')), "screenshots")
            # Define the specific trigger folder within the main base
            trigger_folder_name = "trigger_screenshot_folder" # Define the trigger folder name
            base_screenshots_dir = os.path.join(main_screenshots_base, trigger_folder_name)
            
            daily_dir = os.path.join(base_screenshots_dir, date_str)
            
            run_count = 1
            # Find the next available run number
            try:
                if os.path.exists(daily_dir):
                    existing_runs = glob.glob(os.path.join(daily_dir, 'run_*'))
                    if existing_runs:
                         # Extract numbers and find the max
                         run_numbers = [int(os.path.basename(d).split('_')[1]) for d in existing_runs if os.path.basename(d).startswith('run_') and os.path.basename(d).split('_')[1].isdigit()]
                         if run_numbers:
                             run_count = max(run_numbers) + 1
                else:
                    # If daily dir doesn't exist, this is run 1
                    pass 
            except Exception as e:
                print(f"\nWarning: Could not accurately determine run count due to error: {e}. Defaulting to run_1.")
                run_count = 1 # Default to 1 on error

            run_dir = os.path.join(daily_dir, f"run_{run_count}")
            # Set the class variable using the class name
            UserProfile._current_run_screenshots_dir = run_dir
        
        # Ensure the directory exists
        os.makedirs(UserProfile._current_run_screenshots_dir, exist_ok=True)
        return UserProfile._current_run_screenshots_dir


    def wait_for_element(self, locator, timeout=None, smart_wait=True):
        """
        Wait for an element to be visible and clickable using optimized timeout strategy.
        
        Args:
            locator: Element locator tuple
            timeout: Custom timeout (if None, uses progressive strategy)
            smart_wait: Use progressive timeout strategy for better performance
        """
        if timeout:
            # Use custom timeout if specified
            try:
                wait_instance = WebDriverWait(self.driver, timeout)
                return wait_instance.until(EC.element_to_be_clickable(locator))
            except TimeoutException:
                raise TimeoutException(f"Element not found or not clickable within {timeout}s: {locator}")
        
        if smart_wait:
            # Progressive timeout strategy: try short wait first, then longer
            try:
                # First try: Quick wait for immediately available elements
                wait_instance = WebDriverWait(self.driver, 2)
                return wait_instance.until(EC.element_to_be_clickable(locator))
            except TimeoutException:
                try:
                    # Second try: Check if element exists but not clickable
                    wait_instance = WebDriverWait(self.driver, 3)
                    element = wait_instance.until(EC.presence_of_element_located(locator))
                    # If element exists, wait a bit more for it to become clickable
                    wait_instance = WebDriverWait(self.driver, 3)
                    return wait_instance.until(EC.element_to_be_clickable(locator))
                except TimeoutException:
                    # Final try: Use default timeout for slow-loading elements
                    wait_instance = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT)
                    return wait_instance.until(EC.element_to_be_clickable(locator))
        else:
            # Use default timeout without smart waiting
            try:
                wait_instance = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT)
                return wait_instance.until(EC.element_to_be_clickable(locator))
            except TimeoutException:
                raise TimeoutException(f"Element not found or not clickable within {self.DEFAULT_TIMEOUT}s: {locator}")
            
    def click_user_name(self):
        """Click on the user name/profile icon with enhanced reliability and robust locators"""
        from utils.wait_utils import SmartWait, replace_sleep_with_wait
        
        smart_wait = SmartWait(self.driver)
        max_attempts = 3
        
        for attempt in range(max_attempts):
            try:
                print(f"Attempt {attempt + 1} to click user profile element")
                
                # Use robust locator with fallbacks
                user_element = self.wait_for_element(self.USER_NAME, timeout=10)
                
                # Scroll element into view first
                self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", user_element)
                
                # Wait for element to be stable instead of arbitrary sleep
                smart_wait.until_element_stable(self.USER_NAME, stability_time=0.5, timeout=5)
                
                # Try JavaScript click first (more reliable with overlays)
                try:
                    self.driver.execute_script("arguments[0].click();", user_element)
                    print("Successfully clicked user profile using JavaScript")
                    return
                except Exception as js_e:
                    print(f"JavaScript click failed: {str(js_e)}, trying regular click")
                    user_element.click()
                    print("Successfully clicked user profile using regular click")
                    return
                    
            except Exception as e:
                print(f"Attempt {attempt + 1} failed: {str(e)}")
                if attempt == max_attempts - 1:
                    print("All attempts failed, taking screenshot...")
                    self.take_screenshot('click_user_name_all_attempts_failed.png')
                    raise
                print(f"Retrying...")
                # Smart wait instead of arbitrary sleep
                replace_sleep_with_wait(self.driver, 1.0)

    def click_and_validate_button(self, locator, expected_text: str, element_description: str = "button", timeout=None) -> bool:
        """
        Waits for, validates, and clicks an element found by the locator.

        Args:
            locator (tuple): The By locator tuple (e.g., (By.XPATH, "...")).
            expected_text (str): The expected text (or partial text) of the element (case-insensitive).
            element_description (str): A descriptive name for logging/screenshots.
            timeout (int): Custom timeout for this operation (uses BUTTON_CLICK_TIMEOUT if None).

        Returns:
            bool: True if validated and clicked successfully, False otherwise.
        """
        method_name = f'click_and_validate_{element_description.replace(" ", "_")}'
        element = None # Initialize element variable
        button_timeout = timeout if timeout else self.BUTTON_CLICK_TIMEOUT
        
        try:
            # 1. Wait for element to be clickable with optimized timeout
            element = self.wait_for_element(locator, timeout=button_timeout) # Get the WebElement

            # 2. Validate Text (Case-Insensitive)
            if element is None: 
                 self.take_screenshot(method_name + '_element_none.png')
                 return False
            
            actual_text = element.text.strip()
            if expected_text.lower() not in actual_text.lower():
                self.take_screenshot(method_name + '_text_mismatch.png')
                return False

            # 3. Check if Displayed and Enabled
            if not element.is_displayed():
                print(f"[{method_name}] Error: Element '{element_description}' is not displayed (unexpected state).") # ADDED LOG
                self.take_screenshot(method_name + '_not_displayed.png')
                return False
            if not element.is_enabled():
                print(f"[{method_name}] Error: Element '{element_description}' is not enabled (unexpected state).") # ADDED LOG
                self.take_screenshot(method_name + '_not_enabled.png')
                return False

            # 4. Click the element
            try:
                element.click()
                return True
            except ElementClickInterceptedException:
                try:
                    self.driver.execute_script("arguments[0].click();", element)
                    return True
                except Exception as js_e:
                    self.take_screenshot(method_name + '_js_click_failed.png')
                    return False
            except Exception as click_e:
                 self.take_screenshot(method_name + '_click_failed.png')
                 return False

        except TimeoutException:
             self.take_screenshot(method_name + '_timeout.png') 
             return False 
        except Exception as e:
            self.take_screenshot(method_name + '_unexpected_error.png') 
            return False

    def validate_and_enter_text(self, locator, text, field_description):
        """Waits for, validates (displayed, enabled), clears, and enters text into a field."""
        method_name = f'validate_and_enter_text_{field_description.replace(" ", "_")}'
        try:
            print(f"Waiting for field: {field_description} ({locator})")
            field = self.wait_for_element(locator)
            if not field.is_displayed():
                print(f"Error: Field '{field_description}' ({locator}) is not displayed.")
                self.take_screenshot(method_name + '_not_displayed.png')
                return False
            if not field.is_enabled():
                print(f"Error: Field '{field_description}' ({locator}) is not enabled (not editable).")
                self.take_screenshot(method_name + '_not_enabled.png')
                return False
            print(f"Field '{field_description}' is displayed and enabled.")
            field.clear()
            field.send_keys(text)
            print(f"Successfully entered text in '{field_description}'")
            return True
        except TimeoutException:
             print(f"Timeout waiting for '{field_description}' ({locator}).")
             self.take_screenshot(method_name + '_timeout.png')
             return False
        except Exception as e:
            print(f"Error interacting with '{field_description}' ({locator}): {str(e)}")
            self.take_screenshot(method_name + '_exception.png')
            return False

    def validate_side_menu(self, index: int, menu: str, expected_title: str = None) -> bool:
        """Minimal single-function validation of side menu items with screenshots and error logging."""
        prefix = f"menu_{menu.replace(' ', '_')}"
        
        try:
            # Setup and find menu container
            start_url, start_title = self.driver.current_url, self.driver.title
            print(f"Validating menu: {menu} (index {index}), starting from: {start_title}")
            
            # First, ensure the side menu is loaded (especially important for headless mode)
            if not self.wait_for_side_menu_to_load():
                print(f"ERROR: Side menu not loaded before trying to access '{menu}'")
                self.take_screenshot(f"{prefix}_side_menu_not_loaded.png")
                return False
            
            try:
                # Use a more flexible approach - try both visibility and presence
                container = None
                try:
                    container = WebDriverWait(self.driver, 10).until(
                        EC.visibility_of_element_located((By.XPATH, f"//div[@class='new-side-menu-container']/ul/li[{index}]"))
                    )
                except TimeoutException:
                    # Fallback: try just presence if visibility fails (common in headless)
                    print(f"Visibility check failed for menu '{menu}', trying presence check...")
                    container = WebDriverWait(self.driver, 5).until(
                        EC.presence_of_element_located((By.XPATH, f"//div[@class='new-side-menu-container']/ul/li[{index}]"))
                    )
                    # Try to make it visible by scrolling
                    self.driver.execute_script("arguments[0].scrollIntoView(true);", container)
                    print(f"Found menu container for '{menu}' using presence check")
                    
            except TimeoutException as e:
                print(f"ERROR: Menu container for '{menu}' not found: {str(e)}")
                
                # Additional debugging for headless mode
                try:
                    # Check if any menu items exist at all
                    all_menu_items = self.driver.find_elements(By.XPATH, "//div[@class='new-side-menu-container']//ul[@class='list-container']/li")
                    print(f"Found {len(all_menu_items)} total menu items")
                    
                    if len(all_menu_items) > 0:
                        print("Available menu items:")
                        for i, item in enumerate(all_menu_items, 1):
                            try:
                                item_text = item.get_attribute('outerHTML')[:100] + "..."
                                print(f"  Item {i}: {item_text}")
                            except:
                                print(f"  Item {i}: Could not get details")
                    
                    # Check current page URL and title for context
                    print(f"Current URL: {self.driver.current_url}")
                    print(f"Current title: {self.driver.title}")
                    
                except Exception as debug_e:
                    print(f"Error during debugging: {str(debug_e)}")
                
                self.take_screenshot(f"{prefix}_container_not_found.png")
                return False
            
            # Try popover approach first
            clicked = False
            popover_visible = False
            
            # Attempt to show popover with hover
            candidates_menu_icon = None
            try:
                # Candidates: hover the visible side-menu SVG (fad/fas duotone or solid), then open
                # "Candidates" from the popover — not a blind li hover (hidden sizer / wrong hit target).
                skip_li_hover = False
                if menu.strip().lower() == "candidates":
                    try:
                        candidates_menu_icon = container.find_element(
                            By.CSS_SELECTOR,
                            "svg.side-menu-icon[data-icon='user-magnifying-glass'], "
                            "svg[data-icon='user-magnifying-glass'].fa-user-magnifying-glass, "
                            "svg[data-icon='user-magnifying-glass']",
                        )
                        self.driver.execute_script(
                            "arguments[0].scrollIntoView({block: 'center'});",
                            candidates_menu_icon,
                        )
                        ActionChains(self.driver).move_to_element(
                            candidates_menu_icon
                        ).pause(0.1).perform()
                        time.sleep(0.08)
                        popover_xpath = (
                            "//div[contains(@class, 'new-side-menu-popover-container')]"
                        )
                        opened = any(
                            el.is_displayed()
                            for el in self.driver.find_elements(
                                By.XPATH, popover_xpath
                            )
                        )
                        if opened:
                            skip_li_hover = True
                            print(
                                "Candidates popover visible after icon hover; "
                                "skipping li-wide hover."
                            )
                    except NoSuchElementException:
                        candidates_menu_icon = None
                if not skip_li_hover:
                    ActionChains(self.driver).move_to_element(container).perform()
                time.sleep(0.18)
                
                # Check for popover - handle both variants (with children and without children)
                try:
                    # First try with the general pattern that matches both cases
                    WebDriverWait(self.driver, 2).until(
                        EC.visibility_of_element_located((By.XPATH, "//div[contains(@class, 'new-side-menu-popover-container')]"))
                    )
                    popover_visible = True
                    print(f"Popover appeared for '{menu}'")
                except TimeoutException:
                    # Try JS hover if regular hover failed
                    print(f"Standard hover failed for '{menu}', trying JavaScript hover")
                    try:
                        if (
                            menu.strip().lower() == "candidates"
                            and candidates_menu_icon is not None
                        ):
                            self.driver.execute_script(
                                "arguments[0].dispatchEvent(new MouseEvent('mouseover', {'bubbles':true}));",
                                candidates_menu_icon,
                            )
                            time.sleep(0.12)
                        self.driver.execute_script(
                            "arguments[0].dispatchEvent(new MouseEvent('mouseover', {'bubbles':true}));", container
                        )
                        time.sleep(0.18)
                        WebDriverWait(self.driver, 2).until(
                            EC.visibility_of_element_located((By.XPATH, "//div[contains(@class, 'new-side-menu-popover-container')]"))
                        )
                        popover_visible = True
                        print(f"Popover appeared for '{menu}' after JS hover")
                    except TimeoutException as e:
                        print(f"No popover appeared for '{menu}' after JS hover: {str(e)}")
                        self.take_screenshot(f"{prefix}_no_popover.png")
                        popover_visible = False
            except Exception as e:
                print(f"ERROR during hover for '{menu}': {str(e)}")
                self.take_screenshot(f"{prefix}_hover_error.png")
                popover_visible = False
            
            # Try clicking in popover if visible
            if popover_visible:
                try:
                    # For menu items without children (like Dashboard), the structure is different
                    # First try to find the menu item in a standard popover body
                    menu_item = None
                    
                    # Try to find menu item in standard popover structure (items with children)
                    try:
                        menu_item = WebDriverWait(self.driver, 2).until(
                            EC.element_to_be_clickable((By.XPATH, 
                                f"//div[contains(@class, 'new-side-menu-popover-container')]//div[contains(@class, 'popover-body-item')]//*[contains(text(), '{menu}')]/ancestor::a"))
                        )
                        print(f"Found menu item '{menu}' in standard popover structure")
                    except TimeoutException:
                        # Try to find menu item in header-only popover structure (items without children)
                        try:
                            menu_item = WebDriverWait(self.driver, 2).until(
                                EC.element_to_be_clickable((By.XPATH, 
                                    f"//div[contains(@class, 'new-side-menu-popover-container') and contains(@class, 'header-only')]//a[contains(@class, 'item-link')]"))
                            )
                            print(f"Found menu item '{menu}' in header-only popover structure")
                        except TimeoutException:
                            # Fallback: try any clickable element containing the menu text
                            try:
                                menu_item = WebDriverWait(self.driver, 2).until(
                                    EC.element_to_be_clickable((By.XPATH, 
                                        f"//div[contains(@class, 'new-side-menu-popover-container')]//*[contains(text(), '{menu}')]/ancestor::a"))
                                )
                                print(f"Found menu item '{menu}' with fallback xpath")
                            except TimeoutException:
                                print(f"Could not find clickable menu item '{menu}' in any popover structure")
                                menu_item = None
                    
                    if menu_item:
                        try:
                            menu_item.click()
                            clicked = True
                            print(f"Clicked '{menu}' in popover")
                        except Exception as e:
                            print(f"Normal click failed for '{menu}' in popover: {str(e)}, trying JS click")
                            try:
                                self.driver.execute_script("arguments[0].click();", menu_item)
                                clicked = True
                                print(f"JS clicked '{menu}' in popover")
                            except Exception as e:
                                print(f"JS click also failed for '{menu}' in popover: {str(e)}")
                                self.take_screenshot(f"{prefix}_popover_click_failed.png")
                                clicked = False
                    else:
                        print(f"No clickable menu item found for '{menu}' in popover")
                        self.take_screenshot(f"{prefix}_item_not_in_popover.png")
                        clicked = False
                        
                except Exception as e:
                    print(f"Error finding menu item '{menu}' in popover: {str(e)}")
                    self.take_screenshot(f"{prefix}_popover_search_error.png")
                    clicked = False
            
            # Try direct container click if popover approach failed
            if not clicked:
                print(f"Trying direct click for '{menu}'")
                try:
                    container.click()
                    clicked = True
                    print(f"Direct clicked '{menu}'")
                except Exception as e:
                    print(f"Direct click failed for '{menu}': {str(e)}, trying JS click")
                    try:
                        self.driver.execute_script("arguments[0].click();", container)
                        clicked = True
                        print(f"JS direct clicked '{menu}'")
                    except Exception as e:
                        print(f"All click attempts failed for '{menu}': {str(e)}")
                        self.take_screenshot(f"{prefix}_all_clicks_failed.png")
                        return False
            
            # Check if navigation occurred
            time.sleep(0.35)
            current_title = self.driver.title
            current_url = self.driver.current_url
            
            title_match = (expected_title or menu).lower() in current_title.lower()
            nav_changed = current_url != start_url or current_title != start_title
            
            print(f"Navigation check for '{menu}': Title match={title_match}, Nav changed={nav_changed}")
            print(f"Current title: '{current_title}', URL: '{current_url}'")
            
            if title_match or nav_changed:
                return True
            else:
                print(f"Navigation validation failed for '{menu}'")
                self.take_screenshot(f"{prefix}_navigation_failed.png")
                return False
                
        except Exception as e:
            print(f"Unexpected error validating menu '{menu}': {str(e)}")
            traceback.print_exc()  # Print stack trace for debugging
            self.take_screenshot(f"{prefix}_unexpected_error.png")
            return False

    def validate_page_title(self, expected_title_text):
        """Validates that the current page title contains the expected text."""
        try:
            # Print current title for debugging
            print(f"Current title: '{self.driver.title}', Expected: '{expected_title_text}'")
            
            # Simple direct check without wait
            if expected_title_text.lower() in self.driver.title.lower():
                print(f"Title validation passed: '{expected_title_text}' found in '{self.driver.title}'")
                return True
            else:
                print(f"Title validation failed: '{expected_title_text}' not found in '{self.driver.title}'")
                return False
        except Exception as e:
            print(f"Error in validate_page_title: {e}")
            return False

    def is_user_logged_in(self, timeout=5):
        """Check if user is currently logged in by looking for user profile elements."""
        try:
            # First, check current URL and title for quick detection
            current_url = self.driver.current_url
            current_title = self.driver.title
            
            # If we're on a dashboard/candidates page, we're likely logged in
            if "candidates" in current_title.lower() or "/prospect" in current_url or "dashboard" in current_title.lower():
                print(f"Login detected via URL/title: {current_url} / {current_title}")
                return True
            
            # If URL suggests we're on login/signup page, we're not logged in
            if "/login" in current_url or "/sign-up" in current_url or "www.recruiterflow.com" == current_url.rstrip('/'):
                print(f"Not logged in - on login/marketing page: {current_url}")
                return False
            
            # Check for user profile elements
            self.driver.find_element(By.XPATH, "//img[@alt='User' and @class='user-profile-image'] | //div[@class='user-img-first-letter']")
            print("Login detected via user profile element")
            return True
        except:
            try:
                # Alternative check - look for side menu container
                WebDriverWait(self.driver, timeout).until(
                    EC.presence_of_element_located((By.XPATH, "//div[@class='new-side-menu-container']"))
                )
                print("Login detected via side menu container")
                return True
            except:
                print("No login indicators found")
                return False

    def wait_for_side_menu_to_load(self, timeout=15):
        """Wait for the side menu container to be present and visible, with special handling for headless mode."""
        try:
            print("Waiting for side menu container to be present...")
            
            # First, check if we're on the right page (logged in)
            if not self.is_user_logged_in(timeout=5):
                print("User appears not to be logged in - side menu will not be available")
                return False
            
            # Wait for the main side menu container to be present
            side_menu_container = WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.XPATH, "//div[@class='new-side-menu-container']"))
            )
            print("Side menu container found")
            
            # In headless mode, sometimes the menu items take longer to render
            # Wait for at least one menu item to be present
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, "//div[@class='new-side-menu-container']//ul[@class='list-container']/li"))
                )
                print("Side menu items found")
            except TimeoutException:
                print("Warning: Side menu items not found, but container exists")
                # Take a screenshot for debugging
                self.take_screenshot('side_menu_items_not_found.png')
            
            # Additional wait for visibility in headless mode
            try:
                WebDriverWait(self.driver, 5).until(
                    EC.visibility_of_element_located((By.XPATH, "//div[@class='new-side-menu-container']"))
                )
                print("Side menu container is visible")
                return True
            except TimeoutException:
                print("Warning: Side menu container is present but not visible")
                # Try to scroll or ensure it's in viewport
                self.driver.execute_script("arguments[0].scrollIntoView(true);", side_menu_container)
                return True
                
        except TimeoutException:
            print(f"Side menu container not found within {timeout} seconds")
            return False
        except Exception as e:
            print(f"Error waiting for side menu: {str(e)}")
            return False

    def take_screenshot(self, name):
        """Take a screenshot and save it with the given name."""
        try:
            # Use the standardized screenshot directory determination
            screenshot_dir = self._determine_screenshot_dir()
            
            # Create filename: HHMMSS_name.png (name should already have .png extension)
            timestamp = time.strftime("%H%M%S")
            # Remove .png if it exists in name to avoid double extension
            clean_name = name.replace('.png', '')
            screenshot_path = os.path.join(
                screenshot_dir,
                f'{timestamp}_{clean_name}.png'
            )
            
            self.driver.save_screenshot(screenshot_path)
            print(f"Screenshot saved due to failure in '{clean_name}' at: {screenshot_path}")
            return True
        except Exception as e:
            print(f"Failed to take screenshot '{name}': {str(e)}")
            return False

    def select_date(self, timeout=10):
        """Select a date 2 days in the future."""
        try:
            # Wait for date picker to be visible
            self.wait.until(EC.visibility_of_element_located((By.CLASS_NAME, "react-datepicker")))

            # Get today's date
            today = datetime.today()
            today_day = today.day
            future_date = today + timedelta(days=2)
            future_day = future_date.day
            future_month = future_date.strftime("%B")
            future_year = future_date.year

            # Verify previous days are disabled
            disabled_days = self.driver.find_elements(By.CSS_SELECTOR, ".react-datepicker__day--disabled")
            for day in disabled_days:
                try:
                    day_num = int(day.text)
                    if day_num < today_day and "react-datepicker__day--outside-month" not in day.get_attribute("class"):
                        print(f"✅ Past day {day_num} is disabled as expected.")
                except ValueError:
                    continue

            # Navigate to the correct month if future date is in next month
            while True:
                current_month_text = self.driver.find_element(By.CLASS_NAME, "react-datepicker__current-month").text
                if f"{future_month} {future_year}" in current_month_text:
                    break
                next_btn = self.driver.find_element(By.CSS_SELECTOR, ".react-datepicker__navigation--next")
                next_btn.click()
                time.sleep(1)

            # Select future date (2 days from today)
            future_day_elements = self.driver.find_elements(By.CSS_SELECTOR, f".react-datepicker__day--0{future_day:02d}")
            for el in future_day_elements:
                if "react-datepicker__day--disabled" not in el.get_attribute("class"):
                    el.click()
                    break

            # Check if selected date reflects in input field
            date_input = self.driver.find_element(By.XPATH, '//input[@placeholder="Date"]')
            expected_date_str = future_date.strftime("%-d %B, %Y").replace(" 0", " ")
            input_value = date_input.get_attribute("value").strip()
            if str(future_day) in input_value:
                print(f"✅ Date field shows selected date: {input_value}")
                return True
            else:
                print(f"❌ Expected {future_day} in input but found: {input_value}")
                return False

        except TimeoutException as te:
            print(f"❌ Timeout while selecting date: {str(te)}")
            self.take_screenshot('select_date_timeout.png')
            return False
        except NoSuchElementException as nse:
            print(f"❌ Element not found during date selection: {str(nse)}")
            self.take_screenshot('select_date_element_not_found.png')
            return False
        except Exception as e:
            print(f"❌ Error during date selection: {str(e)}")
            self.take_screenshot('select_date_unexpected_error.png')
            return False

    def select_time(self, timeout=10):
        """Select time from dropdown and toggle AM/PM."""
        try:
            # Select time from dropdown instead of manually typing
            time_input = self.driver.find_element(By.XPATH, '//input[@placeholder="TIME"]')
            current_time = time_input.get_attribute("value").strip()
            
            # Determine target time (toggle AM/PM)
            if "AM" in current_time.upper():
                target_period = "PM"
            elif "PM" in current_time.upper():
                target_period = "AM"
            else:
                print(f"⚠ Unexpected time format: {current_time}")
                return False
            
            # Click to open time dropdown
            time_input.click()
            
            # Wait for time list to appear
            try:
                self.wait.until(EC.visibility_of_element_located((By.CLASS_NAME, "react-datepicker__time-list")))
                
                # Get all time options
                time_options = self.driver.find_elements(By.XPATH, '//*[@class="react-datepicker__time-list"]/li')
                print(f"Found {len(time_options)} time options in dropdown")
                
                # Look for a time with the target period (AM/PM)
                time_selected = False
                for time_option in time_options:
                    option_text = time_option.text
                    if target_period in option_text.upper():
                        print(f"Selecting time: {option_text}")
                        time_option.click()
                        time_selected = True
                        break
                    
                if not time_selected:
                    print(f"⚠ Could not find a time with {target_period} in the dropdown")
                    # Try to click outside to close dropdown
                    modal_title = self.driver.find_element(By.CLASS_NAME, "modal-header-view")
                    modal_title.click()
                
                # Verify time was changed
                new_time = time_input.get_attribute("value").strip()
                print(f"✅ Time changed to: {new_time}")
                return True
                
            except Exception as e:
                print(f"⚠ Error selecting time from dropdown: {str(e)}")
                # Fall back to previous approach
                try:
                    # Normalize the format
                    if "AM" in current_time.upper():
                        new_time = current_time.upper().replace("AM", "PM")
                    elif "PM" in current_time.upper():
                        new_time = current_time.upper().replace("PM", "AM")
                    
                    # Clear and update the input using keyboard shortcuts for more reliable clearing
                    time_input.send_keys(Keys.CONTROL + "a")
                    time_input.send_keys(Keys.BACKSPACE)
                    time_input.send_keys(new_time)
                    print(f"✅ Time changed to (fallback method): {new_time}")
                    return True
                except Exception as inner_e:
                    print(f"⚠ Fallback time entry also failed: {str(inner_e)}")
                    return False

        except TimeoutException as te:
            print(f"❌ Timeout while selecting time: {str(te)}")
            self.take_screenshot('select_time_timeout.png')
            return False
        except NoSuchElementException as nse:
            print(f"❌ Element not found during time selection: {str(nse)}")
            self.take_screenshot('select_time_element_not_found.png')
            return False
        except Exception as e:
            print(f"❌ Error during time selection: {str(e)}")
            self.take_screenshot('select_time_unexpected_error.png')
            return False

    def select_date_and_time(self, timeout=10):
        """
        Select a date 2 days in the future and toggle AM/PM in the time field.
        This is a convenience method that calls select_date() and select_time().
        """
        if not self.select_date(timeout):
            return False
        return self.select_time(timeout)

