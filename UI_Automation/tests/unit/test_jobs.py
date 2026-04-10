from datetime import datetime
import pytest
import sys
import os
import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from data.test_data import FakerData

# Add project root to path
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, '..', '..'))
sys.path.insert(0, project_root)

# Add helpers directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'helpers'))

from src.page_objects.utils import SeleniumHelpers
from src.page_objects.base_page import UserProfile
from src.page_objects.login_page import LoginPage
from src.page_objects.candidates_page import CandidatesPage
from src.page_objects.jobs_page import JobsPage # Reuse for tabs
from helper_methods import WebDriverHelper, SoftAssert
from tests.helpers.externalAPIset import GenericAPIHelper
from data.test_data import test_credentials

# Constants
DEFAULT_TIMEOUT = 20
QUICK_TIMEOUT = 5
JOB_TIMEOUT = 30

AUTO_JOB_DROPDOWN = "//*[@id='requistion-button']"
AUTO_JOB_OPTION = "//*[@class='dropdown-list-container']/a"

@pytest.fixture
def soft_assert():
    return SoftAssert()

class TestJobPage:
    """Simple test class for job creation and basic tab interactions."""

    def __init__(self, driver):
        self.driver = driver
        self.home_page = UserProfile(driver)
        self.job_page = JobsPage(driver)
        self.candidate_page = CandidatesPage(driver)  
        self.utils = SeleniumHelpers(driver)
        self.main_window = driver.current_window_handle
        self.supported_engagement_types = {"Contingent", "Contract", "RPO", "Retained"}
        
    def navigate_to_jobs_page(self):
        """Navigate to Jobs page with error handling"""
        if not self.home_page.validate_side_menu(2, 'Jobs'):
            current_url = self.driver.current_url
            base_parts = current_url.split('/')[:3]
            jobs_url = '/'.join(base_parts) + '/jobs'
            self.driver.get(jobs_url)
        
        WebDriverWait(self.driver, JOB_TIMEOUT).until(
            lambda d: "jobs" in d.current_url.lower()
        )
        time.sleep(1)  # Allow page to stabilize
        print("✅ Navigated to Jobs page")

    def start_job_creation(self):
        """Initiate job creation workflow"""
        success = self.utils.select_dropdown_item_by_text(
            AUTO_JOB_DROPDOWN,
            "Auto Job",
            AUTO_JOB_OPTION
        )
        if not success:
            raise Exception("Failed to select Auto Job from dropdown")
        
        WebDriverWait(self.driver, DEFAULT_TIMEOUT).until(
            EC.url_contains("job/create-new"),
            message="Failed to reach job creation page"
        )
        print("✅ Reached job creation page")
    
    def _build_job_details(self, job_title: str, engagement_type: str) -> dict:
        """Return a base job details dict for a given engagement type."""
        if engagement_type not in self.supported_engagement_types:
            raise ValueError(f"Unsupported engagement type: {engagement_type}")
        return {
            "job_title": job_title,
            "department": "Test Department",
            "location": FakerData().get_location(),
            "company": FakerData().get_company_name(),
            "openings": "10",
            "job_type": engagement_type,
        }

    def create_job_for_engagement(self, engagement_type: str, job_details: dict, billing_details: dict):
        """Dispatch to the single page-object method for creating jobs with billing."""
        return self.job_page.create_job_with_billing(job_details, billing_details)

    # Helper: invoked from e2e to run a specific engagement type end-to-end
    def run_create_job_engagement_scenario(self, driver, test_data, soft_assert, engagement_type, billing_details):
        """Create job for a given engagement type, then add note, task, and activity."""
        main_window_handle = None
        job_title = f"{FakerData().get_job_name()}"
        
        # Store job title in shared data for use in other tests
        GenericAPIHelper.api_data.job_title = job_title

        try:
            self.navigate_to_jobs_page()
            self.start_job_creation()
            soft_assert.soft_assert(
                WebDriverWait(driver, DEFAULT_TIMEOUT).until(EC.url_contains("job/create-new")),
                "Failed to reach create page",
            )

            job_details = self._build_job_details(job_title, engagement_type)
            success, message = self.create_job_for_engagement(engagement_type, job_details, billing_details)
            assert success, f"Failed to create job with billing details: {message}"
            print(f"✅ {message}")
            time.sleep(3) 
            assert self.home_page.validate_side_menu(2, 'Jobs'), "Failed to open Jobs page"
             # Wait for page stability
            assert self.utils.search_profile(job_title, job_title), "Failed to open job"
            self._perform_tab_actions(soft_assert)
            time.sleep(3)

            close_job_profile_button = (By.XPATH, "//*[@id='main-content-wrapper-id']/div/div[2]/div[2]/div[1]")
            WebDriverWait(driver, 10).until(EC.element_to_be_clickable(close_job_profile_button)).click()
            time.sleep(3)
            print("✅ Profile actions completed")

            soft_assert.check_all()

        except Exception as e:
            print(f"❌ Failed: {e}")
            try:
                self.job_page.take_screenshot(f"job_fail_{engagement_type}")
            except Exception:
                driver.save_screenshot(f"job_fail_{int(time.time())}.png")
            raise

        finally:
            if main_window_handle:
                for handle in driver.window_handles:
                    if handle != main_window_handle:
                        driver.switch_to.window(handle)
                        driver.close()
                driver.switch_to.window(main_window_handle)
            time.sleep(1)
            if "jobs" not in driver.current_url.lower():
                driver.get(f"{base_url.rstrip('/')}/jobs")
                WebDriverWait(driver, QUICK_TIMEOUT).until(lambda d: "jobs" in d.current_url.lower())
            print("✅ Cleanup complete")

    def _perform_tab_actions(self, soft_assert):
        """Simple tab flow: Notes, Tasks, Activity."""
        
        # Wait for page to fully stabilize after opening profile
        print("⏳ Waiting for page to stabilize after profile load...")
        time.sleep(2)
        
        # Additional wait for any JavaScript/React components to initialize
        try:
            # Job profile tabs are divs under .tabs-container, not <button>
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located(self.candidate_page.NOTES_TAB_BUTTON)
            )
            print("✓ Page stabilized, Notes tab is present")
        except Exception as e:
            print(f"⚠️ Warning during stabilization check: {e}")
        
        tabs = [
            ('Notes', lambda: self._notes_actions(soft_assert)),
            ('Tasks', lambda: self._tasks_actions(soft_assert)),
            ('Activity', lambda: self._activity_actions(soft_assert))
        ]
        for tab_name, action in tabs:
            try:
                print(f"📋 {tab_name} tab")
                action()
                print(f"✅ {tab_name} done")
            except Exception as e:
                print(f"⚠️ {tab_name} failed: {e}")
                # Screenshot method not available - removed
                soft_assert.soft_assert(False, f"{tab_name} failed: {e}")

    def _notes_actions(self, soft_assert):
        """Test notes tab with job-specific template selection."""
        notes_tab = (By.XPATH, "//*[@id='rf-job-action-conatiner']/div[1]/div[1]/div[1]/div/div[1]/div[1]/div/div/div[2]/div")
        template_field = (By.XPATH, "//*[@class='add-temp-label']")
        template_item = "//div[contains(@class, '-option')]"

        # Open notes tab (scoped locator — broad //*[contains(...,'Notes')] can match non-clickable text)
        soft_assert.soft_assert(
            self.candidate_page.click_and_validate_button(
                self.candidate_page.NOTES_TAB_BUTTON, "Notes", "Notes Tab"
            ),
            "Failed Notes tab",
        )
        time.sleep(2)
        
        # Select job-specific template (if applicable for jobs)
        soft_assert.soft_assert(self.candidate_page.select_dropdown_item_by_text(template_field, 'Job Note Template', template_item), "Failed select template")
        
        # Use centralized notes actions (template already applied)
        iframe = (By.ID, "notes-container_ifr")
        body = (By.ID, "tinymce")
        post = (By.XPATH, "//button[contains(text(), 'Post')]")
        notes_text = 'Automated job note. @admin'
        
        soft_assert.soft_assert(self.candidate_page.fill_text_area(iframe, body, notes_text), "Failed fill notes")
        soft_assert.soft_assert(self.candidate_page.add_mention('System Admin', 'admin@recruiterflow.com'), "Failed mention")
        soft_assert.soft_assert(self.candidate_page.click_and_validate_button(post, 'Post', 'Post Btn'), "Failed post")
        soft_assert.soft_assert(self.candidate_page.validate_activity_log_cards('note', 'QA Automation', 10), "Failed notes log")
        self.driver.switch_to.default_content()

    def _tasks_actions(self, soft_assert):
        """Test tasks tab - using centralized method."""
        soft_assert.soft_assert(self.candidate_page.tasks_actions('Automated Job Task', 'QA Automation', 10), "Failed tasks tab actions")

    def _activity_actions(self, soft_assert):
        """Test activity tab with job-specific template selection."""
        activity_tab = (By.XPATH, "//*[contains(text(), 'Activity')]")
        trigger = (By.XPATH, "//*[@id='rf-job-action-conatiner']/div[1]/div[1]/div[2]/div/div[1]/div[1]/div/div/div[2]/div")
        item = "//div[contains(@class, '-option')]"
        template_field = (By.XPATH, "//*[@class='add-temp-label']")
        template_item = "//div[contains(@class, '-option')]"

        # Open activity tab
        soft_assert.soft_assert(self.candidate_page.click_and_validate_button(activity_tab, 'Activity', 'Activity Tab'), "Failed Activity tab")
        
        # Select activity type and template (job-specific)
        assert self.candidate_page.select_dropdown_item_by_text(trigger, "Coffee(cup of joy)", item, "Activity Type"), \
            "Failed to select activity type"
        assert self.candidate_page.select_dropdown_item_by_text(template_field, 'Job Note Template', template_item), "Failed select template"
        
        # Fill and save activity
        iframe = (By.ID, "custom-activity-create-container_ifr")
        body = (By.ID, "tinymce")
        save = (By.XPATH, "//button[contains(text(), 'Save')]")
        act_text = 'Automated activity note.'
        
        assert self.candidate_page.fill_text_area(iframe, body, act_text), "Failed fill activity notes"
        assert self.candidate_page.click_and_validate_button(save, 'Save', 'Save Btn'), "Failed save activity"
        self.driver.switch_to.default_content()
    