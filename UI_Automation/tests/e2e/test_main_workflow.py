import importlib
import random
import pytest
import sys
import os
import subprocess
import time

from src.page_objects.base_page import UserProfile
from tests.helpers.helper_methods import WebDriverHelper, SoftAssert, retry_on_failure
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from tests.unit.test_reports import ReportsPage

# Import from new structure
from src.page_objects.login_page import LoginPage

# Sequences page objects (used by _SequencesWorkflowRunner)
from src.page_objects.sequences import (
    SequencesListPage,
    SequenceCreationModal,
    SequenceDetailPage,
    StepCustomizationPage,
)
from src.utils.sequence_utils import generate_sequence_name
from data.sequence_test_data import SENDER_PRIMARY, DEFAULT_TIMEZONE

# Import core framework
from src.core.logging_config import TestLogger, DebugMode
from src.core.error_handling import ErrorContext, RetryConfigs
from src.core.driver_factory import DriverFactory
from src.page_objects.settings_page import SettingsPage

# Import utilities
from src.utils.test_decorators import (
    logged_test_method, robust_selenium_action, 
    performance_monitor, robust_test_method
)

# Import test data - ONLY credentials, NOT base_url
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'data'))
from data.test_data import test_credentials

# Prevent pytest auto-discovery by assigning imports to variables
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'unit'))

def _import_test_classes():
    """Import test classes dynamically to prevent pytest auto-discovery"""
    from ..unit.test_candidates import TestCandidatesPage
    from ..unit.test_navigation import TestSideMenu  
    from ..unit.test_custom_fields import TestCustomFields
    from ..unit.test_jobs import TestJobPage
    from ..unit.test_contact import TestContactsPage
    return TestCandidatesPage, TestSideMenu, TestCustomFields, TestJobPage, TestContactsPage

# Store test classes in variables (prevents pytest discovery)
_TestCandidatesPage, _TestSideMenu, _TestCustomFields, _TestJobPage, _TestContactsPage = _import_test_classes()

# Import helpers
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'helpers'))
from ..helpers.helper_methods import WebDriverHelper, SoftAssert, retry_on_failure

# Constants - Optimized for speed
DEFAULT_TIMEOUT = 3
FAST_TIMEOUT = 2
ELEMENT_WAIT = 1
random_number = random.randint(1000000000, 9999999999)

# Initialize enhanced logger
logger = TestLogger()

def check_for_server_errors(driver, detailed_check=False):
    """Quick check for server errors - only when needed"""
    if not detailed_check:
        try:
            title = driver.title.lower()
            url = driver.current_url.lower()
            if any(error in title for error in ['error', '500', '502', '503', '504']) or \
               any(error in url for error in ['error', '500', '502', '503', '504']):
                logger.error("🚨 Server Error detected in title/URL")
                return True
            return False
        except:
            return False
    
    try:
        page_source = driver.page_source[:2000]
        if any(error in page_source for error in ['500 Internal Server Error', 'HTTP 500', 'HTTP 502', 'HTTP 503', 'HTTP 504']):
            logger.error("🚨 Server Error detected in page source")
            try:
                base_page = UserProfile(driver)
                base_page.take_screenshot('server_error_detected.png')
            except:
                pass
            return True
        return False
    except Exception as e:
        return False

@pytest.fixture(scope="module")
def driver_local_chrome():
    """Enhanced fixture to initialize and manage the WebDriver instance for local, visible Chrome"""
    factory = DriverFactory()
    _driver = None
    
    try:
        logger.info("🚀 Creating local VISIBLE Chrome driver using DriverFactory...")
        
        with ErrorContext("Chrome driver creation", logger):
            _driver = factory.create_driver(
                browser_type="chrome",
                headless=False,
                enable_logging=False,
                block_urls=[
                    "https://app.getbeamer.com/*",
                    "*/analytics/*",
                    "*/tracking/*",
                    "*/ads/*",
                    "*/facebook.com/*",
                    "*/google-analytics.com/*",
                    "*/googletagmanager.com/*",
                    "*/doubleclick.net/*"
                ],
                disable_images=True,
                disable_css=False,
                disable_javascript=False,
                disable_plugins=True,
                disable_extensions=True,
                implicit_wait=ELEMENT_WAIT,
                page_load_timeout=60,
                script_timeout=15
            )
        
        logger.info("✅ Successfully created local VISIBLE Chrome driver")
        yield _driver
        
    except Exception as e:
        logger.log_exception(e, "Chrome driver creation failed")
        raise
    finally:
        if _driver:
            try:
                _driver.quit()
                logger.info("✅ Chrome driver cleanup completed")
            except Exception as cleanup_err:
                logger.error(f"❌ Error during driver cleanup: {cleanup_err}")
        factory.cleanup()

