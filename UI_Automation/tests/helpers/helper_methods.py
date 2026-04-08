import json
import time
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from src.page_objects.login_page import LoginPage
from src.page_objects.base_page import UserProfile
from functools import wraps

# Constants - Optimized for better performance
DEFAULT_TIMEOUT = 10  # Reduced from 20 to 10 seconds
QUICK_TIMEOUT = 5     # For fast operations

class WebDriverHelper:
    """Helper class for common WebDriver operations"""
    @staticmethod
    def wait_for_element(driver, xpath, timeout=DEFAULT_TIMEOUT):
        try:
            return WebDriverWait(driver, timeout).until(
                EC.visibility_of_element_located((By.XPATH, xpath))
            )
        except TimeoutException:
            raise TimeoutException(f"Element not found: {xpath}")

    @staticmethod
    def switch_to_window_by_title(driver, expected_title, timeout=DEFAULT_TIMEOUT):
        original_window = driver.current_window_handle
        print(f"Original window handle: {original_window}")
        try:
            windows = driver.window_handles
            print(f"Found windows: {windows}")
            for window in windows:
                if window == original_window:
                    print(f"Skipping original window: {window}")
                    continue
                print(f"Switching to window: {window}")
                driver.switch_to.window(window)
                try:
                    print(f"Waiting for title in window {window} to contain: {expected_title}")
                    WebDriverWait(driver, timeout).until(
                        lambda d: expected_title.lower() in d.title.lower()
                    )
                    print(f"Successfully switched to window '{driver.title}' with handle: {window}")
                    return True
                except TimeoutException:
                    print(f"Timeout waiting for title '{expected_title}' in window {window} (Title: '{driver.title}')")
                    continue
            print(f"No window found with title containing: {expected_title}")
            print(f"Switching back to original window: {original_window}")
            driver.switch_to.window(original_window)
            return False
        except Exception as e:
            print(f"Error switching to window: {str(e)}")
            try:
                print(f"Error occurred, switching back to original window: {original_window}")
                driver.switch_to.window(original_window)
            except Exception as switch_back_err:
                print(f"Could not switch back to original window after error: {switch_back_err}")
            return False

    @staticmethod
    def login(driver, email, password):
        try:
            # Check if we're already on a login page with visible form fields
            try:
                email_field = WebDriverWait(driver, 3).until(
                    EC.presence_of_element_located((By.XPATH, '//*[@id="root"]/div/div/main/div/div[1]/section/form/div[1]/div[1]/div/div/input'))
                )
                password_field = driver.find_element(By.XPATH, '//*[@id="root"]/div/div/main/div/div[1]/section/form/div[1]/div[2]/div/div/input')
                login_button = driver.find_element(By.XPATH, "//button[@class='custom-button rf-sign-in-button']")
                
                print("Login form fields found, filling directly...")
                email_field.clear()
                email_field.send_keys(email)
                password_field.clear()
                password_field.send_keys(password)
                driver.execute_script("arguments[0].click();", login_button)
                print("Login form submitted directly")
                
            except TimeoutException:
                # Fallback to using LoginPage class for form interaction
                print("Direct form filling failed, using LoginPage class...")
                login_page = LoginPage(driver)
                assert login_page.validate_and_enter_text(login_page.EMAIL_FIELD, email, "Login Email Field"), "Failed to fill email"
                assert login_page.validate_and_enter_text(login_page.PASSWORD_FIELD, password, "Login Password Field"), "Failed to fill password"
                assert login_page.click_and_validate_button(login_page.LOGIN_BUTTON, 'Sign in', 'Login Button'), "Failed to click login button"
            
            # Handle "Multiple Logins Detected!" modal
            try:
                modal_title_xpath = "//div[contains(@class, 'modal-title') and contains(text(), 'Multiple Logins Detected!')]"
                WebDriverWait(driver, 3).until(
                    EC.visibility_of_element_located((By.XPATH, modal_title_xpath))
                )
                print("Multiple Logins Detected modal appeared.")
                proceed_button_xpath = "//div[contains(@class, 'modal-footer')]//button[contains(@class, 'primary-button') and normalize-space()='Proceed']"
                proceed_button = WebDriverWait(driver, 2).until(
                    EC.element_to_be_clickable((By.XPATH, proceed_button_xpath))
                )
                proceed_button.click()
                print("Clicked the 'Proceed' button on the Multiple Logins Detected modal.")
                time.sleep(1) # Pause for page to stabilize after modal action
            except TimeoutException:
                print("Multiple Logins Detected modal did not appear or 'Proceed' button not found within the timeout.")
            except Exception as e:
                print(f"An error occurred while handling the multiple logins modal: {e}")

            # After login, always navigate to a known start page to avoid residual redirects
            print("Navigating to candidates as post-login landing page...")
            current = driver.current_url
            origin = "/".join(current.split("/")[:3]) if "://" in current else "https://recruiterflow.com"
            driver.get(f"{origin}/candidates")
            WebDriverWait(driver, DEFAULT_TIMEOUT).until(
                EC.title_contains("Candidates"),
                message=f"Login landing failed: Title did not contain 'Candidates' within {DEFAULT_TIMEOUT}s. Current title: '{driver.title}'"
            )
            print("Successfully landed on candidates page")
        except Exception as e:
            pytest.fail(f"Login failed within helper method: {str(e)}")

    @staticmethod
    def logout(driver):
        home_page = None
        try:
            home_page = UserProfile(driver)
            print("Attempting to click user name for logout...")
            home_page.click_user_name()
            print("User name clicked. Attempting to click logout button...")
            # Use click_and_validate_button for logout
            assert home_page.click_and_validate_button(home_page.LOGOUT_BUTTON, 'Sign Out', 'Logout Button'), "Failed to click logout button"
            print("Logout button clicked. Waiting for Login page title...")
            # Wait for the login page title after clicking logout
            WebDriverWait(driver, DEFAULT_TIMEOUT).until(
                 EC.title_contains("Login"),
                 message=f"Logout failed: Title did not contain 'Login' within {DEFAULT_TIMEOUT}s. Current title: '{driver.title}'"
             )
            print("Logout successful: Title contains 'Login'.")
        except Exception as e:
            print(f"Logout failed: {str(e)}")
            if home_page:
                 try:
                     home_page.take_screenshot('logout_failed.png')
                 except Exception as screenshot_err:
                     print(f"Failed to take screenshot on logout failure: {screenshot_err}")
            pytest.fail(f"Logout failed: {str(e)}")

