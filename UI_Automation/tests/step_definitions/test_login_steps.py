"""
Step definitions for login.feature
Uses pytest-bdd to bind Gherkin steps to Selenium actions.
"""
import pytest
from pytest_bdd import given, when, then, scenarios, parsers
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

from page_objects.login_page import LoginPage
from page_objects.base_page import UserProfile
from test_data import base_url

# Link this module to the feature file
scenarios("../features/login.feature")


# ──────────────────────────────────────────────────────────────────────────────
# Background / Pre-condition steps
# ──────────────────────────────────────────────────────────────────────────────

@given("the user is on the RecruiterFlow home page")
def navigate_to_home_page(driver):
    """Open the RecruiterFlow base URL before each scenario."""
    driver.get(base_url)
    driver.implicitly_wait(10)


@given(parsers.parse('the user is logged in as "{email}" with password "{password}"'))
def user_already_logged_in(driver, email, password):
    """Pre-condition: perform a full login so the scenario can start from an authenticated state."""
    driver.get(base_url)
    page = LoginPage(driver)
    page.login(email, password)


# ──────────────────────────────────────────────────────────────────────────────
# When – user actions
# ──────────────────────────────────────────────────────────────────────────────

@when("the user clicks the Sign In button")
def click_sign_in_button(driver):
    """Navigate directly to the login page."""
    driver.get("https://recruiterflow.com/login")
    driver.implicitly_wait(10)


@when(parsers.re(r'the user enters email "(?P<email>[^"]*)"'))
def enter_email(login_page, email):
    """Type an email address into the email input.  An empty string is skipped so
    we can test the browser's built-in required-field validation."""
    if email:
        login_page.enter_email(email)


@when(parsers.re(r'the user enters password "(?P<password>[^"]*)"'))
def enter_password(login_page, password):
    """Type a password into the password input.  An empty string is skipped for
    the same reason as above."""
    if password:
        login_page.enter_password(password)


@when("the user submits the login form")
def submit_login_form(login_page):
    """Click the Login / Sign-in submit button."""
    login_page.click_login()


@when("the user clicks the logout button")
def click_logout_button(login_page):
    """Click the user-profile avatar and then the Logout menu item."""
    login_page.logout()


# ──────────────────────────────────────────────────────────────────────────────
# Then – assertions
# ──────────────────────────────────────────────────────────────────────────────

@then("the user should be logged in successfully")
def verify_login_success(driver, login_page):
    """Dismiss multiple-logins modal if present, then assert the URL left the login page."""
    login_page.handle_multiple_logins_modal(timeout=5)
    try:
        WebDriverWait(driver, 20).until(
            lambda d: "login" not in d.current_url.lower()
        )
    except TimeoutException:
        pass  # Fall through to assertion for a clear message
    assert "login" not in driver.current_url.lower(), (
        f"Login assertion failed: URL still contains 'login' after submitting valid credentials. "
        f"Current URL: {driver.current_url}"
    )


@then("the user should see a login error message")
def verify_login_error_shown(login_page):
    """Assert the 'Incorrect email/password' snackbar is shown."""
    expected = "Incorrect email/password. Unable to log you in"
    snackbar_text = login_page.get_error_snackbar_text()
    assert snackbar_text is not None, (
        "Expected an error snackbar but none appeared after submitting invalid credentials."
    )
    assert expected.lower() in snackbar_text.lower(), (
        f"Snackbar text mismatch. Expected to contain: '{expected}'. Got: '{snackbar_text}'"
    )


@then("the login form should show a validation error")
def verify_form_validation_error(driver):
    """Assert that blank-field submission keeps the user on the login/sign-in page."""
    current_url = driver.current_url.lower()
    still_on_auth_page = any(keyword in current_url for keyword in ("login", "signin", "sign-in", base_url.rstrip("/")))
    assert still_on_auth_page, (
        f"Expected a validation error to block login, but the page navigated to: {driver.current_url}"
    )


@then("the user should be redirected to the home page")
def verify_redirect_to_home(driver):
    """Assert that after logout the browser lands back on the public home page."""
    try:
        WebDriverWait(driver, 15).until(
            lambda d: base_url.rstrip("/") in d.current_url
                      or any(k in d.current_url.lower() for k in ("login", "signin", "home"))
        )
    except TimeoutException:
        pass  # Fall through to the assertion below for a clear failure message

    current_url = driver.current_url
    assert base_url.rstrip("/") in current_url or any(
        k in current_url.lower() for k in ("login", "signin", "home")
    ), f"Expected home/login page after logout, but got: {current_url}"