@pytest.fixture(scope="module")
def driver_headless_chrome():
    """Enhanced fixture to initialize and manage the WebDriver instance for local headless Chrome"""
    factory = DriverFactory()
    _driver = None
    
    try:
        logger.info("🚀 Creating local HEADLESS Chrome driver using DriverFactory...")
        
        with ErrorContext("Headless Chrome driver creation", logger):
            _driver = factory.create_driver(
                browser_type="chrome",
                headless=True,
                window_size=(1920, 1080),
                enable_logging=False,
                block_urls=[
                    "https://app.getbeamer.com/*"
                ],
                disable_images=False,
                disable_css=False,
                disable_javascript=False,
                implicit_wait=10,
                page_load_timeout=60,
                script_timeout=60
            )
        
        logger.info("✅ Successfully created local HEADLESS Chrome driver")
        yield _driver
        
    except Exception as e:
        logger.log_exception(e, "Headless Chrome driver creation failed")
        raise
    finally:
        if _driver:
            try:
                _driver.quit()
                logger.info("✅ Headless Chrome driver cleanup completed")
            except Exception as cleanup_err:
                logger.error(f"❌ Error during driver cleanup: {cleanup_err}")
        factory.cleanup()

@pytest.fixture(scope="module")
def driver(request):
    """Enhanced main driver fixture that chooses based on environment variable"""
    headless_env = os.getenv('RUN_HEADLESS_BROWSER', '').lower() in {"1", "true", "yes"}
    
    if headless_env:
        logger.info("🤖 Using HEADLESS Chrome driver (RUN_HEADLESS_BROWSER=true)")
        driver_fixture = request.getfixturevalue('driver_headless_chrome')
        yield driver_fixture
        return
    
    try:
        from rhq import ENV, DEV
        if ENV != DEV:
            logger.info("🤖 Using HEADLESS Chrome driver (non-DEV environment)")
            driver_fixture = request.getfixturevalue('driver_headless_chrome')
            yield driver_fixture
        else:
            logger.info("🖥️  Using local VISIBLE Chrome driver (DEV environment)")
            driver_fixture = request.getfixturevalue('driver_local_chrome')
            yield driver_fixture
    except ImportError:
        logger.info("🖥️  Using local VISIBLE Chrome driver (rhq not available, assuming local dev)")
        driver_fixture = request.getfixturevalue('driver_local_chrome')
        yield driver_fixture

@pytest.fixture(autouse=True)
def setup_teardown():
    """Setup and teardown for each test"""
    yield

@pytest.fixture(scope="module")
def test_data():
    """Fixture to load test data from test_data.py"""
    return test_credentials

@pytest.fixture(scope="module", autouse=True)
def module_teardown(driver):
    """Module-level teardown that runs once after all tests in this module"""
    yield
    logger.info("\n--- Module Teardown: Test execution completed ---")

@pytest.fixture
def soft_assert():
    """Fixture that provides a soft assertion instance for test methods"""
    return SoftAssert()

