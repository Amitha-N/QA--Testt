"""
E2E: **Candidate** custom field **Money** (decimals / negatives),
settings (Candidate tab), add candidate (assign job + inline CF + create),
open **Candidates** list, **Edit columns** → search the new field → **Save**,
then assert the **entered Money value** appears in the grid for that candidate.
"""

import os
import re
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

DEFAULT_TIMEOUT = 6
FORM_LOAD_TIMEOUT = 2
QUICK_TIMEOUT = 2

# Canonical app host (marketing root is https://recruiter-flow.com/ ; app login is /login).
APP_BASE_URL = "https://recruiter-flow.com"
LOGIN_URL = f"{APP_BASE_URL}/login"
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
    """
    Wait until the SPA has left /login and exposed an authenticated shell.

    Navigating to /candidates immediately after clicking Sign in races the
    auth handshake; the next API call can 401 and show "You have been logged out".

    We cannot treat ``path != "/login"`` alone as success: e.g. ``/`` (marketing)
    would pass while the app shell is still absent.
    """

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


def _norm_table_blob(text: str) -> str:
    """Collapse whitespace; strip common currency symbols for substring checks."""
    t = text.replace("\u2013", "-").replace("\u2014", "-")
    t = re.sub(r"\s+", " ", t.strip())
    t = re.sub(r"[\$,€£]", "", t)
    return t


def _displayed_money_matches_expected(cell_text: str, expected: str) -> bool:
    """True if normalized cell text shows the same monetary value as ``expected``."""
    disp = _norm_table_blob(cell_text or "")
    exp = _norm_table_blob(expected)
    if exp in disp:
        return True
    if exp.startswith("-"):
        core = exp[1:].strip()
        if core and f"({core})" in disp.replace(" ", ""):
            return True
    return False


# Candidates list uses AG Grid (see sequences_list_page). Read the custom Money column by header.
_AG_READ_CUSTOM_FIELD_CELL_JS = r"""
    var fieldName = arguments[0], email = arguments[1];
    var em = (email || '').trim().toLowerCase();
    var root = document.querySelector('.ag-root-wrapper')
        || document.querySelector('.ag-root')
        || document.body;
    var headers = Array.prototype.slice.call(
        root.querySelectorAll(
            '.ag-header-row .ag-header-cell, div.ag-header-cell[role="columnheader"], div.ag-header-cell'
        )
    );
    var fn = (fieldName || '').trim().toLowerCase();
    var tail = fn.split(/\s+/).filter(function (x) { return x.length >= 4; }).pop() || '';
    var bestIdx = -1;
    var bestScore = -1;
    var i, t, score;
    for (i = 0; i < headers.length; i++) {
        t = (headers[i].innerText || '').replace(/\s+/g, ' ').trim().toLowerCase();
        if (!t) continue;
        score = 0;
        if (t === fn) {
            score = 10000 + t.length;
        } else if (fn.indexOf(t) === 0 || fn.indexOf(' ' + t) !== -1) {
            score = 1000 + t.length;
        } else if (fn.indexOf(t) !== -1) {
            score = 500 + t.length;
        } else if (t.indexOf(fn) !== -1) {
            score = 100 + t.length;
        }
        if (tail && t.indexOf(tail) !== -1) {
            score = Math.max(score, 800 + tail.length);
        }
        if (score > bestScore) {
            bestScore = score;
            bestIdx = i;
        }
    }
    var colId = null;
    var headerIdx = -1;
    if (bestIdx >= 0 && bestScore > 0) {
        colId = headers[bestIdx].getAttribute('col-id');
        headerIdx = bestIdx;
    }
    var rowCandidates = Array.prototype.slice.call(
        root.querySelectorAll(
            '.ag-center-cols-container .ag-row, .ag-body-viewport .ag-row, div.ag-row'
        )
    );
    var seen = {};
    var rows = [];
    for (i = 0; i < rowCandidates.length; i++) {
        var r = rowCandidates[i];
        if (r.classList.contains('ag-header-row')) continue;
        var rt = (r.innerText || '').toLowerCase();
        if (rt.indexOf(em) === -1) continue;
        var rid = r.getAttribute('row-id') || r.getAttribute('row-index') || String(i);
        if (seen[rid]) continue;
        seen[rid] = true;
        rows.push(r);
    }
    if (!rows.length) {
        return {
            cellText: null,
            err: 'no_row',
            dbg: { nHeaders: headers.length, nRowCandidates: rowCandidates.length, em: em }
        };
    }
    var row = rows[0];
    var txt = null;
    if (colId) {
        var nodes = row.querySelectorAll('[col-id]');
        for (var j = 0; j < nodes.length; j++) {
            if (nodes[j].getAttribute('col-id') === colId) {
                txt = (nodes[j].innerText || '').trim();
                break;
            }
        }
    }
    if (!txt && headerIdx >= 0) {
        var cells = row.querySelectorAll('div.ag-cell[role="gridcell"], div.ag-cell');
        if (cells[headerIdx]) {
            txt = (cells[headerIdx].innerText || '').trim();
        }
    }
    if (!txt) {
        return {
            cellText: null,
            err: headerIdx < 0 ? 'no_header' : 'no_cell',
            dbg: {
                colId: colId,
                headerIdx: headerIdx,
                nCells: row.querySelectorAll('div.ag-cell').length
            }
        };
    }
    return { cellText: txt, err: null, dbg: null };
"""


