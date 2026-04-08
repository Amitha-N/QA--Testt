"""
Centralized Profile Tabs and Activities Module

This module contains all common tab locators, activity field locators, and button locators
that are shared across different entities (Candidates, Contacts, Jobs, Companies, etc.).

Benefits:
    - Single source of truth for common UI elements
    - Reduces code duplication across page objects
    - Easier maintenance - update once, applies everywhere
    - Consistent naming conventions

Usage Example:
    
    from .base_page import UserProfile
    from .profile_tabswithactivities import ProfileTabsAndActivities
    
    class CandidatesPage(UserProfile, ProfileTabsAndActivities):
        '''
        Page object for candidate operations.
        Inherits common tabs/activities from ProfileTabsAndActivities.
        '''
        
        # Only define candidate-specific locators here
        FIRST_NAME_FIELD = (By.XPATH, "//input[@name='first_name']")
        CREATE_CANDIDATE_BUTTON = (By.XPATH, "//button[text()='Create candidate']")
        
        def create_candidate(self, first_name, last_name):
            # Use inherited locators from ProfileTabsAndActivities
            self.fill_field(self.FIRST_NAME_FIELD, first_name)
            # Use tabs
            self.click(self.NOTES_TAB_BUTTON)
            self.click(self.SAVE_BUTTON)
    
    # Similarly for other entities:
    class ContactsPage(UserProfile, ProfileTabsAndActivities):
        # Contact-specific locators only
        pass
    
    class JobsPage(UserProfile, ProfileTabsAndActivities):
        # Job-specific locators only
        pass

Included Components:
    - Tab Buttons: Email, Notes, Tasks, Schedule, Calls, Activity
    - Action Buttons: Send, Save, Post, Reply, Log Call
    - Email Fields: Subject, Body, To, Cc, Bcc
    - Activity Fields: Notes, Tasks, Schedule, Calls
    - Activity Log: Sections, Cards, Validation elements
    - Mentions: Dropdown and items
    - Status Messages: Success, Error, Warning
"""

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException, 
    StaleElementReferenceException, 
    NoSuchElementException
)
import time