# ============================================================================
# TEST SCENARIOS 
# ============================================================================
# @pytest.mark.skip(reason="Skipping custom fields test")
def test_custom_fields_scenario(driver, test_data, soft_assert, tenant_config):
    """Test that executes custom fields functionality with improved error handling"""
    logger.info("🔹 Starting Custom Fields Test Scenario")
    
    try:
        # Get credentials
        credentials = next((item for item in test_data if item['loginType'] == 'Google cred'), None)
        assert credentials, "❌ Google credentials not found in test data"
        
        # Login
        logger.info(f"🔐 Logging in to {tenant_config.name}...")
        driver.get(tenant_config.base_url)
        time.sleep(5)
        
        login_page = LoginPage(driver)
        assert login_page.click_signIn(), "❌ Failed to click Sign In button"
        
        WebDriverHelper.login(driver, credentials['email'], credentials['password'])
        logger.info(f"✅ Login successful for: {credentials['loginType']}")
        
        # ENHANCED CLEANUP BEFORE STARTING (verifies and cleans only what exists)
        settings_page = SettingsPage(driver)
        settings_page.verify_and_cleanup_custom_fields(driver, entity_tab='Candidate')
        
        # Execute custom fields tests
        logger.info("📝 Testing custom fields operations...")
        custom_fields_test = _TestCustomFields()
        custom_fields_test.test_create_custom_fields(driver, test_data, soft_assert, tenant_config)
        
        # Verify no server errors
        assert not check_for_server_errors(driver), "❌ Server error detected during custom fields creation"
        
        logger.info("📝 Testing custom field deletion...")
        custom_fields_test.test_delete_custom_field(driver, soft_assert, tenant_config)
        custom_fields_test.test_error_messages(driver, soft_assert, tenant_config)
        custom_fields_test.test_duplicate_custom_field_name(driver, soft_assert, tenant_config)
        custom_fields_test.test_drag_and_drop_custom_field(driver, soft_assert, tenant_config)
        custom_fields_test.test_delete_custom_field_category(driver, soft_assert, tenant_config)
        
        logger.info("✅ Custom fields test completed successfully")
        
    except AssertionError as e:
        logger.error(f"❌ Test assertion failed: {str(e)}")
        check_for_server_errors(driver)
        raise
    except Exception as e:
        logger.error(f"❌ Test failed with exception: {str(e)}")
        check_for_server_errors(driver)
        raise
    finally:
        # ENHANCED CLEANUP AFTER ALL TESTS (success or failure)
        try:
            settings_page = SettingsPage(driver)
            settings_page.verify_and_cleanup_custom_fields( entity_tab='Candidate')
        except Exception as cleanup_error:
            logger.warning(f"⚠️ Cleanup error (non-fatal): {str(cleanup_error)}")
        
        # Logout
        try:
            logger.info("🚪 Logging out from Custom Fields test...")
            WebDriverHelper.logout(driver)
            logger.info("✅ Logout successful")
        except Exception as logout_err:
            logger.error(f"⚠️  Logout failed: {logout_err}")

def test_jobs_scenario(driver, test_data, soft_assert, tenant_config):
    """Test that executes job creation functionality with improved reliability"""
    logger.info("🔹 Starting Job Creation Test Scenario")
    
    try:
        # Get credentials
        credentials = next((item for item in test_data if item['loginType'] == 'Google cred'), None)
        assert credentials, "❌ Google credentials not found in test data"
        
        # Login
        logger.info(f"🔐 Logging in to {tenant_config.name}...")
        driver.get(tenant_config.base_url)
        
        login_page = LoginPage(driver)
        assert login_page.click_signIn(), "❌ Failed to click Sign In button"
        
        WebDriverHelper.login(driver, credentials['email'], credentials['password'])
        logger.info(f"✅ Login successful for: {credentials['loginType']}")
        
        # Execute job creation tests for each engagement type
        logger.info("💼 Testing job creation across engagement types...")
        jobs_test = _TestJobPage(driver)

        engagement_payloads = [
            (
                "Contingent",
                {
                    "currency": "INR",
                    "expected_salary": "1000",
                    "commission_rate": "10",
                    "expected_revenue": "100",
                    "expected_billing_date": "2025-12-31",
                },
            ),
            (
                "Contract",
                {
                    "currency": "INR",
                    "payrate": "1000",
                    "billrate": "1200",
                    "frequency": "month",
                    "frequency_values": "month",
                },
            ),
            (
                "RPO",
                {
                    "currency": "INR",
                    "billrate": "1200",
                    "frequency": "month",
                    "frequency_values": "month",
                },
            ),
            (
                "Retained",
                {
                    "currency": "INR",
                    "tranche_type": "Job is Opened",
                    "revenue": "1000",
                },
            ),
        ]

        for engagement_type, billing_details in engagement_payloads:
            logger.info(f"💼 Creating job for engagement: {engagement_type}")
            jobs_test.run_create_job_engagement_scenario(
                driver,
                test_data,
                soft_assert,
                engagement_type=engagement_type,
                billing_details=billing_details,
            )
        
        # Verify no server errors
        assert not check_for_server_errors(driver), "❌ Server error detected during job creation"
        
        logger.info("✅ Job creation test completed successfully")
        
    except AssertionError as e:
        logger.error(f"❌ Test assertion failed: {str(e)}")
        check_for_server_errors(driver)
        raise
    except Exception as e:
        logger.error(f"❌ Test failed with exception: {str(e)}")
        check_for_server_errors(driver)
        raise
    finally:
        try:
            logger.info("🚪 Logging out from Jobs test...")
            WebDriverHelper.logout(driver)
            logger.info("✅ Logout successful")
        except Exception as logout_err:
            logger.error(f"⚠️  Logout failed: {logout_err}")