def retry_on_failure(max_attempts=3, delay=1):
    """Decorator to retry test methods on failure"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            attempts = 0
            while attempts < max_attempts:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    attempts += 1
                    if attempts == max_attempts:
                        # logger.error(f"Test failed after {max_attempts} attempts: {str(e)}")
                        raise
                    # logger.warning(f"Attempt {attempts} failed, retrying in {delay} seconds...")
                    time.sleep(delay)
            return None
        return wrapper
    return decorator

class SoftAssert:
    """Soft assertion class that collects assertion failures and reports them all at the end"""
    
    def __init__(self):
        self.errors = []
    
    def soft_assert(self, condition, message="Assertion failed"):
        """Perform a soft assertion that doesn't immediately fail the test"""
        if not condition:
            self.errors.append(message)
            print(f"❌ SOFT ASSERTION FAILED: {message}")
        else:
            print(f"✅ SOFT ASSERTION PASSED: {message}")
    
    def check_all(self):
        """Check all collected soft assertions and fail if any failed"""
        if self.errors:
            # Create detailed error message with clear formatting
            error_count = len(self.errors)
            separator = "=" * 80
            error_message = f"\n{separator}\n"
            error_message += f"SOFT ASSERTION FAILURES: {error_count} assertion(s) failed\n"
            error_message += f"{separator}\n"
            for idx, error in enumerate(self.errors, 1):
                error_message += f"{idx}. {error}\n"
            error_message += f"{separator}\n"
            
            self.errors.clear()  # Clear errors after reporting
            pytest.fail(error_message)
        else:
            print("✅ All soft assertions passed!")

    
