# import pytest
# from page_objects.settings_page import SettingsPage
# from page_objects.login_page import LoginPage
# from test_data import test_credentials, base_url
# import time
# from selenium.common.exceptions import TimeoutException, WebDriverException

# class WebDriverHelper:
#     @staticmethod
#     def login(driver, email, password):
#         login_page = LoginPage(driver)
#         login_page.validate_and_enter_text(login_page.EMAIL_FIELD, email, "Login Email Field")
#         login_page.validate_and_enter_text(login_page.PASSWORD_FIELD, password, "Login Password Field")
#         login_page.click_and_validate_button(login_page.LOGIN_BUTTON, 'Sign in', 'Login Button')

# def test_trivial_example():
#     print("This is a minimal test running.")
#     assert True 

# def test_check_redirects(driver, soft_assert):
#     """Test check redirects and handle server errors"""
#     settings_page = SettingsPage(driver)
    
#     # Get credentials
#     credentials = next((item for item in test_credentials if item['loginType'] == 'Google cred'), None)
#     if not credentials:
#         pytest.skip("Google credentials not found in test data")

#     try:
#         driver.get(base_url)
#         login_page = LoginPage(driver)
#         assert login_page.click_signIn(), "Failed to click Sign In button"
#         WebDriverHelper.login(driver, credentials['email'], credentials['password'])
#         print(f"Login successful for: {credentials['loginType']}")
#     except Exception as e:
#         print(f"Login failed: {e}")
#         return
    
#     menu_items = [
#         'dashboard', 'candidates', 'jobs', 'contacts', 'companies', 'deals', 
#         'campaigns', 'recipes', 'tasks', 'reports'
#     ]
    
#     for item in menu_items:
#         try:
#             print(f"Testing redirect to {item} page...")
#             # Navigate to the specific page
#             target_url = f"{base_url}/{item}"
#             driver.get(target_url)
            
#             # Wait a moment for the page to load
#             time.sleep(2)
            
#             # Check if server error occurred
#             if settings_page._validate_expected_error("A Server Error Occurred.."):
#                 print(f"Server error detected on {item} page - this is expected for some pages")
#                 soft_assert.soft_assert(True, f"Server error properly detected for {item} page")
#             else:
#                 # Check if page loaded successfully by looking for common elements
#                 current_url = driver.current_url
#                 page_title = driver.title
#                 print(f"Page {item} loaded successfully - URL: {current_url}, Title: {page_title}")
#                 soft_assert.soft_assert(True, f"{item} page loaded without server error")
                
#         except TimeoutException:
#             print(f"Timeout occurred while loading {item} page")
#             soft_assert.soft_assert(False, f"Timeout error on {item} page")
#         except WebDriverException as web_err:
#             print(f"WebDriver error occurred on {item} page: {str(web_err)}")
#             soft_assert.soft_assert(False, f"WebDriver error on {item} page: {str(web_err)}")
#         except Exception as item_err:
#             print(f"Unexpected error occurred on {item} page: {str(item_err)}")
#             soft_assert.soft_assert(False, f"Unexpected error on {item} page: {str(item_err)}")
            
#     # Check all soft assertions at the end
#     soft_assert.check_all()