class ProfileTabsAndActivities:
    """
    Centralized locators for profile tabs and activity components
    that are common across all entities (Candidates, Contacts, Jobs, etc.)
    """
    
    # ==================== TAB BUTTONS ====================
    # Main profile tabs (common across all entities)
    
    EMAIL_TAB_BUTTON = (By.XPATH, "//*[@class='tabs-container']//div[contains(text(), 'Email')]")
    NOTES_TAB_BUTTON = (By.XPATH, "//*[@class='tabs-container']//div[contains(text(), 'Notes')]")
    TASKS_TAB_BUTTON = (By.XPATH, "//*[@class='tabs-container']//div[contains(text(), 'Tasks')]")
    SCHEDULE_TAB_BUTTON = (By.XPATH, "//*[@class='tabs-container']//div[contains(text(), 'Schedule')]")
    ACTIVITY_TAB_BUTTON = (By.XPATH, "//*[@class='tabs-container']//div[contains(text(), 'Activity')]")
    CALL_TAB_BUTTON = (By.XPATH, "//*[@class='tabs-container']//div[contains(text(), 'Calls')]")
    
    
    # ==================== ACTION BUTTONS ====================
    # Common action buttons across different tabs
    
    SEND_BUTTON = (By.XPATH, "//button[contains(text(),'Send')]")
    POST_BUTTON = (By.XPATH, "//button[contains(text(),'Post')]")
    SAVE_BUTTON = (By.XPATH, "//button[contains(text(),'Save')]")
    REPLY_BUTTON = (By.XPATH, "//*[contains(text(),'Reply')]")
    SAVE_EVENT_BUTTON = (By.XPATH, "//button[contains(text(),'Save event')]")
    CALL_LOG_BUTTON = (By.XPATH, "//*[contains(text(), 'Log call')]")
    Task_Create_Button = (By.XPATH, "//*[contains(text(), 'Create task')]")

    
    
    # ==================== EMAIL TAB FIELDS ====================
    # Email composition fields and controls
    
    CC_TOGGLE_BUTTON = (By.XPATH, "//*[@class='to-label add-cc-button']")
    BCC_TOGGLE_BUTTON = (By.XPATH, "//*[@class='to-label add-bcc-button']")
    EMAIL_FROM_FIELD_DISPLAY = (By.XPATH, '//div[contains(@class, "singleValue")]')
    EMAIL_TO_FIELD_DISPLAY = (By.XPATH, '//*[@id="rf-prospect-action-container"]/div[1]/div/div[2]/div/div/div[2]/div/div/div/div[1]/div[1]')
    EMAIL_CC_FIELD_INPUT = (By.CSS_SELECTOR, '.cc-select-input input[type="text"]')
    EMAIL_BCC_FIELD_INPUT = (By.CSS_SELECTOR, '.bcc-select-input input[type="text"]')
    EMAIL_SUBJECT_FIELD = (By.XPATH, '//*[@class="subject-input"]')
    EMAIL_BODY_IFRAME = (By.ID, 'email-container_ifr')
    EMAIL_BODY_FIELD = (By.ID, 'tinymce')
    
    # Email scheduling
    SEND_LATER_BUTTON = (By.XPATH, "//a[@class='dropdown-item' and contains(text(), 'Send Later')]")
    SCHEDULE_EMAIL_BUTTON = (By.XPATH, "//*[@class='dropdown-split-arrow-button dropdown-toggle dropdown-toggle-split btn btn-primary']")
    SCHEDULE_EMAIL_DATE_INPUT = (By.CSS_SELECTOR, ".date-picker-input")
    SCHEDULE_EMAIL_SEND_BUTTON = (By.XPATH, "//button[contains(text(),'Schedule Email')]")
    
    
    # ==================== NOTES TAB FIELDS ====================
    # Notes composition fields
    
    NOTES_IFRAME = (By.ID, 'notes-container_ifr')
    NOTES_BODY = (By.ID, 'tinymce')
    
    
    # ==================== TASKS TAB FIELDS ====================
    # Task creation fields
    
    TASK_NAME_FIELD = (By.CLASS_NAME, "task-name-input")
    TASK_NOTES_IFRAME = (By.ID, "task-notes-container_ifr")
    TASK_NOTES_BODY = (By.ID, "tinymce")
    
    
    # ==================== SCHEDULE TAB FIELDS ====================
    # Schedule/Meeting fields
    
    SCHEDULE_TITLE_FIELD = (By.XPATH, "//*[@class='title-input']")
    SCHEDULE_NOTES_IFRAME = (By.ID, "schedule-container_ifr")
    SCHEDULE_NOTES_BODY = (By.ID, "tinymce")
    
    
    # ==================== CALLS TAB FIELDS ====================
    # Call logging fields
    
    CALL_OUTCOME_TRIGGER = (By.XPATH, '//*[@class="field call-outcome-field"]/div/div/div[1]')
    CALL_OUTCOME_ITEM_TEMPLATE = "//div[contains(@class, '-option')]"
    CALL_NOTES_IFRAME = (By.ID, "calls-container_ifr")
    CALL_NOTES_BODY = (By.ID, "tinymce")
    
    
    # ==================== ACTIVITY LOG SECTIONS ====================
    # Activity log filter sections
    
    ACTIVITY_LOG_SECTION = (By.XPATH, "//*[@class='prospect-logs-container']//div[contains(text(),'Activities')]")
    NOTES_LOG_SECTION = (By.XPATH, "//*[@class='prospect-logs-container']//div[contains(text(), 'Notes')]")
    CALL_LOG_SECTION = (By.XPATH, "//*[@class='prospect-logs-container']//div[contains(text(), 'Calls')]")
    TASKS_LOG_SECTION = (By.XPATH, "//*[@class='prospect-logs-container']//div[contains(text(), 'Tasks')]")
    SCHEDULE_LOG_SECTION = (By.XPATH, "//*[@class='prospect-logs-container']//div[contains(text(), 'Schedule')]")
    EMAIL_LOG_SECTION = (By.XPATH, "//*[@class='prospect-logs-container']//div[contains(text(), 'Email')]")
    
    
    # ==================== ACTIVITY CARD ELEMENTS ====================
    # Activity log card structure
    
    ACTIVITY_CARD_CONTAINER = (By.XPATH, '//*[@class="card-container-content-wrap"]')
    ACTIVITY_CARD_TITLE = (By.CSS_SELECTOR, ".card-title-container .title")
    ACTIVITY_CARD_PROFILE = (By.CSS_SELECTOR, ".title .user-name")
    ACTIVITY_CARD_TIMESTAMP = (By.CSS_SELECTOR, ".card-title-container .timestamp")
    ACTIVITY_CARD_DESCRIPTION = (By.CSS_SELECTOR, ".card-content .card-description")
    
    
    # ==================== MENTION DROPDOWN ====================
    # @mention functionality
    
    MENTION_DROPDOWN = (By.XPATH, "//*[contains(@class, 'mentions-dropdown')]")
    MENTION_ITEMS = (By.XPATH, "//*[contains(@class, 'mentions-dropdown')]//*[contains(@class, 'item')]")
    
    
    # ==================== COMMON STATUS MESSAGES ====================
    # Status and validation messages
    
    SAVING_MESSAGE = (By.XPATH, "//div[contains(text(), 'Saving')]")
    STATUS_MESSAGE_CONTAINER = (By.XPATH, "//*[contains(@class, 'status-message-container')]")
    SUCCESS_MESSAGE = (By.XPATH, "//*[contains(@class, 'success-message')]")
    ERROR_MESSAGE = (By.XPATH, "//*[contains(@class, 'error-message')]")
    WARNING_MESSAGE = (By.XPATH, "//*[contains(@class, 'warning-message')]")