def test_candidates_scenario(driver, test_data, soft_assert, tenant_config):
    """Test that executes candidate management functionality"""
    logger.info("🔹 Starting Candidates Test Scenario")
    
    try:
        # Get credentials
        credentials = next((item for item in test_data if item['loginType'] == 'Google cred'), None)
        assert credentials, "❌ Google credentials not found in test data"
        
        # Login
        logger.info(f"🔐 Logging in to {tenant_config.name}...")
        driver.get(tenant_config.base_url)
        
        login_page = LoginPage(driver)
        assert login_page.click_signIn(), "❌ Failed to click Sign In button"
        
        WebDriverHelper.login(driver, credentials['email'], credentials['password'])
        logger.info(f"✅ Login successful for: {credentials['loginType']}")
        
        # Execute candidates test
        logger.info("👥 Testing candidate management...")
        candidates_test = _TestCandidatesPage()
        candidates_test.test_create_candidates_and_activities(driver, test_data, soft_assert, tenant_config)
        # candidates_test.test_add_job_to_candidate(driver, soft_assert, tenant_config)
        
        # Verify no server errors
        assert not check_for_server_errors(driver), "❌ Server error detected during candidate operations"
        
        logger.info("✅ Candidates test completed successfully")
        
    except AssertionError as e:
        logger.error(f"❌ Test assertion failed: {str(e)}")
        check_for_server_errors(driver)
        raise
    except Exception as e:
        logger.error(f"❌ Test failed with exception: {str(e)}")
        check_for_server_errors(driver)
        raise
    finally:
        try:
            logger.info("🚪 Logging out from Candidates test...")
            WebDriverHelper.logout(driver)
            logger.info("✅ Logout successful")
        except Exception as logout_err:
            logger.error(f"⚠️  Logout failed: {logout_err}")
# @pytest.mark.skip(reason="Skipping contacts test")
def test_contacts_scenario(driver, test_data, soft_assert, tenant_config):
    """Test that executes contact management functionality"""
    logger.info("🔹 Starting Contacts Test Scenario")
    
    try:
        # Get credentials
        credentials = next((item for item in test_data if item['loginType'] == 'Google cred'), None)
        assert credentials, "❌ Google credentials not found in test data"
        
        # Login
        logger.info(f"🔐 Logging in to {tenant_config.name}...")
        driver.get(tenant_config.base_url)
        
        login_page = LoginPage(driver)
        assert login_page.click_signIn(), "❌ Failed to click Sign In button"
        
        WebDriverHelper.login(driver, credentials['email'], credentials['password'])
        logger.info(f"✅ Login successful for: {credentials['loginType']}")
        
        # Execute contacts test
        logger.info("📇 Testing contact management...")
        contacts_test = _TestContactsPage()
        contacts_test.test_create_contacts_and_activities(driver, test_data, soft_assert, tenant_config)
        
        # Verify no server errors
        assert not check_for_server_errors(driver), "❌ Server error detected during contact operations"
        
        logger.info("✅ Contacts test completed successfully")
        
    except AssertionError as e:
        logger.error(f"❌ Test assertion failed: {str(e)}")
        check_for_server_errors(driver)
        raise
    except Exception as e:
        logger.error(f"❌ Test failed with exception: {str(e)}")
        check_for_server_errors(driver)
        raise
    finally:
        try:
            logger.info("🚪 Logging out from Contacts test...")
            WebDriverHelper.logout(driver)
            logger.info("✅ Logout successful")
        except Exception as logout_err:
            logger.error(f"⚠️  Logout failed: {logout_err}")

