import random
import time
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from tests.helpers.externalAPIset import GenericAPIHelper
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from src.page_objects.candidates_page import CandidatesPage
from src.page_objects.login_page import LoginPage
from src.page_objects.base_page import UserProfile
from data.test_data import test_credentials 
from data.test_data import FakerData  # Removed base_url import # Removed base_url import
from functools import wraps
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'helpers'))
from helper_methods import WebDriverHelper, retry_on_failure, SoftAssert

# Import enhanced framework features
from src.core.logging_config import TestLogger, DebugMode
from src.core.error_handling import ErrorContext, RetryConfigs, TestAutomationError
from src.utils.test_decorators import (
    logged_test_method, robust_selenium_action, 
    performance_monitor, robust_test_method, flaky_test
)

# Constants - Optimized timeouts for better performance
DEFAULT_TIMEOUT = 3  
FORM_LOAD_TIMEOUT = 8
QUICK_TIMEOUT = 5
random_number = random.randint(1000000000, 9999999999)

@pytest.fixture
def soft_assert():
    """Fixture that provides a soft assertion instance for test methods"""
    return SoftAssert()

class TestCandidatesPage:
    """Enhanced test suite for creating candidates with comprehensive logging and error handling"""
    
    def __init__(self):
        self.logger = TestLogger()
        self.error_count = 0

    def _perform_tab_actions(self, driver, candidate_page, candidate_name_full, soft_assert):
        """Test all candidate tabs."""
        tabs = [
            ('Notes', lambda: self._perform_notes_tab_actions(driver, candidate_page, soft_assert)),
            ('Tasks', lambda: self._perform_tasks_tab_actions(driver, candidate_page, soft_assert)),
            ('Schedule', lambda: self._perform_schedule_tab_actions(driver, candidate_page, soft_assert)),
            ('Email', lambda: self._perform_email_tab_actions(driver, candidate_page, candidate_name_full, soft_assert)),
            ('Calls', lambda: self._perform_calls_tab_actions(driver, candidate_page, soft_assert)),
            ('Activity', lambda: self._perform_Activity_tab_actions(driver, candidate_page, soft_assert)),
            ('Schedule Email', lambda: self._perform_ScheduleEmail_tab_actions(driver, candidate_page, candidate_name_full, soft_assert)),
        ]
        
        for tab_name, action in tabs:
            self.logger.info(f"Testing {tab_name} tab...")
            try:
                action()
                self.logger.info(f"✅ {tab_name} complete")
            except Exception as e:
                self.logger.error(f"❌ {tab_name} failed: {str(e)}")
                candidate_page.take_screenshot(f'{tab_name.lower().replace(" ", "_")}_error.png')
                raise

        driver.switch_to.default_content()

    # Simplified tab actions - using centralized methods from ActivityMethods
    def _perform_notes_tab_actions(self, driver, candidate_page, soft_assert):
        """Test notes tab."""
        assert candidate_page.notes_actions('QA Automation', 15), "Failed notes tab actions"

    def _perform_tasks_tab_actions(self, driver, candidate_page, soft_assert):
        """Test tasks tab with Beamer popup handling."""
        # Remove Beamer popup if present before interacting with task fields
        from src.core.driver_factory import remove_beamer_elements
        remove_beamer_elements(driver)
        time.sleep(0.5)
        
        assert candidate_page.tasks_actions('Task 1', 'QA Automation', 15), "Failed tasks tab actions"

    def _perform_schedule_tab_actions(self, driver, candidate_page, soft_assert):
        """Test schedule tab."""
        assert candidate_page.schedule_actions('Test Schedule Title', 'QA Automation', 10), "Failed schedule tab actions"

    def _perform_email_tab_actions(self, driver, candidate_page, candidate_name_full, soft_assert):
        """Test email tab."""
        assert candidate_page.email_actions(
            to_name=candidate_name_full,
            from_text='QA Automation (qa_automation@recruiterflow.com)',
            subject='Email test Subject',
            profile_name='QA Automation',
            timeout=15
        ), "Failed email tab actions"

    def _perform_calls_tab_actions(self, driver, candidate_page, soft_assert):
        """Test calls tab."""
        assert candidate_page.calls_actions('Connected', 'QA Automation', 15), "Failed calls tab actions"

    def _perform_Activity_tab_actions(self, driver, candidate_page, soft_assert):
        """Test activity tab."""
        assert candidate_page.activity_actions('Coffee(cup of joy)', 'QA Automation', 15), "Failed activity tab actions"

    def _perform_ScheduleEmail_tab_actions(self, driver, candidate_page, candidate_name_full, soft_assert):
        """Test schedule email."""
        assert candidate_page.schedule_email_actions(
            to_name=candidate_name_full,
            from_text='QA Automation (qa_automation@recruiterflow.com)',
            profile_name='QA Automation',
            timeout=15
        ), "Failed schedule email actions"

    @logged_test_method()
    @robust_selenium_action(retry_config=RetryConfigs.EXTENDED)
    @performance_monitor(threshold_seconds=60.0)
    def test_create_candidates_and_activities(self, driver, test_data, soft_assert, tenant_config):
        """Test creating candidate and interacting with all profile tabs."""
        # Generate candidate name once and use it consistently
        faker_data = FakerData()
        first_name = faker_data.get_first_name()
        last_name = faker_data.get_last_name()
        candidate_name_full = f'{first_name} {last_name}'
        
        main_window_handle = None
        
        self.logger.info(f"🔹 Creating candidate: {candidate_name_full}")

        try:
            main_window_handle = driver.current_window_handle
            home_page = UserProfile(driver)
            
            # Navigate to candidate creation
            assert home_page.validate_side_menu(2, 'Candidates'), \
                "Failed to open Candidates menu"
            assert home_page.click_and_validate_button(home_page.CREATE_CANDIDATES_BUTTON, '+ Candidate', 'Create Candidate Button'), \
                "Failed to click + Candidate button"
            
            # Switch to form window
            assert WebDriverHelper.switch_to_window_by_title(driver, 'Add candidate', 10), \
                "Failed to switch to Add candidate window"
            
            candidate_page = CandidatesPage(driver)
            WebDriverWait(driver, DEFAULT_TIMEOUT).until(EC.element_to_be_clickable(candidate_page.FIRST_NAME_FIELD))
            
            # Stabilize form
            WebDriverWait(driver, FORM_LOAD_TIMEOUT).until(lambda d: d.execute_script("return document.readyState") == "complete")
            driver.refresh()
            WebDriverWait(driver, QUICK_TIMEOUT).until(EC.presence_of_element_located((By.XPATH, "//*[@class='first-name-container']/input")))
            
            # Remove Beamer popup proactively
            from src.core.driver_factory import remove_beamer_elements
            remove_beamer_elements(driver)
            time.sleep(0.5)
            
            # Fill form
            self.logger.info("Filling candidate form...")
            first_name_loc = (By.XPATH, "//*[@class='first-name-container']/input")
            last_name_loc = (By.XPATH, "//*[@class='last-name-container']/input")
            email_loc = (By.XPATH, "//*[@class='common-email-input-container']/input")
            phone_loc = (By.XPATH, "//*[@class='common-phone-input-container']/div/input")

            # Use the same names we generated earlier for consistency
            assert candidate_page.validate_and_fill_field(first_name_loc, first_name), "Failed to fill first name"
            assert candidate_page.validate_and_fill_field(last_name_loc, last_name), "Failed to fill last name"
            assert candidate_page.validate_warning_onDuplicate(email_loc, 'danishiway96@gmail.com'), "Failed to validate duplicate email warning"
            time.sleep(3)
            # Remove Beamer before filling email (it appears after duplicate check)
            remove_beamer_elements(driver)
            time.sleep(0.5)
            
            assert candidate_page.validate_and_fill_field(email_loc, faker_data.get_email()), "Failed to fill email"
            assert candidate_page.validate_warning_onDuplicate(phone_loc, '9677956928'), "Failed to validate duplicate phone warning"
            assert candidate_page.validate_and_fill_field(phone_loc, str(faker_data.get_phone_number())), "Failed to fill phone"

            # Create candidate
            assert candidate_page.click_and_validate_button(candidate_page.CREATE_BUTTON, 'Create candidate', 'Create Candidate Button'), \
                "Failed to create candidate"
            try:
                WebDriverWait(driver, 8).until(EC.presence_of_element_located(candidate_page.EMAIL_TAB_BUTTON))
            except TimeoutException:
                WebDriverWait(driver, 5).until(lambda d: "/candidate" in d.current_url or "/prospect" in d.current_url)
            
            self.logger.info(f"✅ Candidate created: {candidate_name_full}")

            # Use shared job title from previous UI test, or create one via API
            shared_job_title = GenericAPIHelper.api_data.job_title
            if shared_job_title:
                self.logger.info(f"Using job created in UI test: {shared_job_title}")
            else:
                self.logger.info("No job found from previous test, creating one via API...")
                api_helper = GenericAPIHelper(tenant_config.base_url, tenant_config.api_key)
                shared_job_title, job_id = api_helper.create_job(title_prefix="API Test Job")
                assert job_id, "Failed to create job via API"
                self.logger.info(f"✅ Job created via API: {shared_job_title}")
            
            # Add job to candidate
            assert candidate_page.add_job_to_candidate(shared_job_title), "Failed to add job to candidate"
            self.logger.info(f"✅ Job added to candidate: {shared_job_title}")

            # Test all tabs
            time.sleep(5)
            with DebugMode(self.logger):
                self._perform_tab_actions(driver, candidate_page, candidate_name_full, soft_assert)
            
            self.logger.info("✅ All tabs tested successfully")
                
        except AssertionError as e:
            self.logger.error(f"❌ Test failed: {str(e)}")
            raise
        except Exception as e:
            self.logger.error(f"❌ Unexpected error: {str(e)}")
            raise TestAutomationError("Candidate creation test failed", original_exception=e)
            
        finally:
            # Cleanup
            if main_window_handle:
                current_handles = driver.window_handles
                for handle in current_handles:
                    if handle != main_window_handle:
                        driver.switch_to.window(handle)
                        driver.close()
                driver.switch_to.window(main_window_handle)
            
            time.sleep(2)
            current_url = driver.current_url
            current_title = driver.title.lower()
            
            if not ("candidates" in current_title or "/prospect" in current_url):
                candidates_url = f"{tenant_config.base_url.rstrip('/')}/prospect"
                driver.get(candidates_url)
                WebDriverWait(driver, FORM_LOAD_TIMEOUT).until(EC.title_contains("Candidates"))
            
            soft_assert.check_all()

    # def test_add_job_to_candidate(self, driver, soft_assert, tenant_config):
    #     """Test adding job to candidate."""

    #     try:
    #         home_page = UserProfile(driver)
    #         assert home_page.validate_side_menu(2, 'Candidates'), "Failed to open Candidates menu"
            
    #         assert home_page.search_profile(candidate_name_full, candidate_name_full), "Failed to open candidate"
    #         WebDriverWait(driver, DEFAULT_TIMEOUT).until(EC.element_to_be_clickable(candidate_page.EMAIL_TAB_BUTTON))
    #         assert candidate_page.add_job_to_candidate(job_name), "Failed to add job to candidate"

    #     except AssertionError as e:
    #         self.logger.error(f"❌ Test failed: {str(e)}")
    #         raise
    #     except Exception as e:
    #         self.logger.error(f"❌ Unexpected error: {str(e)}")
    #         raise TestAutomationError("Candidate creation test failed", original_exception=e)
