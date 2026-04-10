import random
import time
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from src.page_objects.candidates_page import CandidatesPage
from src.page_objects.login_page import LoginPage
from src.page_objects.base_page import UserProfile
from data.test_data import test_credentials  # Removed base_url import
from functools import wraps
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'helpers'))
from helper_methods import WebDriverHelper, retry_on_failure, SoftAssert
from src.page_objects.utils import SeleniumHelpers

# Import enhanced framework features
from src.core.logging_config import TestLogger, DebugMode
from src.core.error_handling import ErrorContext, RetryConfigs, TestAutomationError
from src.utils.test_decorators import (
    logged_test_method, robust_selenium_action, 
    performance_monitor, robust_test_method, flaky_test
)

# Constants - Optimized timeouts
DEFAULT_TIMEOUT = 4  
FORM_LOAD_TIMEOUT = 8
QUICK_TIMEOUT = 5
random_number = random.randint(1000000000, 9999999999)

@pytest.fixture
def soft_assert():
    """Fixture that provides a soft assertion instance for test methods"""
    return SoftAssert()

class TestContactsPage:
    """Simplified test suite for creating contacts with tab interactions and error handling."""
    
    def __init__(self):
        self.logger = TestLogger()
        self.error_count = 0

    @logged_test_method()
    @robust_selenium_action(retry_config=RetryConfigs.EXTENDED)
    @performance_monitor(threshold_seconds=60.0)
    def test_create_contacts_and_activities(self, driver, test_data, soft_assert, tenant_config):
        """Test creating a contact and interacting with profile tabs."""
        contact_email = f'john.doe{str(random_number)}@example.com'
        contact_name = f'John Doe{random_number}'
        main_window_handle = None
        
        self.logger.info(f"🔹 Creating contact: {contact_name}")

        try:
            main_window_handle = driver.current_window_handle
            home_page = UserProfile(driver)
            call_utils = SeleniumHelpers(driver)
            
            # Navigate to contact creation
            assert home_page.validate_side_menu(3, 'Contacts', 'contact'), \
                "Failed to open Contacts menu"
            
            contact_button = (By.XPATH, "//button[normalize-space()='+ Contact']")
            assert home_page.click_and_validate_button(contact_button, '+ Contact', 'Create Contact Button'), \
                "Failed to click + Contact button"
            
            # Switch to form
            assert WebDriverHelper.switch_to_window_by_title(driver, 'Add contact', 10), \
                "Failed to switch to Add contact window"
            
            contact_page = CandidatesPage(driver)
            WebDriverWait(driver, DEFAULT_TIMEOUT).until(EC.element_to_be_clickable(contact_page.FIRST_NAME_FIELD))
            
            # Stabilize form
            WebDriverWait(driver, FORM_LOAD_TIMEOUT).until(lambda d: d.execute_script("return document.readyState") == "complete")
            time.sleep(10)
            driver.refresh()
            WebDriverWait(driver, QUICK_TIMEOUT).until(EC.presence_of_element_located((By.XPATH, "//*[@class='first-name-container']/input")))

            # Fill form
            self.logger.info("Filling contact form...")
            first_name_loc = (By.XPATH, "//*[@class='first-name-container']/input")
            last_name_loc = (By.XPATH, "//*[@class='last-name-container']/input")
            email_loc = (By.XPATH, "//*[@class='common-email-input-container']/input")
            phone_loc = (By.XPATH, "//*[@class='common-phone-input-container']/div/input")

            assert call_utils.validate_and_fill_field(first_name_loc, 'John'), "Failed to fill first name"
            assert call_utils.validate_and_fill_field(last_name_loc, f'Doe{random_number}'), "Failed to fill last name"
            assert call_utils.validate_and_fill_field(email_loc, contact_email), "Failed to fill email"
            assert call_utils.validate_and_fill_field(phone_loc, str(random_number)), "Failed to fill phone"
            
            company_loc_xpath = "//*[@class='css-9a5jyi']" 
            company_item_xpath = "//div[contains(@class, '-option')]"
            # Use 'test' company which exists in the dropdown (case-insensitive match should work)
            assert call_utils.select_dropdown_item_by_text(company_loc_xpath, 'test', company_item_xpath, 10), \
                "Failed to select company"

            # Create contact
            create_button = (By.XPATH, "//button[contains(text(), 'Create contact')]")
            assert home_page.click_and_validate_button(create_button, 'Create contact', 'Create Contact Button'), \
                "Failed to create contact"
            
            # Wait for profile
            try:
                WebDriverWait(driver, 8).until(EC.presence_of_element_located(contact_page.EMAIL_TAB_BUTTON))
            except TimeoutException:
                WebDriverWait(driver, 5).until(lambda d: "/contact" in d.current_url)
            
            self.logger.info(f"✅ Contact created: {contact_name}")

            # Test tabs
            time.sleep(5)
            with DebugMode(self.logger):
                self._perform_tab_actions(driver, contact_page, contact_name, soft_assert, call_utils)
            
            self.logger.info("✅ All tabs tested successfully")
                
        except AssertionError as e:
            self.logger.error(f"❌ Test failed: {str(e)}")
            raise
        except Exception as e:
            self.logger.error(f"❌ Unexpected error: {str(e)}")
            raise TestAutomationError("Contact creation test failed", original_exception=e)
            
        finally:
            # Cleanup
            if main_window_handle:
                current_handles = driver.window_handles
                for handle in current_handles:
                    if handle != main_window_handle:
                        driver.switch_to.window(handle)
                        driver.close()
                driver.switch_to.window(main_window_handle)
            
            time.sleep(1)
            if not ("/contact" in driver.current_url or "contact" in driver.title.lower()):
                contacts_url = f"{tenant_config.base_url.rstrip('/')}/contact"
                driver.get(contacts_url)
                WebDriverWait(driver, FORM_LOAD_TIMEOUT).until(EC.title_contains("Contacts"))
            
            soft_assert.check_all()

    def _perform_tab_actions(self, driver, contact_page, contact_name, soft_assert, call_utils):
        """Test all contact tabs."""
        tabs = [
            ('Notes', lambda: self._notes_actions(driver, contact_page, soft_assert)),
            ('Tasks', lambda: self._tasks_actions(driver, contact_page, soft_assert)),
            ('Schedule', lambda: self._schedule_actions(driver, contact_page, soft_assert)),
            ('Email', lambda: self._email_actions(driver, contact_page, contact_name, soft_assert)),
            ('Calls', lambda: self._calls_actions(driver, contact_page, soft_assert)),
            ('Activity', lambda: self._activity_actions(driver, contact_page, soft_assert)),
            ('Schedule Email', lambda: self._schedule_email_actions(driver, contact_page, contact_name, soft_assert)),
        ]
        
        for tab_name, action in tabs:
            self.logger.info(f"Testing {tab_name} tab...")
            try:
                action()
                self.logger.info(f"✅ {tab_name} complete")
            except Exception as e:
                self.logger.error(f"❌ {tab_name} failed: {str(e)}")
                contact_page.take_screenshot(f'{tab_name.lower().replace(" ", "_")}_error.png')
                raise

    # Simplified core tab actions - using centralized methods from ActivityMethods
    def _notes_actions(self, driver, contact_page, soft_assert):
        """Test notes tab."""
        assert contact_page.notes_actions('QA Automation', 15), "Failed notes tab actions"
        
    def _tasks_actions(self, driver, contact_page, soft_assert):
        """Test tasks tab."""
        assert contact_page.tasks_actions('Automated Task', 'QA Automation', 15), "Failed tasks tab actions"

    def _schedule_actions(self, driver, contact_page, soft_assert):
        """Test schedule tab."""
        assert contact_page.schedule_actions('Automated Schedule', 'QA Automation', 15), "Failed schedule tab actions"

    def _email_actions(self, driver, contact_page, contact_name, soft_assert):
        """Test email tab."""
        assert contact_page.email_actions(
            to_name=contact_name,
            from_text='QA Automation (qa_automation@recruiterflow.com)',
            subject='Automated Email Test',
            profile_name='QA Automation',
            timeout=15
        ), "Failed email tab actions"

    def _calls_actions(self, driver, contact_page, soft_assert):
        """Test calls tab."""
        assert contact_page.calls_actions('Connected', 'QA Automation', 15), "Failed calls tab actions"

    def _activity_actions(self, driver, contact_page, soft_assert):
        """Test activity tab."""
        assert contact_page.activity_actions('Coffee(cup of joy)', 'QA Automation', 15), "Failed activity tab actions"

    def _schedule_email_actions(self, driver, contact_page, contact_name, soft_assert):
        """Test schedule email."""
        assert contact_page.schedule_email_actions(
            to_name=contact_name,
            from_text='QA Automation (qa_automation@recruiterflow.com)',
            profile_name='QA Automation',
            timeout=15
        ), "Failed schedule email actions"