def _money_column_matches_entered_value(
    driver, email: str, field_column_title: str, expected: str, timeout: int = 20
) -> dict:
    """
    Poll the candidates AG Grid: column header ~ ``field_column_title``, row ~ ``email``,
    cell text must match ``expected`` (normalized).

    Returns ``{"ok": bool, "cell_text": str|None, "detail": str}`` for assertions / logging.
    """
    last_cell: str | None = None
    res: dict | None = None
    end = time.time() + timeout
    refreshed = False
    start_ts = time.time()
    while time.time() < end:
        try:
            res = driver.execute_script(
                _AG_READ_CUSTOM_FIELD_CELL_JS, field_column_title, email
            )
        except Exception:
            res = None
        if isinstance(res, dict) and res.get("cellText"):
            last_cell = res["cellText"]
            if _displayed_money_matches_expected(last_cell, expected):
                return {"ok": True, "cell_text": last_cell, "detail": ""}
        elif (
            not refreshed
            and (time.time() - start_ts) > timeout / 2
            and isinstance(res, dict)
            and res.get("err") == "no_row"
        ):
            try:
                driver.refresh()
                WebDriverWait(driver, 8).until(
                    lambda d: d.execute_script("return document.readyState") == "complete"
                )
                WebDriverWait(driver, 8).until(
                    lambda d: len(d.find_elements(By.CSS_SELECTOR, "div.ag-row")) > 0
                )
                refreshed = True
            except Exception:
                pass
        time.sleep(0.12)
    detail_parts = []
    if isinstance(res, dict):
        if res.get("err"):
            detail_parts.append(f"grid_script_err={res.get('err')!r}")
        if res.get("dbg") is not None:
            detail_parts.append(f"grid_script_dbg={res.get('dbg')!r}")
    if last_cell is None and isinstance(res, dict) and res.get("cellText"):
        last_cell = res.get("cellText")
    if last_cell:
        detail_parts.append(f"last_cell={last_cell!r}")
    if _money_value_visible_in_candidate_row(driver, email, expected, timeout=4):
        return {
            "ok": True,
            "cell_text": last_cell,
            "detail": " (matched via row text fallback)",
        }
    return {
        "ok": False,
        "cell_text": last_cell,
        "detail": "; ".join(detail_parts) if detail_parts else "no_cell_read",
    }


def _money_value_visible_in_candidate_row(
    driver, row_fragment: str, expected: str, timeout: int = 12
) -> bool:
    """
    Fallback: true if some ``div[@role='row']`` that contains ``row_fragment`` (e.g. email)
    also shows ``expected`` (e.g. ``-11.12``), allowing minor formatting noise.
    """
    safe = (row_fragment or "").replace("\\", "\\\\").replace('"', '\\"')
    exp = _norm_table_blob(expected)
    end = time.time() + timeout
    while time.time() < end:
        try:
            row = driver.find_element(
                By.XPATH,
                f"//div[@role='row'][contains(.,\"{safe}\")]",
            )
            blob = _norm_table_blob(row.text)
            if exp in blob:
                return True
            if exp.startswith("-"):
                core = exp[1:].strip()
                if core and f"({core})" in blob.replace(" ", ""):
                    return True
        except NoSuchElementException:
            pass
        time.sleep(0.04)
    return False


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
            "Creating Candidate field %r type=%r category=%r",
            field_name,
            field_type,
            category_name,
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
    """Candidate **Money** custom field validation."""

    def test_money_and_money_range_candidate_flow(
        self, driver, soft_assert, tenant_config
    ):
        """Login, Money CF, add form → create, edit columns to show field, assert grid value."""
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

            first_name_loc = (By.XPATH, "//*[@class='first-name-container']/input")
            last_name_loc = (By.XPATH, "//*[@class='last-name-container']/input")
            email_loc = (By.XPATH, "//*[@class='common-email-input-container']/input")
            phone_loc = (By.XPATH, "//*[@class='common-phone-input-container']/div/input")

            assert candidate_page.validate_and_fill_field(first_name_loc, first_name), (
                "Failed first name"
            )
            assert candidate_page.validate_and_fill_field(last_name_loc, last_name), (
                "Failed last name"
            )
            assert candidate_page.validate_and_fill_field(email_loc, email), "Failed email"
            assert candidate_page.validate_and_fill_field(
                phone_loc, str(faker.get_phone_number())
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

            money_check = _money_column_matches_entered_value(
                driver,
                email,
                field_name_money,
                VALUE_MONEY,
                timeout=22,
            )
            assert money_check["ok"], (
                f"Money column {field_name_money!r}: UI should show entered value "
                f"{VALUE_MONEY!r} for {email!r}. "
                f"cell_text={money_check.get('cell_text')!r}. "
                f"{money_check.get('detail', '')}"
            )

            logger.info(
                "Candidate Money flow: column %r shows %r (entered %r)%s",
                field_name_money,
                money_check.get("cell_text"),
                VALUE_MONEY,
                money_check.get("detail") or "",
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
