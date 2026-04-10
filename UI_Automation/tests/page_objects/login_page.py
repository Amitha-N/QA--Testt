from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, ElementClickInterceptedException
# Imports moved to UserProfile (HomePage)
# import os             
# import datetime       
# import glob

# Import the new Base Page
# Updated import for base page
from page_objects.base_page import UserProfile 

class LoginPage(UserProfile): # Inherit from UserProfile
    """Page object for the login page, including initial sign-in click."""

    # Locators (marketing nav: Sign In links to /candidates login)
    SIGN_IN_BUTTON = (By.XPATH, "//*[@id='rf-sign-in-button']")
    EMAIL_FIELD = (By.XPATH, '//*[@id="root"]/div/div/main/div/div[1]/section/form/div[1]/div[1]/div/div/input')
    PASSWORD_FIELD = (By.XPATH, '//*[@id="root"]/div/div/main/div/div[1]/section/form/div[1]/div[2]/div/div/input')
    LOGIN_BUTTON = (By.XPATH, "//button[@class='custom-button rf-sign-in-button']")
    ERROR_SNACKBAR = (By.XPATH, "//*[contains(text(), 'Incorrect email/password. Unable to log you in')]")
    MULTIPLE_LOGINS_MODAL = (By.XPATH, "//div[contains(@class, 'modal-title') and contains(text(), 'Multiple Logins Detected!')]")
    MULTIPLE_LOGINS_PROCEED = (By.XPATH, "//div[contains(@class, 'modal-footer')]//button[contains(@class, 'primary-button') and normalize-space()='Proceed']")

    def click_signIn(self):
        """Click the sign in button (often to reveal the login form). Returns True/False."""
        # Using inherited click_and_validate_button for robustness
        if not self.click_and_validate_button(self.SIGN_IN_BUTTON, "Sign in", "Sign In Button"):
             print("click_signIn failed validation/click.") # Add specific log
             # No exception raised here, allows test to decide how to handle
             return False
        return True

    def enter_email(self, email):
        """Enter email in the email field using the generic method from UserProfile."""
        if not self.validate_and_enter_text(self.EMAIL_FIELD, email, "Login Email Field"):
            raise Exception("Login failed: Could not enter email.")

    def enter_password(self, password):
        """Enter password in the password field using the generic method from UserProfile."""
        if not self.validate_and_enter_text(self.PASSWORD_FIELD, password, "Login Password Field"):
            raise Exception("Login failed: Could not enter password.") # Avoid logging password

    def click_login(self):
        """Clicks the login button after ensuring it is clickable. Returns True/False."""
        try:
            btn = self.wait_for_element(self.LOGIN_BUTTON)
            btn.click()
            return True
        except Exception as e:
            print(f"click_login failed: {e}")
            return False

    def get_error_snackbar_text(self, timeout=5):
        """Wait for and return the text of the login error snackbar, or None if not shown."""
        try:
            el = WebDriverWait(self.driver, timeout).until(
                EC.visibility_of_element_located(self.ERROR_SNACKBAR)
            )
            return el.text.strip()
        except TimeoutException:
            return None

    def handle_multiple_logins_modal(self, timeout=5):
        """Dismiss the 'Multiple Logins Detected!' modal if it appears."""
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.visibility_of_element_located(self.MULTIPLE_LOGINS_MODAL)
            )
            print("Multiple Logins Detected modal appeared.")
            proceed = WebDriverWait(self.driver, 3).until(
                EC.element_to_be_clickable(self.MULTIPLE_LOGINS_PROCEED)
            )
            proceed.click()
            print("Clicked 'Proceed' on Multiple Logins Detected modal.")
        except TimeoutException:
            pass  # Modal didn't appear — that's fine

    def logout(self):
        """Click the user profile icon then the Sign Out menu item."""
        self.click_user_name()
        logout_btn = self.wait_for_element(self.LOGOUT_BUTTON)
        logout_btn.click()

    def login(self, email, password, click_sign_in_first=True):
        """Performs the full login sequence."""
        print(f"Attempting login for: {email}")

        if click_sign_in_first:
            self.driver.get("https://recruiterflow.com/login")
            self.driver.implicitly_wait(10)
                  
        # These methods now call validate_and_enter_text implicitly and raise exceptions on failure
        self.enter_email(email) 
        self.enter_password(password)
            
        if not self.click_login():
            raise Exception("Login sequence failed: Could not click login button.")

        self.handle_multiple_logins_modal()

        # Wait for navigation away from the login page
        try:
            WebDriverWait(self.driver, 20).until(
                lambda d: "login" not in d.current_url.lower()
            )
        except TimeoutException:
            pass

        print(f"Login sequence completed for: {email}")
        return True


