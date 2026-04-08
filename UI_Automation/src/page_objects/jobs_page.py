from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.common.exceptions import (
    TimeoutException, 
    ElementNotInteractableException, 
    StaleElementReferenceException, 
    NoSuchElementException,
    ElementClickInterceptedException
)
from typing import Dict, Optional, List, Tuple
import time
import logging
from .base_page import UserProfile
from .utils import SeleniumHelpers

logger = logging.getLogger(__name__)

class JobsPage(UserProfile):
    """Enhanced page object for job operations with improved robustness and dynamic handling"""
    
    # Locators organized by category
    class Locators:
        # Button locators
        ADD_DETAILS_BTN = (By.XPATH, "//button[contains(text(), '+Add Details')]")
        SAVE_BTN = (By.XPATH, "//*[contains(text(), 'Save')]")
        UPDATE_BTN = (By.XPATH, "//button[contains(text(), 'Update')]")
        CREATE_FINISH_BTN = (By.XPATH, "//button[contains(text(), 'Create and finish')]")
        YES_CONTINUE_BTN = (By.XPATH, "//button[contains(text(), 'Yes, Continue')]")
        ADD_TRANCHE_BTN = (By.XPATH, "//button[contains(text(), '+Add Tranche')]")
        
        # Input field locators
        JOB_TITLE_INPUT = (By.XPATH, "//input[@placeholder='Enter job title']")
        OPENINGS_INPUT = (By.XPATH, "//input[@placeholder='Number of openings']")
        EXPECTED_SALARY_INPUT = (By.XPATH, "//input[@placeholder='Expected Salary']")
        COMMISSION_RATE_INPUT = (By.XPATH, "//input[@placeholder='Commission Rate']")
        EXPECTED_REVENUE_INPUT = (By.XPATH, "//input[@placeholder='Revenue']")
        CONTRACT_START_DATE = (By.XPATH, "//input[@placeholder='Select Start Date']")
        CONTRACT_END_DATE = (By.XPATH, "//input[@placeholder='Select End Date']")
        PAY_RATE_INPUT = (By.XPATH, "//input[@placeholder='Pay Rate']")
        BILL_RATE_INPUT = (By.XPATH, "//input[@placeholder='Bill Rate']")
        EXPECTED_BILLING_DATE = (By.XPATH, "//input[@placeholder='Expected billing date']")
        DAYS_INPUT = (By.XPATH, "//*[contains(@placeholder, 'Days')]")
        
        # Frequency field locators
        HOURS_PER_DAY = (By.XPATH, "//*[contains(@placeholder, 'Hours per day')]")
        DAYS_PER_WEEK = (By.XPATH, "//*[contains(@placeholder, 'Days per week')]")
        DAYS_PER_MONTH = (By.XPATH, "//*[contains(@placeholder, 'Days per month')]")
        WEEKS_PER_MONTH = (By.XPATH, "//*[contains(@placeholder, 'Weeks per month')]")
        
        # Dropdown locators
        ENGAGEMENT_TYPE_DROPDOWN = (By.XPATH, "//*[@class='engagement-type-select']")
        dept_trigger = "//div[contains(@class, 'css-13cymwt-control') and .//*[contains(text(), 'Choose or create a department')]]"
        dept_option = "//*[contains(@class, 'css-1pahdxg-option')]"
        loc_trigger = "//div[contains(@class, 'css-13cymwt-control') and .//*[contains(text(), 'Start typing to search')]]"
        loc_option = "//*[contains(@class, 'css-1pahdxg-option')]"
        company_trigger = "//div[contains(@class, 'css-13cymwt-control') and .//*[contains(text(), 'Add or choose company')]]"
        company_option = "//*[contains(@class, 'css-1pahdxg-option')]"

        PAYROLL_FREQUENCY_DROPDOWN = (By.XPATH, "//*[contains(@class, 'frequency-dropdown')]")
        TRANCHE_TYPE_DROPDOWN = (By.XPATH, "//*[contains(text(), 'Select tranche type')]")
        STAGE_DROPDOWN = (By.XPATH, "//*[contains(@placeholder, 'Choose stage')]")
        
        # Other locators
        DROPDOWN_OPTION = (By.XPATH, "//*[contains(@class, 'css-1pahdxg-option')]")
        STATUS_MESSAGE_POPUP = (By.XPATH, "//div[@class='status-message-popup-container']")
        CONFIRMATION_POPUP_INPUT = (By.XPATH, "//*[@placeholder='Enter the keyword here']")
        BILLING_TAB = (By.XPATH, "//*[text()='Billing']")

    # Configuration for frequency field validation
    FREQUENCY_FIELD_CONFIG = {
        "hr": {
            "enabled": ["hours_per_day", "days_per_week", "days_per_month"],
            "disabled": ["weeks_per_month"],
            "default_values": {"hours_per_day": "8", "days_per_week": "5", "days_per_month": "22"}
        },
        "day": {
            "enabled": ["days_per_week", "days_per_month"],
            "disabled": ["hours_per_day", "weeks_per_month"],
            "default_values": {"days_per_week": "5", "days_per_month": "22"}
        },
        "week": {
            "enabled": ["weeks_per_month"],
            "disabled": ["hours_per_day", "days_per_week", "days_per_month"],
            "default_values": {"weeks_per_month": "4"}
        },
        "month": {
            "enabled": ["weeks_per_month"],
            "disabled": ["hours_per_day", "days_per_week", "days_per_month"],
            "default_values": {"weeks_per_month": "4"}
        }
    }

    # Tranche type configuration
    TRANCHE_CONFIG = {
        "When Job Is Opened": {
            "fields": ["revenue"]
        },
        "When Candidate Moves to Stage": {
            "fields": ["stage", "revenue"]
        },
        "Day(s) After Candidate Moves to Hired": {
            "fields": ["days", "revenue"]
        },
        "Day(s) After Candidate Starts": {
            "fields": ["days", "revenue"]
        }
    }

    def __init__(self, driver):
        super().__init__(driver)
        self.utils = SeleniumHelpers(driver)
        self.default_timeout = 10

    def _wait_for_loading(self, timeout: int = 10) -> None:
        """Wait for loading overlays to disappear - delegates to utils"""
        self.utils.wait_for_loading_overlay_to_disappear(timeout)

    def validate_status_message(self, expected_message: str, timeout: int = 5) -> bool:
        """Validate status message popup"""
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.text_to_be_present_in_element(self.Locators.STATUS_MESSAGE_POPUP, expected_message)
            )
            logger.info(f"Status: {expected_message}")
            return True
        except TimeoutException:
            logger.warning(f"Status message not found: {expected_message}")
            return False
        except Exception as e:
            logger.error(f"Status validation error: {str(e)}")
            return False

    def fill_job_details(self, job_details: Dict[str, str]) -> bool:
        """Fill job details form and create job"""
        try:
            logger.info("Filling job details form")
            
            # Validate required fields
            required_fields = ["job_title", "department", "location", "company", "openings"]
            missing = [f for f in required_fields if f not in job_details]
            if missing:
                logger.error(f"Missing fields: {missing}")
                return False

            # Fill form fields
            if not self.utils.validate_and_fill_field(self.Locators.JOB_TITLE_INPUT, job_details["job_title"]):
                return False
            if not self.utils.create_option_in_dropdown(self.Locators.dept_trigger, self.Locators.dept_option, job_details["department"]):
                return False
            if not self.utils.create_option_in_dropdown(self.Locators.loc_trigger, self.Locators.loc_option, job_details["location"]):
                return False
            if not self.utils.create_option_in_dropdown(self.Locators.company_trigger, self.Locators.company_option, job_details["company"]):
                return False
            if not self.utils.validate_and_fill_field(self.Locators.OPENINGS_INPUT, str(job_details["openings"])):
                return False

            # Create and verify
            if not self.utils.click_element(self.Locators.CREATE_FINISH_BTN):
                return False

            time.sleep(3)
            
            try:
                WebDriverWait(self.driver, 10).until(EC.element_to_be_clickable(self.Locators.UPDATE_BTN))
                logger.info("Job created successfully")
                return True
            except TimeoutException:
                logger.error("Job creation failed - Update button not found")
                self.take_screenshot("job_creation_failed.png")
                return False

        except Exception as e:
            logger.error(f"Job details error: {str(e)}")
            self.take_screenshot("job_details_error.png")
            return False

    def set_engagement_type(self, engagement_type: str) -> bool:
        """Set engagement type with confirmation"""
        try:
            logger.info(f"Setting engagement type: {engagement_type}")

            # First, check if the engagement type is already set
            try:
                dropdown_element = self.driver.find_element(*self.Locators.ENGAGEMENT_TYPE_DROPDOWN)
                current_text = dropdown_element.text.strip()
                
                if engagement_type in current_text:
                    logger.info(f"Engagement type '{engagement_type}' is already set. Skipping selection.")
                    time.sleep(1)  # ← ADD THIS: Allow UI to stabilize
                    return True
            except Exception as e:
                logger.warning(f"Could not check current engagement type: {str(e)}")
                # Continue with selection process

            # Click the dropdown to open it
            if not self.utils.click_element(self.Locators.ENGAGEMENT_TYPE_DROPDOWN, timeout=10):
                logger.error("Failed to click engagement type dropdown")
                return False
            
            # Wait for dropdown menu to appear
            time.sleep(2)
            
            # Try multiple strategies to find and click the option
            option_found = False
            
            # Strategy 1: Find within the dropdown menu structure
            try:
                # Look for the option within a dropdown menu/list structure
                option_locator = (By.XPATH, f"//div[contains(@class, 'custom-select-option') or contains(@class, 'select-option')]//div[text()='{engagement_type}']")
                element = WebDriverWait(self.driver, 5).until(EC.presence_of_element_located(option_locator))
                self.driver.execute_script("arguments[0].click();", element)
                option_found = True
                logger.info(f"Found option using strategy 1: {engagement_type}")
            except:
                pass
            
            # Strategy 2: Direct text match (case-sensitive)
            if not option_found:
                try:
                    option_locator = (By.XPATH, f"//div[text()='{engagement_type}']")
                    element = WebDriverWait(self.driver, 5).until(EC.element_to_be_clickable(option_locator))
                    self.driver.execute_script("arguments[0].click();", element)
                    option_found = True
                    logger.info(f"Found option using strategy 2: {engagement_type}")
                except:
                    pass
            
            # Strategy 3: Contains text (more flexible)
            if not option_found:
                try:
                    option_locator = (By.XPATH, f"//*[contains(text(), '{engagement_type}') and not(contains(@class, 'engagement-type-select'))]")
                    element = WebDriverWait(self.driver, 5).until(EC.element_to_be_clickable(option_locator))
                    self.driver.execute_script("arguments[0].click();", element)
                    option_found = True
                    logger.info(f"Found option using strategy 3: {engagement_type}")
                except:
                    pass
            
            if not option_found:
                logger.error(f"Failed to click engagement type option: {engagement_type} using all strategies")
                self.take_screenshot("engagement_type_option_not_found.png")
                return False

            # Wait for confirmation popup (with shorter timeout since it might not appear if no change)
            time.sleep(1)
            
            # Try to handle confirmation popup - it may not appear if clicking the same option
            try:
                confirmation_input = WebDriverWait(self.driver, 3).until(
                    EC.presence_of_element_located(self.Locators.CONFIRMATION_POPUP_INPUT)
                )
                
                # If popup appeared, fill it and continue
                if not self.utils.enter_text(self.Locators.CONFIRMATION_POPUP_INPUT, engagement_type.upper()):
                    return False
                time.sleep(1)

                if not self.utils.click_element(self.Locators.YES_CONTINUE_BTN):
                    return False
                    
            except TimeoutException:
                # Popup didn't appear - could mean same option was clicked or no change needed
                logger.info("Confirmation popup did not appear - option may already be selected")
                # Close the dropdown by clicking elsewhere or pressing ESC
                from selenium.webdriver.common.keys import Keys
                try:
                    self.driver.find_element(By.TAG_NAME, 'body').send_keys(Keys.ESCAPE)
                except:
                    pass

            # Verify - wait a bit longer in case the change is processing
            time.sleep(1)
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.text_to_be_present_in_element(self.Locators.ENGAGEMENT_TYPE_DROPDOWN, engagement_type)
                )
                logger.info(f"Engagement type set: {engagement_type}")
                return True
            except TimeoutException:
                logger.error("Engagement type verification failed")
                self.take_screenshot("engagement_type_failed.png")
                return False

        except Exception as e:
            logger.error(f"Engagement type error: {str(e)}")
            self.take_screenshot("engagement_type_error.png")
            return False

    def navigate_to_billing_tab(self) -> bool:
        """Navigate to the billing tab"""
        try:
            self._wait_for_loading()
            time.sleep(1)
            
            if not self.utils.click_element(self.Locators.BILLING_TAB):
                logger.error("Failed to navigate to billing tab")
                return False
            
            time.sleep(1)
            logger.info("Navigated to billing tab")
            return True
        except Exception as e:
            logger.error(f"Billing tab navigation error: {str(e)}")
            return False

    def _validate_frequency_fields(self, frequency: str, field_values: Dict[str, str]) -> bool:
        """
        Validate and fill frequency-specific fields
        
        Args:
            frequency: Selected frequency (hr, day, week, month)
            field_values: Dictionary of field values to fill
        """
        try:
            config = self.FREQUENCY_FIELD_CONFIG.get(frequency)
            if not config:
                logger.error(f"Invalid frequency: {frequency}")
                return False

            field_map = {
                "hours_per_day": self.Locators.HOURS_PER_DAY,
                "days_per_week": self.Locators.DAYS_PER_WEEK,
                "days_per_month": self.Locators.DAYS_PER_MONTH,
                "weeks_per_month": self.Locators.WEEKS_PER_MONTH
            }

            # Validate enabled/disabled state
            for field_name, locator in field_map.items():
                try:
                    element = self.driver.find_element(*locator)
                    is_enabled = element.is_enabled()
                    should_be_enabled = field_name in config["enabled"]

                    if is_enabled != should_be_enabled:
                        logger.error(
                            f"Field {field_name} enabled state mismatch. "
                            f"Expected: {should_be_enabled}, Actual: {is_enabled}"
                        )
                        return False

                    # Fill enabled fields
                    if is_enabled:
                        value = field_values.get(field_name) or config["default_values"].get(field_name)
                        if value:
                            element.clear()
                            element.send_keys(str(value))
                            logger.info(f"Filled {field_name} with {value}")

                except NoSuchElementException:
                    logger.warning(f"Field {field_name} not found")

            return True

        except Exception as e:
            logger.error(f"Error validating frequency fields: {str(e)}")
            return False

    def set_contingent_billing(self, billing_details: Dict[str, str]) -> bool:
        """Set contingent billing details"""
        try:
            if not self.navigate_to_billing_tab():
                return False
            if not self.set_engagement_type("Contingent"):
                return False
            if not self.utils.click_element(self.Locators.ADD_DETAILS_BTN, timeout=10):
                return False
            
            # Wait for form to render after clicking Add Details
            time.sleep(2)

            # Validate mandatory fields by trying to save empty form
            if not self.utils.click_element(self.Locators.SAVE_BTN):
                return False
            # self.validate_status_message("Please complete all mandatory fields (*) to continue")  

            # Fill billing details
            # PAYROLL_CURRENCY_DROPDOWN = (By.XPATH, "//*[contains(@class, 'money-control')]/div/select")
            # if not self.utils.select_dropdown_item_by_text(self.Locators.PAYROLL_CURRENCY_DROPDOWN[1], billing_details.get("currency", "INR")):
            #     logger.error("Failed to select currency")
            #     return False
            if not self.utils.enter_text(self.Locators.EXPECTED_SALARY_INPUT, billing_details["expected_salary"]):
                return False
            if not self.utils.enter_text(self.Locators.COMMISSION_RATE_INPUT, billing_details["commission_rate"]):
                return False
            if not self.utils.enter_text(self.Locators.EXPECTED_REVENUE_INPUT, billing_details["expected_revenue"]):
                return False
            if not self.utils.enter_text(self.Locators.EXPECTED_BILLING_DATE, billing_details["expected_billing_date"]):
                return False

            Attributes_dropdown = "//*[contains(@class, 'beneficiary-field')]"
            Attributes_option = "//*[contains(@class, '-option')]"
            if not self.utils.select_dropdown_item_by_text(Attributes_dropdown, "Job Recruiter", Attributes_option):
                return False
            # Save and validate
            if not self.utils.click_element(self.Locators.SAVE_BTN):
                return False
            
            # WebDriverWait will handle the timing - no fixed sleep needed
            if not self.validate_status_message("Job billing details saved successfully", timeout=15):
                logger.error("Failed to validate billing save")
                return False

            logger.info("Contingent billing saved")
            return True
        except Exception as e:
            logger.error(f"Contingent billing error: {str(e)}")
            self.take_screenshot("contingent_billing_error.png")
            return False

    def set_contract_billing(self, billing_details: Dict[str, str], 
                            test_all_frequencies: bool = False) -> bool:
        """Set contract billing details"""
        try:
            if not self.navigate_to_billing_tab():
                return False
            if not self.set_engagement_type("Contract"):
                return False
            if not self.utils.click_element(self.Locators.ADD_DETAILS_BTN):
                return False
            
            # Wait for form to render
            time.sleep(2)

            # Dates: start = today, end = today + 1
            if not self.utils.select_date(date_input_locator=self.Locators.CONTRACT_START_DATE, timeout=10, offset_days=0):
                return False
            if not self.utils.select_date(date_input_locator=self.Locators.CONTRACT_END_DATE, timeout=10, offset_days=1):
                return False

            # PAYROLL_CURRENCY_DROPDOWN = (By.XPATH, "//*[contains(@class, 'payroll-unit-control-input')]/div")
            # # Rates
            # if not self.utils.select_dropdown_item_by_text(
            #     self.Locators.PAYROLL_CURRENCY_DROPDOWN[1],
            #     billing_details.get("currency", "INR"),
            #     dropdown_xpath=None,
            #     timeout=15,
            # ):
            #     return False
            if not self.utils.enter_text(self.Locators.PAY_RATE_INPUT, billing_details["payrate"]):
                return False
            if not self.utils.enter_text(self.Locators.BILL_RATE_INPUT, billing_details["billrate"]):
                return False

            # Frequencies: iterate list if provided, else single frequency or full sweep
            raw_freq_values = billing_details.get("frequency_values", {})
            if not isinstance(raw_freq_values, dict):
                logger.warning(
                    "frequency_values not a dict (got %s); defaulting to empty",
                    type(raw_freq_values).__name__,
                )
                raw_freq_values = {}

            frequencies = (
                billing_details.get("frequencies")
                or (["hr", "day", "week", "month"] if test_all_frequencies else [billing_details.get("frequency", "hr")])
            )

            # Optional per-frequency value map; fallback to shared frequency_values
            freq_values_map = billing_details.get("frequency_values_map", {})

            for freq in frequencies:
                # react-select option ids are dynamic; match any option id
                dropdown_xpath = "//*[contains(@id,'react-select') and contains(@id,'-option')]"
                if not self.utils.select_dropdown_item_by_text(
                    self.Locators.PAYROLL_FREQUENCY_DROPDOWN[1],
                    freq,
                    dropdown_xpath,
                    timeout=15,
                ):
                    logger.error("Failed to select payroll frequency: %s", freq)
                    return False
                time.sleep(1)

                frequency_values = freq_values_map.get(freq, raw_freq_values)
                if not self._validate_frequency_fields(freq, frequency_values):
                    return False

                if not self.utils.click_element(self.Locators.SAVE_BTN):
                    return False
                
                # WebDriverWait will handle the timing - no fixed sleep needed
                if not self.validate_status_message("Job billing details saved successfully", timeout=15):
                    logger.error("Failed to validate billing save")
                    return False

                if not test_all_frequencies:
                    break

            logger.info("Contract billing saved")
            return True

        except Exception as e:
            logger.error(f"Contract billing error: {str(e)}")
            self.take_screenshot("contract_billing_error.png")
            return False

    def set_rpo_billing(self, billing_details: Dict[str, str], 
                       test_all_frequencies: bool = False) -> bool:
        """Set RPO billing details"""
        try:
            if not self.navigate_to_billing_tab():
                return False
            if not self.set_engagement_type("RPO"):
                return False
            if not self.utils.click_element(self.Locators.ADD_DETAILS_BTN):
                return False
            
            # Wait for form to render
            time.sleep(2)

            # Enter bill rate
            if not self.utils.enter_text(self.Locators.BILL_RATE_INPUT, billing_details["billrate"]):
                return False

            # Handle frequencies similar to Contract
            raw_freq_values = billing_details.get("frequency_values", {})
            if not isinstance(raw_freq_values, dict):
                logger.warning(
                    "frequency_values not a dict (got %s); defaulting to empty",
                    type(raw_freq_values).__name__,
                )
                raw_freq_values = {}

            frequencies = (
                billing_details.get("frequencies")
                or (["hr", "day", "week", "month"] if test_all_frequencies else [billing_details.get("frequency", "hr")])
            )

            freq_values_map = billing_details.get("frequency_values_map", {})

            for freq in frequencies:
                # Use same dropdown strategy as Contract
                PAYROLL_FREQUENCY_DROPDOWN = (By.XPATH, "//*[@id='main-content-wrapper-id']/div/div[3]/div/div/div[2]/div/div[2]/div/div[4]/div/div/div/div/div[3]/div/div/div")
                dropdown_xpath = "//*[contains(@id,'react-select') and contains(@id,'-option')]"
                if not self.utils.select_dropdown_item_by_text(
                    PAYROLL_FREQUENCY_DROPDOWN[1], 
                    freq,
                    dropdown_xpath,
                    timeout=15,
                ):
                    logger.error("Failed to select payroll frequency: %s", freq)
                    return False
                time.sleep(1)

                frequency_values = freq_values_map.get(freq, raw_freq_values)
                if not self._validate_frequency_fields(freq, frequency_values):
                    return False

                if not self.utils.click_element(self.Locators.SAVE_BTN):
                    return False
                
                # WebDriverWait will handle the timing - no fixed sleep needed
                if not self.validate_status_message("Job billing details saved successfully", timeout=15):
                    logger.error("Failed to validate billing save")
                    return False

                if not test_all_frequencies:
                    break

            logger.info("RPO billing saved")
            return True

        except Exception as e:
            logger.error(f"RPO billing error: {str(e)}")
            self.take_screenshot("rpo_billing_error.png")
            return False

    def set_retained_billing(self, tranche_details: Dict[str, str]) -> bool:
        """Set retained billing with tranche details"""
        try:
            if not self.navigate_to_billing_tab():
                return False
            if not self.set_engagement_type("Retained"):
                return False
            if not self.utils.click_element(self.Locators.ADD_TRANCHE_BTN):
                return False
            
            # Wait for form to render
            time.sleep(2)

            tranche_type = tranche_details["tranche_type"]
            dropdown_xpath = "//*[contains(@id,'react-select') and contains(@id,'-option')]"
            if not self.utils.select_dropdown_item_by_text(self.Locators.TRANCHE_TYPE_DROPDOWN[1], tranche_type, dropdown_xpath):
                return False

            # Fill based on tranche type
            if tranche_type == "Job is Opened":
                if not self.utils.enter_text(self.Locators.EXPECTED_REVENUE_INPUT, tranche_details["revenue"]):
                    return False

            elif tranche_type == "When Candidate Moves to Stage":
                if not self.utils.select_dropdown_item_by_text(self.Locators.STAGE_DROPDOWN[1], tranche_details.get("stage", "Client Interview")):
                    return False
                if not self.utils.enter_text(self.Locators.EXPECTED_REVENUE_INPUT, tranche_details["revenue"]):
                    return False

            elif tranche_type in ["Day(s) After Candidate Moves to Hired", "Day(s) After Candidate Starts"]:
                if not self.utils.enter_text(self.Locators.DAYS_INPUT, tranche_details.get("days", "1")):
                    return False
                if not self.utils.enter_text(self.Locators.EXPECTED_REVENUE_INPUT, tranche_details["revenue"]):
                    return False

            # Save and validate
            if not self.utils.click_element(self.Locators.SAVE_BTN):
                return False
            
            # WebDriverWait will handle the timing - no fixed sleep needed
            if not self.validate_status_message("Tranche details saved successfully", timeout=15):
                logger.error("Failed to validate tranche save")
                return False
            
            logger.info("Retained billing saved")
            return True

        except Exception as e:
            logger.error(f"Retained billing error: {str(e)}")
            self.take_screenshot("retained_billing_error.png")
            return False

    # Job type to billing method mapping
    BILLING_METHOD_MAP = {
        "Contingent": "set_contingent_billing",
        "Contract": "set_contract_billing",
        "RPO": "set_rpo_billing",
        "Retained": "set_retained_billing"
    }

    def _validate_job_creation_inputs(self, job_details: Dict[str, str], 
                                     billing_details: Dict[str, str]) -> Tuple[bool, str]:
        """
        Validate inputs for job creation
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Validate job_details
        if not job_details:
            return False, "job_details cannot be empty"
        
        required_job_fields = ["job_title", "department", "location", "company", "openings", "job_type"]
        missing_fields = [f for f in required_job_fields if f not in job_details]
        if missing_fields:
            return False, f"Missing required job fields: {', '.join(missing_fields)}"
        
        # Validate job_type
        job_type = job_details.get("job_type")
        if job_type not in self.BILLING_METHOD_MAP:
            valid_types = ', '.join(self.BILLING_METHOD_MAP.keys())
            return False, f"Invalid job_type '{job_type}'. Valid types: {valid_types}"
        
        # Validate billing_details
        if not billing_details:
            return False, "billing_details cannot be empty"
        
        # Validate billing details based on job type
        billing_validators = {
            "Contingent": ["currency", "expected_salary", "commission_rate", 
                          "expected_revenue", "expected_billing_date"],
            "Contract": ["currency", "payrate", "billrate", "frequency"],
            "RPO": ["currency", "billrate", "frequency"],
            "Retained": ["tranche_type", "revenue"]
        }
        
        required_billing_fields = billing_validators.get(job_type, [])
        missing_billing_fields = [f for f in required_billing_fields if f not in billing_details]
        if missing_billing_fields:
            return False, f"Missing required billing fields for {job_type}: {', '.join(missing_billing_fields)}"
        
        return True, ""

    def _execute_billing_setup(self, job_type: str, billing_details: Dict[str, str]) -> Tuple[bool, str]:
        """Execute billing setup based on job type"""
        method_name = self.BILLING_METHOD_MAP.get(job_type)
        
        if not method_name:
            return False, f"No billing method found for: {job_type}"
        
        billing_method = getattr(self, method_name, None)
        if not billing_method or not callable(billing_method):
            return False, f"Billing method '{method_name}' not found"
        
        try:
            logger.info(f"Executing billing setup: {method_name}")
            success = billing_method(billing_details)
            
            if success:
                logger.info(f"✓ {job_type} billing configured")
                return True, ""
            else:
                return False, f"{method_name} returned False"
                
        except Exception as e:
            error_msg = f"Exception in {method_name}: {str(e)}"
            logger.error(error_msg)
            self.take_screenshot(f"billing_error.png")
            return False, error_msg

    def create_job_with_billing(self, job_details: Dict[str, str], 
                               billing_details: Dict[str, str],
                               skip_validation: bool = False) -> Tuple[bool, str]:
        """
        Complete job creation workflow with billing details
        
        Args:
            job_details: Job information dictionary
                Required keys: job_title, department, location, company, openings, job_type
                Optional keys: description, requirements, etc.
            billing_details: Billing configuration based on job_type
                For Contingent: currency, expected_salary, commission_rate, expected_revenue, expected_billing_date
                For Contract/RPO: currency, payrate, billrate, frequency, frequency_values (optional)
                For Retained: tranche_type, revenue, stage (optional), days (optional)
            skip_validation: Skip input validation (use with caution)
            
        Returns:
            Tuple of (success: bool, message: str)
            
        Examples:
            >>> job_data = {
            ...     "job_title": "Senior Developer",
            ...     "department": "Engineering",
            ...     "location": "Remote",
            ...     "company": "Tech Corp",
            ...     "openings": "5",
            ...     "job_type": "Contract"
            ... }
            >>> billing_data = {
            ...     "currency": "USD",
            ...     "payrate": "100",
            ...     "billrate": "150",
            ...     "frequency": "hr",
            ...     "frequency_values": {"hours_per_day": "8", "days_per_week": "5"}
            ... }
            >>> success, message = page.create_job_with_billing(job_data, billing_data)
        """
        job_type = job_details.get("job_type", "Unknown")
        
        try:
            logger.info(f"=== Starting Job Creation: {job_type} ===")
            
            # Step 1: Validate inputs
            if not skip_validation:
                logger.info("Validating inputs...")
                is_valid, error_msg = self._validate_job_creation_inputs(job_details, billing_details)
                if not is_valid:
                    return False, f"Validation Error: {error_msg}"
                logger.info("✓ Validation passed")
            
            # Step 2: Create job
            logger.info("Creating job...")
            if not self.fill_job_details(job_details):
                self.take_screenshot("job_creation_failed.png")
                return False, "Failed to create job"
            logger.info("✓ Job created")
            
            # Step 3: Setup billing
            logger.info(f"Setting up {job_type} billing...")
            billing_success, billing_error = self._execute_billing_setup(job_type, billing_details)
            
            if not billing_success:
                self.take_screenshot("billing_setup_failed.png")
                return False, f"Billing setup failed: {billing_error}"
            
            logger.info(f"=== Job Creation Complete: {job_type} ===")
            return True, f"Job created successfully with {job_type} billing"

        except KeyError as e:
            error = f"Missing required key: {str(e)}"
            logger.error(error)
            self.take_screenshot("job_creation_error.png")
            return False, error
            
        except Exception as e:
            error = f"Job creation error: {str(e)}"
            logger.error(error)
            logger.exception(e)
            self.take_screenshot("job_creation_error.png")
            return False, error

    