# @pytest.mark.skip(reason="Skipping side menu test")
def test_side_menu_scenario(driver, test_data, tenant_config):
    """Test that executes side menu navigation functionality"""
    logger.info("🔹 Starting Side Menu Test Scenario")
    
    try:
        # Get credentials
        credentials = next((item for item in test_data if item['loginType'] == 'Google cred'), None)
        assert credentials, "❌ Google credentials not found in test data"
        
        # Login
        logger.info(f"🔐 Logging in to {tenant_config.name}...")
        driver.get(tenant_config.base_url)
        time.sleep(5)
        
        login_page = LoginPage(driver)
        assert login_page.click_signIn(), "❌ Failed to click Sign In button"
        
        WebDriverHelper.login(driver, credentials['email'], credentials['password'])
        logger.info(f"✅ Login successful for: {credentials['loginType']}")
        
        # Execute side menu test
        logger.info("🧭 Testing side menu navigation...")
        side_menu_test = _TestSideMenu()
        side_menu_test.test_side_menu(driver, test_data, tenant_config = tenant_config)
        
        # Verify no server errors
        assert not check_for_server_errors(driver), "❌ Server error detected during side menu navigation"
        
        logger.info("✅ Side menu test completed successfully")
        
    except AssertionError as e:
        logger.error(f"❌ Test assertion failed: {str(e)}")
        check_for_server_errors(driver)
        raise
    except Exception as e:
        logger.error(f"❌ Test failed with exception: {str(e)}")
        check_for_server_errors(driver)
        raise
    finally:
        try:
            logger.info("🚪 Logging out from Side Menu test...")
            WebDriverHelper.logout(driver)
            logger.info("✅ Logout successful")
        except Exception as logout_err:
            logger.error(f"⚠️  Logout failed: {logout_err}")

# @pytest.mark.skip(reason="Skipping reports test")
def test_reports_scenarios(driver, test_data, tenant_config, api_key):
    """Test that executes reports functionality with improved error handling"""
    logger.info("🔹 Starting Reports Test Scenario")
    
    try:
        # Get credentials
        credentials = next((item for item in test_data if item['loginType'] == 'Google cred'), None)
        assert credentials, "❌ Google credentials not found in test data"
        
        # Login
        logger.info(f"🔐 Logging in to {tenant_config.name}...")
        driver.get(tenant_config.base_url)
        
        login_page = LoginPage(driver)
        assert login_page.click_signIn(), "❌ Failed to click Sign In button"
        
        WebDriverHelper.login(driver, credentials['email'], credentials['password'])
        logger.info(f"✅ Login successful for: {credentials['loginType']}")
        
        # Import test functions
        from tests.unit.test_reports import (
            test_candidate_creation_updates_report,
            test_job_creation_updates_report, 
            test_jobPipeline_updates_report,
            test_milestones_updates_report,
            # test_Revenue_updates_report,
            test_disqualified_updates_report,
            test_opportunity_create_workflow,
            test_created_contact_updates_report,
        )

        # Execute report tests
        logger.info("📊 Testing candidate creation report...")
        test_candidate_creation_updates_report(driver, tenant_config, tenant_config.api_key, test_data)
        
        logger.info("📊 Testing job creation report...")
        test_job_creation_updates_report(driver, tenant_config, tenant_config.api_key, test_data)
        
        logger.info("📊 Testing job pipeline report...")
        test_jobPipeline_updates_report(driver, tenant_config, tenant_config.api_key, test_data)
        
        logger.info("�� Testing milestones report...")
        test_milestones_updates_report(driver, tenant_config, tenant_config.api_key, test_data)
        
        # logger.info("📊 Testing revenue report...")
        # test_Revenue_updates_report(driver, tenant_config, tenant_config.api_key, test_data)
        
        logger.info("📊 Testing disqualified report...")
        test_disqualified_updates_report(driver, tenant_config, tenant_config.api_key, test_data)
        
        logger.info("📊 Testing opportunity creation...")
        test_opportunity_create_workflow(driver, tenant_config, tenant_config.api_key, test_data)
        
        logger.info("📊 Testing contact creation report...")
        test_created_contact_updates_report(driver, tenant_config, tenant_config.api_key, test_data)
        
        # Verify no server errors
        assert not check_for_server_errors(driver), "❌ Server error detected during reports operations"
        
        logger.info("✅ Reports test completed successfully")

    except AssertionError as e:
        logger.error(f"❌ Test assertion failed: {str(e)}")
        check_for_server_errors(driver)
        raise
    except Exception as e:
        logger.error(f"❌ Test failed with exception: {str(e)}")
        check_for_server_errors(driver)
        raise
    finally:
        try:
            logger.info("🚪 Logging out from Reports test...")
            WebDriverHelper.logout(driver)
            logger.info("✅ Logout successful")
        except Exception as logout_err:
            logger.error(f"⚠️  Logout failed: {logout_err}")


