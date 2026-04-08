import time
import pytest
from datetime import datetime
from typing import Optional
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
import sys
import os

# Add project root to path
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, '..', '..'))
sys.path.insert(0, project_root)

from src.page_objects.utils import SeleniumHelpers
from src.page_objects.base_page import UserProfile
from src.page_objects.candidates_page import CandidatesPage
from tests.helpers.helper_methods import SoftAssert
from tests.helpers.externalAPIset import GenericAPIHelper
from tests.unit.test_candidates import TestCandidatesPage
from tests.unit.test_jobs import TestJobsPage
from data.test_data import base_url, test_credentials

# Constants
DEFAULT_TIMEOUT = 20
SHORT_TIMEOUT = 5
PLACEMENT_TIMEOUT = 30


@pytest.fixture
def soft_assert():
    """Fixture for soft assertions"""
    return SoftAssert()


@pytest.fixture
def api_helper():
    """Fixture for API helper"""
    return GenericAPIHelper()


class PlacementPage:
    """Helper class for placement-related operations"""
    
    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, DEFAULT_TIMEOUT)
        self.utils = SeleniumHelpers(driver)
        self.candidates_page = CandidatesPage(driver)
    
    def add_job_to_candidate(self, job_name: str, soft_assert: SoftAssert) -> bool:
        """Add a job to the current candidate"""
        try:
            # Click "+ Add job" button
            add_job_button = (By.XPATH, "//*[contains(text(), '+ Add job')]")
            soft_assert.soft_assert(
                self.utils.click_button_by_locator(add_job_button),
                "Failed to click '+ Add job' button"
            )
            time.sleep(2)
            
            # Click on job search dropdown
            job_search_dropdown = (By.XPATH, "//*[contains(@class,'css-19bb58m')]")
            self.wait.until(EC.element_to_be_clickable(job_search_dropdown)).click()
            time.sleep(1)
            
            # Search and select the job
            job_option = (By.XPATH, f"//span[contains(text(), '{job_name}')]")
            self.wait.until(EC.element_to_be_clickable(job_option)).click()
            time.sleep(1)
            
            # Click "Add" button
            add_button = (By.XPATH, "//button[contains(text(), 'Add')]")
            self.wait.until(EC.element_to_be_clickable(add_button)).click()
            time.sleep(2)
            
            print(f"✅ Successfully added job '{job_name}' to candidate")
            return True
            
        except Exception as e:
            print(f"❌ Failed to add job to candidate: {e}")
            return False
    
    def move_to_hired_stage(self, salary: str, revenue: str, soft_assert: SoftAssert) -> bool:
        """Move candidate from current stage to Hired stage"""
        try:
            # Click on the stage dropdown (e.g., "Sourced")
            stage_dropdown = (By.XPATH, "//button[contains(@id, 'dropdown-stage-move')]")
            self.wait.until(EC.element_to_be_clickable(stage_dropdown)).click()
            time.sleep(1)
            
            # Click on "Hired" option
            hired_option = (By.XPATH, "//a[contains(text(), 'Hired')]")
            self.wait.until(EC.element_to_be_clickable(hired_option)).click()
            time.sleep(2)
            
            # Enter salary
            salary_field = (By.XPATH, "//*[@placeholder='Salary']")
            salary_input = self.wait.until(EC.presence_of_element_located(salary_field))
            salary_input.clear()
            salary_input.send_keys(salary)
            time.sleep(0.5)
            
            # Enter revenue
            revenue_field = (By.XPATH, "//*[@placeholder='Revenue']")
            revenue_input = self.wait.until(EC.presence_of_element_located(revenue_field))
            revenue_input.clear()
            revenue_input.send_keys(revenue)
            time.sleep(0.5)
            # Click "Close" or "Save" button to confirm
            save_button = (By.XPATH, "//button[contains(text(), 'Save')]")
            self.wait.until(EC.element_to_be_clickable(save_button)).click()
            time.sleep(2)
            
            print(f"✅ Successfully moved candidate to Hired stage with salary: ${salary} and revenue: ${revenue}")
            return True
            
        except Exception as e:
            print(f"❌ Failed to move candidate to Hired stage: {e}")
            return False


