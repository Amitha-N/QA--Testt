"""E2E: Candidate Money custom field — create field, add candidate with value, show column, assert grid."""

import os
import sys
import time
import uuid
from urllib.parse import quote, urlparse

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import (
    NoSuchElementException,
    NoSuchWindowException,
    StaleElementReferenceException,
    TimeoutException,
)

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "..", ".."))
sys.path.insert(0, project_root)

from data.test_data import FakerData
from src.core.driver_factory import remove_beamer_elements
from src.core.logging_config import TestLogger
from src.page_objects.base_page import UserProfile
from src.page_objects.candidates_page import CandidatesPage
from src.page_objects.login_page import LoginPage
from src.page_objects.settings_page import SettingsPage
from src.utils.locator_utils import MoneyMoneyRangeLocators
from tests.helpers.helper_methods import SoftAssert, WebDriverHelper
from tests.helpers.candidate_money_grid import (
    _displayed_money_matches_expected,
    _money_column_matches_entered_value,
    _scroll_candidates_ag_grid_horizontal_to_end,
    _wait_candidates_grid_shows_column_tail,
)

DEFAULT_TIMEOUT = 6
FORM_LOAD_TIMEOUT = 2

# Canonical app host (marketing root is https://recruiter-flow.com/ ; app login is /login).
APP_BASE_URL = "https://recruiter-flow.com"
TEST_EMAIL = "amitha@recruiterflow.com"
TEST_PASSWORD = "Qwerty1@"

# Settings type label (exact). Field **name** is unique per run (see test body).
FIELD_TYPE_MONEY = "Money"
VALUE_MONEY = "-11.12"

def _login_url_for_tenant(tenant_config) -> str:
    """Resolve /login URL from tenant config (avoids wrong host when using -T)."""
    raw = (getattr(tenant_config, "base_url", None) or APP_BASE_URL).rstrip("/")
    raw = str(raw)
    if raw.lower().endswith("/login"):
        return raw
    return f"{raw}/login"


def _wait_for_login_session_ready(driver, timeout: int = 40) -> None:
    """Wait until past /login with a real app shell (URL or profile chrome), not marketing /."""

    def _session_ready(d) -> bool:
        try:
            raw = d.current_url
        except NoSuchWindowException:
            return False
        if isinstance(raw, (bytes, bytearray)):
            surl = raw.decode("utf-8", errors="replace")
        else:
            surl = str(raw or "")
        u = surl.lower()
        p = urlparse(surl).path.rstrip("/")
        if p == "/login" or u.rstrip("/").endswith("/login"):
            return False
        if any(
            frag in u
            for frag in ("/candidates", "/prospect", "/dashboard", "/jobs")
        ):
            return True
        try:
            els = d.find_elements(
                By.XPATH, "//div[contains(@class,'user-img-first-letter')]"
            )
            return bool(els) and els[0].is_displayed()
        except (NoSuchWindowException, StaleElementReferenceException):
            return False

    try:
        WebDriverWait(driver, timeout).until(_session_ready)
    except TimeoutException:
        try:
            cur = driver.current_url
        except Exception:
            cur = "(browser window closed or unavailable)"
        pytest.fail(
            f"Login did not reach an authenticated shell within {timeout}s "
            f"(URL={cur!r}). Check credentials, captcha, MFA, or multiple-login flow."
        )
    try:
        WebDriverWait(driver, min(timeout, 2)).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
    except (TimeoutException, NoSuchWindowException):
        pass


def _click_multiple_logins_proceed_if_present(driver, timeout: int = 4) -> None:
    """Dismiss 'Multiple Logins Detected' by clicking Proceed when that modal appears."""
    try:
        btn = WebDriverWait(driver, timeout).until(
            EC.element_to_be_clickable(MoneyMoneyRangeLocators.MULTIPLE_LOGINS_PROCEED)
        )
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
        try:
            btn.click()
        except Exception:
            driver.execute_script("arguments[0].click();", btn)
        time.sleep(0.02)
        try:
            handles = driver.window_handles
            if len(handles) > 1:
                driver.switch_to.window(handles[-1])
        except Exception:
            pass
    except TimeoutException:
        pass


