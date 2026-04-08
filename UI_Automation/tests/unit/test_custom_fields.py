import time
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from src.page_objects.base_page import UserProfile
from src.page_objects.settings_page import SettingsPage
from data.test_data import test_credentials
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'helpers'))
from helper_methods import SoftAssert

# Import logging
from src.core.logging_config import TestLogger

# Constants
DEFAULT_TIMEOUT = 20

class TestCustomFields:
    """Test suite for custom fields functionality"""
    
    def __init__(self):
        self.logger = TestLogger()
   
    def test_create_custom_fields(self, driver, test_data, soft_assert, tenant_config):
        """Test creating custom fields"""
        self.logger.info("🔹 Creating custom fields...")
        home_page = None
        settings_page = None
        
        try:
            home_page = UserProfile(driver)
            settings_page = SettingsPage(driver)

            # Navigate to settings page
            SETTINGS_BUTTON = (By.XPATH, "//a[@href='/settings']")
            settings_button = home_page.wait_for_element(SETTINGS_BUTTON)
            settings_button.click()
            
            # Validate page title
            title_condition = WebDriverWait(driver, DEFAULT_TIMEOUT).until(
                EC.title_contains('Settings'),
                message=f"Failed to navigate to settings page: {driver.title}"
            )
            assert title_condition, "Failed to navigate to settings page"
            
            # Navigate to custom fields section
            assert settings_page.click_and_validate_button(settings_page.Custom_fields_BUTTON, 'Custom fields', 'Custom fields button'), \
                "Failed to click Custom fields button"
            
            # Create custom field
            assert settings_page.create_custom_field('Auto_Single-select', 'Single-select', 'Candidate', ['Option 1', 'Option 2'], 'Automated_test'), \
                "Failed to create custom field Single-select"

            self.logger.info("✅ Custom fields created successfully")
            
        except AssertionError as e:
            self.logger.error(f"❌ Test failed: {str(e)}")
            if home_page:
                home_page.take_screenshot('custom_fields_test_error.png')
            raise
        except Exception as e:
            self.logger.error(f"❌ Unexpected error: {str(e)}")
            if home_page:
                home_page.take_screenshot('custom_fields_test_error.png')
            raise
        finally:
            soft_assert.check_all()
   
    def test_delete_custom_field(self, driver, soft_assert, tenant_config):
        """Test deleting custom field"""
        self.logger.info("🔹 Deleting custom field...")
        home_page = None
        settings_page = SettingsPage(driver)
        
        try:
            assert settings_page.delete_custom_field('Auto_Single-select', 'Automated_test'), \
                "Failed to delete custom field Single-select"
            
            self.logger.info("✅ Custom field deleted successfully")
            
        except AssertionError as e:
            self.logger.error(f"❌ Test failed: {str(e)}")
            if home_page:
                home_page.take_screenshot('custom_fields_test_error.png')
            raise
        except Exception as e:
            self.logger.error(f"❌ Unexpected error: {str(e)}")
            if home_page:
                home_page.take_screenshot('custom_fields_test_error.png')
            raise
        finally:
            soft_assert.check_all()

    def test_error_messages(self, driver, soft_assert, tenant_config):
        """Test error messages"""
        self.logger.info("🔹 Testing error messages...")
        home_page = None
        settings_page = SettingsPage(driver)
        
        try:
            # Test empty field name
            assert settings_page.create_custom_field(
                ' ', 'Number', 'Candidate', category_name='Automated_test',
                expected_error_message="Please provide a name for the field"
            ), "Failed to handle empty field name"
            
            driver.refresh()
            
            # Test empty field type
            assert settings_page.create_custom_field(
                'Single-select', ' ', 'Candidate', ['Option 1', 'Option 2'], 'Automated_test',
                expected_error_message="Please select a field type!"
            ), "Failed to handle empty field type"
            
            driver.refresh()
            
            # Test empty options
            assert settings_page.create_custom_field(
                'Single-select', 'Single-select', 'Candidate', ' ', 'Automated_test', 
                expected_error_message="Please add at least one option"
            ), "Failed to handle empty options"
            
            driver.refresh()
            
            # Test empty parent and child field
            assert settings_page.create_custom_field(
                'Parent-Child', 'Parent-Child', 'Candidate', ' ', 'Automated_test',
                expected_error_message="Parent and child field is required field"
            ), "Failed to handle empty parent and child field"
            
            # Create field for category testing
            assert settings_page.create_custom_field('Auto_Single-select', 'Single-select', 'Candidate', ['Option 1', 'Option 2'], 'Automated_test'), \
                "Failed to create custom field Single-select"
            
            # Test category rename
            assert settings_page.update_category('Automated_test', 'newAutomated_test', 'Category renamed successfully!'), \
                "Failed to update category name"
            assert settings_page.update_category('newAutomated_test', ' ', 'Please enter a valid category name!'), \
                "Failed to validate empty category name"
            
            driver.refresh()
            
            # Clean up
            assert settings_page.delete_custom_field_category('newAutomated_test', 'Uncategorized'), \
                "Failed to delete custom field category"
            
            driver.refresh()
            time.sleep(2)
            
            assert settings_page.delete_custom_field('Auto_Single-select', 'Uncategorized'), \
                "Failed to delete custom field Single-select"
            
            self.logger.info("✅ Error message tests completed")
          
        except AssertionError as e:
            self.logger.error(f"❌ Test failed: {str(e)}")
            if home_page:
                home_page.take_screenshot('custom_fields_test_error.png')
            raise
        except Exception as e:
            self.logger.error(f"❌ Unexpected error: {str(e)}")
            if home_page:
                home_page.take_screenshot('custom_fields_test_error.png')
            raise
        finally:
            soft_assert.check_all()
    
    def test_duplicate_custom_field_name(self, driver, soft_assert, tenant_config):
        """Test duplicate custom field name"""
        self.logger.info("🔹 Testing duplicate field name...")
        home_page = None
        settings_page = SettingsPage(driver)
        
        try:
            field_name = "Auto_Department"
            field_type = "Single-select"
            entity_tab = "Candidate"
            options = ["HR", "Engineering"]
            category_name = "Uncategorized"

            # Create field first time (should succeed)
            assert settings_page.create_custom_field(
                field_name=field_name,
                field_type=field_type,
                entity_tab=entity_tab,
                options=options,
                category_name=category_name
            ), f"Failed to create initial field '{field_name}'"
            
            # Attempt to create same field again (should show error)
            assert settings_page.create_custom_field(
                field_name=field_name,
                field_type=field_type,
                entity_tab=entity_tab,
                options=options,
                category_name=category_name,
                expected_error_message='A field with this name already exists'
            ), "Duplicate field creation should fail"

            driver.refresh()
            
            # Create same name in different entity (should succeed)
            assert settings_page.create_custom_field(
                field_name=field_name,
                field_type=field_type,
                entity_tab='Job',
                options=options,
                category_name=category_name
            ), "Duplicate field in different entity should succeed"
            
            # Clean up
            assert settings_page.delete_custom_field(field_name, 'Uncategorized'), \
                "Failed to delete custom field"
            driver.refresh()
            assert settings_page.delete_custom_field(field_name, 'Uncategorized'), \
                "Failed to delete custom field"
            
            self.logger.info("✅ Duplicate name test completed")
            
        except AssertionError as e:
            self.logger.error(f"❌ Test failed: {str(e)}")
            if home_page:
                home_page.take_screenshot('custom_fields_test_error.png')
            raise
        except Exception as e:
            self.logger.error(f"❌ Unexpected error: {str(e)}")
            if home_page:
                home_page.take_screenshot('custom_fields_test_error.png')
            raise
        finally:
            soft_assert.check_all()

    def test_drag_and_drop_custom_field(self, driver, soft_assert, tenant_config):
        """Test drag and drop custom field"""
        self.logger.info("🔹 Testing drag and drop...")
        home_page = None
        settings_page = SettingsPage(driver)
        
        try:
            # Create custom fields
            assert settings_page.create_custom_field('Auto_Single-select1', 'Single-select', 'Candidate', ['Option 1', 'Option 2'], category_name='Automated_test'), \
                "Failed to create custom field Single-select"
            assert settings_page.create_custom_field('Auto_Multi-select1', 'Multi-select', 'Candidate', ['Option 1', 'Option 2', 'Option 3'], category_name='Automated_test'), \
                "Failed to create custom field Multi-select"
            assert settings_page.create_custom_field('Auto_Parent-Child1', 'Parent-Child', 'Candidate', {'Parent 1': ['Child 1', 'Child 2'], 'Parent 2': ['Child 3', 'Child 4']}, category_name='Automated_test'), \
                "Failed to create custom field Parent-Child"
            assert settings_page.create_custom_field('Auto_Short Text1', 'Short Text', 'Candidate', category_name='Automated_test'), \
                "Failed to create custom field Short Text"
           
            # Drag and drop custom fields
            assert settings_page.drag_and_drop_field('Auto_Single-select1', 'Automated_test', 'Uncategorized'), \
                "Failed to drag and drop Single-select"
            driver.refresh()
            assert settings_page.drag_and_drop_field('Auto_Multi-select1', 'Automated_test', 'Uncategorized'), \
                "Failed to drag and drop Multi-select"
            driver.refresh()
            assert settings_page.drag_and_drop_field('Auto_Short Text1', 'Automated_test', 'Uncategorized'), \
                "Failed to drag and drop Short Text"
            driver.refresh()
            assert settings_page.drag_and_drop_field('Auto_Parent-Child1', 'Automated_test', 'Uncategorized'), \
                "Failed to drag and drop Parent-Child"

            # Verify fields in new category
            assert settings_page.check_the_field_is_present_in_the_category_and_its_options('Auto_Single-select1', 'Uncategorized', ['Option 1', 'Option 2']), \
                "Failed to verify Single-select in new category"
            driver.refresh()
            assert settings_page.check_the_field_is_present_in_the_category_and_its_options('Auto_Multi-select1', 'Uncategorized', ['Option 1', 'Option 2', 'Option 3']), \
                "Failed to verify Multi-select in new category"
            driver.refresh()
            assert settings_page.check_the_field_is_present_in_the_category_and_its_options('Auto_Parent-Child1', 'Uncategorized', {'Parent 1': ['Child 1', 'Child 2'], 'Parent 2': ['Child 3', 'Child 4']}), \
                "Failed to verify Parent-Child in new category"
            driver.refresh()
            assert settings_page.check_the_field_is_present_in_the_category_and_its_options('Auto_Short Text1', 'Uncategorized'), \
                "Failed to verify Short Text in new category"
            driver.refresh()

            # Delete custom fields
            assert settings_page.delete_custom_field('Auto_Single-select1', 'Uncategorized'), \
                "Failed to delete Single-select"
            driver.refresh()
            assert settings_page.delete_custom_field('Auto_Multi-select1', 'Uncategorized'), \
                "Failed to delete Multi-select"
            driver.refresh()
            assert settings_page.delete_custom_field('Auto_Parent-Child1', 'Uncategorized'), \
                "Failed to delete Parent-Child"
            driver.refresh()
            assert settings_page.delete_custom_field('Auto_Short Text1', 'Uncategorized'), \
                "Failed to delete Short Text"
            
            self.logger.info("✅ Drag and drop test completed")
           
        except AssertionError as e:
            self.logger.error(f"❌ Test failed: {str(e)}")
            if home_page:
                home_page.take_screenshot('custom_fields_test_error.png')
            raise
        except Exception as e:
            self.logger.error(f"❌ Unexpected error: {str(e)}")
            if home_page:
                home_page.take_screenshot('custom_fields_test_error.png')
            raise
        finally:
            soft_assert.check_all()
    
    def test_delete_custom_field_category(self, driver, soft_assert, tenant_config):
        """Test delete custom field category"""
        self.logger.info("🔹 Testing category deletion...")
        home_page = None
        settings_page = SettingsPage(driver)
        
        try:
            # Create custom fields in different categories
            assert settings_page.create_custom_field('Auto_Single-select1', 'Single-select', 'Candidate', ['Option 1', 'Option 2'], category_name='Automated_test'), \
                "Failed to create Single-select"
            assert settings_page.create_custom_field('Auto_Multi-select1', 'Multi-select', 'Candidate', ['Option 1', 'Option 2', 'Option 3'], category_name='Automated_test'), \
                "Failed to create Multi-select"
            assert settings_page.create_custom_field('Auto_Parent-Child1', 'Parent-Child', 'Candidate', {'Parent 1': ['Child 1', 'Child 2'], 'Parent 2': ['Child 3', 'Child 4']}, category_name='Automated_test1'), \
                "Failed to create Parent-Child"
            assert settings_page.create_custom_field('Auto_Short Text1', 'Short Text', 'Candidate', category_name='Automated_test2'), \
                "Failed to create Short Text"

            # Move fields between categories
            assert settings_page.drag_and_drop_field('Auto_Single-select1', 'Automated_test', 'Automated_test1'), \
                "Failed to move Single-select"
            driver.refresh()
            assert settings_page.drag_and_drop_field('Auto_Multi-select1', 'Automated_test', 'Automated_test1'), \
                "Failed to move Multi-select"

            # Delete categories
            driver.refresh()
            assert settings_page.delete_custom_field_category('Automated_test2', 'Automated_test1'), \
                "Failed to delete Automated_test2 category"
            driver.refresh()
            assert settings_page.delete_custom_field_category('Automated_test1', 'Uncategorized'), \
                "Failed to delete Automated_test1 category"
            driver.refresh()
            assert settings_page.delete_custom_field_category('Automated_test', 'Uncategorized'), \
                "Failed to delete Automated_test category"

            # Clean up fields
            driver.refresh()
            assert settings_page.delete_custom_field('Auto_Single-select1', 'Uncategorized'), \
                "Failed to delete Single-select"
            driver.refresh()
            assert settings_page.delete_custom_field('Auto_Multi-select1', 'Uncategorized'), \
                "Failed to delete Multi-select"
            driver.refresh()
            assert settings_page.delete_custom_field('Auto_Short Text1', 'Uncategorized'), \
                "Failed to delete Short Text"
            assert settings_page.delete_custom_field('Auto_Parent-Child1', 'Uncategorized'), \
                "Failed to delete Parent-Child"
            
            self.logger.info("✅ Category deletion test completed")

        except AssertionError as e:
            self.logger.error(f"❌ Test failed: {str(e)}")
            if home_page:
                home_page.take_screenshot('delete_custom_field_category_error.png')
            raise
        except Exception as e:
            self.logger.error(f"❌ Unexpected error: {str(e)}")
            if home_page:
                home_page.take_screenshot('delete_custom_field_category_error.png')
            raise
        finally:
            soft_assert.check_all()