class TestPlacement:
    """Test class for placement creation and validation"""
    
    def test_create_placement_scenario(self, driver, test_data, soft_assert, api_helper):
        """
        Test scenario: Create a placement by adding a candidate to a job and moving them to Hired stage
        
        Steps:
        1. Navigate to Candidates page
        2. Search for a specific candidate
        3. Open candidate profile
        4. Add a job to the candidate
        5. Move candidate to "Hired" stage
        6. Enter salary and revenue information
        7. Verify placement is created
        """
        main_window_handle = None
        candidate_email = TestCandidatesPage.candidate_email
        candidate_name_full = TestCandidatesPage.candidate_name_full
        job_title = TestJobsPage.job_title
    
        job_name = "Test Company"  # Update with actual job name
        salary_amount = "1000"
        revenue_amount = "1000"
        
        try:
            # Store main window handle
            main_window_handle = driver.current_window_handle
            
            # Initialize helpers
            home_page = UserProfile(driver)
            utils = SeleniumHelpers(driver)
            placement_helper = PlacementPage(driver)
            
            # Step 1: Navigate to Candidates page
            assert home_page.validate_side_menu(2, 'Candidates'), "Failed to open Candidates page"
            time.sleep(3)  # Wait for page stability
            assert utils.search_profile(candidate_email, candidate_name_full), "Failed to open candidate"
            WebDriverWait(driver, DEFAULT_TIMEOUT).until(
            EC.element_to_be_clickable(utils.close_profile_button),
                    message=f"Close profile button not clickable after {DEFAULT_TIMEOUT}s"
                ).click()
            
            # Step 4: Add job to candidate
            print(f"📋 Step 4: Adding job '{job_title}' to candidate...")
            soft_assert.soft_assert(
                placement_helper.add_job_to_candidate(job_title, soft_assert),
                f"Failed to add job '{job_title}' to candidate"
            )
            print(f"✅ Job '{job_title}' added to candidate")
            
            # Step 5-6: Move to Hired stage with salary and revenue
            print(f"📋 Step 5-6: Moving candidate to Hired stage...")
            soft_assert.soft_assert(
                placement_helper.move_to_hired_stage(salary_amount, revenue_amount, soft_assert),
                "Failed to move candidate to Hired stage"
            )
            print(f"✅ Candidate moved to Hired stage with salary ${salary_amount} and revenue ${revenue_amount}")
            time.sleep(3)
            
            # Step 7: Verify placement was created
            print("📋 Step 7: Verifying placement creation...")
            # You can add validation here by checking:
            # - The stage is now "Hired" in the UI
            # - A success message appears
            # - The candidate appears in placement reports
            hired_stage_indicator = (By.XPATH, "//span[contains(text(), 'Hired')] | //*[contains(@class, 'stage') and contains(text(), 'Hired')]")
            try:
                WebDriverWait(driver, SHORT_TIMEOUT).until(
                    EC.presence_of_element_located(hired_stage_indicator)
                )
                soft_assert.soft_assert(True, "Placement verified: Candidate is in Hired stage")
                print("✅ Placement successfully created and verified")
            except TimeoutException:
                soft_assert.soft_assert(False, "Failed to verify Hired stage indicator")
                print("⚠️ Could not verify Hired stage indicator")
            
            # Check all soft assertions
            soft_assert.check_all()
            print("✅ All placement scenario steps completed successfully")
            
        except Exception as e:
            print(f"❌ Placement scenario failed: {e}")
            driver.save_screenshot(f"placement_fail_{int(time.time())}.png")
            raise
            
        finally:
            # Cleanup: Close any extra windows and return to candidates page
            if main_window_handle:
                for handle in driver.window_handles:
                    if handle != main_window_handle:
                        driver.switch_to.window(handle)
                        driver.close()
                driver.switch_to.window(main_window_handle)
            
            # Navigate back to candidates page
            time.sleep(1)
            if "candidates" not in driver.current_url.lower():
                driver.get(f"{base_url.rstrip('/')}/candidates")
                WebDriverWait(driver, SHORT_TIMEOUT).until(
                    lambda d: "candidates" in d.current_url.lower()
                )
            print("✅ Cleanup complete - returned to Candidates page")
    
    def test_verify_placement_in_revenue_report(self, driver, test_data, soft_assert):
        """
        Test scenario: Verify that the placement appears in the Revenue report
        
        This test should run after test_create_placement_scenario to verify
        that the placement data is correctly reflected in reports.
        """
        try:
            home_page = UserProfile(driver)
            utils = SeleniumHelpers(driver)
            
            # Navigate to Reports -> Revenue
            print("📋 Navigating to Revenue report...")
            if not home_page.validate_side_menu(8, 'Reports'):
                raise AssertionError("Failed to navigate to Reports menu")
            
            time.sleep(3)
            
            # Click on Revenue section
            revenue_section = (By.XPATH, "//*[contains(@class, 'sub-title') and contains(text(),'Revenue')]")
            WebDriverWait(driver, DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(revenue_section)
            ).click()
            time.sleep(3)
            
            print("✅ Navigated to Revenue report")
            
            # Verify revenue value appears in report
            # The report should show the $1,000 revenue we just created
            revenue_value_xpath = "//span[contains(text(), '$1,000') or contains(text(), '1,000')]"
            try:
                revenue_element = WebDriverWait(driver, DEFAULT_TIMEOUT).until(
                    EC.presence_of_element_located((By.XPATH, revenue_value_xpath))
                )
                actual_revenue = revenue_element.text
                print(f"✅ Found revenue in report: {actual_revenue}")
                soft_assert.soft_assert(True, f"Revenue verified in report: {actual_revenue}")
            except TimeoutException:
                print("⚠️ Could not find revenue value in report")
                soft_assert.soft_assert(False, "Failed to find revenue value in report")
            
            soft_assert.check_all()
            
        except Exception as e:
            print(f"❌ Revenue report verification failed: {e}")
            driver.save_screenshot(f"revenue_report_fail_{int(time.time())}.png")
            raise


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])