def _maybe_refresh_grid_for_new_column(driver, base: str, email: str, field_tail: str) -> None:
    """New columns can lag; optional reload + wait for header tail (hex suffix)."""
    if len(field_tail) < 6:
        return
    try:
        driver.refresh()
        WebDriverWait(driver, 10).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
        driver.get(f"{base}/candidates?q={quote(email)}")
        WebDriverWait(driver, 10).until(
            EC.any_of(
                EC.url_contains("/candidates"),
                EC.url_contains("/prospect"),
            )
        )
        WebDriverWait(driver, 10).until(
            lambda d: len(d.find_elements(By.CSS_SELECTOR, "div.ag-row")) > 0
        )
        _wait_candidates_grid_shows_column_tail(driver, field_tail)
        _scroll_candidates_ag_grid_horizontal_to_end(driver)
    except TimeoutException:
        pass


@pytest.fixture
def soft_assert():
    return SoftAssert()


class _CandidateMoneySettingsPage(SettingsPage):
    """Extends SettingsPage: decimal/negative toggles for Candidate **Money** fields."""

    def _enable_decimal_and_negative_toggles(self) -> bool:
        try:
            for loc in (
                MoneyMoneyRangeLocators.LABEL_ALLOW_DECIMAL,
                MoneyMoneyRangeLocators.LABEL_ALLOW_NEGATIVE,
            ):
                label = WebDriverWait(self.driver, 3).until(
                    EC.presence_of_element_located(loc)
                )
                self.driver.execute_script(
                    "arguments[0].scrollIntoView({block: 'center'});", label
                )
                cb = None
                try:
                    cb = label.find_element(By.XPATH, ".//input[@type='checkbox']")
                except NoSuchElementException:
                    try:
                        cb = label.find_element(
                            By.XPATH, "./preceding-sibling::input[@type='checkbox']"
                        )
                    except NoSuchElementException:
                        cb = label.find_element(
                            By.XPATH, "./../input[@type='checkbox']"
                        )
                if not cb.is_selected():
                    try:
                        label.click()
                    except Exception:
                        self.driver.execute_script("arguments[0].click();", cb)
            return True
        except Exception as exc:
            self.logger.error("Decimal/negative toggles failed: %s", exc)
            self.take_screenshot("money_cf_toggles_failed.png")
            return False

    def create_candidate_money_field(
        self, field_name: str, field_type: str, category_name: str
    ) -> bool:
        self.logger.info(
            f"Creating Candidate field {field_name!r} type={field_type!r} "
            f"category={category_name!r}"
        )
        try:
            self._ensure_clean_state()
            self._navigate_to_custom_fields()
            self._select_entity_tab("Candidate")
            self._close_existing_forms()

            create_btn = self.get_create_button_locator("Candidate")
            self._fast_click_if_available(create_btn, "Create Candidate field button")
            self._fill_field_name(field_name)
            if not self._select_field_type(field_type):
                return False
            if not self._handle_field_options(field_type, None):
                return False
            try:
                overlay = self.driver.find_element(By.CSS_SELECTOR, ".css-1kfdb0e")
                self.driver.execute_script("arguments[0].remove();", overlay)
            except Exception:
                pass

            if not self._enable_decimal_and_negative_toggles():
                return False

            if category_name:
                assert self.create_custom_field_category(
                    category_name
                ), f"Failed to create/select category: {category_name}"

            try:
                root = self.driver.find_element(By.ID, "rfCustomFieldEditMode")
                self.driver.execute_script(
                    "arguments[0].scrollIntoView({block: 'end'});", root
                )
            except Exception:
                pass

            return self._submit_form_and_validate(None, field_name)
        except Exception as exc:
            self.logger.error("create_candidate_money_field failed: %s", exc)
            self.take_screenshot("create_candidate_money_field_error.png")
            return False