# # ============================================================================
# # SEQUENCES WORKFLOW RUNNER
# # ============================================================================
# # A thin wrapper that exercises the Sequences module using page objects
# # directly — no pytest fixtures required — so it plugs cleanly into the
# # workflow scenario pattern used by all other scenarios in this file.

# class _SequencesWorkflowRunner:
#     """
#     Sequences smoke runner for test_main_workflow.py.

#     Covers the critical path through the MCS module:
#       1. Navigate to Sequences page
#       2. Create Sequence button visible
#       3. Create a draft sequence via the creation modal
#       4. Verify it appears in the table
#       5. Open sequence detail page
#       6. Verify draft tabs (Steps / Settings / Recipients) are visible
#       7. Add an automated email step
#       8. Navigate back to list and verify row still present
#       9. Cleanup — delete the test sequence

#     Designed to be called after login, before logout, exactly like the
#     _TestCustomFields / _TestJobPage / _TestCandidatesPage runners.
#     """

#     def __init__(self):
#         self._logger = TestLogger()

#     # ------------------------------------------------------------------
#     # Main entry point
#     # ------------------------------------------------------------------
#     def run_sequences_smoke(self, driver, test_data, soft_assert, tenant_config):
#         """
#         Execute sequence smoke scenarios.

#         Args:
#             driver        : authenticated WebDriver (already logged in)
#             test_data     : list of credential dicts from test_data.py
#             soft_assert   : SoftAssert instance
#             tenant_config : TenantConfig for the current tenant
#         """
#         seq_name  = generate_sequence_name("E2E Workflow Seq")
#         list_page = SequencesListPage(driver)
#         modal     = SequenceCreationModal(driver)
#         detail    = SequenceDetailPage(driver)
#         steps     = StepCustomizationPage(driver)

#         try:
#             # ── 1. Navigate to Sequences ──────────────────────────────
#             self._logger.info("📧 [Sequences] Navigating to Sequences page...")
#             list_page.navigate_to_sequences()
#             on_page = list_page.is_on_sequences_page()
#             soft_assert.soft_assert(on_page, "Sequences: page loaded after navigation")

#             # ── 2. Create Sequence button visible ─────────────────────
#             btn_visible = list_page.helpers.is_element_present(
#                 list_page.CREATE_SEQUENCE_BTN, timeout=10
#             )
#             soft_assert.soft_assert(
#                 btn_visible, "Sequences: 'Create Sequence' button visible"
#             )

#             # ── 3. Create a draft sequence ────────────────────────────
#             self._logger.info(f"📧 [Sequences] Creating draft sequence: '{seq_name}'")
#             list_page.click_create_sequence_button()
#             modal.create_sequence_manually(
#                 name=seq_name,
#                 sender=SENDER_PRIMARY,
#                 timezone=DEFAULT_TIMEZONE,
#             )
#             self._logger.info("📧 [Sequences] Draft sequence created")

#             # ── 4. Verify sequence appears in table ───────────────────
#             list_page.navigate_to_sequences()
#             row_visible = list_page.is_sequence_row_visible(seq_name)
#             soft_assert.soft_assert(
#                 row_visible,
#                 f"Sequences: '{seq_name}' appears in the sequences table"
#             )

#             # ── 5. Open sequence detail page ──────────────────────────
#             self._logger.info("📧 [Sequences] Opening sequence detail page...")
#             list_page.click_sequence_by_name(seq_name)
#             page_loaded = detail.wait_for_page_load()
#             soft_assert.soft_assert(
#                 page_loaded, "Sequences: detail page loaded successfully"
#             )

#             # ── 6. Draft tabs visible ─────────────────────────────────
#             visible_tabs = detail.get_visible_tabs()
#             for expected_tab in ["Steps", "Settings", "Recipients"]:
#                 soft_assert.soft_assert(
#                     any(expected_tab.lower() in t.lower() for t in visible_tabs),
#                     f"Sequences: tab '{expected_tab}' visible on draft detail page"
#                 )

