"""
Recipients Tab Page Object.

Covers MCS-189 to MCS-226 (Recipients tab module):
  - Empty state  (MCS-189)
  - Recipient count display  (MCS-190)
  - Status summary row  (MCS-191)
  - Add Recipients flow  (MCS-192 – MCS-195)
  - Recipients table: columns, rows  (MCS-196 – MCS-199)
  - Filters: sender, status, next-step  (MCS-200 – MCS-210)
  - Search recipients  (MCS-211 – MCS-212)
  - Hover interactions  (MCS-213)
  - Pagination  (MCS-214)
  - Three-dot row actions  (MCS-215 – MCS-220)
  - Bulk selection and bulk actions  (MCS-221 – MCS-226)
"""

import logging
from typing import List, Optional

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from src.page_objects.base_page import UserProfile
from src.page_objects.utils import SeleniumHelpers

logger = logging.getLogger(__name__)


class RecipientsTabPage(UserProfile):
    """
    Page Object for the Recipients tab within a sequence detail view.

    Assumes the caller has already navigated to the sequence detail page
    and clicked the 'Recipients' tab.

    Usage::

        recipients = RecipientsTabPage(driver)
        recipients.wait_for_tab_load()
        recipients.click_add_recipients()
        recipients.search_recipient("John Doe")
    """

    # ──────────────────────────────────────────────────────────────────────
    # TAB PANEL / EMPTY STATE  (MCS-189)
    # ──────────────────────────────────────────────────────────────────────
    TAB_PANEL         = (By.CSS_SELECTOR,
        "[data-testid='recipients-panel'], .recipients-tab, [role='tabpanel']"
    )
    EMPTY_STATE       = (By.CSS_SELECTOR,
        "[data-testid='recipients-empty'], .recipients-empty-state"
    )
    EMPTY_STATE_MSG   = (By.XPATH,
        "//*[contains(normalize-space(),'No recipients added') "
        "or contains(normalize-space(),'no recipients')]"
    )
    EMPTY_STATE_ADD_BTN = (By.XPATH,
        "//button[normalize-space()='Add Recipients' or normalize-space()='+ Add Recipients']"
    )

    # ──────────────────────────────────────────────────────────────────────
    # RECIPIENT COUNT / STATUS SUMMARY  (MCS-190 – MCS-191)
    # ──────────────────────────────────────────────────────────────────────
    RECIPIENT_COUNT    = (By.CSS_SELECTOR,
        "[data-testid='recipient-count'], .recipient-count, .tab-count"
    )
    STATUS_SUMMARY_BAR = (By.CSS_SELECTOR,
        "[data-testid='status-summary'], .status-summary, .recipient-stats"
    )

    # ──────────────────────────────────────────────────────────────────────
    # ADD RECIPIENTS  (MCS-192 – MCS-195)
    # ──────────────────────────────────────────────────────────────────────
    ADD_RECIPIENTS_BTN  = (By.XPATH,
        "//button[normalize-space()='Add Recipients' or normalize-space()='+ Add Recipients']"
    )
    ADD_RECIPIENTS_MODAL = (By.CSS_SELECTOR,
        "[data-testid='add-recipients-modal'], .add-recipients-dialog, [role='dialog']"
    )
    RECIPIENT_SEARCH_IN_MODAL = (By.CSS_SELECTOR,
        "[data-testid='add-recipient-search'], input[placeholder*='Search candidate' i], "
        "[aria-label*='search candidate' i]"
    )
    RECIPIENT_RESULT_ITEMS = (By.CSS_SELECTOR,
        "[data-testid='recipient-result'], .candidate-result, [role='option']"
    )
    CONFIRM_ADD_BTN     = (By.XPATH,
        "//*[@role='dialog']//button[normalize-space()='Add' or normalize-space()='Add Recipients']"
    )
    CANCEL_ADD_BTN      = (By.XPATH,
        "//*[@role='dialog']//button[normalize-space()='Cancel']"
    )
    ADD_RECIPIENT_ERROR = (By.CSS_SELECTOR,
        "[data-testid='add-recipient-error'], .add-recipient-error"
    )

    # ──────────────────────────────────────────────────────────────────────
    # RECIPIENTS TABLE  (MCS-196 – MCS-199)
    # ──────────────────────────────────────────────────────────────────────
    TABLE_HEADER_CELLS = (By.CSS_SELECTOR,
        "[data-testid='recipients-table'] thead th, .recipients-table thead th"
    )
    TABLE_ROWS         = (By.CSS_SELECTOR,
        "[data-testid='recipients-table'] tbody tr, .recipients-table tbody tr"
    )
    SELECT_ALL_CHECKBOX = (By.CSS_SELECTOR,
        "[data-testid='recipients-table'] thead input[type='checkbox']"
    )
    ROW_CHECKBOX       = (By.CSS_SELECTOR,
        "[data-testid='recipients-table'] tbody tr input[type='checkbox']"
    )

    EXPECTED_COLUMNS = ["Name", "Status", "Current Step", "Sender", "Next Step Date", "Actions"]

    # ──────────────────────────────────────────────────────────────────────
    # FILTERS  (MCS-200 – MCS-210)
    # ──────────────────────────────────────────────────────────────────────
    FILTER_SENDER_DD    = (By.CSS_SELECTOR,
        "[data-testid='filter-sender'], [aria-label*='Filter by sender' i], "
        "select[name='filter_sender']"
    )
    FILTER_STATUS_DD    = (By.CSS_SELECTOR,
        "[data-testid='filter-status'], [aria-label*='Filter by status' i], "
        "select[name='filter_status']"
    )
    FILTER_NEXT_STEP_DD = (By.CSS_SELECTOR,
        "[data-testid='filter-next-step'], [aria-label*='Filter by next step' i], "
        "select[name='filter_next_step']"
    )
    ACTIVE_FILTER_CHIPS = (By.CSS_SELECTOR, ".filter-chip, [data-testid='filter-chip']")
    FILTER_CLEAR_BTN    = (By.XPATH,
        "//button[normalize-space()='Clear Filters' or normalize-space()='Reset']"
    )

    # ──────────────────────────────────────────────────────────────────────
    # SEARCH  (MCS-211 – MCS-212)
    # ──────────────────────────────────────────────────────────────────────
    SEARCH_INPUT  = (By.CSS_SELECTOR,
        "[data-testid='recipients-search'], input[placeholder*='Search recipient' i], "
        "input[aria-label*='Search' i]"
    )
    NO_RESULTS    = (By.XPATH,
        "//*[contains(normalize-space(),'No recipients found') "
        "or contains(normalize-space(),'No results')]"
    )

    # ──────────────────────────────────────────────────────────────────────
    # THREE-DOT ROW ACTIONS  (MCS-215 – MCS-220)
    # ──────────────────────────────────────────────────────────────────────
    ROW_ACTIONS_TRIGGER = (By.CSS_SELECTOR,
        "tbody tr td:last-child button, tbody tr td[data-col='actions'] button, "
        "[data-testid='row-actions-btn']"
    )
    ACTION_REMOVE      = (By.XPATH, "//li[normalize-space()='Remove'] | //button[normalize-space()='Remove']")
    ACTION_PAUSE_REC   = (By.XPATH, "//li[normalize-space()='Pause'] | //button[normalize-space()='Pause']")
    ACTION_RESUME_REC  = (By.XPATH, "//li[normalize-space()='Resume'] | //button[normalize-space()='Resume']")
    ACTION_VIEW_ERRORS = (By.XPATH, "//li[normalize-space()='View Errors'] | //button[normalize-space()='View Errors']")
    ACTION_VIEW_PROFILE= (By.XPATH, "//li[normalize-space()='View Profile'] | //button[normalize-space()='View Profile']")

    # ──────────────────────────────────────────────────────────────────────
    # BULK ACTIONS  (MCS-221 – MCS-226)
    # ──────────────────────────────────────────────────────────────────────
    BULK_ACTION_BAR      = (By.CSS_SELECTOR,
        "[data-testid='bulk-action-bar'], .bulk-actions-bar, .bulk-bar"
    )
    BULK_SELECTED_COUNT  = (By.CSS_SELECTOR,
        "[data-testid='bulk-count'], .bulk-selected-count"
    )
    BULK_REMOVE_BTN      = (By.XPATH, "//button[normalize-space()='Remove Selected']")
    BULK_PAUSE_BTN       = (By.XPATH, "//button[normalize-space()='Pause Selected']")
    BULK_RESUME_BTN      = (By.XPATH, "//button[normalize-space()='Resume Selected']")
    BULK_CHANGE_SENDER   = (By.XPATH, "//button[normalize-space()='Change Sender']")
    CONFIRM_ACTION_BTN   = (By.XPATH,
        "//*[@role='dialog']//button[normalize-space()='Confirm' or normalize-space()='Remove']"
    )

    # ──────────────────────────────────────────────────────────────────────
    # PAGINATION  (MCS-214)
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
        """Wait for the Recipients tab panel to be visible."""
        t = timeout or self.DEFAULT_TIMEOUT
        try:
            WebDriverWait(self.driver, t).until(
                EC.presence_of_element_located(self.TAB_PANEL)
            )
            logger.info("✅ Recipients tab loaded")
            return True
        except TimeoutException:
            logger.error("❌ Recipients tab panel not found")
            return False

    # ══════════════════════════════════════════════════════════════════════
    # EMPTY STATE  (MCS-189)
    # ══════════════════════════════════════════════════════════════════════

    def is_empty_state_visible(self) -> bool:
        """Return True if the 'No recipients added' empty state is shown."""
        return (
            self.helpers.is_element_present(self.EMPTY_STATE, timeout=3)
            or self.helpers.is_element_present(self.EMPTY_STATE_MSG, timeout=3)
        )

    def get_empty_state_message(self) -> str:
        """Return the empty-state message text."""
        try:
            return WebDriverWait(self.driver, 4).until(
                EC.visibility_of_element_located(self.EMPTY_STATE_MSG)
            ).text.strip()
        except TimeoutException:
            return ""

    # ══════════════════════════════════════════════════════════════════════
    # COUNT / STATS  (MCS-190 – MCS-191)
    # ══════════════════════════════════════════════════════════════════════

    def get_recipient_count(self) -> int:
        """
        Return the numeric recipient count shown in the tab header or summary.

        Returns:
            Integer count, or 0 if not parseable.
        """
        try:
            text = self.wait_for_element(self.RECIPIENT_COUNT).text.strip()
            return int("".join(filter(str.isdigit, text))) if text else 0
        except (TimeoutException, ValueError):
            return 0

    def get_status_summary_text(self) -> str:
        """Return the full status summary bar text (MCS-191)."""
        try:
            return self.wait_for_element(self.STATUS_SUMMARY_BAR).text.strip()
        except TimeoutException:
            return ""

    # ══════════════════════════════════════════════════════════════════════
    # ADD RECIPIENTS  (MCS-192 – MCS-195)
    # ══════════════════════════════════════════════════════════════════════

    def click_add_recipients(self) -> bool:
        """Click the 'Add Recipients' button to open the add modal."""
        try:
            btn_locator = (
                self.EMPTY_STATE_ADD_BTN
                if self.is_empty_state_visible()
                else self.ADD_RECIPIENTS_BTN
            )
            btn = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(btn_locator)
            )
            btn.click()
            self.wait.until(EC.visibility_of_element_located(self.ADD_RECIPIENTS_MODAL))
            logger.info("✅ Add Recipients modal opened")
            return True
        except TimeoutException:
            logger.error("❌ Add Recipients button or modal not found")
            return False

    def search_candidate_in_modal(self, name: str) -> bool:
        """Type a candidate name into the add-recipients search field."""
        try:
            field = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.RECIPIENT_SEARCH_IN_MODAL)
            )
            field.clear()
            field.send_keys(name)
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.presence_of_all_elements_located(self.RECIPIENT_RESULT_ITEMS)
            )
            logger.info(f"✅ Searched for candidate: '{name}'")
            return True
        except TimeoutException:
            logger.error(f"❌ Candidate search field not found or no results for '{name}'")
            return False

    def select_candidate_result(self, name: str) -> bool:
        """Select a candidate from the search results list in the modal."""
        try:
            locator = (By.XPATH,
                f"//*[@role='option' or contains(@class,'candidate-result')]"
                f"[contains(normalize-space(),'{name}')]"
            )
            option = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(locator)
            )
            option.click()
            logger.info(f"✅ Candidate '{name}' selected")
            return True
        except TimeoutException:
            logger.error(f"❌ Candidate '{name}' not found in results")
            return False

    def confirm_add_recipients(self) -> bool:
        """Click the 'Add' confirmation button in the modal."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.CONFIRM_ADD_BTN)
            ).click()
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.invisibility_of_element_located(self.ADD_RECIPIENTS_MODAL)
            )
            logger.info("✅ Recipients added")
            return True
        except TimeoutException:
            logger.error("❌ Add confirmation failed or modal did not close")
            return False

    def add_recipient_by_name(self, name: str) -> bool:
        """High-level: open modal → search → select → confirm (MCS-192)."""
        return (
            self.click_add_recipients()
            and self.search_candidate_in_modal(name)
            and self.select_candidate_result(name)
            and self.confirm_add_recipients()
        )

    # ══════════════════════════════════════════════════════════════════════
    # TABLE  (MCS-196 – MCS-199)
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

    def get_row_count(self) -> int:
        """Return the number of recipient rows in the table."""
        try:
            return len(self.driver.find_elements(*self.TABLE_ROWS))
        except Exception:
            return 0

    def get_recipient_status(self, name: str) -> str:
        """Return the status badge text for the named recipient row."""
        try:
            locator = (By.XPATH,
                f"//tbody//tr[contains(.,'{name}')]"
                f"//td[contains(@data-col,'status') or position()=2]//*[contains(@class,'badge')]"
            )
            badge = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.presence_of_element_located(locator)
            )
            return badge.text.strip()
        except TimeoutException:
            return ""

    # ══════════════════════════════════════════════════════════════════════
    # FILTERS  (MCS-200 – MCS-210)
    # ══════════════════════════════════════════════════════════════════════

    def apply_status_filter(self, status: str) -> bool:
        """Select a status filter option."""
        try:
            return self.helpers.select_dropdown_item_by_text(self.FILTER_STATUS_DD[1], status)
        except Exception:
            logger.error(f"❌ Status filter '{status}' not applied")
            return False

    def apply_sender_filter(self, sender: str) -> bool:
        """Select a sender filter option."""
        try:
            return self.helpers.select_dropdown_item_by_text(self.FILTER_SENDER_DD[1], sender)
        except Exception:
            logger.error(f"❌ Sender filter '{sender}' not applied")
            return False

    def apply_next_step_filter(self, step: str) -> bool:
        """Select a next-step filter option."""
        try:
            return self.helpers.select_dropdown_item_by_text(self.FILTER_NEXT_STEP_DD[1], step)
        except Exception:
            return False

    def clear_filters(self) -> bool:
        """Click the clear filters button."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.FILTER_CLEAR_BTN)
            ).click()
            return True
        except TimeoutException:
            return False

    def get_active_filter_chips(self) -> List[str]:
        """Return list of currently-applied filter chip labels."""
        try:
            chips = self.driver.find_elements(*self.ACTIVE_FILTER_CHIPS)
            return [c.text.strip() for c in chips if c.text.strip()]
        except Exception:
            return []

    # ══════════════════════════════════════════════════════════════════════
    # SEARCH  (MCS-211 – MCS-212)
    # ══════════════════════════════════════════════════════════════════════

    def search_recipient(self, query: str) -> bool:
        """Type into the recipients search field and wait for table update."""
        try:
            field = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.SEARCH_INPUT)
            )
            field.clear()
            field.send_keys(query)
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                lambda d: (
                    d.find_elements(*self.TABLE_ROWS) or
                    d.find_elements(*self.NO_RESULTS)
                )
            )
            logger.info(f"✅ Searched recipients: '{query}'")
            return True
        except TimeoutException:
            logger.error("❌ Recipient search failed")
            return False

    def is_no_results_shown(self) -> bool:
        """Return True if the 'No recipients found' message is visible."""
        return self.helpers.is_element_present(self.NO_RESULTS, timeout=3)

    # ══════════════════════════════════════════════════════════════════════
    # THREE-DOT ROW ACTIONS  (MCS-215 – MCS-220)
    # ══════════════════════════════════════════════════════════════════════

    def open_row_actions(self, recipient_name: str) -> bool:
        """Click the three-dot menu for a specific recipient row."""
        try:
            locator = (By.XPATH,
                f"//tbody//tr[contains(.,'{recipient_name}')]"
                f"//td[last()]//button"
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
            action: 'remove' | 'pause' | 'resume' | 'view_errors' | 'view_profile'
        """
        action_map = {
            "remove":       self.ACTION_REMOVE,
            "pause":        self.ACTION_PAUSE_REC,
            "resume":       self.ACTION_RESUME_REC,
            "view_errors":  self.ACTION_VIEW_ERRORS,
            "view_profile": self.ACTION_VIEW_PROFILE,
        }
        locator = action_map.get(action.lower())
        if not locator:
            logger.error(f"❌ Unknown row action: '{action}'")
            return False
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(locator)
            ).click()
            logger.info(f"✅ Row action clicked: '{action}'")
            return True
        except TimeoutException:
            logger.error(f"❌ Action '{action}' not clickable")
            return False

    # ══════════════════════════════════════════════════════════════════════
    # BULK ACTIONS  (MCS-221 – MCS-226)
    # ══════════════════════════════════════════════════════════════════════

    def select_all_recipients(self) -> bool:
        """Click select-all checkbox in the table header."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.SELECT_ALL_CHECKBOX)
            ).click()
            self.wait.until(EC.visibility_of_element_located(self.BULK_ACTION_BAR))
            logger.info("✅ All recipients selected")
            return True
        except TimeoutException:
            logger.error("❌ Select-all checkbox not found")
            return False

    def get_bulk_selected_count(self) -> int:
        """Return the integer count shown in the bulk action bar."""
        try:
            text = self.wait_for_element(self.BULK_SELECTED_COUNT).text.strip()
            return int("".join(filter(str.isdigit, text))) if text else 0
        except (TimeoutException, ValueError):
            return 0

    def bulk_remove_recipients(self) -> bool:
        """Click 'Remove Selected' and confirm."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.BULK_REMOVE_BTN)
            ).click()
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.CONFIRM_ACTION_BTN)
            ).click()
            logger.info("✅ Bulk remove confirmed")
            return True
        except TimeoutException:
            logger.error("❌ Bulk remove or confirm failed")
            return False

    def bulk_pause_recipients(self) -> bool:
        """Click 'Pause Selected'."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.BULK_PAUSE_BTN)
            ).click()
            return True
        except TimeoutException:
            return False

    # ══════════════════════════════════════════════════════════════════════
    # PAGINATION  (MCS-214)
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
        """Return pagination display text."""
        try:
            return self.wait_for_element(self.PAGINATION_INFO).text.strip()
        except TimeoutException:
            return ""