class Test_MoneyAndMoneyRange:
    def test_money_and_money_range_candidate_flow(
        self, driver, soft_assert, tenant_config
    ):
        logger = TestLogger()
        faker = FakerData()
        first_name = faker.get_unique_first_name()
        last_name = faker.get_unique_last_name()
        email = faker.get_email()
        category_name = f"Automated_money_cf_{int(time.time())}"
        main_window = None
        cleanup_custom_fields = False
        field_name_money = None

        settings_page = _CandidateMoneySettingsPage(driver)
        home_page = UserProfile(driver)

        try:
            main_window = driver.current_window_handle

            driver.get(_login_url_for_tenant(tenant_config))
            login_page = LoginPage(driver)
            # /login shows the email/password form directly — no marketing "Sign In" step
            assert login_page.login(
                TEST_EMAIL, TEST_PASSWORD, click_sign_in_first=False
            ), "Login failed"
            _click_multiple_logins_proceed_if_present(driver, timeout=4)
            _wait_for_login_session_ready(driver, timeout=40)

            origin = urlparse(driver.current_url)
            base = f"{origin.scheme}://{origin.netloc}".rstrip("/")
            cur = driver.current_url.lower()
            if "/candidates" not in cur and "/prospect" not in cur:
                driver.get(f"{base}/candidates")
            WebDriverWait(driver, 4).until(
                EC.any_of(
                    EC.title_contains("Candidates"),
                    EC.url_contains("/candidates"),
                    EC.url_contains("/prospect"),
                )
            )
            # Header cluster after route (same shell as post-login wait).
            try:
                WebDriverWait(driver, 4).until(
                    EC.any_of(
                        EC.presence_of_element_located(
                            (
                                By.CSS_SELECTOR,
                                ".alert-settings-and-user-icon-container",
                            )
                        ),
                        EC.presence_of_element_located(
                            (By.CSS_SELECTOR, "a.settings-icon")
                        ),
                        EC.presence_of_element_located(
                            (By.XPATH, "//div[contains(@class,'user-img-first-letter')]")
                        ),
                    )
                )
            except TimeoutException as exc:
                on_login = "/login" in driver.current_url.lower()
                pytest.fail(
                    "Candidates view did not show authenticated header. "
                    + (
                        "Still on /login — session rejected or expired."
                        if on_login
                        else "Inspect DOM / role for this tenant."
                    )
                    + f" URL={driver.current_url!r}. {exc}"
                )

            cleanup_custom_fields = True

            uid = uuid.uuid4().hex[:8]
            field_name_money = f"Money auto {uid}"

            # Settings → Custom fields via sidebar (gear + Custom fields), not direct URL.
            settings_page._navigate_to_custom_fields()

            assert settings_page.create_candidate_money_field(
                field_name_money, FIELD_TYPE_MONEY, category_name
            ), f"Failed to create field {field_name_money!r}"

            # Candidates list
            assert home_page.validate_side_menu(2, "Candidates"), "Failed to open Candidates"

            assert home_page.click_and_validate_button(
                home_page.CREATE_CANDIDATES_BUTTON,
                "+ Candidate",
                "Create Candidate Button",
            ), "Failed to click + Candidate"
            assert WebDriverHelper.switch_to_window_by_title(
                driver, "Add candidate", 6
            ), "Failed to switch to Add candidate window"

            candidate_page = CandidatesPage(driver)
            WebDriverWait(driver, DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(candidate_page.FIRST_NAME_FIELD)
            )
            WebDriverWait(driver, FORM_LOAD_TIMEOUT).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )
            remove_beamer_elements(driver)
            time.sleep(0.1)

            assert candidate_page.validate_and_fill_field(
                candidate_page.FIRST_NAME_FIELD, first_name
            ), "Failed first name"
            assert candidate_page.validate_and_fill_field(
                candidate_page.LAST_NAME_FIELD, last_name
            ), "Failed last name"
            assert candidate_page.validate_and_fill_field(
                candidate_page.EMAIL_FIELD, email
            ), "Failed email"
            assert candidate_page.validate_and_fill_field(
                candidate_page.PHONE_FIELD, str(faker.get_phone_number())
            ), "Failed phone"

            assert candidate_page.select_assign_to_job_first_option(), (
                "Assign to job (first option) failed — tenant may have no open jobs"
            )
            assert candidate_page.show_add_candidate_custom_fields_section(), (
                "Show custom fields on add-candidate form failed"
            )
            assert candidate_page.fill_add_candidate_custom_field_money_by_title(
                field_name_money, VALUE_MONEY
            ), "Fill Money custom field on add form failed"

            assert candidate_page.click_and_validate_button(
                candidate_page.CREATE_BUTTON,
                "Create candidate",
                "Create Candidate Button",
            ), "Create candidate failed"
            try:
                WebDriverWait(driver, 3).until(
                    EC.presence_of_element_located(candidate_page.EMAIL_TAB_BUTTON)
                )
            except TimeoutException:
                WebDriverWait(driver, 7).until(
                    lambda d: "/candidate" in d.current_url or "/prospect" in d.current_url
                )

            for handle in driver.window_handles:
                if handle != main_window:
                    driver.switch_to.window(handle)
                    driver.close()
            driver.switch_to.window(main_window)

            driver.get(f"{base}/candidates?q={quote(email)}")
            WebDriverWait(driver, DEFAULT_TIMEOUT).until(
                EC.any_of(
                    EC.url_contains("/candidates"),
                    EC.url_contains("/prospect"),
                )
            )
            WebDriverWait(driver, DEFAULT_TIMEOUT).until(
                lambda d: len(d.find_elements(By.XPATH, "//div[@role='row']")) > 0
            )

            assert candidate_page.open_candidates_edit_columns_modal(), (
                "Edit columns (columns icon) did not open"
            )
            assert candidate_page.edit_columns_search_field_name_and_save(
                field_name_money
            ), (
                "Edit columns: search field name and Save failed"
            )

            WebDriverWait(driver, 10).until(
                lambda d: len(d.find_elements(By.CSS_SELECTOR, "div.ag-header-cell")) > 0
            )
            _scroll_candidates_ag_grid_horizontal_to_end(driver)

            field_tail = field_name_money.strip().split()[-1].lower()
            _maybe_refresh_grid_for_new_column(driver, base, email, field_tail)

            money_check = _money_column_matches_entered_value(
                driver,
                email,
                field_name_money,
                VALUE_MONEY,
                row_hint=f"{first_name} {last_name}",
                timeout=22,
            )
            assert money_check["ok"], (
                f"Money column {field_name_money!r}: UI should show entered value "
                f"{VALUE_MONEY!r} for {email!r}. "
                f"cell_text={money_check.get('cell_text')!r}. "
                f"{money_check.get('detail', '')}"
            )

            cell_raw = (money_check.get("cell_text") or "").strip()
            if cell_raw:
                assert _displayed_money_matches_expected(cell_raw, VALUE_MONEY), (
                    f"Column {field_name_money!r}: displayed {cell_raw!r} must match "
                    f"entered {VALUE_MONEY!r}"
                )

            src = f"cell={cell_raw!r}" if cell_raw else "row/fallback"
            pass_msg = f"PASS: {field_name_money!r} shows {VALUE_MONEY!r} ({src})"
            print(pass_msg)
            logger.info(pass_msg)
            logger.info(
                f"Money flow detail: column={field_name_money!r} "
                f"cell_text={money_check.get('cell_text')!r} "
                f"{money_check.get('detail') or ''}"
            )

        except AssertionError as exc:
            logger.error(f"Test failed: {exc}")
            home_page.take_screenshot("money_money_range_test_failed.png")
            raise
        except Exception as exc:
            logger.error(f"Unexpected error: {exc}")
            home_page.take_screenshot("money_money_range_test_error.png")
            raise
        finally:
            soft_assert.check_all()
            if cleanup_custom_fields and field_name_money:
                try:
                    settings_page._navigate_to_custom_fields()
                    settings_page._select_entity_tab("Candidate")
                    for fname in (field_name_money,):
                        try:
                            settings_page.delete_custom_field(fname, category_name)
                            driver.refresh()
                            time.sleep(0.03)
                        except Exception:
                            pass
                except Exception:
                    pass
            if main_window and main_window in driver.window_handles:
                driver.switch_to.window(main_window)
