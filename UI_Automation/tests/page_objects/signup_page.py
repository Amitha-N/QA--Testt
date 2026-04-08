from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, ElementClickInterceptedException
from page_objects.base_page import UserProfile
import time

class SignUpPage(UserProfile):
    """Page object for the signup page"""
    
    # Locators
    FREE_TRIAL_BUTTON = (By.XPATH, "//button[@class='custom-button rf-free-trial-button']")
    EMAIL_FIELD = (By.XPATH, '//*[@type="email"]')
    COMPANY_NAME_FIELD = (By.XPATH, '//*[@placeholder="Enter company name"]')
    GOOGLE_ACCOUNT = (By.XPATH, "//*[@class='platform-select-container']/div[1]")
    MICROSOFT_ACCOUNT = (By.XPATH, '//*[@class="platform-select-container"]/div[2]')
    AGREEMENT_CHECKBOX = (By.XPATH, '//*[@class="checkbox-input"]')
    SIGNUP_BUTTON = (By.XPATH, '//button[@class="custom-button rf-sign-up-button"]')
    GOOGLE_PROFILE = (By.XPATH, '//*[@class="aZvCDf oqdnae W7Aapd zpCp3 SmR8"]')
    GOOGLE_CONTINUE_BUTTON = (By.XPATH, '//*[@class="VfPpkd-LgbsSe VfPpkd-LgbsSe-OWXEXe-INsAgc VfPpkd-LgbsSe-OWXEXe-dgl2Hf Rj2Mlf OLiIxf PDpWxe P62QJc LQeN7 BqKGqe pIzcPc TrZEUc lw1w4b"][2]')
    Google_NextButton = (By.XPATH, '//*[@id="identifierNext"]/div/button/span')
    

    def enter_email(self, email):
        """Enter email in the email field"""
        try:
            email_field = self.wait_for_element(self.EMAIL_FIELD)
            email_field.clear()
            email_field.send_keys(email)
        except Exception as e:
            raise Exception(f"Failed to enter email: {str(e)}")

    def enter_companyName(self, name):
        """Enter company name in the company name field"""
        try:
            company_field = self.wait_for_element(self.COMPANY_NAME_FIELD)
            company_field.clear()
            company_field.send_keys(name)
        except Exception as e:
            raise Exception(f"Failed to enter company name: {str(e)}")

    def select_google(self):
        """Select Google as the signup method"""
        try:
            self.wait_for_element(self.GOOGLE_ACCOUNT).click()
        except ElementClickInterceptedException:
            self.driver.execute_script("arguments[0].click();", 
                                    self.wait_for_element(self.GOOGLE_ACCOUNT))

    def select_microsoft(self):
        """Select Microsoft as the signup method"""
        try:
            self.wait_for_element(self.MICROSOFT_ACCOUNT).click()
        except ElementClickInterceptedException:
            self.driver.execute_script("arguments[0].click();", 
                                    self.wait_for_element(self.MICROSOFT_ACCOUNT))

    def check_agrement(self):
        """Check the agreement checkbox"""
        try:
            agreement_checkbox = self.wait_for_element(self.AGREEMENT_CHECKBOX)
            if not agreement_checkbox.is_selected():
                agreement_checkbox.click()
            return True
        except Exception as e:
            raise Exception(f"Failed to check agreement: {str(e)}")

    def click_signup(self):
        """Click the signup button"""
        try:
            signup_button = self.wait_for_element(self.SIGNUP_BUTTON)
            if signup_button.is_enabled():
                signup_button.click()
                return True
            self._take_screenshot_on_failure(method_name='click_signup')
            return False
        except ElementClickInterceptedException:
            self.driver.execute_script("arguments[0].click();", signup_button)
            return True
        except Exception as e:
            raise Exception(f"Failed to click signup button: {str(e)}")

    def click_freeTrial_button(self):
        """Click the free trial button"""
        try:
            self.wait_for_element(self.FREE_TRIAL_BUTTON).click()
        except ElementClickInterceptedException:
            self.driver.execute_script("arguments[0].click();", 
                                    self.wait_for_element(self.FREE_TRIAL_BUTTON))

    def switch_to_GoogleWindow(self):
        """Switch to the Google signup window"""
        current_window = self.driver.current_window_handle
        WebDriverWait(self.driver, 15).until(EC.number_of_windows_to_be(2))
        all_windows = self.driver.window_handles
        for window in all_windows:
            if window != current_window:
                self.driver.switch_to.window(window)
                break

    def validate_googleProfile(self):
        """Validate and select Google profile for signup"""
        try:
            # Wait for Google account selection page to load
            self.wait_for_element(self.GOOGLE_PROFILE)
            
            # Get all available Google profiles
            profiles = self.driver.find_elements(*self.GOOGLE_PROFILE)
            
            # Find the profile with the correct email
            target_profile = None
            for profile in profiles:
                profile_text = profile.text
                if "Danish Faraz" in profile_text:
                    target_profile = profile
                    break
            
            if not target_profile:
                raise Exception("Google profile not found")
            
            # Click on the profile
            try:
                target_profile.click()
            except ElementClickInterceptedException:
                self.driver.execute_script("arguments[0].click();", target_profile)
            
            # Wait for and click the first continue button
            continue_button = self.wait_for_element(self.GOOGLE_CONTINUE_BUTTON)
            try:
                continue_button.click()
            except ElementClickInterceptedException:
                self.driver.execute_script("arguments[0].click();", continue_button)
            
            # Wait for and click the second continue button
            time.sleep(2)  # Small delay to ensure the second button is loaded
            continue_button = self.wait_for_element(self.GOOGLE_CONTINUE_BUTTON)
            try:
                continue_button.click()
            except ElementClickInterceptedException:
                self.driver.execute_script("arguments[0].click();", continue_button)
            
            # Wait for the signup process to complete
            time.sleep(3)  # Wait for the page to load after signup
            
        except TimeoutException as e:
            raise Exception(f"Timeout while waiting for Google profile elements: {str(e)}")
        except Exception as e:
            raise Exception(f"Failed to validate Google profile: {str(e)}")


