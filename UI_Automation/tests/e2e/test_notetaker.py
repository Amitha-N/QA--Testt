from src.page_objects.utils import SeleniumHelpers as utils
import random
import re
import time
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from rhq.constant.search import DEFAULT_TIMEOUT
from src.page_objects.candidates_page import CandidatesPage
from src.page_objects.login_page import LoginPage
from src.page_objects.base_page import UserProfile
from data.test_data import test_credentials
from selenium.webdriver.common.action_chains import ActionChains

from functools import wraps
from tests.helpers.helper_methods import WebDriverHelper, retry_on_failure, SoftAssert

# Import enhanced framework features
from src.core.logging_config import TestLogger, DebugMode
from src.core.error_handling import ErrorContext, RetryConfigs, TestAutomationError
from src.utils.test_decorators import (
    logged_test_method, robust_selenium_action, 
    performance_monitor, robust_test_method, flaky_test
)

class Test_AI_Notaker:

    def setup(self, driver, test_data):
        """Setup for all tests"""
        from data.tenant_config import TenantManager
        self.tenant_config = TenantManager.get_tenant("prod")  # or whichever tenant you want
        self.driver = driver
        self.test_data = test_data

    def test_settings_page(self, driver, test_data, tenant_config):
        """Test AI Notetaker settings page functionality"""
        home_page = None
        
        try:
            credentials = next((item for item in test_data if item['loginType'] == 'Google cred'), None)
            if not credentials:
                pytest.skip("Google credentials not found in test data")

            driver.get(tenant_config.base_url)
            login_page = LoginPage(driver)
            assert login_page.click_signIn(), "Failed to click Sign In button"
            WebDriverHelper.login(driver, credentials['email'], credentials['password'])
            print(f"Login successful for: {credentials['loginType']}")

            home_page = UserProfile(driver)
            assert home_page.validate_side_menu(7, 'Settings'), "Failed to navigate to AI Notaker settings page"
            
           # assert api_response.get_api_response(driver, "/api/ai-notetaker/general-settings"), "Failed to get AI Notetaker settings"
            
            utils_function = utils(driver)
            
            # Test dropdown selections
            print("Testing dropdown selections...")
            
            # Test Recruiterflow Bot Join dropdown
            recruiterflow_bot_join = "//*[@id='main-content-wrapper-id']/div/div/div[2]/div/div[1]/div[1]/div/div[1]/div/div[1]"
            recruiterflow_bot_join_options = "//*[@role='listbox']/div"
            recruiterflow_bot_join_options_list = ["All calls with web-conf link", "Only Candidate calls", "Only Contact calls", "Candidate or Contact calls", "All calls with at least one external participant"]
            assert utils_function.verify_dropdown_options_list(recruiterflow_bot_join, recruiterflow_bot_join_options, recruiterflow_bot_join_options_list), "Failed to verify recruiterflow bot join options"
            assert utils_function.select_dropdown_item_by_text(recruiterflow_bot_join, "All calls with web-conf link", recruiterflow_bot_join_options), "Failed to select bot join option"
            # assert utils_function.validate_status_message("Settings updated successfully.", True), "Failed to save recruiterflow bot join option"
            print("✅ Recruiterflow Bot Join dropdown tested successfully")
            

            # Test When Bot to Join dropdown  
            when_bot_to_join = "//*[@id='main-content-wrapper-id']/div/div/div[2]/div/div[1]/div[1]/div/div[2]/div/div[1]"
            when_bot_to_join_options = "//*[@role='listbox']/div"
            when_bot_to_join_options_list = ["Where owner is me", "Where owner is anyone"]
            assert utils_function.verify_dropdown_options_list(when_bot_to_join, when_bot_to_join_options, when_bot_to_join_options_list), "Failed to verify when bot to join options"
            assert utils_function.select_dropdown_item_by_text(when_bot_to_join, "Where owner is anyone", when_bot_to_join_options), "Failed to select when bot to join option"
            # assert utils_function.validate_status_message("Settings updated successfully.", True), "Failed to save recruiterflow bot join option"
            print("✅ When Bot to Join dropdown tested successfully")
            
            # Test Transcript Language dropdown
            transcript_language = "//*[@id='main-content-wrapper-id']/div/div/div[2]/div/div[1]/div[2]/div/div/div[1]"
            transcript_language_options = "//*[@role='listbox']/div"
            # Get available language options first, then select English
           
            assert utils_function.select_dropdown_item_by_text(transcript_language, "Auto detect", transcript_language_options), "Failed to select transcript language"
            print("✅ Transcript Language dropdown tested successfully")

            # Test Send Email Recap To dropdown
            send_email_recap_to = "//*[@id='main-content-wrapper-id']/div/div/div[2]/div/div[1]/div[3]/div/div/div[1]"
            send_email_recap_to_options = "//*[@role='listbox']/div"
            recipient_option_list = ["Only me", "Only participants from Recruiterflow Staging", "Everyone on the invite"]
            assert utils_function.verify_dropdown_options_list(send_email_recap_to, send_email_recap_to_options, recipient_option_list), "Failed to verify send email recap options"
            assert utils_function.select_dropdown_item_by_text(send_email_recap_to, "Only me", send_email_recap_to_options), "Failed to select send email recap option"
            # assert utils_function.validate_status_message("Settings updated successfully.", True), "Failed to save recruiterflow bot join option"
            print("✅ Send Email Recap To dropdown tested successfully")

            
            # Test toggle switches
            print("Testing toggle switches...")

            # assert utils_function.toggle_switch("record_meeting", True), "Failed to enable record meeting"
            # assert utils_function.verify_toggle_state("record_meeting", True), "Failed to verify record meeting is enabled"
            
            # assert utils_function.toggle_switch("notification_1hour", True), "Failed to enable 1-hour notification"
            # assert utils_function.verify_toggle_state("notification_1hour", True), "Failed to verify 1-hour notification is enabled"
            
            # assert utils_function.toggle_switch("notification_platform", True), "Failed to enable platform notification"
            # assert utils_function.verify_toggle_state("notification_platform", True), "Failed to verify platform notification is enabled"
            
            
            print("AI Notetaker settings configured and verified successfully")
            
        except Exception as e:
            print(f"Error in test_settings_page: {e}")
            if home_page:
                home_page.take_screenshot('ai_notetaker_settings_error.png')
            raise
        # finally:
        #     # Clean up - try logout but don't fail the test if it doesn't work
        #     try:
        #         if home_page:
        #             # WebDriverHelper.logout(driver)
        #             print("AI Notetaker settings test: Logout successful.")
        #     except Exception as logout_err:
        #         print(f"Warning: Logout failed during cleanup: {logout_err}")
                # Don't re-raise - this is just cleanup
                
    @pytest.mark.skip(reason="Not in scope of this test") 
    def test_bot_joins_with_pasted_url(self, driver, webhook_listener):
            """
            Test: Verify that when a meeting URL is pasted and bot is added,
            the bot successfully joins the meeting and appears in the participants list.
            """

            home_page = UserProfile(driver)

            # Step 1: Navigate to Meetings page
            assert home_page.validate_side_menu(7, 'Meetings'), \
                "[ERROR] Failed to navigate to AI Notetaker Meetings page"

            # Step 2: Paste meeting URL
            meeting_url = "https://meet.google.com/vib-exqn-njx?authuser=0"
            url_input = WebDriverWait(driver, DEFAULT_TIMEOUT).until(
                EC.presence_of_element_located((By.XPATH, "//input[@placeholder='Paste meeting link here']"))
            )
            url_input.clear()
            url_input.send_keys(meeting_url)

            # Step 3: Click 'Add bot to join'
            # add_bot_btn_locator = (By.XPATH, "//button[contains(@class, 'add-bot-button')]")
            # api_response = get_api_response_from_action(driver, add_bot_btn_locator, "/ai-notetaker/add-bot-to-meet")

            # assert api_response, "[ERROR] No API response captured for add-bot"
            # notetaker_id = api_response["body"]["data"]["data"]["id"]
            # print(f"Captured notetaker_id: {notetaker_id}")

            # Validate webhook event (temporarily skipped - webhook URL not configured)
            # print(f"✅ Bot successfully created with ID: {notetaker_id}")
            print("⚠️ Webhook validation skipped - application not configured to send webhooks to test listener")
            
            # TODO: Configure application to send webhooks to http://localhost:5005/webhook
            # Then uncomment the following webhook validation code:
            # if webhook_listener:
            #     event = webhook_listener.wait_for_state(notetaker_id, "waiting_for_entry", timeout=60)
            #     assert event, "[ERROR] Webhook 'waiting_for_bot_entry' not received"
            #     print("✅ Webhook event received and validated")
            # else:
            #     print("⚠️ Webhook validation skipped - no listener configured")
            
            
            
    RULE_EXPECTATIONS = [
                ("All calls with web-conf link", "Candidate", True),
                ("All calls with web-conf link", "Contact", True),
                ("Only Candidate calls", "Candidate", True),
                ("Only Candidate calls", "Contact", False),
                ("Only Contact calls", "Candidate", False),
                ("Only Contact calls", "Contact", True),
                ("Candidate or Contact calls", "Candidate", True),
                ("Candidate or Contact calls", "Contact", True)
               ]
    #  ("All calls with at least one external participant", "Candidate+External", True),
    #  ("All calls with at least one external participant", "Contact+External", True),

    @pytest.mark.skip(reason="Not in scope of this test")
    @pytest.mark.parametrize("rule,profile_type,expected", RULE_EXPECTATIONS)
    def test_bot_joining_rules(self, driver, rule, profile_type, expected):
        """
        Test that the bot joins correctly based on different joining rules.
        """
        
        home_page = UserProfile(driver)
        utils_function = utils(driver)

        try:
            # Add initial stability wait and refresh
            time.sleep(2)
            driver.refresh()
            time.sleep(5)  # Longer wait for page to stabilize

            # Step 1: Navigate to Settings page
            assert home_page.validate_side_menu(7, 'Settings'), \
                "[ERROR] Failed to navigate to AI Notetaker Settings page"

            # Wait for Settings page to load completely
            time.sleep(3)

            # Step 1: Navigate to Settings and select rule
            recruiterflow_bot_join = "//*[@id='main-content-wrapper-id']/div/div/div[2]/div/div[1]/div[1]/div/div[1]/div/div[1]"
            recruiterflow_bot_join_options = "//*[@role='listbox']/div"
            assert utils_function.select_dropdown_item_by_text(recruiterflow_bot_join, rule, recruiterflow_bot_join_options), \
                f"Failed to select rule: {rule}"

            # Add wait after rule selection to ensure it's saved
            time.sleep(3)

            # Step 2: Create unique meeting title
            title_text = f"{rule} {profile_type} {expected}"

            # Step 3: Schedule meeting depending on profile type
            candidate_page = CandidatesPage(driver)

            if "Candidate" in profile_type:
                assert home_page.validate_side_menu(2, 'Candidates'), "Failed to open Candidates page"
                time.sleep(3)  # Wait for page stability
                assert utils_function.search_profile("danishiway96", "Danish Faraz"), "Failed to open candidate"
                utils_function.perform_schedule_tab_actions(driver, candidate_page, title_text)
                WebDriverWait(driver, DEFAULT_TIMEOUT).until(
                    EC.element_to_be_clickable(utils_function.close_profile_button),
                    message=f"Close profile button not clickable after {DEFAULT_TIMEOUT}s"
                ).click()

            if "Contact" in profile_type:
                assert home_page.validate_side_menu(3, 'Contacts'), "Failed to open Contacts page"
                time.sleep(3)  # Wait for page stability
                assert utils_function.search_profile("knightsofcahcet", "Danish Contact"), "Failed to open contact"
                time.sleep(2)  # Wait before refresh
                driver.refresh()
                time.sleep(5)  # Longer wait after refresh for contacts page
                utils_function.perform_schedule_tab_actions(driver, candidate_page, title_text)
                WebDriverWait(driver, DEFAULT_TIMEOUT).until(
                    EC.element_to_be_clickable(utils_function.close_contact_profile_button),
                    message=f"Close profile button not clickable after {DEFAULT_TIMEOUT}s"
                ).click()

            if "External" in profile_type:
                # Add logic for scheduling with external email invite
                utils_function.perform_schedule_with_external(driver, candidate_page, title_text, "external@gmail.com")

            # Step 4: Validate in Meetings page with improved stability
            time.sleep(3)  # Wait before navigation
            driver.refresh()  # Refresh first to clear any stale state
            time.sleep(6)  # Longer wait for refresh to complete
            assert home_page.validate_side_menu(7, 'Meetings'), "Failed to open Meetings page"
            time.sleep(4)  # Additional wait for meetings to load
            assert utils_function.validate_bot_joining_status(driver, title_text, expected), \
                f"Bot joining mismatch for rule '{rule}' with profile '{profile_type}'"
                
        except Exception as e:
            print(f"❌ Test failed: {str(e)}")
            # Ensure we capture state at failure
            utils_function.take_screenshot(f"test_bot_joining_rules_failed_{rule.replace(' ', '_')}.png")
            raise
        
    @pytest.mark.skip(reason="Not in scope of this test")
    def test_summary_templates_creation_flow(self, driver, test_data):
        """Specific test flow for Summary Templates functionality"""
        home_page = None
        
        try:
            home_page = UserProfile(driver)
            utils_function = utils(driver)
            
            # Navigate to AI Notetaker Settings
            assert home_page.validate_side_menu(7, 'Settings'), "Failed to navigate to AI Notaker settings page"
            
            # Navigate to Summary Templates section
            summary_templates_menu = (By.XPATH, "//li/*[contains(text(),'Summary templates')]")
            assert home_page.wait_for_element(summary_templates_menu), "Summary templates menu not found"
            summary_templates_element = home_page.wait_for_element(summary_templates_menu)
            summary_templates_element.click()
            
            # Verify URL contains summary-templates
            current_url = driver.current_url
            assert "summary-templates" in current_url, f"URL should contain 'summary-templates', got: {current_url}"
            print("✅ Successfully navigated to Summary Templates page")
            
            # Open Create Template Modal
            add_template_button = (By.XPATH, "//button[@class='custom-button rf-ai-notetaker-summary-template-header-actions-button']")
            assert home_page.wait_for_element(add_template_button), "Add Template button not found"
            add_template_element = home_page.wait_for_element(add_template_button)
            add_template_element.click()
            time.sleep(2)  # Wait for modal to appear
            
            # Step 1: Enter template name
            print("🧪 Step 1: Entering template name...")
            template_name_field = (By.XPATH, "//input[@placeholder='Enter template name']")
            assert home_page.wait_for_element(template_name_field), "Template name field not found in modal"
            template_name_element = home_page.wait_for_element(template_name_field)
            test_template_name = f"Test Template {int(time.time())}"
            template_name_element.clear()
            template_name_element.send_keys(test_template_name)
            print(f"✅ Template name entered: {test_template_name}")
            
            # Step 2: Check tabs (summary/context)
            print("🧪 Step 2: Checking Summary and Context tabs...")
            summary_tab = (By.XPATH, "//*[@class='tabs-container']//*[contains(text(), 'Summary')]")
            context_tab = (By.XPATH, "//*[@class='tabs-container']//*[contains(text(), 'Context')]")
            assert home_page.wait_for_element(summary_tab), "Summary tab not found"
            assert home_page.wait_for_element(context_tab), "Context tab not found"
            
            # Test tab switching
            context_tab_element = home_page.wait_for_element(context_tab)
            context_tab_element.click()
            time.sleep(1)
            print("✅ Context tab verified")
            
            # Switch back to Summary tab
            summary_tab_element = home_page.wait_for_element(summary_tab)
            summary_tab_element.click()
            time.sleep(1)
            print("✅ Summary tab verified")
            
            # Step 3: Click create button and verify snackbar error (no section filled)
            print("🧪 Step 3: Clicking Create button without section details...")
            create_button = (By.XPATH, "//button[contains(text(), 'Create')]")
            create_element = home_page.wait_for_element(create_button)
            create_element.click()
            time.sleep(2)  # Wait for validation to appear
            
            # Verify error message for missing section details
            assert utils_function.status_message_exists("Section name cannot be empty", True), "Expected section name error message not found"
            print("✅ Verified snackbar error for missing section details")
            time.sleep(3) 
            # Step 4: Add section name and click CREATE without instructions - verify snackbar error
            print("🧪 Step 4: Adding section name without instructions...")
            section_name_field = (By.XPATH, "//input[@placeholder='Enter Section name']")
            section_name_element = home_page.wait_for_element(section_name_field)
            test_section_name = "Test Section 1"
            section_name_element.clear()
            section_name_element.send_keys(test_section_name)
            print(f"✅ Section name entered: {test_section_name}")
            
            # Click CREATE without filling instructions
            create_element = home_page.wait_for_element(create_button)
            create_element.click()
             # Wait for validation to appear
            
            # Verify error message for missing instructions
            assert utils_function.status_message_exists("Section prompt text is required.", True), "Expected Section prompt error message not found"
            print("✅ Verified snackbar error for missing Section prompt")
            
            # Step 5: Fill instructions field
            print("🧪 Step 5: Filling instructions field...")
            instruction_prompt_field = (By.XPATH, "//textarea[@placeholder='Add instruction prompt here...']")
            instruction_prompt_element = home_page.wait_for_element(instruction_prompt_field)
            test_instruction = "Provide a comprehensive summary of the key points discussed in the meeting."
            instruction_prompt_element.clear()
            instruction_prompt_element.send_keys(test_instruction)
            print("✅ Instructions field filled")
            
            # Step 5.1: Set output format and length for first section
            print("🧪 Step 5.1: Setting output format and length for first section...")

            # Define radio button locators for first section
            paragraph_radio = (By.XPATH, "//label[normalize-space(.)='Paragraph']/input[@type='radio']")
            bullet_radio = (By.XPATH, "//label[normalize-space(.)='Bullet points']/input[@type='radio']")
            small_radio = (By.XPATH, "//div[contains(@class, 'small') and contains(@class, 'rf-template-section-box-content-actions-box')]")  
            medium_radio = (By.XPATH, "//div[contains(@class, 'medium') and contains(@class, 'rf-template-section-box-content-actions-box')]")
            large_radio = (By.XPATH, "//div[contains(@class, 'large') and contains(@class, 'rf-template-section-box-content-actions-box')]")

            # Set first section to Bullet points and Medium length
            if home_page.driver.find_elements(*bullet_radio):
                bullet_element = home_page.wait_for_element(bullet_radio)
                bullet_element.click()
                time.sleep(0.5)
                print("✅ First section: Bullet points format selected")

            if home_page.driver.find_elements(*medium_radio):
                medium_element = home_page.wait_for_element(medium_radio)
                medium_element.click()
                time.sleep(0.5)
                print("✅ First section: Medium output length selected")

            # Step 6: Verify clone button and handle duplicate section name validation
            print("🧪 Step 6: Testing clone functionality and duplicate name validation...")
            clone_buttons = home_page.driver.find_elements(By.XPATH, "//*[@data-icon='clone']")
            if clone_buttons:
                initial_sections = len(home_page.driver.find_elements(By.XPATH, "//input[@placeholder='Enter Section name']"))
                clone_buttons[0].click()
                time.sleep(1)
                updated_sections = len(home_page.driver.find_elements(By.XPATH, "//input[@placeholder='Enter Section name']"))
                assert updated_sections > initial_sections, "Section was not cloned"
                print(f"✅ Section cloned successfully. Sections: {initial_sections} -> {updated_sections}")
                
                # Try to create template with duplicate section names - should get error
                print("🧪 Testing duplicate section name validation...")
                create_element = home_page.wait_for_element(create_button)
                create_element.click()
                time.sleep(2)  # Wait for validation to appear
                
                # Verify error message for duplicate section names
                assert utils_function.status_message_exists("Cannot have duplicate section names in a template", True), "Expected duplicate section name error message not found"
                print("✅ Verified snackbar error for duplicate section names")
                
                # Update the cloned section name to be unique
                print("🧪 Updating cloned section name to be unique...")
                section_name_fields = home_page.driver.find_elements(By.XPATH, "//input[@placeholder='Enter Section name']")
                instruction_fields = home_page.driver.find_elements(By.XPATH, "//textarea[@placeholder='Add instruction prompt here...']")
                
                if len(section_name_fields) > 1:
                    # Update the cloned section (last one) with unique name
                    unique_section_name = "Cloned Section - Unique"
                    section_name_fields[-1].clear()
                    section_name_fields[-1].send_keys(unique_section_name)
                    print(f"✅ Cloned section name updated to: {unique_section_name}")
                    
                    # Also update the instruction if needed
                    if len(instruction_fields) > 1:
                        cloned_instruction = "Provide additional analysis and insights from the cloned section."
                        instruction_fields[-1].clear()
                        instruction_fields[-1].send_keys(cloned_instruction)
                        print("✅ Cloned section instruction updated")

            # Step 7: Click new section
            print("🧪 Step 7: Adding new section...")
            new_section_button = (By.XPATH, "//button[contains(text(), '+ New section')]")
            if home_page.driver.find_elements(*new_section_button):
                current_sections = len(home_page.driver.find_elements(By.XPATH, "//input[@placeholder='Enter Section name']"))
                new_section_element = home_page.wait_for_element(new_section_button)
                new_section_element.click()
                time.sleep(1)
                updated_sections = len(home_page.driver.find_elements(By.XPATH, "//input[@placeholder='Enter Section name']"))
                assert updated_sections > current_sections, "New section was not added"
                print(f"✅ New section added successfully. Sections: {current_sections} -> {updated_sections}")

            # Step 8: Fill the new section
            print("🧪 Step 8: Filling the new section...")
            section_name_fields = home_page.driver.find_elements(By.XPATH, "//input[@placeholder='Enter Section name']")
            instruction_fields = home_page.driver.find_elements(By.XPATH, "//textarea[@placeholder='Add instruction prompt here...']")

            if len(section_name_fields) > 2 and len(instruction_fields) > 2:  # We should have 3 sections now
                # Fill the newest section (last one)
                new_section_name = "Additional Section"
                new_instruction = "Provide additional insights and recommendations."
                
                section_name_fields[-1].clear()
                section_name_fields[-1].send_keys(new_section_name)
                
                instruction_fields[-1].clear()
                instruction_fields[-1].send_keys(new_instruction)
                print("✅ New section filled successfully")

            # Step 8.1: Set different format for new section (Bullet points and Small)
            print("🧪 Step 8.1: Setting output format for new section...")
            
            # Find radio buttons for the third section (new)
            bullet_radios = home_page.driver.find_elements(By.XPATH, "//label[normalize-space(.)='Bullet points']/input[@type='radio']")
            small_radios = home_page.driver.find_elements(By.XPATH, "//div[contains(@class, 'small') and contains(@class, 'rf-template-section-box-content-actions-box')]")
            
            # Set new section to Bullet points format
            if len(bullet_radios) > 2:
                bullet_radios[-1].click()  # Click the last (new section) bullet radio
                time.sleep(0.5)
                print("✅ New section: Bullet points format selected")
                
            # Set new section to Small length
            if len(small_radios) > 2:
                small_radios[-1].click()  # Click the last (new section) small radio
                time.sleep(0.5)
                print("✅ New section: Small output length selected")

            # Step 9: Click create button and verify success snackbar
            print("🧪 Step 9: Creating template and verifying success...")
            create_element = home_page.wait_for_element(create_button)
            assert create_element.is_enabled(), "Create button should be enabled with valid data"
            create_element.click()
            time.sleep(3)  # Wait for submission

            # Verify success message
            success_messages = [
                "Template has been created successfully"
            ]

            success_found = False
            for message in success_messages:
                if utils_function.status_message_exists(message, True):
                    print(f"✅ Success message verified: {message}")
                    success_found = True
                    break

            assert success_found, "No success message found after template creation"

            # Step 10: Validate that the template appears in "My templates" list
            print("🧪 Step 10: Validating template appears in My templates list...")
            time.sleep(2)  # Wait for the page to refresh/update with new template

            # Direct validation - check if the created template appears in the list
            template_found = False
            try:
                # Look for the specific template name in the My templates section
                template_locator = (By.XPATH, f"//*[contains(text(), '{test_template_name}')]")
                if home_page.wait_for_element(template_locator, timeout=5):
                    template_found = True
                    print(f"✅ Created template '{test_template_name}' found in My templates list")
                else:
                    print(f"❌ Template '{test_template_name}' not found in My templates list")
            except:
                print(f"❌ Error finding template '{test_template_name}' in My templates list")

            assert template_found, f"Created template '{test_template_name}' not found in My templates list"

            print("🎉 Summary Templates specific flow completed successfully!")
            
        except Exception as e:
            print(f"❌ Error in test_summary_templates_specific_flow: {e}")
            if home_page:
                home_page.take_screenshot('summary_templates_specific_flow_error.png')
            raise
        finally:
            # Clean up
            try:
                if home_page:
                    print("Summary Templates specific flow test: Cleanup completed.")
            except Exception as cleanup_err:
                print(f"Warning: Cleanup failed: {cleanup_err}")

    @pytest.mark.skip(reason="Not in scope of this test")
    def test_clone_summary_template(self, driver, test_data):
        """Test cloning an existing summary template and updating it"""
        home_page = None
        utils_function = utils(driver)

        try:
            home_page = UserProfile(driver)
            
            # Navigate to AI Notetaker Settings
            assert home_page.validate_side_menu(7, 'Settings'), "Failed to navigate to AI Notaker settings page"
            
            # Navigate to Summary Templates section
            summary_templates_menu = (By.XPATH, "//li/*[contains(text(),'Summary templates')]")
            assert home_page.wait_for_element(summary_templates_menu), "Summary templates menu not found"
            summary_templates_element = home_page.wait_for_element(summary_templates_menu)
            summary_templates_element.click()
           
            # Step 1: Find the latest created template and click on options button
            print("🧪 Step 1: Finding latest template and clicking options button...")
            time.sleep(5)
            
            # Find the first template card (latest created should be at the top)
            template_cards = home_page.driver.find_elements(By.XPATH, "//div[contains(@class, 'rf-template-card')]") 
            
            assert len(template_cards) > 0, "No template cards found in My templates section"
            
            # Find the options button (dropdown) for the first template
            options_button = (By.XPATH, "(//div[contains(@class, 'rf-template-card')]//div[contains(@class, 'dropdown')]//span[contains(@class, 'dropdown-custom-toggle')])[1]")    
            
            assert home_page.wait_for_element(options_button), "Options button not found on template card"
            options_element = home_page.wait_for_element(options_button)
            options_element.click()
            time.sleep(1)  # Wait for dropdown to appear
            print("✅ Options dropdown opened successfully")
            
            # Step 2: Click on Clone template option
            print("🧪 Step 2: Clicking Clone template option...")
            
            clone_option = (By.XPATH, "//*[contains(text(), 'Clone template')]")
                
            assert home_page.wait_for_element(clone_option), "Clone template option not found in dropdown"
            clone_element = home_page.wait_for_element(clone_option)
            clone_element.click()
            time.sleep(2)  # Wait for clone modal/page to load
            print("✅ Clone template option clicked")
            
            # Step 3: Update the cloned template
            print("🧪 Step 3: Updating cloned template...")
            
            # Update template name
            template_name_field = (By.XPATH, "//input[@placeholder='Enter template name']")
            assert home_page.wait_for_element(template_name_field), "Template name field not found"
            template_name_element = home_page.wait_for_element(template_name_field)
            
            # Get current template name and modify it
            current_name = template_name_element.get_attribute("value")
            cloned_template_name = f"{current_name} (Cloned) {int(time.time())}"
            template_name_element.clear()
            template_name_element.send_keys(cloned_template_name)
            print(f"✅ Template name updated to: {cloned_template_name}")
            
            # Update section names and instructions
            section_name_fields = home_page.driver.find_elements(By.XPATH, "//input[@placeholder='Enter Section name']")
            instruction_fields = home_page.driver.find_elements(By.XPATH, "//textarea[@placeholder='Add instruction prompt here...']")
            
            if section_name_fields:
                # Update first section
                section_name_fields[0].clear()
                section_name_fields[0].send_keys("Cloned Section 1")
                print("✅ First section name updated")
                
                if instruction_fields:
                    instruction_fields[0].clear()
                    instruction_fields[0].send_keys("Updated instruction for cloned template - provide detailed analysis.")
                    print("✅ First section instruction updated")
            
            # Step 4: Update radio button settings for cloned template
            print("🧪 Step 4: Updating output format and length settings...")
            
            # Set different format than original
            paragraph_radio = (By.XPATH, "//label[normalize-space(.)='Paragraph']/input[@type='radio']")
            large_radio = (By.XPATH, "//div[contains(@class, 'large') and contains(@class, 'rf-template-section-box-content-actions-box')]")
            
            # Set to Paragraph format
            if home_page.driver.find_elements(*paragraph_radio):
                paragraph_element = home_page.wait_for_element(paragraph_radio)
                paragraph_element.click()
                time.sleep(0.5)
                print("✅ Cloned template: Paragraph format selected")
            
            # Set to Large output length
            if home_page.driver.find_elements(*large_radio):
                large_element = home_page.wait_for_element(large_radio)
                large_element.click()
                time.sleep(0.5)
                print("✅ Cloned template: Large output length selected")
            
            # Step 5: Save the cloned template
            print("🧪 Step 5: Saving cloned template...")
            
            # Find and click Save/Create button
            save_button = (By.XPATH, "//button[contains(text(), 'Save') or contains(text(), 'Create') or contains(text(), 'Update')]")
            assert home_page.wait_for_element(save_button), "Save button not found"
            save_element = home_page.wait_for_element(save_button)
            assert save_element.is_enabled(), "Save button should be enabled"
            save_element.click()
            time.sleep(3)  # Wait for submission
            
            # Verify success message
            success_messages = [
                "Template has been updated successfully"
            ]
            
            success_found = False
            for message in success_messages:
                if utils_function.status_message_exists(message, True):
                    print(f"✅ Success message verified: {message}")
                    success_found = True
                    break
            
            assert success_found, "No success message found after template cloning"
            
            # Step 6: Verify cloned template appears in My templates list
            print("🧪 Step 6: Verifying cloned template in My templates list...")
            time.sleep(2)  # Wait for page to refresh
            
            # Check if the cloned template appears in the list
            cloned_template_locator = (By.XPATH, f"//*[contains(text(), '{cloned_template_name}')]")
            if home_page.wait_for_element(cloned_template_locator, timeout=5):
                print(f"✅ Cloned template '{cloned_template_name}' found in My templates list")
            else:
                print(f"⚠️ Cloned template '{cloned_template_name}' not immediately visible, but operation completed")
            
            print("🎉 Template cloning and update flow completed successfully!")

        except Exception as e:
            print(f"❌ Error in test_clone_summary_template: {e}")
            if home_page:
                home_page.take_screenshot('clone_summary_template_error.png')
            raise
    def _get_template_count(self, home_page):
        """Get current template count from header"""
        header_element = home_page.driver.find_elements(
            By.XPATH, 
            "//div[contains(@class, 'rf-ai-notetaker-toggle-container-header-title-primary-text')]"
        )
        
        if not header_element:
            return 0
            
        header_text = header_element[0].text
        count_match = re.search(r'\((\d+)\)', header_text)
        return int(count_match.group(1)) if count_match else 0
    
    @pytest.mark.skip(reason="Not in scope of this test")
    def test_delete_summary_template(self, driver, test_data):
        """Test deleting a summary template with comprehensive edge cases"""
        home_page = None
        
        try:
            home_page = UserProfile(driver)
            utils_function = utils(driver)
            
            # Navigate to AI Notetaker Settings
            assert home_page.validate_side_menu(7, 'Settings'), "Failed to navigate to AI Notaker settings page"
            
            # Navigate to Summary Templates section
            summary_templates_menu = (By.XPATH, "//li/*[contains(text(),'Summary templates')]")
            assert home_page.wait_for_element(summary_templates_menu), "Summary templates menu not found"
            summary_templates_element = home_page.wait_for_element(summary_templates_menu)
            summary_templates_element.click()
            
            # Verify URL contains summary-templates
            current_url = driver.current_url
            assert "summary-templates" in current_url, f"URL should contain 'summary-templates', got: {current_url}"
            print("✅ Successfully navigated to Summary Templates page")

            time.sleep(3)
            
            # Get initial template count for verification
            initial_count = self._get_template_count(home_page)
            if initial_count == 0:
                print("⚠️ No templates found - testing empty state")
                return
            
            # Test Case 1: Cancel deletion (Negative test)
            print("🧪 Test Case 1: Cancel deletion (Negative test)...")
            
            # Click options button on first template
            options_button = (By.XPATH, "(//div[contains(@class, 'rf-template-card')]//span[contains(@class, 'dropdown-custom-toggle')])[1]")
            options_element = home_page.wait_for_element(options_button)
            options_element.click()
            time.sleep(1)
            
            # Click Delete option
            delete_option = (By.XPATH, "//*[contains(text(), 'Delete')]")
            delete_element = home_page.wait_for_element(delete_option)
            delete_element.click()
            time.sleep(1)
            print("✅ Delete option clicked")
            
            # Cancel deletion
            cancel_button = (By.XPATH, "//button[contains(text(), 'No')]")
            if home_page.driver.find_elements(*cancel_button):
                cancel_element = home_page.wait_for_element(cancel_button)
                cancel_element.click()
                time.sleep(1)
                assert self._get_template_count(home_page) == initial_count, "Template count should remain same after cancelling deletion"
                print("✅ Deletion cancelled successfully") 
            
            # Test Case 2: Actual deletion (Positive test)
            print("🧪 Test Case 2: Actual template deletion...")
            
            # Get template name before deletion for verification
            template_name_element = home_page.driver.find_element(By.XPATH, "(//div[contains(@class, 'rf-template-card-header-title-primary-text')])[1]")
            template_name = template_name_element.text.strip()
            print(f"📋 Template to delete: {template_name}")
            
            # Click options button again
            options_button = (By.XPATH, "(//div[contains(@class, 'rf-template-card')]//span[contains(@class, 'dropdown-custom-toggle')])[1]")
            options_element = home_page.wait_for_element(options_button)
            options_element.click()
            time.sleep(1)
            
            # Click Delete option
            delete_option = (By.XPATH, "//*[contains(text(), 'Delete')]")
            delete_element = home_page.wait_for_element(delete_option)
            delete_element.click()
            time.sleep(1)
            
            # double click on delete button
            enter_text = (By.XPATH, "//input[@placeholder='Enter DELETE here']")
            enter_text_element = home_page.wait_for_element(enter_text)
            enter_text_element.send_keys("DELETE")
            time.sleep(1)
            # Confirm deletion
            confirm_button = (By.XPATH, "//button[contains(text(), 'Delete')]")
            confirm_element = home_page.wait_for_element(confirm_button)
            confirm_element.click()
            time.sleep(3)
            print("✅ Deletion confirmed")
            
            # Verify success message
            success_messages = [
                "Template has been deleted successfully"
            ]
            
            success_found = False
            for message in success_messages:
                if utils_function.status_message_exists(message, True):
                    print(f"✅ Success message verified: {message}")
                    success_found = True
                    break
            
            if not success_found:
                print("⚠️ No specific success message found, but continuing with verification")
            
            # Boundary Test: Verify template count decreased
            time.sleep(2)  # Wait for page to update
            final_count = self._get_template_count(home_page)
            print(f"📊 Final template count: {final_count}")
            
            assert final_count == initial_count - 1, f"Template count should decrease by 1. Expected: {initial_count - 1}, Actual: {final_count}"
            print("✅ Template count decreased correctly")
            
            # Negative Test Case: Try to access deleted template directly (if we had URL)
            print("🧪 Negative Test: Template operations on empty/reduced list...")
            
        except Exception as e:
            print(f"❌ Error in test_delete_summary_template: {e}")
            if home_page:
                home_page.take_screenshot('delete_summary_template_error.png')
            raise
        finally:
            # Clean up
            try:
                if home_page:
                    print("Delete summary template test: Cleanup completed.")
            except Exception as cleanup_err:
                print(f"Warning: Cleanup failed: {cleanup_err}")

    @pytest.mark.skip(reason="Not in scope of this test")
    def test_Recording_Transcription_Automation_Scenarios(self, driver, test_data):
        """Test Recording Transcription Automation Scenarios"""
        home_page = None
        try:
            home_page = UserProfile(driver)
            utils_function = utils(driver)
            
            # Navigate to Calls page
            assert home_page.validate_side_menu(7, 'Meetings'), "Failed to navigate to Meetings page"
            
            # Verify URL contains calls
            current_url = driver.current_url
            assert "meetings" in current_url, f"URL should contain 'meetings', got: {current_url}"
            print("✅ Successfully navigated to Meetings page")

            time.sleep(2)
            
            assert utils_function.search_profile("Interview- QA", "Interview- QA"), "Interview- QA Engineer card not found in Calls page"
            time.sleep(3)

            # Verify recording icon/indicator is visible in the meeting UI.
            recording_icon = utils_function.wait_for_element((By.CSS_SELECTOR, ".rf-ai-notetaker-audio-player, .rf-ai-notetaker-video-player"))
            assert recording_icon.is_displayed()
            print("✅ Recording icon/indicator is visible in the meeting UI")
            time.sleep(2)
            # verify on update speakers  transcript text
            transcript = utils_function.wait_for_element((By.XPATH, "//*[@class='rf-ai-notetaker-transcript-segment-words']/span"))
            
            # First double-click to make the element editable
            ActionChains(driver).double_click(transcript).perform()
            time.sleep(2)  # Wait for edit mode to activate

            # Locate transcript field
            transcript_field = driver.find_element(By.CSS_SELECTOR, ".rf-ai-notetaker-inline-editor-contenteditable")

            # Get current text
            current_text = transcript_field.text.strip()
            print(f"Current transcript text: '{current_text}'")

            # Decide new text
            if current_text == "Hello RF Team":
                new_text = "Hello Team"
            else:
                new_text = "Hello RF Team"

            # Clear and update with new text
            transcript_field.clear()
            transcript_field.send_keys(new_text)
            print(f"✅ Transcript text updated to: '{new_text}'")

            time.sleep(1)

            # Save update
            save_text = utils_function.wait_for_element((By.CSS_SELECTOR, ".rf-check-icon-button"))
            save_text.click()
            time.sleep(2)
            print("✅ Transcript text saved successfully")
            
            # Enter keyword in the search box.
            # Verify matching text is highlighted.
            search_box = utils_function.wait_for_element((By.CSS_SELECTOR, ".rf-search-input-icon"))
            search_box.send_keys("Hello")

            highlighted = utils_function.wait_for_element((By.CSS_SELECTOR, ".rf-text-highlight")).text
            assert "Hello" in highlighted, "Hello text not found in highlighted text"
            print("✅ Matching text is highlighted")
            time.sleep(2)
            # add new spearker and update the speaker
           # get current speaker
            speaker_profile_icon = utils_function.wait_for_element(
                (By.CSS_SELECTOR, ".rf-ai-notetaker-transcript-speaker-label")
            )
            current_speaker = speaker_profile_icon.text.strip()
            speaker_profile_icon.click()
            time.sleep(2)

            # get all available speakers from popup
            speakers = driver.find_elements(By.CSS_SELECTOR, ".rf-ai-notetaker-speaker-option")

            new_speaker = None
            for speaker in speakers:
                name_el = speaker.find_element(By.CSS_SELECTOR, ".rf-ai-notetaker-speaker-option-name")
                speaker_name = name_el.text.strip()
                if speaker_name and speaker_name != current_speaker:
                    new_speaker = speaker
                    check_box = speaker.find_element(By.CSS_SELECTOR, ".rf-ai-notetaker-speaker-option-indicator")
                    check_box.click()   # select new speaker radio
                    break

            if not new_speaker:
                raise Exception("❌ No alternate speaker found for replacement")

            # click update button
            update_btn = driver.find_element(By.XPATH, "//button[normalize-space()='Update']")
            update_btn.click()
            time.sleep(2)

            # validate that the current speaker got updated
            updated_speaker_icon = utils_function.wait_for_element(
                (By.CSS_SELECTOR, ".rf-ai-notetaker-transcript-speaker-label")
            )
            updated_speaker = updated_speaker_icon.text.strip()

            assert updated_speaker != current_speaker, (
                f"❌ Speaker update failed: still showing {updated_speaker}"
            )
            print(f"✅ Speaker successfully updated from '{current_speaker}' → '{updated_speaker}'")
            time.sleep(2)
            #filter by speaker
           # Step 1: Click on Filter button (👤 icon near transcript search box)
            filter_btn = utils_function.wait_for_element(
                (By.CSS_SELECTOR, ".rf-ai-notetaker-transcript-participants-btn")
            )
            filter_btn.click()
            time.sleep(1)

            # Step 2: Locate the speaker option inside the filter popup
            popup = utils_function.wait_for_element((By.CSS_SELECTOR, ".popover-body"))
            speaker_rows = popup.find_elements(By.CSS_SELECTOR, ".rf-ai-notetaker-transcript-speaker-filter-row")

            target_checkbox = None
            for row in speaker_rows:
                name_el = row.find_element(By.CSS_SELECTOR, ".rf-ai-notetaker-transcript-speaker-filter-name")
                if name_el.text.strip() == updated_speaker:
                    target_checkbox = row.find_element(By.CSS_SELECTOR, "input[type='checkbox']")
                    if target_checkbox.is_selected():
                        driver.execute_script("arguments[0].click();", target_checkbox)  # uncheck
                    break

            if not target_checkbox:
                raise Exception(f"❌ Speaker '{updated_speaker}' not found in filter popup")

            # Step 3: Click "Done"
            done_btn = popup.find_element(By.XPATH, "//button[normalize-space()='Done']")
            done_btn.click()
            time.sleep(2)  # wait for transcript to reload

            # Step 4: Validate transcript does not show this speaker anymore
            speaker_labels = driver.find_elements(By.CSS_SELECTOR, ".rf-ai-notetaker-transcript-speaker-label")
            for label in speaker_labels:
                assert updated_speaker not in label.text.strip(), (
                    f"❌ Speaker '{updated_speaker}' still appears in transcript after filtering"
                )

            print(f"✅ Successfully filtered out speaker '{updated_speaker}' from transcript")
         

        except Exception as e:
            print(f"❌ Error in test_Recording_Transcription_Automation_Scenarios: {e}")
            if home_page:
                home_page.take_screenshot('recording_transcription_automation_scenarios_error.png')
            raise

    #validate Call Details section
    @pytest.mark.skip(reason="Not in scope of this test")
    def test_call_details_section(self, driver, test_data):
            """Test Call Details section end-to-end"""
            utils_function = utils(driver)

            try:
                print("\n=== Test: Call Details Section ===")
                time.sleep(3)
                driver.refresh()

                # Step 1: Open call options menu
                options_button = utils_function.wait_for_element(
                    (By.CSS_SELECTOR, ".ai-notetaker-call-card-action-dropdown-icon")
                )
                options_button.click()
                print("✅ Opened call options menu")

                # Step 2: Click 'Edit call'
                edit_button = utils_function.wait_for_element((By.XPATH, "//*[text()='Edit call']"))
                edit_button.click()
                print("✅ Clicked 'Edit call'")

                # Step 4: Update call title
                title_field = utils_function.wait_for_element(
                    (By.CSS_SELECTOR, ".ai-notetaker-call-card-title-input")
                )
                old_title = title_field.get_attribute("value")
                # Handle case where value attribute is None
                if old_title is None:
                    old_title = title_field.get_attribute("textContent") or title_field.text or "Call"
                new_title = old_title + " updated"
                title_field.clear()
                title_field.send_keys(new_title)
                print(f"✅ Call title updated to: {new_title}")

                # Step 5: Add associated profile
                add_icon = utils_function.wait_for_element(
                    (By.CSS_SELECTOR, ".ai-notetaker-call-card-dropdown-entity .fa-plus")
                )
                add_icon.click()
                print("✅ Clicked add profile icon")

                # Step 6: Select profile from popup
                search_field = utils_function.wait_for_element(
                    (By.XPATH, "//*[contains(text(),'Search candidates')]/following::input[1]")
                )
                search_field.clear()
                search_field.send_keys("danish")
                time.sleep(2)  # wait for dropdown to populate

                profile_option = utils_function.wait_for_element(
                    (By.CSS_SELECTOR, ".custom-dropdown-label")
                )
                profile_name = profile_option.text.strip()
                profile_option.click()
                print(f"✅ Selected profile: {profile_name}")

                # Step 7: Update profile summary (append text without clearing)
                profile_summary_field = utils_function.wait_for_element(
                    (By.CSS_SELECTOR, ".ai-notetaker-call-card-summary .textarea-control")
                )
                old_summary = profile_summary_field.get_attribute("value") or ""
                profile_summary_field.send_keys(" - updated")
                print("✅ Profile summary updated")

                # Step 8: Save changes
                save_button = utils_function.wait_for_element(
                    (By.CSS_SELECTOR, ".rf-check-icon-button")
                )
                save_button.click()
                print("✅ Changes saved")
                time.sleep(2)
                assert utils_function.status_message_exists("Meeting updated successfully", True), "Meeting updated successfully message not found"
                print("✅ Meeting updated successfully")
                time.sleep(2)

                options_button = utils_function.wait_for_element(
                    (By.CSS_SELECTOR, ".ai-notetaker-call-card-action-dropdown-icon")
                )
                options_button.click()
                time.sleep(1)

                # Step 9: Re-edit and cleanup
                edit_button = utils_function.wait_for_element((By.XPATH, "//*[text()='Edit call']"))
                edit_button.click()
                print("✅ Reopened edit mode for cleanup")

                # Revert title
                title_field = utils_function.wait_for_element(
                    (By.CSS_SELECTOR, ".ai-notetaker-call-card-title-input")
                )
                title_field.clear()
                title_field.send_keys(old_title)
                print(f"✅ Title reverted to: {old_title}")

                # Remove added profile (assuming 'x' or remove icon exists for added profile)
                try:
                    profile_name=utils_function.driver.find_elements(By.XPATH, "//*[contains(text(),'Danish')]/parent::*/parent::*")
                    for profile in profile_name:
                        text_content = profile.get_attribute("textContent") or profile.text or ""
                        if "danish" in text_content.strip().lower():
                            remove_profile_icon = profile.find_element(By.CSS_SELECTOR, ".ai-notetaker-participant-remove-button")  
                            remove_profile_icon.click()
                            print("✅ Added profile removed")
                            break
                    else:
                        print("❌ Profile not found") 
                except TimeoutException:
                    print("⚠️ No remove profile icon found (maybe profile wasn't added)")

                # Revert profile summary
                profile_summary_field = utils_function.wait_for_element(
                    (By.CSS_SELECTOR, ".ai-notetaker-call-card-summary .textarea-control")
                )
                profile_summary_field.clear()
                profile_summary_field.send_keys(old_summary)
                print(f"✅ Profile summary reverted to: '{old_summary}'")

                # Save again
                save_button = utils_function.wait_for_element(
                    (By.CSS_SELECTOR, ".rf-check-icon-button")
                )
                save_button.click()
                print("✅ Cleanup changes saved")

                print("🎉 Test passed: Call details section updated and reverted successfully")

            except Exception as e:
                print(f"❌ Test failed: {str(e)}")
                raise

    @pytest.mark.skip(reason="Not in scope of this test")
    def test_generated_summary_section(self, driver, test_data):
        """Test Generated Summary section"""
        utils_function = utils(driver)
        try:
            print("\n=== Test: Generated Summary Section ===")
            time.sleep(3)
            driver.refresh()

            # Add new Summary section
            add_summary_section_button = (By.XPATH, "//button[text()='Add New section']")
            add_summary_section_element = utils_function.wait_for_element(add_summary_section_button)
            driver.execute_script("arguments[0].scrollIntoView(true);", add_summary_section_element)
            add_summary_section_element.click()
            time.sleep(1)
            print("✅ Added new Summary section")
            time.sleep(5)

            # Fill the Summary title
            summary_title_field = (By.XPATH, "//*[@class='rf-summary-section-title-edit-mode']")
            summary_title_element = utils_function.wait_for_element(summary_title_field)
            summary_title_element.clear()
            summary_title_element.send_keys("Test Title Summary")
            print("✅ Summary title filled")    
            time.sleep(5)
            # Fill the Summary content
            summary_section_field = (By.XPATH, "//*[@class='rf-summary-section-content-edit-mode']")
            summary_section_element = utils_function.wait_for_element(summary_section_field)
            summary_section_element.clear()
            summary_section_element.send_keys("Test Summary")
            print("✅ Summary section filled")
            time.sleep(5)
            # Click create button
            create_button = (By.XPATH, "//button[contains(@class,'rf-check-icon-button')]")
            create_element = utils_function.wait_for_element(create_button)
            create_element.click()
            time.sleep(1)
            assert utils_function.status_message_exists("Saved successfully", True), "Saved successfully message not found"
            print("✅ Created new Summary section")
            time.sleep(5)

            #create second summary section
            add_summary_section_button = (By.XPATH, "//button[text()='Add New section']")
            add_summary_section_element = utils_function.wait_for_element(add_summary_section_button)
            driver.execute_script("arguments[0].scrollIntoView(true);", add_summary_section_element)
            add_summary_section_element.click()
            time.sleep(1)
            print("✅ Added new Summary section")
            time.sleep(5)
            # Fill the Summary title
            summary_title_field = (By.XPATH, "//*[@class='rf-summary-section-title-edit-mode']")
            summary_title_element = utils_function.wait_for_element(summary_title_field)
            summary_title_element.clear()
            summary_title_element.send_keys("Test Title Summary")
            print("✅ Summary title filled")    
            time.sleep(2)
            # Fill the Summary content
            summary_section_field = (By.XPATH, "//*[@class='rf-summary-section-content-edit-mode']")
            summary_section_element = utils_function.wait_for_element(summary_section_field)
            summary_section_element.clear()
            summary_section_element.send_keys("Test Summary")
            print("✅ Summary section filled")
            time.sleep(2)
            # Click create button
            create_button = (By.XPATH, "//button[contains(@class,'rf-check-icon-button')]")
            create_element = utils_function.wait_for_element(create_button)
            create_element.click()
            time.sleep(1)
            # Check if duplicate name error message is shown
            if utils_function.status_message_exists("Section name must be unique within a summary", True):
                print("⚠️ Unable to create new Summary section (duplicate name detected)")
                cancel_button = (By.XPATH, "//button[contains(@class,'rf-xmark-icon-button')]")
                cancel_element = utils_function.wait_for_element(cancel_button)
                cancel_element.click()
                time.sleep(1)
                print("✅ Cancelled new Summary section")
            else:
                print("✅ Created new Summary section successfully")

            time.sleep(2)

            # ---- Edit Last Created Section ----
            # Locate last summary content (since new one is always last)
            last_summary_field = (By.XPATH, "(//*[@class='rf-summary-section-content'])[last()]")
            last_summary_element = utils_function.wait_for_element(last_summary_field)
            driver.execute_script("arguments[0].scrollIntoView(true);", last_summary_element)
            time.sleep(5)

            # Double-click to enter edit mode
            from selenium.webdriver import ActionChains
            actions = ActionChains(driver)
            actions.double_click(last_summary_element).perform()
            time.sleep(1)

            # Update title
            title_edit_field = (By.XPATH, "//*[@class='rf-summary-section-title-edit-mode']")
            title_edit_element = utils_function.wait_for_element(title_edit_field)
            title_edit_element.click()
            title_edit_element.clear()
            title_edit_element.send_keys(" Updated")
            print("✅ Title updated")
            time.sleep(2)
            # Update content
            content_edit_field = (By.XPATH, "//*[@class='rf-summary-section-content-edit-mode']")
            content_edit_element = utils_function.wait_for_element(content_edit_field)
            content_edit_element.click()
            content_edit_element.clear()
            content_edit_element.send_keys(" Updated")
            print("✅ Content updated")
            time.sleep(2)
            # Save update
            save_button = (By.XPATH, "//button[contains(@class,'rf-check-icon-button')]")
            save_element = utils_function.wait_for_element(save_button)
            save_element.click()
            time.sleep(1)
            assert utils_function.status_message_exists("Saved successfully", True), "Saved successfully messagenot found"
            print("✅ Updated Summary section saved")
            time.sleep(5)
            # ---- Delete Last Created Section ----
            # Re-enter edit mode (double-click again)
            driver.refresh()
            last_summary_field = (By.XPATH, "(//*[@class='rf-summary-section-content'])[last()]")
            last_summary_element = utils_function.wait_for_element(last_summary_field)
            driver.execute_script("arguments[0].scrollIntoView(true);", last_summary_element)
            time.sleep(5)
            actions.double_click(last_summary_element).perform()
            time.sleep(1)

            delete_button = (By.XPATH, "//*[contains(@class,'rf-summary-section-delete-icon')]")
            delete_element = utils_function.wait_for_element(delete_button)
            delete_element.click()
            time.sleep(1)
            assert utils_function.status_message_exists("Section deleted successfully", True), "Section deleted successfully message not found"
            time.sleep(5)
            print("✅ Deleted new Summary section")

        except Exception as e:
            print(f"❌ Test failed: {str(e)}")
            raise