#             # ── 7. Add an email step ──────────────────────────────────
#             self._logger.info("📧 [Sequences] Adding an email step...")
#             detail.click_tab("Steps")
#             steps.add_email_step(
#                 subject="E2E Workflow Test {{first_name}}",
#                 body="Hi {{first_name}}, automated e2e workflow email.",
#             )
#             step_count = steps.get_step_count_on_canvas()
#             soft_assert.soft_assert(
#                 step_count >= 1,
#                 f"Sequences: email step added to canvas (count={step_count})"
#             )

#             # ── 8. Navigate back; row still present ───────────────────
#             self._logger.info("📧 [Sequences] Verifying row persists after step add...")
#             list_page.navigate_to_sequences()
#             row_still_visible = list_page.is_sequence_row_visible(seq_name)
#             soft_assert.soft_assert(
#                 row_still_visible,
#                 f"Sequences: '{seq_name}' still present in table after edit"
#             )

#             soft_assert.check_all()
#             self._logger.info("✅ [Sequences] Smoke run passed")

#         except Exception as e:
#             self._logger.error(f"❌ [Sequences] Smoke run failed: {e}")
#             soft_assert.check_all()
#             raise

#         finally:
#             # ── 9. Cleanup — delete the test sequence ─────────────────
#             self._logger.info(f"🧹 [Sequences] Deleting test sequence '{seq_name}'...")
#             try:
#                 list_page.navigate_to_sequences()
#                 if list_page.is_sequence_row_visible(seq_name):
#                     list_page.open_row_actions_menu(seq_name)
#                     list_page.click_row_action("delete")
#                     self._logger.info(f"✅ [Sequences] Deleted '{seq_name}'")
#             except Exception as cleanup_err:
#                 self._logger.warning(
#                     f"⚠️ [Sequences] Cleanup failed for '{seq_name}': {cleanup_err}"
#                 )


# # ============================================================================
# # TEST SCENARIO — SEQUENCES
# # ============================================================================

# def test_sequences_scenario(driver, test_data, soft_assert, tenant_config):
#     """
#     E2E test scenario for the Sequences (MCS) module.

#     Runs the critical-path smoke test after login:
#       - Create draft sequence
#       - Verify table + detail page
#       - Add email step
#       - Cleanup

#     Executes after the other scenarios in the workflow run order.
#     Follows the identical login → run → server-error-check → logout pattern
#     used by every other scenario in this file.
#     """
#     logger.info("🔹 Starting Sequences Test Scenario")

#     try:
#         # ── Credentials ───────────────────────────────────────────────
#         credentials = next(
#             (item for item in test_data if item["loginType"] == "Google cred"), None
#         )
#         assert credentials, "❌ Google credentials not found in test data"

#         # ── Login ─────────────────────────────────────────────────────
#         logger.info(f"🔐 Logging in to {tenant_config.name}...")
#         driver.get(tenant_config.base_url)

#         login_page = LoginPage(driver)
#         assert login_page.click_signIn(), "❌ Failed to click Sign In button"

#         WebDriverHelper.login(driver, credentials["email"], credentials["password"])
#         logger.info(f"✅ Login successful for: {credentials['loginType']}")

#         # ── Run sequences smoke ───────────────────────────────────────
#         logger.info("📧 Testing Sequences module (MCS smoke)...")
#         sequences_runner = _SequencesWorkflowRunner()
#         sequences_runner.run_sequences_smoke(driver, test_data, soft_assert, tenant_config)

#         # ── Server error guard ────────────────────────────────────────
#         assert not check_for_server_errors(driver), \
#             "❌ Server error detected during sequences operations"

#         logger.info("✅ Sequences test scenario completed successfully")

#     except AssertionError as e:
#         logger.error(f"❌ Test assertion failed: {str(e)}")
#         check_for_server_errors(driver)
#         raise
#     except Exception as e:
#         logger.error(f"❌ Test failed with exception: {str(e)}")
#         check_for_server_errors(driver)
#         raise
#     finally:
#         try:
#             logger.info("🚪 Logging out from Sequences test...")
#             WebDriverHelper.logout(driver)
#             logger.info("✅ Logout successful")
#         except Exception as logout_err:
#             logger.error(f"⚠️  Logout failed: {logout_err}")


# if __name__ == "__main__":
#     pytest.main(["-v", "--tb=short", __file__])