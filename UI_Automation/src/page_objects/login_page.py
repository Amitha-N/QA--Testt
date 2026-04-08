from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, ElementClickInterceptedException
import time
# Imports moved to UserProfile (HomePage)
# import os             
# import datetime       
# import glob

# Import enhanced framework features
from ..core.logging_config import TestLogger
from ..core.error_handling import ErrorContext, retry_on_selenium_error, RetryConfigs
from ..utils.test_decorators import logged_action, robust_selenium_action

# Import the new Base Page
from .base_page import UserProfile 

class LoginPage(UserProfile): # Inherit from UserProfile
    """Enhanced page object for the login page with comprehensive logging and error handling."""
    
    def __init__(self, driver):
        super().__init__(driver)
        self.logger = TestLogger()
    
    # Locators
    SIGN_IN_BUTTON = (By.XPATH, "//*[contains(text(),'Sign In')]")
    EMAIL_FIELD = (By.XPATH, '//*[@id="root"]/div/div/main/div/div[1]/section/form/div[1]/div[1]/div/div/input')
    PASSWORD_FIELD = (By.XPATH, '//*[@id="root"]/div/div/main/div/div[1]/section/form/div[1]/div[2]/div/div/input')
    LOGIN_BUTTON = (By.XPATH, "//button[@class='custom-button rf-sign-in-button']")

    @robust_selenium_action(retry_config=RetryConfigs.QUICK)
    @logged_action("Click sign in button")
    def click_signIn(self):
        """Click the Sign In button to reveal login form."""
        with ErrorContext("Sign in button click", self.logger):
            try:
                # Wait for page to be fully loaded
                WebDriverWait(self.driver, 15).until(
                    lambda d: d.execute_script("return document.readyState") == "complete"
                )
                
                # Find and click Sign In button
                signin_element = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located(self.SIGN_IN_BUTTON)
                )
                
                # Ensure element is visible and in viewport
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", signin_element)
                time.sleep(0.5)
                
                # Use regular click first, fallback to JS
                try:
                    signin_element.click()
                except:
                    self.driver.execute_script("arguments[0].click();", signin_element)
                
                # Verify login form appeared
                WebDriverWait(self.driver, 5).until(EC.presence_of_element_located(self.EMAIL_FIELD))
                
                self.logger.log_action("Sign in button clicked successfully", "login form revealed")
                return True
                
            except Exception as e:
                self.logger.error(f"Failed to click Sign In: {e}")
                self.take_screenshot("click_signIn.png")
                return False

    @robust_selenium_action(retry_config=RetryConfigs.STANDARD)
    @logged_action("Enter email address")
    def enter_email(self, email):
        """Enhanced email entry with retry logic and logging."""
        with ErrorContext("Email field interaction", self.logger):
            if not self.validate_and_enter_text(self.EMAIL_FIELD, email, "Login Email Field"):
                self.logger.error(f"Failed to enter email: {email}")
                raise Exception("Login failed: Could not enter email.")
            self.logger.log_action("Email entered successfully", f"Email: {email[:3]}***")

    @robust_selenium_action(retry_config=RetryConfigs.STANDARD)
    @logged_action("Enter password")
    def enter_password(self, password):
        """Enhanced password entry with retry logic and logging."""
        with ErrorContext("Password field interaction", self.logger):
            if not self.validate_and_enter_text(self.PASSWORD_FIELD, password, "Login Password Field"):
                self.logger.error("Failed to enter password")
                raise Exception("Login failed: Could not enter password.")
            self.logger.log_action("Password entered successfully", "Password field filled")

    @robust_selenium_action(retry_config=RetryConfigs.STANDARD)
    @logged_action("Click login button")
    def click_login(self):
        """Enhanced login button click with retry logic and logging."""
        with ErrorContext("Login button interaction", self.logger):
            if not self.click_and_validate_button(self.LOGIN_BUTTON, "Sign in", "Login Submit Button"):
                self.logger.error("Failed to click login button")
                return False
            self.logger.log_action("Login button clicked successfully", "login process initiated")
            return True

    @robust_selenium_action(retry_config=RetryConfigs.EXTENDED)
    @logged_action("Perform complete login sequence")
    def login(self, email, password, click_sign_in_first=True):
        """Enhanced complete login sequence with comprehensive logging and error handling."""
        with ErrorContext("Complete login sequence", self.logger):
            self.logger.log_step(f"Starting login sequence for user: {email[:3]}***")
            
            if click_sign_in_first:
                if not self.click_signIn():
                    self.logger.error("Login sequence failed: Could not click the initial Sign In button")
                    raise Exception("Login sequence failed: Could not click the initial Sign In button.")
                      
            # These methods now call validate_and_enter_text implicitly and raise exceptions on failure
            self.enter_email(email) 
            self.enter_password(password)
                
            if not self.click_login():
                self.logger.error("Login sequence failed: Could not click login button")
                raise Exception("Login sequence failed: Could not click login button.")
                
            self.logger.log_assertion(f"Login sequence completed successfully for: {email[:3]}***", True)
            return True
    
    @retry_on_selenium_error(config=RetryConfigs.EXTENDED)
    @logged_action("Wait for dashboard to load")
    def wait_for_dashboard_load(self, timeout=20):
        """Enhanced wait for dashboard load with retry logic and logging."""
        with ErrorContext("Dashboard loading verification", self.logger):
            try:
                # Wait for elements that indicate successful login
                WebDriverWait(self.driver, timeout).until(
                    EC.presence_of_element_located((By.XPATH, "//div[@class='user-img-first-letter']"))
                )
                self.logger.log_assertion("Dashboard loaded successfully", True)
                return True
            except TimeoutException:
                self.logger.log_assertion("Dashboard failed to load within timeout", False)
                return False