class MicrosoftAccount(UserProfile):
    """Page object for Microsoft account signup"""
    
    # Locators
    MS_PASSWORD_FIELD = (By.XPATH, '//input[@name="passwd"]')
    MS_SIGNUP_BUTTON = (By.XPATH, '//*[@value="Sign in"]')
    ACCEPT_BUTTON = (By.XPATH, '//*[@value="Yes"]')

    def enter_password(self, password):
        """Enter password in the Microsoft password field"""
        try:
            password_field = self.wait_for_element(self.MS_PASSWORD_FIELD)
            password_field.clear()
            password_field.send_keys(password)
        except Exception as e:
            raise Exception(f"Failed to enter Microsoft password: {str(e)}")

    def click_MSlogin(self):
        """Click the Microsoft sign in button"""
        try:
            self.wait_for_element(self.MS_SIGNUP_BUTTON).click()
        except ElementClickInterceptedException:
            self.driver.execute_script("arguments[0].click();", 
                                    self.wait_for_element(self.MS_SIGNUP_BUTTON))

    def click_yes(self):
        """Click the yes button on Microsoft consent screen"""
        try:
            self.wait_for_element(self.ACCEPT_BUTTON).click()
        except ElementClickInterceptedException:
            self.driver.execute_script("arguments[0].click();", 
                                    self.wait_for_element(self.ACCEPT_BUTTON))


class GoogleAccount(UserProfile):
    """Page object for Google account signup"""
    
    # Locators
    GODADDY_EMAIL_FIELD = (By.XPATH, '//input[@id="username"]')
    GODADDY_PASSWORD_FIELD = (By.XPATH, '//input[@id="password"]')
    GODADDY_SIGNUP_BUTTON = (By.XPATH, '//button[@id="submitBtn"]')

    def enter_email(self, email):
        """Enter email in the GoDaddy email field"""
        try:
            email_field = self.wait_for_element(self.GODADDY_EMAIL_FIELD)
            email_field.clear()
            email_field.send_keys(email)
        except Exception as e:
            raise Exception(f"Failed to enter GoDaddy email: {str(e)}")

    def enter_password(self, password):
        """Enter password in the GoDaddy password field"""
        try:
            password_field = self.wait_for_element(self.GODADDY_PASSWORD_FIELD)
            password_field.clear()
            password_field.send_keys(password)
        except Exception as e:
            raise Exception(f"Failed to enter GoDaddy password: {str(e)}")

    def click_login(self):
        """Click the GoDaddy login button"""
        try:
            self.wait_for_element(self.GODADDY_SIGNUP_BUTTON).click()
        except ElementClickInterceptedException:
            self.driver.execute_script("arguments[0].click();", 
                                    self.wait_for_element(self.GODADDY_SIGNUP_BUTTON))
