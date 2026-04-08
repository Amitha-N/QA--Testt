import time
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from src.page_objects.login_page import LoginPage
from src.page_objects.base_page import UserProfile
from data.test_data import test_credentials
from functools import wraps
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'helpers'))
from helper_methods import WebDriverHelper, retry_on_failure

# Import logging
from src.core.logging_config import TestLogger

# Constants
DEFAULT_TIMEOUT = 20

class TestSideMenu:
    """Test suite for side menu functionality"""
    
    def __init__(self):
        self.logger = TestLogger()
    
    @retry_on_failure(max_attempts=3, delay=2)
    def test_side_menu(self, driver, test_data, tenant_config):
        """Test side menu functionality. Ensures user is logged in before testing."""
        self.logger.info("🔹 Testing side menu navigation...")
        home_page = None
        
        try:
            home_page = UserProfile(driver)   
            menu_items = [
                (1, 'Dashboard', 'Dashboard'), 
                (2, 'Candidates', 'Candidates'), 
                (2, 'Jobs', 'Jobs'),
                (2, 'Placements', 'Placements'),
                (3, 'Contacts', 'Contacts'), 
                (3, 'Companies', 'Companies'), 
                (3, 'Deals', 'deals'),
                (4, 'Campaigns', 'Campaigns'), 
                (4, 'Recipes', 'Recipes'), 
                (4, 'Tasks', 'Tasks'),
                (5, 'Meetings', 'meetings'), 
                (5, 'Settings', 'settings'),
                (6, 'Job Change Alerts', 'job-change-alerts'),
                (7, 'Reports', 'reports'), 
                (7, 'Recruiterflow BI', 'advanced-reporting'),
                (7, 'Goals', 'goals')
            ]
            
            for item in menu_items:
                group_index, button_text = item[0], item[1]
                expected_title = item[2] if len(item) > 2 else None

                assert home_page.validate_side_menu(group_index, button_text, expected_title), \
                    f"Failed to validate side menu: {button_text}"

            self.logger.info("✅ Side menu navigation test completed")

        except AssertionError as e:
            self.logger.error(f"❌ Test failed: {str(e)}")
            if home_page:
                home_page.take_screenshot('test_side_menu_error.png')
            elif driver:
                driver.save_screenshot('test_side_menu_error_no_po.png')
            raise
        except Exception as e:
            self.logger.error(f"❌ Unexpected error: {str(e)}")
            if home_page:
                home_page.take_screenshot('test_side_menu_error.png')
            elif driver:
                driver.save_screenshot('test_side_menu_error_no_po.png')
            raise