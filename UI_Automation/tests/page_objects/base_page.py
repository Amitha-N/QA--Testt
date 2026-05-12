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
    """Base Page object for common functionalities and User Profile elements."""
    
    # Class variable to store the screenshot directory for the current run
    _current_run_screenshots_dir = None 
    
    # Constants (Can stay here or be moved to specific inheriting classes if not truly global)
    DEFAULT_TIMEOUT = 15 # Increased default timeout for general use
    # Ensure locators used by click_and_validate_button are tuples
    # Using normalize-space() for robustness against whitespace variations
    CREATE_CANDIDATES_BUTTON = (By.XPATH, "//button[normalize-space()='+ Candidate']")
    USER_NAME_BUTTON = (By.XPATH, "//div[contains(@class, 'user-name')]") # Assuming this is also a button/clickable div
    LOGOUT_BUTTON = (By.XPATH, "//p[contains(text(), 'Sign Out')]") # Already a tuple

    # Locators specific to User Profile interaction
    USER_NAME = (By.XPATH, "//img[@alt='User' and @class='user-profile-image'] | //div[@class='user-img-first-letter']")
    SAVE_BUTTON = (By.XPATH, "//button[contains(text(), 'Create candidate')]")
    FIRST_NAME_FIELD = (By.XPATH, "//*[@class='first-name-container']/input")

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

    def _take_screenshot_on_failure(self, method_name="unknown_method"):
        """Helper method to take a screenshot when a step fails (returns False)."""
        try:
            target_dir = self._determine_screenshot_dir()

            # Create filename: HHMMSS_method_name.png
            now = datetime.now()
            time_str = now.strftime("%H%M%S")
            safe_method_name = "".join([c if c.isalnum() else "_" for c in method_name])
            # Limit method name length if necessary
            safe_method_name = safe_method_name[:50] if len(safe_method_name) > 50 else safe_method_name
            screenshot_file = os.path.join(target_dir, f"{time_str}_{safe_method_name}.png")

            # Take and save screenshot
            self.driver.save_screenshot(screenshot_file)
            print(f"\nScreenshot saved due to failure in '{method_name}' at: {screenshot_file}")

        except Exception as e:
            print(f"\nFailed to take screenshot for failure in '{method_name}': {e}")

    def wait_for_element(self, locator, timeout=None):
        """Wait for an element to be visible and clickable using the default or specified timeout."""
        timeout = timeout if timeout else self.DEFAULT_TIMEOUT
        try:
            # Use the instance's wait object if specific timeout isn't needed
            # Or create a new wait if a different timeout is passed
            wait_instance = WebDriverWait(self.driver, timeout)
            return wait_instance.until(
                EC.element_to_be_clickable(locator)
            )
        except TimeoutException:
            # Add screenshot here if desired for wait failures
            # self._take_screenshot_on_failure(method_name=f'wait_for_element_{locator[1]}') 
            raise TimeoutException(f"Element not found or not clickable within {timeout}s: {locator}")
            
    def click_user_name(self):
        """Click on the user name/profile icon, trying multiple locators."""
        locators = [self.USER_NAME, self.USER_NAME_BUTTON]
        for locator in locators:
            try:
                user_element = self.wait_for_element(locator)
                try:
                    user_element.click()
                except ElementClickInterceptedException:
                    self.driver.execute_script("arguments[0].click();", user_element)
                return
            except TimeoutException:
                continue
        raise TimeoutException("User profile element not found with any known locator.")

    def click_and_validate_button(self, locator, expected_text: str, element_description: str = "button") -> bool:
        """
        Waits for, validates, and clicks an element found by the locator.

        Args:
            locator (tuple): The By locator tuple (e.g., (By.XPATH, "...")).
            expected_text (str): The expected text (or partial text) of the element (case-insensitive).
            element_description (str): A descriptive name for logging/screenshots.

        Returns:
            bool: True if validated and clicked successfully, False otherwise.
        """
        method_name = f'click_and_validate_{element_description.replace(" ", "_")}'
        element = None # Initialize element variable
        try:
            # 1. Wait for element to be clickable
            element = self.wait_for_element(locator) # Get the WebElement

            # 2. Validate Text (Case-Insensitive)
            if element is None: 
                 self._take_screenshot_on_failure(method_name=method_name + '_element_none')
                 return False
            
            actual_text = element.text.strip()
            if expected_text.lower() not in actual_text.lower():
                self._take_screenshot_on_failure(method_name=method_name + '_text_mismatch')
                return False

            # 3. Check if Displayed and Enabled
            if not element.is_displayed():
                print(f"[{method_name}] Error: Element '{element_description}' is not displayed (unexpected state).") # ADDED LOG
                self._take_screenshot_on_failure(method_name=method_name + '_not_displayed')
                return False
            if not element.is_enabled():
                print(f"[{method_name}] Error: Element '{element_description}' is not enabled (unexpected state).") # ADDED LOG
                self._take_screenshot_on_failure(method_name=method_name + '_not_enabled')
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
                    self._take_screenshot_on_failure(method_name=method_name + '_js_click_failed')
                    return False
            except Exception as click_e:
                 self._take_screenshot_on_failure(method_name=method_name + '_click_failed')
                 return False

        except TimeoutException:
             self._take_screenshot_on_failure(method_name=method_name + '_timeout') 
             return False 
        except Exception as e:
            self._take_screenshot_on_failure(method_name=method_name + '_unexpected_error') 
            return False

    def validate_and_enter_text(self, locator, text, field_description):
        """Waits for, validates (displayed, enabled), clears, and enters text into a field."""
        method_name = f'validate_and_enter_text_{field_description.replace(" ", "_")}'
        try:
            print(f"Waiting for field: {field_description} ({locator})")
            field = self.wait_for_element(locator)
            if not field.is_displayed():
                print(f"Error: Field '{field_description}' ({locator}) is not displayed.")
                self._take_screenshot_on_failure(method_name=method_name + '_not_displayed')
                return False
            if not field.is_enabled():
                print(f"Error: Field '{field_description}' ({locator}) is not enabled (not editable).")
                self._take_screenshot_on_failure(method_name=method_name + '_not_enabled')
                return False
            print(f"Field '{field_description}' is displayed and enabled.")
            field.clear()
            field.send_keys(text)
            print(f"Successfully entered text in '{field_description}'")
            return True
        except TimeoutException:
             print(f"Timeout waiting for '{field_description}' ({locator}).")
             self._take_screenshot_on_failure(method_name=method_name + '_timeout')
             return False
        except Exception as e:
            print(f"Error interacting with '{field_description}' ({locator}): {str(e)}")
            self._take_screenshot_on_failure(method_name=method_name + '_exception')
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
                self._take_screenshot_on_failure(f"{prefix}_side_menu_not_loaded")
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
                
                self._take_screenshot_on_failure(f"{prefix}_container_not_found")
                return False
            
            # Try popover approach first
            clicked = False
            popover_visible = False
            
            # Attempt to show popover with hover
            candidates_menu_icon = None
            try:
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
                        ).pause(0.25).perform()
                        time.sleep(0.2)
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
                time.sleep(0.5)
                
                # Check for popover - handle both variants (with children and without children)
                try:
                    # First try with the general pattern that matches both cases
                    WebDriverWait(self.driver, 3).until(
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
                            time.sleep(0.35)
                        self.driver.execute_script(
                            "arguments[0].dispatchEvent(new MouseEvent('mouseover', {'bubbles':true}));", container
                        )
                        time.sleep(0.5)
                        WebDriverWait(self.driver, 3).until(
                            EC.visibility_of_element_located((By.XPATH, "//div[contains(@class, 'new-side-menu-popover-container')]"))
                        )
                        popover_visible = True
                        print(f"Popover appeared for '{menu}' after JS hover")
                    except TimeoutException as e:
                        print(f"No popover appeared for '{menu}' after JS hover: {str(e)}")
                        self._take_screenshot_on_failure(f"{prefix}_no_popover")
                        popover_visible = False
            except Exception as e:
                print(f"ERROR during hover for '{menu}': {str(e)}")
                self._take_screenshot_on_failure(f"{prefix}_hover_error")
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
                                self._take_screenshot_on_failure(f"{prefix}_popover_click_failed")
                                clicked = False
                    else:
                        print(f"No clickable menu item found for '{menu}' in popover")
                        self._take_screenshot_on_failure(f"{prefix}_item_not_in_popover")
                        clicked = False
                        
                except Exception as e:
                    print(f"Error finding menu item '{menu}' in popover: {str(e)}")
                    self._take_screenshot_on_failure(f"{prefix}_popover_search_error")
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
                        self._take_screenshot_on_failure(f"{prefix}_all_clicks_failed")
                        return False
            
            # Check if navigation occurred
            time.sleep(1)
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
                self._take_screenshot_on_failure(f"{prefix}_navigation_failed")
                return False
                
        except Exception as e:
            print(f"Unexpected error validating menu '{menu}': {str(e)}")
            traceback.print_exc()  # Print stack trace for debugging
            self._take_screenshot_on_failure(f"{prefix}_unexpected_error")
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
                self._take_screenshot_on_failure('side_menu_items_not_found')
            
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
            timestamp = time.strftime("%H%M%S")
            date_folder = time.strftime("%d-%m-%Y")
            screenshot_dir = os.path.join(
                os.getcwd(), 
                'screenshots',
                'trigger_screenshot_folder',
                date_folder,
                f'run_{self.run_number}'
            )
            os.makedirs(screenshot_dir, exist_ok=True)
            
            screenshot_path = os.path.join(
                screenshot_dir,
                f'{timestamp}_{name}.png'
            )
            
            self.driver.save_screenshot(screenshot_path)
            print(f"Screenshot saved due to failure in '{name}' at: {screenshot_path}")
            return True
        except Exception as e:
            print(f"Failed to take screenshot '{name}': {str(e)}")
            return False

    def select_date_and_time(self, timeout=10):
        """Select a date 2 days in the future and toggle AM/PM in the time field."""
        try:
            # Wait for date picker to be visible
            self.wait.until(EC.visibility_of_element_located((By.CLASS_NAME, "react-datepicker")))

            # Step 1: Get today's date
            today = datetime.today()
            today_day = today.day
            future_date = today + timedelta(days=2)
            future_day = future_date.day
            future_month = future_date.strftime("%B")
            future_year = future_date.year

            # Step 1.1: Verify previous days are disabled
            disabled_days = self.driver.find_elements(By.CSS_SELECTOR, ".react-datepicker__day--disabled")
            for day in disabled_days:
                try:
                    day_num = int(day.text)
                    if day_num < today_day and "react-datepicker__day--outside-month" not in day.get_attribute("class"):
                        print(f"✅ Past day {day_num} is disabled as expected.")
                except ValueError:
                    continue

            # Step 2: Navigate to the correct month if future date is in next month
            while True:
                current_month_text = self.driver.find_element(By.CLASS_NAME, "react-datepicker__current-month").text
                if f"{future_month} {future_year}" in current_month_text:
                    break
                next_btn = self.driver.find_element(By.CSS_SELECTOR, ".react-datepicker__navigation--next")
                next_btn.click()
                time.sleep(1)

            # Step 3: Select future date (2 days from today)
            future_day_elements = self.driver.find_elements(By.CSS_SELECTOR, f".react-datepicker__day--0{future_day:02d}")
            for el in future_day_elements:
                if "react-datepicker__day--disabled" not in el.get_attribute("class"):
                    el.click()
                    break

            # Step 4: Check if selected date reflects in input field
            date_input = self.driver.find_element(By.XPATH, '//input[@placeholder="Date"]')
            expected_date_str = future_date.strftime("%-d %B, %Y").replace(" 0", " ")
            input_value = date_input.get_attribute("value").strip()
            if str(future_day) in input_value:
                print(f"✅ Date field shows selected date: {input_value}")
            else:
                print(f"❌ Expected {future_day} in input but found: {input_value}")

            # Step 5: Select time from dropdown instead of manually typing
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
                except Exception as inner_e:
                    print(f"⚠ Fallback time entry also failed: {str(inner_e)}")
                    return False

            return True
        except TimeoutException as te:
            print(f"❌ Timeout while selecting date and time: {str(te)}")
            self._take_screenshot_on_failure('select_date_timeout')
            return False
        except NoSuchElementException as nse:
            print(f"❌ Element not found during date selection: {str(nse)}")
            self._take_screenshot_on_failure('select_date_element_not_found')
            return False
        except Exception as e:
            print(f"❌ Error during date selection: {str(e)}")
            self._take_screenshot_on_failure('select_date_unexpected_error')
            return False