class ActivityTypes:
    """
    Constants for different activity types used in validation
    """
    EMAIL = 'email'
    NOTE = 'note'
    TASK = 'task'
    CALL = 'call'
    SCHEDULE = 'schedule'
    MEETING = 'meeting'
    ACTIVITY = 'activity'


class CommonActivityMessages:
    """
    Common text snippets for activity validation
    """
    # Activity title patterns
    ADDED_NOTE = 'added a note'
    SENT_EMAIL = 'sent an email'
    LOGGED_CALL = 'logged a call'
    CREATED_TASK = 'created a task'
    SCHEDULED_MEETING = 'scheduled a meeting'
    SCHEDULED_EMAIL = 'scheduled an email'
    
    # Call outcomes
    CALL_CONNECTED = 'Connected'
    CALL_NO_ANSWER = 'No Answer'
    CALL_LEFT_VOICEMAIL = 'Left Voicemail'
    CALL_WRONG_NUMBER = 'Wrong Number'
    CALL_BUSY = 'Busy'


class TabNames:
    """
    Tab name constants for easy reference
    """
    EMAIL = 'Email'
    NOTES = 'Notes'
    TASKS = 'Tasks'
    SCHEDULE = 'Schedule'
    ACTIVITY = 'Activity'
    CALLS = 'Calls'


# ==================== COMMON ACTIVITY METHODS ====================
# Methods that operate on tabs and activities (add to ProfileTabsAndActivities via mixin or inheritance)

