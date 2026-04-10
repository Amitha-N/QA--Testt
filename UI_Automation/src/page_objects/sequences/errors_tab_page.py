"""
Errors Tab Page Object.

Covers MCS-227 to MCS-266 (Error tabs module):
  - Empty state  (MCS-227)
  - Errors table columns  (MCS-228 – MCS-229)
  - Error type display  (MCS-230 – MCS-232)
  - Error detail panel  (MCS-233 – MCS-241)
  - Row actions: retry, dismiss, mark-as-resolved  (MCS-242 – MCS-248)
  - Bulk selection and bulk actions  (MCS-249 – MCS-255)
  - Filters  (MCS-256 – MCS-260)
  - Pagination  (MCS-261 – MCS-266)
"""

import logging
from typing import List

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from src.page_objects.base_page import UserProfile
from src.page_objects.utils import SeleniumHelpers

logger = logging.getLogger(__name__)


class ErrorsTabPage(UserProfile):
    """
    Page Object for the Errors tab within a sequence detail view.

    Assumes the caller has already navigated to the sequence detail and
    clicked the 'Errors' tab.

    Usage::

        errors = ErrorsTabPage(driver)
        errors.wait_for_tab_load()
        count = errors.get_error_count()
        errors.open_error_detail_panel("John Doe")
    """

    # ──────────────────────────────────────────────────────────────────────
    # TAB PANEL / EMPTY STATE  (MCS-227)
    # ──────────────────────────────────────────────────────────────────────
    TAB_PANEL       = (By.CSS_SELECTOR,
        "[data-testid='errors-panel'], .errors-tab, [role='tabpanel']"
    )
    EMPTY_STATE     = (By.CSS_SELECTOR,
        "[data-testid='errors-empty'], .errors-empty-state"
    )
    EMPTY_STATE_MSG = (By.XPATH,
        "//*[contains(normalize-space(),'No errors found') "
        "or contains(normalize-space(),'no errors')]"
    )

    # ──────────────────────────────────────────────────────────────────────
    # ERRORS TABLE  (MCS-228 – MCS-232)
    # ──────────────────────────────────────────────────────────────────────
    TABLE_HEADER_CELLS  = (By.CSS_SELECTOR,
        "[data-testid='errors-table'] thead th, .errors-table thead th"
    )
    TABLE_ROWS          = (By.CSS_SELECTOR,
        "[data-testid='errors-table'] tbody tr, .errors-table tbody tr"
    )
    ERROR_TYPE_CELLS    = (By.CSS_SELECTOR,
        "td[data-col='error_type'], tbody tr td:nth-child(2), "
        "[data-testid='error-type-cell']"
    )
    SELECT_ALL_CHECKBOX = (By.CSS_SELECTOR,
        "[data-testid='errors-table'] thead input[type='checkbox']"
    )
    ROW_CHECKBOX        = (By.CSS_SELECTOR,
        "[data-testid='errors-table'] tbody tr input[type='checkbox']"
    )
    ERROR_COUNT_BADGE   = (By.CSS_SELECTOR,
        "[data-testid='errors-count'], .errors-count, .tab-count"
    )

    EXPECTED_COLUMNS = ["Recipient Name", "Error Type", "Step", "Date/Time", "Actions"]
    KNOWN_ERROR_TYPES = [
        "Email Bounce", "Invalid Email", "LinkedIn Not Connected",
        "No Phone", "Mailbox Full", "Unsubscribed",
    ]

    # ──────────────────────────────────────────────────────────────────────
    # ERROR DETAIL PANEL  (MCS-233 – MCS-241)
    # ──────────────────────────────────────────────────────────────────────
    DETAIL_PANEL           = (By.CSS_SELECTOR,
        "[data-testid='error-detail-panel'], .error-detail-panel, .error-detail-drawer"
    )
    DETAIL_RECIPIENT_NAME  = (By.CSS_SELECTOR,
        "[data-testid='detail-recipient-name'], .detail-name"
    )
    DETAIL_ERROR_TYPE      = (By.CSS_SELECTOR,
        "[data-testid='detail-error-type'], .detail-error-type"
    )
    DETAIL_STEP_INFO       = (By.CSS_SELECTOR,
        "[data-testid='detail-step'], .detail-step"
    )
    DETAIL_TIMESTAMP       = (By.CSS_SELECTOR,
        "[data-testid='detail-timestamp'], .detail-date"
    )
    DETAIL_CLOSE_BTN       = (By.CSS_SELECTOR,
        "[data-testid='detail-close'], .detail-panel-close, button[aria-label='Close panel']"
    )

    # ──────────────────────────────────────────────────────────────────────
    # ROW ACTIONS  (MCS-242 – MCS-248)
    # ──────────────────────────────────────────────────────────────────────
    ROW_ACTIONS_TRIGGER  = (By.CSS_SELECTOR,
        "tbody tr td:last-child button, [data-testid='error-row-actions']"
    )
    ACTION_RETRY         = (By.XPATH,
        "//li[normalize-space()='Retry'] | //button[normalize-space()='Retry']"
    )
    ACTION_DISMISS       = (By.XPATH,
        "//li[normalize-space()='Dismiss'] | //button[normalize-space()='Dismiss']"
    )
    ACTION_MARK_RESOLVED = (By.XPATH,
        "//li[normalize-space()='Mark as Resolved'] | //button[normalize-space()='Mark as Resolved']"
    )
    ACTION_VIEW_PROFILE  = (By.XPATH,
        "//li[normalize-space()='View Profile'] | //button[normalize-space()='View Profile']"
    )
    CONFIRM_ACTION_BTN   = (By.XPATH,
        "//*[@role='dialog']//button[normalize-space()='Confirm' "
        "or normalize-space()='Dismiss' or normalize-space()='Retry']"
    )

    # ──────────────────────────────────────────────────────────────────────
    # BULK ACTIONS  (MCS-249 – MCS-255)
    # ──────────────────────────────────────────────────────────────────────
    BULK_ACTION_BAR     = (By.CSS_SELECTOR,
        "[data-testid='bulk-action-bar'], .bulk-actions-bar"
    )
    BULK_SELECTED_COUNT = (By.CSS_SELECTOR,
        "[data-testid='bulk-count'], .bulk-selected-count"
    )
    BULK_RETRY_BTN      = (By.XPATH, "//button[normalize-space()='Retry Selected']")
    BULK_DISMISS_BTN    = (By.XPATH,
        "//button[normalize-space()='Dismiss Selected' or normalize-space()='Dismiss All']"
    )
    BULK_CONFIRM_BTN    = (By.XPATH,
        "//*[@role='dialog']//button[normalize-space()='Confirm' or normalize-space()='Dismiss']"
    )

    # ──────────────────────────────────────────────────────────────────────
    # FILTERS  (MCS-256 – MCS-260)
    # ──────────────────────────────────────────────────────────────────────
    FILTER_ERROR_TYPE_DD = (By.CSS_SELECTOR,
        "[data-testid='filter-error-type'], select[name='filter_error'], "
        "[aria-label*='Filter by error type' i]"
    )
    FILTER_STEP_DD       = (By.CSS_SELECTOR,
        "[data-testid='filter-step'], select[name='filter_step']"
    )
    ACTIVE_FILTER_CHIPS  = (By.CSS_SELECTOR, ".filter-chip, [data-testid='filter-chip']")
    FILTER_CLEAR_BTN     = (By.XPATH,
        "//button[normalize-space()='Clear Filters' or normalize-space()='Reset']"
    )

    # ──────────────────────────────────────────────────────────────────────
    # PAGINATION  (MCS-261 – MCS-266)
    # ──────────────────────────────────────────────────────────────────────
    PAGINATION_NEXT = (By.XPATH, "//button[@aria-label='Next page' or normalize-space()='Next']")
    PAGINATION_PREV = (By.XPATH, "//button[@aria-label='Previous page' or normalize-space()='Previous']")
    PAGINATION_INFO = (By.CSS_SELECTOR, ".pagination-info, [data-testid='pagination-info']")

    # ──────────────────────────────────────────────────────────────────────
    # INIT
    # ──────────────────────────────────────────────────────────────────────
    def __init__(self, driver):
        super().__init__(driver)
        self.helpers = SeleniumHelpers(driver)
        self.wait = WebDriverWait(driver, self.DEFAULT_TIMEOUT)

    # ══════════════════════════════════════════════════════════════════════
    # TAB LOAD
    # ══════════════════════════════════════════════════════════════════════

    def wait_for_tab_load(self, timeout: int = None) -> bool:
        """Wait for the Errors tab panel to be visible."""
        t = timeout or self.DEFAULT_TIMEOUT
        try:
            WebDriverWait(self.driver, t).until(
                EC.presence_of_element_located(self.TAB_PANEL)
            )
            logger.info("✅ Errors tab loaded")
            return True
        except TimeoutException:
            logger.error("❌ Errors tab panel not found")
            return False

    # ══════════════════════════════════════════════════════════════════════
    # EMPTY STATE  (MCS-227)
    # ══════════════════════════════════════════════════════════════════════

    def is_empty_state_visible(self) -> bool:
        """Return True if 'No errors found' is displayed."""
        return self.helpers.is_element_present(self.EMPTY_STATE, timeout=3)

    def get_empty_state_message(self) -> str:
        """Return the empty-state message text."""
        try:
            return WebDriverWait(self.driver, 4).until(
                EC.visibility_of_element_located(self.EMPTY_STATE_MSG)
            ).text.strip()
        except TimeoutException:
            return ""

    # ══════════════════════════════════════════════════════════════════════
    # TABLE  (MCS-228 – MCS-232)
    # ══════════════════════════════════════════════════════════════════════

    def get_table_column_headers(self) -> List[str]:
        """Return list of visible column header texts."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.presence_of_all_elements_located(self.TABLE_HEADER_CELLS)
            )
            cells = self.driver.find_elements(*self.TABLE_HEADER_CELLS)
            return [c.text.strip() for c in cells if c.text.strip()]
        except TimeoutException:
            return []

    def get_error_row_count(self) -> int:
        """Return the number of error rows in the table."""
        try:
            return len(self.driver.find_elements(*self.TABLE_ROWS))
        except Exception:
            return 0

    def get_error_count_from_badge(self) -> int:
        """Return integer from the errors count badge/header."""
        try:
            text = self.wait_for_element(self.ERROR_COUNT_BADGE).text.strip()
            return int("".join(filter(str.isdigit, text))) if text else 0
        except (TimeoutException, ValueError):
            return 0

    def get_error_types_in_table(self) -> List[str]:
        """Return list of all error type values shown in the error-type column."""
        try:
            cells = self.driver.find_elements(*self.ERROR_TYPE_CELLS)
            return [c.text.strip() for c in cells if c.text.strip()]
        except Exception:
            return []

    def get_error_type_for_recipient(self, recipient_name: str) -> str:
        """Return the error type text for a specific recipient row."""
        try:
            locator = (By.XPATH,
                f"//tbody//tr[contains(.,'{recipient_name}')]"
                f"//td[contains(@data-col,'error') or position()=2]"
            )
            cell = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.presence_of_element_located(locator)
            )
            return cell.text.strip()
        except TimeoutException:
            return ""

    # ══════════════════════════════════════════════════════════════════════
    # ERROR DETAIL PANEL  (MCS-233 – MCS-241)
    # ══════════════════════════════════════════════════════════════════════

    def open_error_detail_panel(self, recipient_name: str) -> bool:
        """
        Click a recipient row to open the error detail panel.

        Args:
            recipient_name: Name text to identify the row.

        Returns:
            True if panel opened.
        """
        try:
            locator = (By.XPATH,
                f"//tbody//tr[contains(.,'{recipient_name}')]//td[1]"
            )
            cell = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(locator)
            )
            cell.click()
            self.wait.until(EC.visibility_of_element_located(self.DETAIL_PANEL))
            logger.info(f"✅ Error detail panel opened for '{recipient_name}'")
            return True
        except TimeoutException:
            logger.error(f"❌ Could not open detail panel for '{recipient_name}'")
            return False

    def get_detail_panel_recipient(self) -> str:
        """Return recipient name shown in the open detail panel."""
        try:
            return self.wait_for_element(self.DETAIL_RECIPIENT_NAME).text.strip()
        except TimeoutException:
            return ""

    def get_detail_panel_error_type(self) -> str:
        """Return error type shown in the open detail panel."""
        try:
            return self.wait_for_element(self.DETAIL_ERROR_TYPE).text.strip()
        except TimeoutException:
            return ""

    def get_detail_panel_step(self) -> str:
        """Return step info shown in the detail panel."""
        try:
            return self.wait_for_element(self.DETAIL_STEP_INFO).text.strip()
        except TimeoutException:
            return ""

    def get_detail_panel_timestamp(self) -> str:
        """Return the timestamp shown in the detail panel."""
        try:
            return self.wait_for_element(self.DETAIL_TIMESTAMP).text.strip()
        except TimeoutException:
            return ""

    def close_detail_panel(self) -> bool:
        """Close the error detail panel."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.DETAIL_CLOSE_BTN)
            ).click()
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.invisibility_of_element_located(self.DETAIL_PANEL)
            )
            logger.info("✅ Detail panel closed")
            return True
        except TimeoutException:
            logger.error("❌ Could not close detail panel")
            return False

    def is_detail_panel_visible(self) -> bool:
        """Return True if the error detail panel is open."""
        return self.helpers.is_element_present(self.DETAIL_PANEL, timeout=3)

    # ══════════════════════════════════════════════════════════════════════
    # ROW ACTIONS  (MCS-242 – MCS-248)
    # ══════════════════════════════════════════════════════════════════════

    def open_row_actions(self, recipient_name: str) -> bool:
        """Open three-dot menu for a specific error row."""
        try:
            locator = (By.XPATH,
                f"//tbody//tr[contains(.,'{recipient_name}')]//td[last()]//button"
            )
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(locator)
            ).click()
            logger.info(f"✅ Row actions opened for '{recipient_name}'")
            return True
        except TimeoutException:
            logger.error(f"❌ Row actions not found for '{recipient_name}'")
            return False

    def click_row_action(self, action: str) -> bool:
        """
        Click an action from the opened three-dot menu.

        Args:
            action: 'retry' | 'dismiss' | 'mark_resolved' | 'view_profile'
        """
        action_map = {
            "retry":          self.ACTION_RETRY,
            "dismiss":        self.ACTION_DISMISS,
            "mark_resolved":  self.ACTION_MARK_RESOLVED,
            "view_profile":   self.ACTION_VIEW_PROFILE,
        }
        locator = action_map.get(action.lower())
        if not locator:
            logger.error(f"❌ Unknown action: '{action}'")
            return False
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(locator)
            ).click()
            logger.info(f"✅ Error action clicked: '{action}'")
            return True
        except TimeoutException:
            logger.error(f"❌ Action '{action}' not clickable")
            return False

    def retry_error_for_recipient(self, recipient_name: str) -> bool:
        """High-level: open row actions → click Retry (MCS-242)."""
        return self.open_row_actions(recipient_name) and self.click_row_action("retry")

    def dismiss_error_for_recipient(self, recipient_name: str) -> bool:
        """High-level: open row actions → click Dismiss → confirm (MCS-243)."""
        if not (self.open_row_actions(recipient_name) and self.click_row_action("dismiss")):
            return False
        try:
            if self.helpers.is_element_present(self.CONFIRM_ACTION_BTN, timeout=3):
                WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                    EC.element_to_be_clickable(self.CONFIRM_ACTION_BTN)
                ).click()
            return True
        except TimeoutException:
            return False

    # ══════════════════════════════════════════════════════════════════════
    # BULK ACTIONS  (MCS-249 – MCS-255)
    # ══════════════════════════════════════════════════════════════════════

    def select_all_errors(self) -> bool:
        """Click select-all checkbox."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.SELECT_ALL_CHECKBOX)
            ).click()
            self.wait.until(EC.visibility_of_element_located(self.BULK_ACTION_BAR))
            logger.info("✅ All errors selected")
            return True
        except TimeoutException:
            return False

    def get_bulk_selected_count(self) -> int:
        """Return count shown in the bulk action bar."""
        try:
            text = self.wait_for_element(self.BULK_SELECTED_COUNT).text.strip()
            return int("".join(filter(str.isdigit, text))) if text else 0
        except (TimeoutException, ValueError):
            return 0

    def bulk_retry_errors(self) -> bool:
        """Click 'Retry Selected'."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.BULK_RETRY_BTN)
            ).click()
            return True
        except TimeoutException:
            return False

    def bulk_dismiss_errors(self) -> bool:
        """Click 'Dismiss Selected' and confirm."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.BULK_DISMISS_BTN)
            ).click()
            if self.helpers.is_element_present(self.BULK_CONFIRM_BTN, timeout=3):
                WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                    EC.element_to_be_clickable(self.BULK_CONFIRM_BTN)
                ).click()
            logger.info("✅ Bulk dismiss confirmed")
            return True
        except TimeoutException:
            return False

    # ══════════════════════════════════════════════════════════════════════
    # FILTERS  (MCS-256 – MCS-260)
    # ══════════════════════════════════════════════════════════════════════

    def apply_error_type_filter(self, error_type: str) -> bool:
        """Select an error type from the filter dropdown."""
        try:
            return self.helpers.select_dropdown_item_by_text(
                self.FILTER_ERROR_TYPE_DD[1], error_type
            )
        except Exception:
            return False

    def apply_step_filter(self, step: str) -> bool:
        """Filter errors by step name."""
        try:
            return self.helpers.select_dropdown_item_by_text(
                self.FILTER_STEP_DD[1], step
            )
        except Exception:
            return False

    def clear_filters(self) -> bool:
        """Clear all active filters."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.FILTER_CLEAR_BTN)
            ).click()
            return True
        except TimeoutException:
            return False

    def get_active_filter_chips(self) -> List[str]:
        """Return list of active filter chip texts."""
        try:
            chips = self.driver.find_elements(*self.ACTIVE_FILTER_CHIPS)
            return [c.text.strip() for c in chips if c.text.strip()]
        except Exception:
            return []

    # ══════════════════════════════════════════════════════════════════════
    # PAGINATION  (MCS-261 – MCS-266)
    # ══════════════════════════════════════════════════════════════════════

    def go_to_next_page(self) -> bool:
        """Click the next page button."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.PAGINATION_NEXT)
            ).click()
            return True
        except TimeoutException:
            return False

    def get_pagination_info(self) -> str:
        """Return pagination display text e.g. 'Showing 1–25 of 50'."""
        try:
            return self.wait_for_element(self.PAGINATION_INFO).text.strip()
        except TimeoutException:
            return ""
