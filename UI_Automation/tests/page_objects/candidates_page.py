from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from page_objects.base_page import UserProfile
import re
import time
import traceback
from selenium.common.exceptions import TimeoutException, ElementNotInteractableException, StaleElementReferenceException, NoSuchElementException, WebDriverException, ElementClickInterceptedException
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.chrome.service import Service
import random

class CandidatesPage(UserProfile):
    """Page object for candidate operations"""
    
    # Locators (Example locators, update as needed)
    FIRST_NAME_FIELD = (By.XPATH, "//*[@class='first-name-container']/input")
    LAST_NAME_FIELD = (By.XPATH, "//*[@class='last-name-container']/input")
    EMAIL_FIELD = (By.XPATH, "//*[@class='common-email-input-container']/input")
    PHONE_FIELD = (By.XPATH, "//*[@class='common-phone-input-container']/div/input")
    CREATE_BUTTON = (By.XPATH, "//button[contains(text(), 'Create candidate')]")
    SAVING_MESSAGE = (By.XPATH, "//div[contains(text(), 'Saving')]")
    STATUS_MESSAGE_CONTAINER = (By.XPATH, "//*[contains(@class, 'status-message-container')]")
    EMAIL_TAB_BUTTON = (By.XPATH, "//*[@class='tabs-container']//div[contains(text(), 'Email')]")
    NOTES_TAB_BUTTON = (By.XPATH, "//*[@class='tabs-container']//div[contains(text(), 'Notes')]")
    TASKS_TAB_BUTTON = (By.XPATH, "//*[@class='tabs-container']//div[contains(text(), 'Tasks')]")
    SCHEDULE_TAB_BUTTON = (By.XPATH, "//*[@class='tabs-container']//div[contains(text(), 'Schedule')]")
    ACTIVITY_TAB_BUTTON =(By.XPATH,"//*[@class='tabs-container']//div[contains(text(), 'Activity')]")
    CALL_TAB_BUTTON = (By.XPATH, "//*[@class='tabs-container']//div[contains(text(), 'Calls')]")
    CC_TOGGLE_BUTTON = (By.XPATH, "//*[@class='to-label add-cc-button']")
    BCC_TOGGLE_BUTTON = (By.XPATH, "//*[@class='to-label add-bcc-button']")
    EMAIL_FROM_FIELD_DISPLAY = (By.XPATH, '//div[contains(@class, "singleValue")]')
    EMAIL_TO_FIELD_DISPLAY = (By.XPATH, '//*[@id="rf-prospect-action-container"]/div[1]/div/div[2]/div/div/div[2]/div/div/div/div[1]/div[1]')
    EMAIL_CC_FIELD_INPUT = (By.CSS_SELECTOR, '.cc-select-input input[type="text"]')
    EMAIL_BCC_FIELD_INPUT = (By.CSS_SELECTOR, '.bcc-select-input input[type="text"]')
    EMAIL_SUBJECT_FIELD = (By.XPATH, '//*[@class="subject-input"]')
    EMAIL_BODY_IFRAME = (By.ID, 'email-container_ifr')
    EMAIL_BODY_FIELD = (By.ID, 'tinymce')
    SEND_BUTTON = (By.XPATH, "//button[contains(text(),'Send')]")
    POST_BUTTON = (By.XPATH, "//button[contains(text(),'Post')]")
    SAVE_BUTTON = (By.XPATH, "//button[contains(text(),'Save')]")
    REPLY_BUTTON = (By.XPATH, "//*[contains(text(),'Reply')]")
    SAVE_EVENT_BUTTON = (By.XPATH, "//button[contains(text(),'Save event')]")
    SEND_LATER_BUTTON = (By.XPATH, "//a[@class='dropdown-item' and contains(text(), 'Send Later')]")
    CALL_LOG_BUTTON = (By.XPATH, "//*[contains(text(), 'Log call')]")
    ACTIVITY_LOG_SECTION = (By.XPATH, "//*[@class='prospect-logs-container']//div[contains(text(),'Activities')]")
    NOTES_LOG_SECTION = (By.XPATH, "//*[@class='prospect-logs-container']//div[contains(text(), 'Notes')]")
    CALL_LOG_SECTION = (By.XPATH, "//*[@class='prospect-logs-container']//div[contains(text(), 'Calls')]")
    TASKS_LOG_SECTION = (By.XPATH, "//*[@class='prospect-logs-container']//div[contains(text(), 'Tasks')]")
    SCHEDULE_EMAIL_BUTTON = (By.XPATH,"//*[@class='dropdown-split-arrow-button dropdown-toggle dropdown-toggle-split btn btn-primary']")
    SCHEDULE_EMAIL_DATE_INPUT = (By.CSS_SELECTOR, ".date-picker-input")
    SCHEDULE_EMAIL_SEND_BUTTON = (By.XPATH, "//button[contains(text(),'Schedule Email')]")
   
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
                self._take_screenshot_on_failure(method_name='validate_and_fill_field')
                return False
                
            # Click the field to focus it
            field.click()
            field.clear()
            # Send new text
            field.send_keys(text)
            print(f"Successfully filled field {locator} with text: {text}")
            return True
            
        except Exception as e:
            print(f"Error handling field {locator}: {str(e)}")
            self._take_screenshot_on_failure(method_name='validate_and_fill_field')
            return False
    
    def validate_warning_onDuplicate(self, locator, text):
        """
        Enters text into a field, clicks save, and validates the expected duplicate warning message.
        Args:
            locator: Tuple of (By, value) for the input field.
            text: Text to enter in the field (the duplicate value).
        Returns:
            bool: True if the expected warning is found, False otherwise.
        """
        try:
            field = self.wait.until(EC.presence_of_element_located(locator))

            if not field.is_enabled():
                print(f"Field {locator} is not editable")
                self._take_screenshot_on_failure(method_name='validate_warning_onDuplicate')
                return False

            field.click()
            field.clear()
            field.send_keys(text)
            print(f"Successfully filled field {locator} with duplicate text: {text}")

            # Use the generic button click method instead of the deleted specific one
            print(f"Clicking save button ({self.CREATE_BUTTON}) to check for duplicate warning...")
            if not self.click_and_validate_button(self.CREATE_BUTTON, 'Create candidate'): # Assuming 'Create candidate' is the button text
                 # click_and_validate_button likely handles screenshot on failure, but log context
                 print("Failed to click save button during duplicate validation.")
                 self._take_screenshot_on_failure(method_name='validate_warning_duplicate_save_click_fail') # Extra screenshot for context
                 return False

            # Wait for saving message to potentially appear and disappear
            try:
                print("Attempting to wait for saving message to disappear (if it appeared)...")
                # Wait for saving message to disappear (adjust timeout as needed)
                # This will time out harmlessly if the message never appeared or disappeared quickly
                WebDriverWait(self.driver, 3).until(EC.invisibility_of_element_located(self.SAVING_MESSAGE))
                print("Saving message disappeared or was not found (which is okay)." )
            except TimeoutException:
                print("Saving message did not disappear within timeout (or never appeared). Continuing...")

            # Add a small delay before checking the warning
            print("Adding small delay before checking warning...")
            time.sleep(0.5) # Added delay

            # Wait for the status/warning message container AND validate its text
            try:
                print("Waiting for warning message container with expected text...")
                # Wait until the container is visible AND its text contains one of the expected warnings
                # Using a condition that checks for partial text is often more robust
                WebDriverWait(self.driver, 10).until(
                    EC.text_to_be_present_in_element(self.STATUS_MESSAGE_CONTAINER, 'A profile with this') # Wait for partial expected text
                )
                print("Warning message container found with expected partial text.")

                # Re-fetch the element to get the full text reliably after the wait condition is met
                warning_element = self.driver.find_element(*self.STATUS_MESSAGE_CONTAINER)
                warning_text = warning_element.text.strip()
                print(f"Extracted warning text: '{warning_text}'")

                expected_warnings = ['A profile with this Email already exists', 'A profile with this Phone Number already exists']

                if any(warning in warning_text for warning in expected_warnings):
                    print(f"Expected warning message validated successfully: '{warning_text}'")
                    return True
                else:
                    # This path should be less likely now due to the wait condition
                    print(f"Validation FAILED: Unexpected warning message after waiting. Found: '{warning_text}'")
                    self._take_screenshot_on_failure(method_name='validate_warning_onDuplicate_failed_validation')
                    return False
            except TimeoutException:
                print("Validation FAILED: Timed out waiting for the expected warning message text.")
                # Get current text if container exists, otherwise say it wasn't found
                try:
                    current_container = self.driver.find_element(*self.STATUS_MESSAGE_CONTAINER)
                    current_text = current_container.text.strip()
                    print(f"Container found, but text was: '{current_text}'")
                except NoSuchElementException:
                    print("Warning message container was not found at all after timeout.")
                
                self._take_screenshot_on_failure(method_name='validate_warning_onDuplicate_timeout')
                return False

        except Exception as e:
            print(f"Error during duplicate validation for field {locator}: {str(e)}")
            self._take_screenshot_on_failure(method_name='validate_warning_onDuplicate_exception') # Specific screenshot name
            return False


    def fill_email_form(self, from_text, to_text,subject_text=None, body_text=None):
        """Fill the email form with the given parameters.

        Args:
            from_text: Expected text in the 'From' field.
            to_text: Text for the 'To' field.
            cc_text: Text for the 'CC' field (can be None or empty) if none then send cc_text.
            bcc_text: Text for the 'BCC' field (can be None or empty) if none then send bcc_text.
            subject_text: Text for the 'Subject' field.
        body_text: Text for the email body/text editor field.

        Returns:
            True if all validation and filling steps were successful, False otherwise.
        """
        all_successful = True
        # 1. Validate FROM field
        try:
            # Assuming a common pattern for react-select: find inner text element
            # Adjust locator as needed based on actual HTML structure of the displayed value
            actual_from_text_element = self.wait.until(EC.visibility_of_element_located(self.EMAIL_FROM_FIELD_DISPLAY))
            actual_from_text = actual_from_text_element.text.strip()

            if actual_from_text == from_text:
                print(f"SUCCESS: FROM field validated. Found: '{actual_from_text}'")
            else:
                print(f"FAILURE: FROM field validation failed. Expected: '{from_text}', Found: '{actual_from_text}'")
                self._take_screenshot_on_failure('fill_email_from_mismatch')
                all_successful = False
        except (NoSuchElementException, TimeoutException) as e:
            print(f"FAILURE: Could not find or validate FROM field ({self.EMAIL_FROM_FIELD_DISPLAY}): {e}")
            self._take_screenshot_on_failure('fill_email_from_not_found')
            all_successful = False

        # 2. Validate TO field text (as per comments)
        print(f"Validating TO field text. Expecting: '{to_text}'")
        try:
            # Find the element displaying the current 'To' value
            to_field_display_element = self.wait.until(EC.visibility_of_element_located(self.EMAIL_TO_FIELD_DISPLAY))
            actual_to_text = to_field_display_element.text.strip()
            
            if actual_to_text != to_text:
                 print(f"FAILURE: TO field validation failed. Expected: '{to_text}', Found: '{actual_to_text}'")
                 self._take_screenshot_on_failure('fill_email_to_mismatch')
                 all_successful = False
                 
        except (NoSuchElementException, TimeoutException) as e:
            print(f"FAILURE: Could not find or validate TO field text ({self.EMAIL_TO_FIELD_DISPLAY}): {e}")
            self._take_screenshot_on_failure('fill_email_to_not_found')
            all_successful = False
        # 5. Fill SUBJECT field
        print("Filling SUBJECT field...")
        try:
            # Custom interaction for Subject field
            print(f"Waiting for Subject input field: {self.EMAIL_SUBJECT_FIELD}")
            subject_input = self.wait.until(EC.visibility_of_element_located(self.EMAIL_SUBJECT_FIELD))
            # subject_input.click() # Optional
            subject_input.click()
            subject_input.clear()
            subject_input.send_keys(subject_text)
            print(f"SUCCESS: SUBJECT field filled with '{subject_text}' using direct send_keys")
            
        except (NoSuchElementException, TimeoutException, ElementNotInteractableException) as e:
             print(f"FAILURE: Could not fill SUBJECT field ({self.EMAIL_SUBJECT_FIELD}): {e}")
             self._take_screenshot_on_failure('fill_email_subject_error')
             all_successful = False

        return all_successful
    
    def fill_text_area(self, iframe_locator, body_locator, text):
        """Fills a text area field located within an iframe."""
        print("Filling text area...")
        try:
            # Switch to iframe
            print(f"Switching to iframe: {iframe_locator}")
            self.wait.until(EC.frame_to_be_available_and_switch_to_it(iframe_locator))
            print("Switched to iframe.")

            # Check if TinyMCE editor exists
            is_tinymce = self.driver.execute_script("""
                return (typeof tinymce !== 'undefined' && tinymce.editors && tinymce.editors.length > 0)
            """)
            
            if is_tinymce:
                print("TinyMCE editor detected, using JavaScript method")
                # Extract editor ID from iframe locator
                editor_id = iframe_locator[1].replace('_ifr', '')
                print(f"Using editor ID: {editor_id}")

                # Try using JavaScript with specific editor ID
                js_script = """
                    if (typeof tinymce !== 'undefined') {
                        var editor = tinymce.get(arguments[0]);
                        if (editor) {
                            editor.setContent(arguments[1]);
                            return true;
                        }
                    }
                    return false;
                """
                success = self.driver.execute_script(js_script, editor_id, text)
                
                if not success:
                    print("JavaScript method failed, falling back to traditional method")
                    self._use_traditional_input(body_locator, text)
            else:
                print("Regular text area detected, using traditional input method")
                self._use_traditional_input(body_locator, text)

            print(f"Successfully filled text area with: '{text[:50]}...'")
            return True

        except Exception as e:
            print(f"Error filling text area: {str(e)}")
            self._take_screenshot_on_failure('fill_text_area_error')
            return False
        finally:
            try:
                self.driver.switch_to.default_content()
                print("Switched back from iframe.")
            except Exception as switch_err:
                print(f"Warning: Failed to switch back from iframe: {switch_err}")

    def _use_traditional_input(self, body_locator, text):
        """Helper method to input text using traditional send_keys method."""
        body_element = self.wait.until(EC.visibility_of_element_located(body_locator))
        body_element.clear()
        body_element.send_keys(text)
        print("Text entered using traditional method")

    def select_dropdown_item_by_text(self, trigger_locator, item_text, items_xpath_template, dropdown_name="Dropdown"):
        """
        Clicks dropdown trigger and selects item by exact text match.
        
        Args:
            trigger_locator: Locator tuple for the dropdown trigger element
            item_text: The exact text to match
            items_xpath_template: Base XPath for option items
            dropdown_name: Name for logging purposes
        
        Returns:
            bool: True if item was found and clicked, False otherwise
        """
        method_name = f'select_{dropdown_name.replace(" ", "_")}'
        print(f"[{method_name}] Looking for option with text: '{item_text}'")
        
        try:
            # Click trigger to open dropdown with retry
            max_attempts = 3
            for attempt in range(max_attempts):
                try:
                    print(f"[{method_name}] Attempt {attempt + 1} to click trigger")
                    trigger = self.wait_for_element(trigger_locator)
                    trigger.click()
                    print(f"[{method_name}] Clicked dropdown trigger")
                    break
                except Exception as click_e:
                    if attempt == max_attempts - 1:
                        print(f"[{method_name}] Failed to click trigger after {max_attempts} attempts: {str(click_e)}")
                        raise
                    print(f"[{method_name}] Click attempt {attempt + 1} failed, retrying...")
                    time.sleep(1)
            
            # Wait for dropdown to be visible
            dropdown_locator = (By.XPATH, items_xpath_template)
            print(f"[{method_name}] Waiting for dropdown to be visible")
            WebDriverWait(self.driver, 10).until(
                EC.visibility_of_element_located(dropdown_locator)
            )
            
            # Multiple attempts to find and click the correct option
            for attempt in range(max_attempts):
                print(f"[{method_name}] Attempt {attempt + 1} to find and click option")
                
                # Get all options
                options = self.driver.find_elements(By.XPATH, items_xpath_template)
                print(f"[{method_name}] Found {len(options)} options")
                
                # Print all available options for debugging
                print(f"[{method_name}] Available options:")
                for opt in options:
                    try:
                        print(f"[{method_name}] - '{opt.text.strip()}'")
                    except:
                        print(f"[{method_name}] - <unable to get text>")
                
                # Traverse through options
                for option in options:
                    try:
                        option_text = option.text.strip()
                        print(f"[{method_name}] Checking option: '{option_text}'")
                        
                        # Check for exact text match
                        if option_text == item_text:
                            print(f"[{method_name}] Found matching option: '{option_text}'")
                            
                            # Try JavaScript click first
                            try:
                                print(f"[{method_name}] Attempting JavaScript click...")
                                self.driver.execute_script("arguments[0].click();", option)
                                print(f"[{method_name}] Successfully clicked option using JavaScript")
                                return True
                            except Exception as js_e:
                                print(f"[{method_name}] JavaScript click failed: {str(js_e)}, trying regular click")
                                try:
                                    option.click()
                                    print(f"[{method_name}] Successfully clicked option using regular click")
                                    return True
                                except Exception as click_e:
                                    print(f"[{method_name}] Regular click failed: {str(click_e)}")
                                    raise
                                
                    except StaleElementReferenceException:
                        print(f"[{method_name}] Option became stale, continuing to next")
                        continue
                    except Exception as e:
                        print(f"[{method_name}] Error checking option: {str(e)}")
                        continue
                
                if attempt < max_attempts - 1:
                    print(f"[{method_name}] No match found, waiting and retrying...")
                    time.sleep(1)
                    # Try clicking trigger again
                    trigger = self.wait_for_element(trigger_locator)
                    trigger.click()
            
            print(f"[{method_name}] No option found with exact text: '{item_text}' after {max_attempts} attempts")
            self._take_screenshot_on_failure(f"{method_name}_no_match")
            return False
            
        except Exception as e:
            print(f"[{method_name}] Error in dropdown selection: {str(e)}")
            traceback.print_exc()
            self._take_screenshot_on_failure(f"{method_name}_error")
            return False

    def wait_for_presence(self, locator, timeout=None):
        """Wait for an element to be present in the DOM using the default or specified timeout."""
        timeout = timeout if timeout else self.DEFAULT_TIMEOUT
        try:
            wait_instance = WebDriverWait(self.driver, timeout)
            return wait_instance.until(
                EC.presence_of_element_located(locator)
            )
        except TimeoutException:
            # You might want to add screenshot logic here too if needed
            # self._take_screenshot_on_failure(method_name=f'wait_for_presence_{locator[1]}')
            raise TimeoutException(f"Element not found in DOM within {timeout}s: {locator}")
        
    def validate_activity_log_cards(self, title_text, profile_text, timeout=10):
        """Validate activity log cards in sequence: title, profile, time, and body.
        Only proceeds with further validations if title matches."""
        try:
            cards = WebDriverWait(self.driver, timeout).until(
                EC.presence_of_all_elements_located((By.XPATH, '//*[@class="card-container-content-wrap"]'))
            )
            
            for index, card in enumerate(cards, start=1):
                print(f"\n🔍 Validating card {index}...")
                title_matches = False

                # 1. First validate Title
                try:
                    title_elem = card.find_elements(By.CSS_SELECTOR, ".card-title-container .title")
                    if title_elem and title_elem[0].text.strip():
                        current_title = title_elem[0].text.strip()
                        if title_text.lower() in current_title.lower():
                            print(f"✅ Title matches: {current_title}")
                            title_matches = True
                        else:
                            print(f"❌ Title doesn't match. Expected: {title_text}, Found: {current_title}")
                            continue  # Skip to next card if title doesn't match
                    else:
                        print("❌ Title is empty")
                        continue  # Skip to next card if title is empty
                except NoSuchElementException:
                    print("❌ Title element not found")
                    continue  # Skip to next card if title element not found

                # Only proceed with other validations if title matched
                if title_matches:
                    # 2. Validate Profile Name
                    try:
                        profile_elem = card.find_elements(By.CSS_SELECTOR, ".owner-container .title")
                        if profile_elem and profile_elem[0].text.strip():
                            current_profile = profile_elem[0].text.strip()
                            if profile_text.lower() in current_profile.lower():
                                print(f"✅ Profile matches: {current_profile}")
                            else:
                                print(f"⚠️ Profile doesn't match. Expected: {profile_text}, Found: {current_profile}")
                        else:
                            print("ℹ️ Profile is empty (may be optional)")
                    except NoSuchElementException:
                        print("ℹ️ Profile element not found (may be optional)")

                    # 3. Validate Timestamp
                    try:
                        time_elem = card.find_elements(By.CSS_SELECTOR, ".date-time span")
                        if time_elem and time_elem[0].text.strip():
                            print(f"✅ Timestamp present: {time_elem[0].text.strip()}")
                        else:
                            print("⚠️ Timestamp is empty")
                    except NoSuchElementException:
                        print("❌ Timestamp element not found")

                    # 4. Validate Description/Body
                    try:
                        desc_elem = card.find_elements(By.CSS_SELECTOR, ".desc")
                        if desc_elem and desc_elem[0].text.strip():
                            preview = desc_elem[0].text.strip()[:60]
                            print(f"✅ Description present: {preview}...")
                        else:
                            print("⚠️ Description is empty")
                    except NoSuchElementException:
                        print("❌ Description element not found")

        except Exception as e:
            print(f"🚨 Failed to load or validate activity log cards: {str(e)}")
            traceback.print_exc()  # Print full stack trace for debugging
            return False

        return True
    
    def add_mention(self, mention_name, mention_email):
        """
        Add a mention in notes by traversing the list and finding matching item.
        
        Args:
            mention_name: Name to look for in the mention list
            mention_email: Email to verify for the mention
            
        Returns:
            bool: True if match was found and clicked, False otherwise
        """
        try:
            print(f"Looking for mention: {mention_name} ({mention_email})")
            
            # Wait for dropdown menu to appear
            dropdown_xpath = "//*[@class='rte-autocomplete dropdown-menu']"
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.XPATH, dropdown_xpath))
            )
            print("Mention dropdown appeared")
            
            # Small delay to ensure list is populated
            time.sleep(1)
            
            # Get all list items
            items = self.driver.find_elements(By.XPATH, f"{dropdown_xpath}//li")
            print(f"Found {len(items)} mention items")
            
            # Traverse through items
            for item in items:
                try:
                    item_text = item.text.strip()
                    print(f"Checking item text: {item_text}")
                    
                    # Check if this item matches our criteria
                    if mention_name in item_text and mention_email in item_text:
                        print(f"Found matching item: {item_text}")
                        
                        # Try JavaScript click first
                        try:
                            print("Attempting JavaScript click...")
                            self.driver.execute_script("arguments[0].click();", item)
                            print("Successfully clicked mention using JavaScript")
                            return True
                        except Exception as js_e:
                            print(f"JavaScript click failed: {str(js_e)}, trying regular click")
                            item.click()
                            print("Successfully clicked mention using regular click")
                            return True
                            
                except StaleElementReferenceException:
                    print("Element became stale, continuing to next item")
                    continue
                except Exception as item_e:
                    print(f"Error checking item: {str(item_e)}")
                    continue
            
            print(f"No matching mention found for {mention_name} ({mention_email})")
            self._take_screenshot_on_failure('mention_not_found')
            return False
            
        except TimeoutException:
            print("Mention dropdown list did not appear")
            self._take_screenshot_on_failure('mention_list_timeout')
            return False
        except Exception as e:
            print(f"Error in add_mention_innotes: {str(e)}")
            traceback.print_exc()
            self._take_screenshot_on_failure('add_mention_error')
            return False