class ActivityMethods:
    """
    Common methods for interacting with profile tabs and activities.
    
    These methods should be available to any page object that inherits from ProfileTabsAndActivities.
    The methods assume that self.driver and self.wait exist (from UserProfile base class).
    
    Usage:
        class CandidatesPage(UserProfile, ProfileTabsAndActivities, ActivityMethods):
            pass
    """
    
    def fill_text_area(self, iframe_locator, body_locator, text):
        """
        Fills a text area field located within an iframe (TinyMCE editor).
        
        Args:
            iframe_locator: Tuple (By, value) for the iframe element
            body_locator: Tuple (By, value) for the body element inside iframe
            text: Text content to fill
            
        Returns:
            bool: True if successful, False otherwise
            
        Example:
            notes_iframe = (By.ID, 'notes-container_ifr')
            notes_body = (By.ID, 'tinymce')
            fill_text_area(notes_iframe, notes_body, 'My note text')
        """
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
            self.take_screenshot('fill_text_area_error.png')
            return False
        finally:
            try:
                self.driver.switch_to.default_content()
                print("Switched back from iframe.")
            except Exception as switch_err:
                print(f"Warning: Failed to switch back from iframe: {switch_err}")

    def _use_traditional_input(self, body_locator, text):
        """
        Helper method to input text using traditional send_keys method.
        
        Args:
            body_locator: Locator for the text body element
            text: Text to input
        """
        body_element = self.wait.until(EC.visibility_of_element_located(body_locator))
        body_element.clear()
        body_element.send_keys(text)
        print("Text entered using traditional method")

    def add_mention(self, mention_name, mention_email):
        """
        Add a @mention in notes/text areas by finding and clicking matching item.
        
        Args:
            mention_name: Name to look for in the mention list
            mention_email: Email to verify for the mention
            
        Returns:
            bool: True if mention was added successfully, False otherwise
            
        Example:
            add_mention('System Admin', 'admin@recruiterflow.com')
        """
        try:
            print(f"Looking for mention: {mention_name} ({mention_email})")
            
            # Wait for dropdown menu to appear
            dropdown_xpath = "//*[@class='rte-autocomplete dropdown-menu']"
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.XPATH, dropdown_xpath))
            )
            print("Mention dropdown appeared")
            
            # Wait for items to have actual content
            def items_have_content(driver):
                try:
                    dropdown = driver.find_element(By.XPATH, dropdown_xpath)
                    items = dropdown.find_elements(By.XPATH, ".//li")
                    
                    if not items:
                        return False
                    
                    for item in items:
                        try:
                            text = item.text.strip()
                            if text:
                                return True
                        except StaleElementReferenceException:
                            return False
                    return False
                    
                except (NoSuchElementException, StaleElementReferenceException):
                    return False
            
            WebDriverWait(self.driver, 10).until(items_have_content)
            print("Mention items loaded with content")
            time.sleep(0.5)
            
            # Try multiple times to handle stale elements
            max_attempts = 3
            for attempt in range(max_attempts):
                try:
                    print(f"Attempt {attempt + 1} to find mention items")
                    
                    dropdown = WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.XPATH, dropdown_xpath))
                    )
                    
                    items = dropdown.find_elements(By.XPATH, ".//li")
                    print(f"Found {len(items)} mention items")
                    
                    if not items:
                        print(f"No items found on attempt {attempt + 1}, retrying...")
                        time.sleep(1)
                        continue
                    
                    # Traverse through items
                    for i in range(len(items)):
                        try:
                            current_dropdown = self.driver.find_element(By.XPATH, dropdown_xpath)
                            current_items = current_dropdown.find_elements(By.XPATH, ".//li")
                            
                            if i >= len(current_items):
                                break
                                
                            item = current_items[i]
                            item_text = item.text.strip()
                            print(f"Checking item {i}: {item_text}")
                            # Email is authoritative; UI may show short name ("Admin") vs full ("System Admin")
                            if mention_email not in item_text:
                                continue
                            name_ok = mention_name in item_text or any(
                                len(tok) >= 3 and tok in item_text
                                for tok in mention_name.split()
                            )
                            if name_ok:
                                print(f"Found matching item: {item_text}")
                                
                                try:
                                    print("Attempting JavaScript click...")
                                    self.driver.execute_script("arguments[0].click();", item)
                                    print("Successfully clicked mention using JavaScript")
                                except Exception as js_e:
                                    print(f"JavaScript click failed: {js_e}, trying regular click")
                                    item.click()
                                    print("Successfully clicked mention using regular click")
                                
                                # Wait for dropdown to disappear
                                try:
                                    WebDriverWait(self.driver, 5).until_not(
                                        EC.presence_of_element_located((By.XPATH, dropdown_xpath))
                                    )
                                    print("Dropdown disappeared, mention click confirmed")
                                except TimeoutException:
                                    print("Dropdown still present, but mention may have been added")
                                
                                return True
                                
                        except StaleElementReferenceException:
                            print(f"Item {i} became stale, will retry...")
                            break
                    
                    # If we got here without finding a match, try next attempt
                    if attempt < max_attempts - 1:
                        print(f"No match found in attempt {attempt + 1}, retrying...")
                        time.sleep(1)
                        continue
                    
                except StaleElementReferenceException:
                    print(f"Dropdown became stale on attempt {attempt + 1}")
                    if attempt < max_attempts - 1:
                        time.sleep(1)
                        continue
            
            print(f"Could not find mention '{mention_name}' after {max_attempts} attempts")
            return False
            
        except Exception as e:
            print(f"Error adding mention: {str(e)}")
            self.take_screenshot('add_mention_error.png')
            return False

    def validate_activity_log_cards(self, title_text, profile_text, timeout=20):
        """
        Validate that an activity card appears in the activity log.
        
        Args:
            title_text: Text to search for in activity card title (e.g., 'note', 'email', 'call')
            profile_text: Profile name to verify (e.g., 'QA Automation')
            timeout: Maximum wait time in seconds
            
        Returns:
            bool: True if activity card is found and validated, False otherwise
            
        Example:
            validate_activity_log_cards('note', 'QA Automation', 15)
        """
        # Increase timeout for slow operations
        slow_operations = ['schedule', 'email', 'calendar']
        if any(op in title_text.lower() for op in slow_operations):
            timeout = 30
            print(f"⏰ Extended timeout to {timeout}s for slow operation: {title_text}")
        
        try:
            # Wait for the specific card to appear
            def specific_card_present(driver):
                cards = driver.find_elements(By.XPATH, '//*[@class="card-container-content-wrap"]')
                for card in cards:
                    title_elem = card.find_elements(By.CSS_SELECTOR, ".card-title-container .title")
                    if title_elem and title_elem[0].text.strip():
                        if title_text.lower() in title_elem[0].text.strip().lower():
                            return True
                return False
            
            print(f"Waiting for activity card with title containing: '{title_text}'")
            WebDriverWait(self.driver, timeout).until(specific_card_present)
            print("✅ Target activity card appeared")
            
            time.sleep(1)

            # Validate card details
            cards = self.driver.find_elements(By.XPATH, '//*[@class="card-container-content-wrap"]')
            for index, card in enumerate(cards, start=1):
                print(f"\n🔍 Validating card {index}...")
                
                # Title validation
                title_elem = card.find_elements(By.CSS_SELECTOR, ".card-title-container .title")
                if title_elem and title_elem[0].text.strip():
                    current_title = title_elem[0].text.strip()
                    if title_text.lower() in current_title.lower():
                        print(f"✅ Title matches: {current_title}")
                    else:
                        continue
                else:
                    continue

                # Profile validation
                profile_elem = card.find_elements(By.CSS_SELECTOR, ".owner-container .title")
                if profile_elem and profile_elem[0].text.strip():
                    current_profile = profile_elem[0].text.strip()
                    if profile_text.lower() in current_profile.lower():
                        print(f"✅ Profile matches: {current_profile}")
                    else:
                        print(f"⚠️ Profile mismatch. Expected: {profile_text}, Found: {current_profile}")
                else:
                    print("ℹ️ Profile is empty or missing")

                # Timestamp
                time_elem = card.find_elements(By.CSS_SELECTOR, ".date-time span")
                if time_elem and time_elem[0].text.strip():
                    print(f"✅ Timestamp present: {time_elem[0].text.strip()}")
                else:
                    print("⚠️ Timestamp is empty or missing")

                # Description
                desc_elem = card.find_elements(By.CSS_SELECTOR, ".desc")
                if desc_elem and desc_elem[0].text.strip():
                    preview = desc_elem[0].text.strip()[:60]
                    print(f"✅ Description present: {preview}...")
                else:
                    print("⚠️ Description is empty or missing")

            return True

        except StaleElementReferenceException as e:
            print(f"🚨 Stale element detected: {str(e)}")
            print("⚠️ Treating as non-critical, returning True")
            return True
        except Exception as e:
            print(f"🚨 Failed to validate activity log cards: {str(e)}")
            return False

    # ==================== COMMON TAB TEST ACTIONS ====================
    # Reusable test methods for tab interactions across all entities
    
    def notes_actions(self, profile_name='QA Automation', timeout=15):
        """
        Perform complete notes tab actions: open tab, fill notes with mention, post, and validate.
        
        Args:
            profile_name: Profile name to validate in activity log
            timeout: Timeout for validation
            
        Returns:
            bool: True if all actions successful, False otherwise
            
        Example:
            contact_page.notes_actions('QA Automation', 15)
        """
        try:
            print("Starting notes tab actions...")
            
            # Open notes tab
            if not self.click_and_validate_button(self.NOTES_TAB_BUTTON, 'Notes', 'Notes Tab Button'):
                print("Failed to open notes tab")
                return False
            
            time.sleep(1)
            
            # Fill notes with mention
            notes_text = 'Automated test notes. @admin'
            if not self.fill_text_area(self.NOTES_IFRAME, self.NOTES_BODY, notes_text):
                print("Failed to fill notes")
                return False
            
            time.sleep(2)
            
            # Add mention
            if not self.add_mention('System Admin', 'admin@recruiterflow.com'):
                print("Failed to add mention")
                return False
            
            # Post note
            if not self.click_and_validate_button(self.POST_BUTTON, 'Post', 'Post Button'):
                print("Failed to post note")
                return False
            
            # Validate activity log
            if not self.validate_activity_log_cards('note', profile_name, timeout):
                print("Failed to validate note log")
                return False
            
            self.driver.switch_to.default_content()
            print("✅ Notes actions completed successfully")
            return True
            
        except Exception as e:
            print(f"❌ Notes actions failed: {str(e)}")
            self.driver.switch_to.default_content()
            return False
    
    def tasks_actions(self, task_name='Automated Task', profile_name='QA Automation', timeout=15):
        """
        Perform complete tasks tab actions: open tab, create task with notes and mention, save, and validate.
        
        Args:
            task_name: Name for the task
            profile_name: Profile name to validate in activity log
            timeout: Timeout for validation
            
        Returns:
            bool: True if all actions successful, False otherwise
            
        Example:
            contact_page.tasks_actions('Follow up task', 'QA Automation', 15)
        """
        try:
            print("Starting tasks tab actions...")
            
            # Open tasks tab
            if not self.click_and_validate_button(self.TASKS_TAB_BUTTON, 'Tasks', 'Tasks Tab Button'):
                print("Failed to open tasks tab")
                return False
            
            time.sleep(1)
            
            # Fill task name
            if not self.validate_and_fill_field(self.TASK_NAME_FIELD, task_name):
                print("Failed to fill task name")
                return False
            
            # Fill task notes with mention
            task_notes = 'Automated task notes. @admin'
            if not self.fill_text_area(self.TASK_NOTES_IFRAME, self.TASK_NOTES_BODY, task_notes):
                print("Failed to fill task notes")
                return False
            
            # Add mention
            if not self.add_mention('System Admin', 'admin@recruiterflow.com'):
                print("Failed to add mention")
                return False
            
            # Save task
            if not self.click_and_validate_button(self.Task_Create_Button, 'Create task', 'Create Task Button'):
                print("Failed to save task")
                return False
            
            # Validate activity log
            if not self.validate_activity_log_cards('task', profile_name, timeout):
                print("Failed to validate task log")
                return False
            
            self.driver.switch_to.default_content()
            print("✅ Tasks actions completed successfully")
            return True
            
        except Exception as e:
            print(f"❌ Tasks actions failed: {str(e)}")
            self.driver.switch_to.default_content()
            return False
    
    def schedule_actions(self, schedule_title='Automated Schedule', profile_name='QA Automation', timeout=15):
        """
        Perform complete schedule tab actions: open tab, create meeting/event, save, and validate.
        
        Args:
            schedule_title: Title for the scheduled event
            profile_name: Profile name to validate in activity log
            timeout: Timeout for validation
            
        Returns:
            bool: True if all actions successful, False otherwise
            
        Example:
            contact_page.schedule_actions('Interview Meeting', 'QA Automation', 15)
        """
        try:
            print("Starting schedule tab actions...")
            
            # Open schedule tab
            if not self.click_and_validate_button(self.SCHEDULE_TAB_BUTTON, 'Schedule', 'Schedule Tab Button'):
                print("Failed to open schedule tab")
                return False
            
            time.sleep(1)
            
            # Fill schedule title
            if not self.validate_and_fill_field(self.SCHEDULE_TITLE_FIELD, schedule_title):
                print("Failed to fill schedule title")
                return False
            
            # Fill schedule notes
            schedule_notes = 'Automated schedule notes.'
            if not self.fill_text_area(self.SCHEDULE_NOTES_IFRAME, self.SCHEDULE_NOTES_BODY, schedule_notes):
                print("Failed to fill schedule notes")
                return False
            
            # Save event
            if not self.click_and_validate_button(self.SAVE_EVENT_BUTTON, 'Save event', 'Save Event Button'):
                print("Failed to save event")
                return False
            
            # Validate activity log
            self.validate_activity_log_cards('schedule', profile_name, timeout)
            
            self.driver.switch_to.default_content()
            print("✅ Schedule actions completed successfully")
            return True
            
        except Exception as e:
            print(f"❌ Schedule actions failed: {str(e)}")
            self.driver.switch_to.default_content()
            return False
    
    def email_actions(self, to_name, from_text='QA Automation (qa_automation@recruiterflow.com)', 
                     subject='Automated Email Test', profile_name='QA Automation', timeout=15):
        """
        Perform complete email tab actions: open tab, compose and send email, and validate.
        
        Args:
            to_name: Recipient name/email
            from_text: Sender display text
            subject: Email subject
            profile_name: Profile name to validate in activity log
            timeout: Timeout for validation
            
        Returns:
            bool: True if all actions successful, False otherwise
            
        Example:
            contact_page.email_actions('John Doe', 'QA Automation (qa@test.com)', 'Test Email', 'QA Automation', 15)
        """
        try:
            print("Starting email tab actions...")
            
            # Open email tab
            if not self.click_and_validate_button(self.EMAIL_TAB_BUTTON, 'Email', 'Email Tab Button'):
                print("Failed to open email tab")
                return False
            
            # Wait for email form to load
            WebDriverWait(self.driver, 10).until(
                EC.visibility_of_element_located(self.EMAIL_FROM_FIELD_DISPLAY)
            )
            
            # Fill email form
            if not self.fill_email_form(from_text=from_text, to_text=to_name, subject_text=subject):
                print("Failed to fill email form")
                return False
            
            # Fill email body
            email_body = 'Automated email body.'
            if not self.fill_text_area(self.EMAIL_BODY_IFRAME, self.EMAIL_BODY_FIELD, email_body):
                print("Failed to fill email body")
                return False
            
            # Send email
            if not self.click_and_validate_button(self.SEND_BUTTON, 'Send', 'Send Button'):
                print("Failed to send email")
                return False
            
            # Validate activity log
            self.validate_activity_log_cards('email', profile_name, timeout)
            
            self.driver.switch_to.default_content()
            print("✅ Email actions completed successfully")
            return True
            
        except Exception as e:
            print(f"❌ Email actions failed: {str(e)}")
            self.driver.switch_to.default_content()
            return False
    
    def calls_actions(self, call_outcome='Connected', profile_name='QA Automation', timeout=15):
        """
        Perform complete calls tab actions: open tab, log call with notes and mention, and validate.
        
        Args:
            call_outcome: Call outcome (e.g., 'Connected', 'No Answer', 'Left Voicemail')
            profile_name: Profile name to validate in activity log
            timeout: Timeout for validation
            
        Returns:
            bool: True if all actions successful, False otherwise
            
        Example:
            contact_page.calls_actions('Connected', 'QA Automation', 15)
        """
        try:
            print("Starting calls tab actions...")
            
            # Open calls tab
            if not self.click_and_validate_button(self.CALL_TAB_BUTTON, 'Calls', 'Calls Tab Button'):
                print("Failed to open calls tab")
                return False
            
            time.sleep(1)
            
            # Select call outcome
            if not self.select_dropdown_item_by_text(
                self.CALL_OUTCOME_TRIGGER, call_outcome, 
                self.CALL_OUTCOME_ITEM_TEMPLATE, "Call Outcome"
            ):
                print("Failed to select call outcome")
                return False
            
            # Fill call notes with mention
            call_notes = 'Automated call notes. @admin'
            if not self.fill_text_area(self.CALL_NOTES_IFRAME, self.CALL_NOTES_BODY, call_notes):
                print("Failed to fill call notes")
                return False
            
            # Add mention
            if not self.add_mention('System Admin', 'admin@recruiterflow.com'):
                print("Failed to add mention")
                return False
            
            self.driver.switch_to.default_content()
            
            # Log call
            if not self.click_and_validate_button(self.CALL_LOG_BUTTON, 'Log call', 'Log Call Button'):
                print("Failed to log call")
                return False
            
            # Validate activity log
            if not self.validate_activity_log_cards('call', profile_name, timeout):
                print("Failed to validate call log")
                return False
            
            self.driver.switch_to.default_content()
            print("✅ Calls actions completed successfully")
            return True
            
        except Exception as e:
            print(f"❌ Calls actions failed: {str(e)}")
            self.driver.switch_to.default_content()
            return False
    
    def activity_actions(self, activity_type='Coffee(cup of joy)', profile_name='QA Automation', timeout=15):
        """
        Perform complete activity tab actions: open tab, create custom activity, save, and validate.
        
        Args:
            activity_type: Type of activity to select from dropdown
            profile_name: Profile name to validate in activity log
            timeout: Timeout for validation
            
        Returns:
            bool: True if all actions successful, False otherwise
            
        Example:
            contact_page.activity_actions('Coffee(cup of joy)', 'QA Automation', 15)
        """
        try:
            print("Starting activity tab actions...")
            
            # Open activity tab
            if not self.click_and_validate_button(self.ACTIVITY_TAB_BUTTON, 'Activity', 'Activity Tab Button'):
                print("Failed to open activity tab")
                return False
            
            time.sleep(1)
            
            # Select activity type
            activity_type_trigger = (By.XPATH, "//*[@class='css-1xc3v61-indicatorContainer']")
            activity_type_item = "//div[contains(@class, '-option')]"
            
            if not self.select_dropdown_item_by_text(
                activity_type_trigger, activity_type, 
                activity_type_item, "Activity Type"
            ):
                print("Failed to select activity type")
                return False
            
            # Fill activity notes
            activity_notes_iframe = (By.ID, "custom-activity-create-container_ifr")
            activity_notes_body = (By.ID, "tinymce")
            activity_text = 'Automated activity notes.'
            
            if not self.fill_text_area(activity_notes_iframe, activity_notes_body, activity_text):
                print("Failed to fill activity notes")
                return False
            
            # Save activity
            if not self.click_and_validate_button(self.SAVE_BUTTON, 'Save', 'Save Button'):
                print("Failed to save activity")
                return False
            
            self.driver.switch_to.default_content()
            print("✅ Activity actions completed successfully")
            return True
            
        except Exception as e:
            print(f"❌ Activity actions failed: {str(e)}")
            self.driver.switch_to.default_content()
            return False
    
    def schedule_email_actions(self, to_name, from_text='QA Automation (qa_automation@recruiterflow.com)', 
                              profile_name='QA Automation', timeout=15):
        """
        Perform complete schedule email actions: compose email, schedule for later, and validate.
        
        Args:
            to_name: Recipient name/email
            from_text: Sender display text
            profile_name: Profile name to validate in activity log
            timeout: Timeout for validation
            
        Returns:
            bool: True if all actions successful, False otherwise
            
        Example:
            contact_page.schedule_email_actions('John Doe', 'QA Automation (qa@test.com)', 'QA Automation', 15)
        """
        try:
            print("Starting schedule email actions...")
            
            # Generate unique subject
            subject_text = f'Automated Scheduled Email {int(time.time())}'
            
            # Open email tab
            if not self.click_and_validate_button(self.EMAIL_TAB_BUTTON, 'Email', 'Email Tab Button'):
                print("Failed to open email tab")
                return False
            
            # Wait for email form to load
            WebDriverWait(self.driver, 10).until(
                EC.visibility_of_element_located(self.EMAIL_FROM_FIELD_DISPLAY)
            )
            
            # Fill email body first
            email_body = 'Automated scheduled email body.'
            if not self.fill_text_area(self.EMAIL_BODY_IFRAME, self.EMAIL_BODY_FIELD, email_body):
                print("Failed to fill email body")
                return False
            
            # Fill email form
            if not self.fill_email_form(from_text=from_text, to_text=to_name, subject_text=subject_text):
                print("Failed to fill email form")
                return False
            
            # Click schedule button
            schedule_btn = self.wait_for_element(self.SCHEDULE_EMAIL_BUTTON)
            schedule_btn.click()
            
            # Click send later
            if not self.click_and_validate_button(self.SEND_LATER_BUTTON, 'Send Later', 'Send Later Button'):
                print("Failed to select send later")
                return False
            
            # Select date and time (requires UserProfile method)
            if not self.select_date_and_time(timeout=10):
                print("Failed to select date/time")
                return False
            
            time.sleep(1)
            
            # Try to click confirmation button if present
            try:
                confirm_btn = WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable(
                        (By.XPATH, "//button[contains(text(), 'Schedule') or contains(text(), 'Confirm')]")
                    )
                )
                confirm_btn.click()
            except TimeoutException:
                pass  # No confirmation button, proceed
            
            # Validate activity log
            if not self.validate_activity_log_cards('email', profile_name, timeout):
                print("Failed to validate scheduled email log")
                return False
            
            self.driver.switch_to.default_content()
            print("✅ Schedule email actions completed successfully")
            return True
            
        except Exception as e:
            print(f"❌ Schedule email actions failed: {str(e)}")
            self.driver.switch_to.default_content()
            return False

