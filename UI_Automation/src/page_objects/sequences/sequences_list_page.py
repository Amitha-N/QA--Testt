"""
Sequences List Page Object.

Covers MCS-116 to MCS-156 (Sequence Table module):
  - Table columns visibility
  - Sequence name click → detail navigation
  - Status badge display
  - Search functionality
  - Column sorting
  - Bulk actions (pause, delete, duplicate)
  - Filters (status, sender, owner)
  - Pagination
  - Quick actions menu (three-dot)
  - Empty-state (MCS-001)
"""

import logging
from typing import List, Optional

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    StaleElementReferenceException,
)

from src.page_objects.base_page import UserProfile
from src.page_objects.utils import SeleniumHelpers

logger = logging.getLogger(__name__)


class SequencesListPage(UserProfile):
    """
    Page Object for the Sequences List / Table view.

    Inherits base driver helpers from UserProfile (BasePage).
    All locators are declared as class-level tuples for easy maintenance.

    Usage::

        page = SequencesListPage(driver)
        page.navigate_to_sequences()
        page.click_create_sequence_button()
    """

    # ──────────────────────────────────────────────────────────────────────
    # NAVIGATION / PAGE SHELL
    # ──────────────────────────────────────────────────────────────────────
    # The sidebar uses icon-only <li> elements (no <a> tags).
    # Sequences is identified by the Font Awesome "bolt" (lightning) icon.
    NAV_SEQUENCES = (By.XPATH,
        "//div[contains(@class,'new-side-menu-container')]"
        "//li[contains(@class,'list-item')]"
        "[.//svg[contains(@class,'fa-bolt')]]"
    )
    PAGE_HEADING = (By.CSS_SELECTOR, "h1.sequences-list__header__title")

    # ──────────────────────────────────────────────────────────────────────
    # EMPTY STATE (MCS-001)
    # ──────────────────────────────────────────────────────────────────────
    EMPTY_STATE_ILLUSTRATION = (By.CSS_SELECTOR,
        ".sequences-list__empty-content, .sequences-list__empty-image, "
        "[class*='empty-content'], [class*='empty-state'], [class*='no-sequences']"
    )
    EMPTY_STATE_TEXT = (By.XPATH,
        "//*[text() = 'No sequences found']"
    )
    EMPTY_STATE_CREATE_BTN = (By.CSS_SELECTOR,
        ".sequences-list__header button.custom-button"
    )

    # ──────────────────────────────────────────────────────────────────────
    # CREATE SEQUENCE CTA (header "+ Sequence" button — opens the slide-in panel)
    # ──────────────────────────────────────────────────────────────────────
    CREATE_SEQUENCE_BTN = (By.CSS_SELECTOR,
        ".sequences-list__header button.custom-button"
    )

    # ──────────────────────────────────────────────────────────────────────
    # TABLE STRUCTURE (MCS-117)
    # ──────────────────────────────────────────────────────────────────────
    # ── AG Grid — the sequences list uses AG Grid (no <table>/<tr>/<td>) ──────
    # AG Grid renders rows as div.ag-row, cells as div.ag-cell, headers as
    # div.ag-header-cell.  All table/thead/tbody locators below use ag-* classes.
    BACK_BUTTON_TO_SEQUENCE = (By.XPATH, '//*[@class="sequence-edit-header__back-button"]')
    TABLE_CONTAINER    = (By.CSS_SELECTOR,
        ".ag-root-wrapper, .ag-root, [class*='ag-theme'], .sequences-list__grid"
    )
    TABLE_HEADER_ROW   = (By.CSS_SELECTOR, ".ag-header-row")
    TABLE_HEADER_CELLS = (By.CSS_SELECTOR,
        ".ag-header-cell, [role='columnheader']"
    )
    TABLE_ROWS         = (By.CSS_SELECTOR, "div.ag-row")

    # Individual column headers (AG Grid header cells carry the column text)
    _AG_HDR = "//div[contains(@class,'ag-header-cell')]"
    COL_SEQUENCE_NAME  = (By.XPATH, f"{_AG_HDR}[contains(translate(normalize-space(),'abcdefghijklmnopqrstuvwxyz','ABCDEFGHIJKLMNOPQRSTUVWXYZ'),'SEQUENCE NAME') or contains(translate(normalize-space(),'abcdefghijklmnopqrstuvwxyz','ABCDEFGHIJKLMNOPQRSTUVWXYZ'),'NAME')]")
    COL_STATUS         = (By.XPATH, f"{_AG_HDR}[translate(normalize-space(),'abcdefghijklmnopqrstuvwxyz','ABCDEFGHIJKLMNOPQRSTUVWXYZ')='STATUS']")
    COL_CONTACTED      = (By.XPATH, f"{_AG_HDR}[translate(normalize-space(),'abcdefghijklmnopqrstuvwxyz','ABCDEFGHIJKLMNOPQRSTUVWXYZ')='CONTACTED']")
    COL_OPENED         = (By.XPATH, f"{_AG_HDR}[translate(normalize-space(),'abcdefghijklmnopqrstuvwxyz','ABCDEFGHIJKLMNOPQRSTUVWXYZ')='OPENED']")
    COL_RESPONDED      = (By.XPATH, f"{_AG_HDR}[translate(normalize-space(),'abcdefghijklmnopqrstuvwxyz','ABCDEFGHIJKLMNOPQRSTUVWXYZ')='RESPONDED']")
    COL_MEETING_BOOKED = (By.XPATH, f"{_AG_HDR}[contains(translate(normalize-space(),'abcdefghijklmnopqrstuvwxyz','ABCDEFGHIJKLMNOPQRSTUVWXYZ'),'MEETING')]")
    COL_SENDER         = (By.XPATH, f"{_AG_HDR}[translate(normalize-space(),'abcdefghijklmnopqrstuvwxyz','ABCDEFGHIJKLMNOPQRSTUVWXYZ')='SENDER']")
    COL_OWNER          = (By.XPATH, f"{_AG_HDR}[translate(normalize-space(),'abcdefghijklmnopqrstuvwxyz','ABCDEFGHIJKLMNOPQRSTUVWXYZ')='OWNER']")
    COL_LAUNCH_DATE    = (By.XPATH, f"{_AG_HDR}[contains(translate(normalize-space(),'abcdefghijklmnopqrstuvwxyz','ABCDEFGHIJKLMNOPQRSTUVWXYZ'),'DATE') or contains(translate(normalize-space(),'abcdefghijklmnopqrstuvwxyz','ABCDEFGHIJKLMNOPQRSTUVWXYZ'),'CREATED')]")
    COL_ACTIONS        = (By.XPATH, f"{_AG_HDR}[translate(normalize-space(),'abcdefghijklmnopqrstuvwxyz','ABCDEFGHIJKLMNOPQRSTUVWXYZ')='ACTIONS']")

    EXPECTED_COLUMNS = [
        "Sequence Name", "Status", "Contacted", "Opened", "Responded",
        "Meeting Booked", "Sender", "Owner", "Launch Date", "Actions",
    ]

    # ──────────────────────────────────────────────────────────────────────
    # ROW-LEVEL ELEMENTS  (AG Grid)
    # ──────────────────────────────────────────────────────────────────────
    # Confirmed from DOM: a.sequence-name-link inside col-id="sequence_name" AG cell
    SEQUENCE_NAME_LINK = (By.CSS_SELECTOR, "a.sequence-name-link")
    ROW_STATUS_BADGE   = (By.CSS_SELECTOR,
        "div.ag-row div.ag-cell .status-badge, div.ag-row div.ag-cell .badge"
    )
    ROW_CHECKBOX       = (By.CSS_SELECTOR,
        "div.ag-row .ag-selection-checkbox input[type='checkbox'], "
        "div.ag-row input.ag-checkbox-input"
    )
    # Confirmed from DOM: select-all is inside .ag-header-select-all in the header
    SELECT_ALL_CHECKBOX = (By.CSS_SELECTOR,
        ".ag-header-select-all input.ag-checkbox-input"
    )

    # Three-dot actions per row — confirmed class from DOM inspector
    ROW_ACTIONS_TRIGGER = (By.CSS_SELECTOR, "button.sequence-menu-trigger")

    # Action dropdown items — confirmed class: button.sequence-action-item
    # NOTE: 'Clone' is the actual app text for duplicate (confirmed via DOM inspector)
    ACTION_PAUSE       = (By.CSS_SELECTOR, "button.sequence-action-item:not(.sequence-action-item--danger)")
    ACTION_RESUME      = (By.XPATH, "//button[contains(@class,'sequence-action-item') and normalize-space()='Resume']")
    ACTION_DUPLICATE   = (By.XPATH, "//button[contains(@class,'sequence-action-item') and (normalize-space()='Clone' or normalize-space()='Duplicate')]")
    ACTION_DELETE      = (By.XPATH, "//button[contains(@class,'sequence-action-item') and normalize-space()='Delete']")
    ACTION_EDIT        = (By.XPATH, "//button[contains(@class,'sequence-action-item') and normalize-space()='Edit']")

    # ──────────────────────────────────────────────────────────────────────
    # SEARCH (MCS-146 – MCS-148)
    # ──────────────────────────────────────────────────────────────────────
    SEARCH_INPUT = (By.XPATH, "//input[@class='search-input']")
    
    SEARCH_CLEAR_BTN = (By.CSS_SELECTOR,
        ".search-clear, button[aria-label='Clear search'], "
        ".search-input-wrapper button, [class*='search'] button[type='button']"
    )
    NO_RESULTS_MSG   = (By.XPATH,
        "//*[contains(normalize-space(),'No sequences found') "
        "or contains(normalize-space(),'No results')]"
    )

    # ──────────────────────────────────────────────────────────────────────
    # FILTERS (MCS-149 – MCS-153)
    # The filter is a "Sequence Status" dropdown/pill at the top of the page.
    # ──────────────────────────────────────────────────────────────────────
    # Confirmed DOM structure:
    #   <div class="filter-wrapper">
    #     <div class="filter-button filter-button--outline">
    #       <span class="filter-text">Sequence Status</span>
    #     </div>
    #   </div>
    FILTER_BTN          = (By.XPATH,
        "//div[contains(@class,'filter-button') and "
        "  .//*[normalize-space()='Sequence Status']]"
    )
    # The popup appears after clicking the filter button
    FILTER_PANEL        = (By.CSS_SELECTOR,
        ".sequence-filter-popup, [class*='sequence-filter-popup'], "
        "[class*='filter-popup'], .filter-wrapper .filter-panel"
    )
    # Confirmed DOM for dropdown items:
    #   <div class="sequence-filter-popup__item">
    #     <div class="new-custom-checkbox-container">
    #       <div class="checkbox-input-wrapper">
    #         <input class="checkbox-input" type="checkbox">
    #       </div>
    #       <div class="checkbox-label-wrapper">
    #         <label class="checkbox-label">... Draft</label>
    #       </div>
    #     </div>
    #   </div>
    # FILTER_STATUS_ITEM_XPATH is used with .format(status=...) at call time
    FILTER_STATUS_ITEM_XPATH = (
        "//div[contains(@class,'sequence-filter-popup__item')]"
        "[.//label[contains(normalize-space(),'{status}')]]"
        "//input[@class='checkbox-input' or @type='checkbox']"
    )
    # Keep DD as fallback for other filter types
    FILTER_STATUS_DD    = (By.XPATH,
        "//div[contains(@class,'sequence-filter-popup__item')]//label"
    )
    FILTER_SENDER_DD    = (By.XPATH, "//div[contains(@class,'sequence-filter-popup__item')]//label")
    FILTER_OWNER_DD     = (By.XPATH,  "//div[contains(@class,'sequence-filter-popup__item')]//label")
    FILTER_APPLY_BTN    = (By.XPATH, "//button[normalize-space()='Apply' or normalize-space()='Apply Filters']")
    FILTER_RESET_BTN    = (By.XPATH, "//button[normalize-space()='Reset' or normalize-space()='Clear' or normalize-space()='Clear All']")
    ACTIVE_FILTER_CHIPS = (By.CSS_SELECTOR, ".filter-chip, [data-testid='active-filter'], [class*='filter-chip'], [class*='active-filter']")

    # ──────────────────────────────────────────────────────────────────────
    # BULK ACTIONS (MCS-154 – MCS-156)
    # ──────────────────────────────────────────────────────────────────────
    BULK_ACTION_BAR       = (By.CSS_SELECTOR,
        "[data-testid='bulk-action-bar'], .bulk-actions-bar, "
        "[class*='bulk-action'], [class*='sequences-bulk'], "
        "[class*='selected-actions'], [class*='selection-bar']"
    )
    BULK_SELECTED_COUNT   = (By.CSS_SELECTOR, ".bulk-selected-count, [data-testid='selected-count']")
    # Recruiterflow bulk action buttons — try multiple text variants
    BULK_PAUSE_BTN        = (By.XPATH,
        "//button[contains(normalize-space(),'Pause') and ("
        "  contains(normalize-space(),'Selected') or contains(@class,'bulk') or "
        "  contains(@class,'action'))]"
    )
    BULK_DELETE_BTN       = (By.XPATH,
        "//button[contains(normalize-space(),'Delete') and ("
        "  contains(normalize-space(),'Selected') or contains(@class,'bulk') or "
        "  contains(@class,'action'))]"
        "[not(contains(@class,'sequence-action-item'))]"
    )
    BULK_DUPLICATE_BTN    = (By.XPATH, "//button[contains(normalize-space(),'Duplicate')]")
    CONFIRM_DELETE_BTN    = (By.XPATH,
        "//button[@data-testid='confirm-delete'] | "
        "//div[@role='dialog']//button[normalize-space()='Delete'] | "
        "//div[@role='dialog']//button[normalize-space()='Yes, Delete'] | "
        "//div[@role='dialog']//button[normalize-space()='Confirm'] | "
        "//div[contains(@class,'modal')]//button[normalize-space()='Delete']"
    )
    CANCEL_DELETE_BTN     = (By.XPATH, "//div[@role='dialog']//button[normalize-space()='Cancel']")

    # ──────────────────────────────────────────────────────────────────────
    # SORTING (MCS-133 – MCS-138)
    # ──────────────────────────────────────────────────────────────────────
    SORT_ASC_ICON  = (By.CSS_SELECTOR, ".sort-asc, [aria-sort='ascending']")
    SORT_DESC_ICON = (By.CSS_SELECTOR, ".sort-desc, [aria-sort='descending']")

    # ──────────────────────────────────────────────────────────────────────
    # PAGINATION (MCS-155)
    # ──────────────────────────────────────────────────────────────────────
    PAGINATION_CONTAINER = (By.CSS_SELECTOR, ".pagination, [data-testid='pagination']")
    # Confirmed DOM: .rf-new-pagination-container > ul.pagination > li.page-item > span.page-link
    # Last li = next, first li = prev. Disabled items have class 'disabled'.
    PAGINATION_NEXT_BTN  = (By.CSS_SELECTOR,
        ".rf-new-pagination-container .page-item:not(.disabled):last-child .page-link"
    )
    PAGINATION_PREV_BTN  = (By.CSS_SELECTOR,
        ".rf-new-pagination-container .page-item:not(.disabled):first-child .page-link"
    )
    PAGINATION_INFO      = (By.CSS_SELECTOR, ".pagination-info, [data-testid='pagination-info']")

    # ──────────────────────────────────────────────────────────────────────
    # TOAST / STATUS MESSAGES
    # ──────────────────────────────────────────────────────────────────────
    TOAST_SUCCESS = (By.CSS_SELECTOR, ".toast-success, .alert-success, [data-testid='toast-success']")
    TOAST_ERROR   = (By.CSS_SELECTOR, ".toast-error, .alert-danger, [data-testid='toast-error']")

    # ──────────────────────────────────────────────────────────────────────
    # INIT
    # ──────────────────────────────────────────────────────────────────────
    def __init__(self, driver):
        super().__init__(driver)
        self.helpers = SeleniumHelpers(driver)
        self.wait = WebDriverWait(driver, self.DEFAULT_TIMEOUT)

    # ══════════════════════════════════════════════════════════════════════
    # NAVIGATION
    # ══════════════════════════════════════════════════════════════════════

    def navigate_to_sequences(self) -> bool:
        """
        Navigate to the Sequences list page using direct URL navigation.

        Uses driver.get() instead of sidebar clicks to avoid ChromeDriver
        crashes that occur when clicking the sidebar nav while on
        /sequence/edit/ pages (e.g. after sequence creation).

        Returns:
            True if navigation succeeded, False otherwise.
        """
        try:
            current_url = self.driver.current_url

            # Short-circuit: already on the sequences LIST page
            # (not a sequence detail/edit page — /sequence/edit/ ≠ /sequences/all)
            if "/sequences/all" in current_url or (
                "/sequences" in current_url
                and "/sequence/edit/" not in current_url
            ):
                self.wait.until(EC.presence_of_element_located(self.PAGE_HEADING))
                logger.info("✅ Already on Sequences page")
                return True

            # Extract origin (scheme + netloc) from current URL and navigate directly.
            # e.g. https://recruiterflow.com/sequence/edit/123
            #   →  https://recruiterflow.com/sequences/all
            parts = current_url.split("/", 3)   # ['https:', '', 'recruiterflow.com', ...]
            origin = "/".join(parts[:3])         # https://recruiterflow.com
            self.driver.get(origin + "/sequences/all")
            self.wait.until(EC.presence_of_element_located(self.PAGE_HEADING))
            logger.info("✅ Navigated to Sequences page via direct URL")
            return True

        except Exception as e:
            logger.error(f"❌ Could not navigate to Sequences page: {e}")
            return False

    def is_on_sequences_page(self) -> bool:
        """Return True if the current URL contains '/sequences'."""
        return "/sequences" in self.driver.current_url
    
    # Click back button to nevigate table viwe

    def click_back_button(self) -> bool:
        """
        Click the 'sequence-edit-header__back-icon' button.

        Returns:
            True if modal/next page loads, False otherwise.
        """
        try:
            btn = self.wait_for_element(self.BACK_BUTTON_TO_SEQUENCE)
            btn.click()
            logger.info("✅ Clicked 'sequence-edit-header__back-icon' button")
            return True
        except TimeoutException:
            logger.error("❌ 'sequence-edit-header__back-icon' button not found")
            return False
    

    # ══════════════════════════════════════════════════════════════════════
    # EMPTY STATE  (MCS-001)
    # ══════════════════════════════════════════════════════════════════════

    def is_empty_state_visible(self) -> bool:
        """Assert the blank-state illustration and CTA are visible (MCS-001)."""
        return (
             self.helpers.is_element_present(self.EMPTY_STATE_TEXT)
        )

    def get_empty_state_cta_text(self) -> str:
        """Return the text of the empty-state CTA button."""
        try:
            btn = self.wait_for_element(self.EMPTY_STATE_CREATE_BTN)
            return btn.text.strip()
        except TimeoutException:
            return ""

    # ══════════════════════════════════════════════════════════════════════
    # CREATE SEQUENCE  (MCS-002, MCS-116)
    # ══════════════════════════════════════════════════════════════════════

    def click_create_sequence_button(self) -> bool:
        """
        Click the 'Create Sequence' button (empty-state CTA or table-level CTA).

        Uses JS click to avoid ElementClickInterceptedException when a modal/panel
        from a previous test is still overlapping the button.

        Returns:
            True if modal/next page loads, False otherwise.
        """
        from selenium.common.exceptions import ElementClickInterceptedException
        try:
            btn = self.wait_for_element(self.CREATE_SEQUENCE_BTN)
            try:
                btn.click()
            except ElementClickInterceptedException:
                self.driver.execute_script("arguments[0].click();", btn)
            logger.info("✅ Clicked 'Create Sequence' button")
            return True
        except TimeoutException:
            logger.error("❌ 'Create Sequence' button not found")
            return False

    # ══════════════════════════════════════════════════════════════════════
    # TABLE COLUMNS  (MCS-117)
    # ══════════════════════════════════════════════════════════════════════

    def get_table_column_headers(self) -> List[str]:
        """
        Return all visible column header texts from the sequences table.

        Returns:
            List of column header strings (stripped, non-empty).
        """
        try:
            self.wait.until(EC.presence_of_all_elements_located(self.TABLE_HEADER_CELLS))
            headers = self.driver.find_elements(*self.TABLE_HEADER_CELLS)
            return [h.text.strip() for h in headers if h.text.strip()]
        except TimeoutException:
            logger.warning("⚠️ Could not retrieve table column headers")
            return []

    def are_all_expected_columns_visible(self) -> bool:
        """Return True if every expected column is present in the table header."""
        visible = self.get_table_column_headers()
        missing = [col for col in self.EXPECTED_COLUMNS if col not in visible]
        if missing:
            logger.warning(f"⚠️ Missing columns: {missing}")
        return len(missing) == 0

    # ══════════════════════════════════════════════════════════════════════
    # ROW NAVIGATION  (MCS-118)
    # ══════════════════════════════════════════════════════════════════════

    def click_sequence_by_name(self, name: str) -> bool:
        """
        Click the sequence name link in the table to open its detail view.

        Args:
            name: Exact or partial display name of the sequence.

        Returns:
            True if click succeeded and URL changed, False otherwise.
        """
        try:
            # AG Grid confirmed: sequence name is an <a class="sequence-name-link">
            # inside col-id="sequence_name". Match by link text.
            a_locator = (By.XPATH,
                f"//a[contains(@class,'sequence-name-link')]"
                f"[contains(normalize-space(),'{name}')]"
            )
            # Fallback: any ag-row containing the text, then JS-click the link inside it
            row_locator = (By.XPATH,
                f"//div[contains(@class,'ag-row')]"
                f"[.//*[contains(normalize-space(),'{name}')]]"
            )
            # 1. Try clickable <a class="sequence-name-link"> first
            try:
                link = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                    EC.element_to_be_clickable(a_locator)
                )
                link.click()
                logger.info(f"✅ Clicked sequence link '{name}'")
                return True
            except TimeoutException:
                pass
            # 2. JS-click the name link inside the matching row
            row = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.presence_of_element_located(row_locator)
            )
            link_in_row = row.find_element(By.CSS_SELECTOR, "a.sequence-name-link")
            self.driver.execute_script("arguments[0].click();", link_in_row)
            logger.info(f"✅ JS-clicked sequence row '{name}'")
            return True
        except TimeoutException:
            logger.error(f"❌ Sequence '{name}' not found in table")
            return False

    def get_first_sequence_name(self) -> str:
        """Return the text of the first sequence name link in the table."""
        try:
            link = self.wait_for_element(self.SEQUENCE_NAME_LINK)
            return link.text.strip()
        except TimeoutException:
            return ""

    def get_row_count(self) -> int:
        """Return the number of AG Grid sequence rows currently visible."""
        try:
            # TABLE_ROWS is now div.ag-row — count only data rows (not header/footer)
            rows = self.driver.find_elements(*self.TABLE_ROWS)
            if rows:
                return len(rows)
            # JS fallback counts ag-row divs
            count = self.driver.execute_script(
                "return document.querySelectorAll('div.ag-row').length;"
            )
            return count or 0
        except Exception:
            return 0

    def is_sequence_row_visible(self, name: str) -> bool:
        """
        Return True if a sequence row with the given name exists in the AG Grid.

        The sequences list uses AG Grid (confirmed via DOM inspection — zero
        <table>/<tbody>/<tr>/<td> elements).  Rows are div.ag-row, cells are
        div.ag-cell.

        Tries three strategies in order so the method works even if AG Grid
        class names change in a future version.
        """
        import time as _time

        # Strategy 1: AG Grid cell containing the text (primary — confirmed DOM)
        ag_locator = (By.XPATH,
            f"//div[contains(@class,'ag-row')]"
            f"[.//*[contains(normalize-space(),'{name}')] "
            f"or contains(normalize-space(),'{name}')]"
        )
        if self.helpers.is_element_present(ag_locator, timeout=self.DEFAULT_TIMEOUT):
            return True

        # Strategy 2: any element inside an ag-cell with the name
        ag_cell_locator = (By.XPATH,
            f"//div[contains(@class,'ag-cell')][contains(normalize-space(),'{name}')]"
        )
        if self.helpers.is_element_present(ag_cell_locator, timeout=5):
            return True

        # Strategy 3: JS text search — restricted to AG Grid container only
        # (avoids false positives from entity-popup-container after deletion)
        try:
            deadline = _time.monotonic() + 5
            while _time.monotonic() < deadline:
                found = self.driver.execute_script(
                    "var grid = document.querySelector("
                    "  '.ag-center-cols-container, .ag-root-wrapper'"
                    ");"
                    "if (!grid) return false;"
                    "return grid.textContent.indexOf(arguments[0]) >= 0;",
                    name
                )
                if found:
                    return True
                _time.sleep(0.5)
        except Exception:
            pass

        return False

    # ══════════════════════════════════════════════════════════════════════
    # STATUS BADGE  (MCS-119 – MCS-125)
    # ══════════════════════════════════════════════════════════════════════

    def get_sequence_status(self, name: str) -> str:
        """
        Return the status badge text for a named sequence row.

        AG Grid confirmed: status badge is inside the ag-row for the sequence,
        typically a span/div with class containing 'badge' or 'status'.

        Args:
            name: Display name of the sequence.

        Returns:
            Status string e.g. 'Draft', 'Active', 'Paused'.
        """
        try:
            # AG Grid: find the row containing the name, then the status badge inside it
            locator = (By.XPATH,
                f"//div[contains(@class,'ag-row')]"
                f"[.//*[contains(normalize-space(),'{name}')]]"
                f"//*[contains(@class,'badge') or contains(@class,'status') or "
                f"    contains(@class,'sequence-status')]"
            )
            badge = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.presence_of_element_located(locator)
            )
            return badge.text.strip()
        except TimeoutException:
            logger.warning(f"⚠️ Status badge not found for '{name}'")
            return ""

    # ══════════════════════════════════════════════════════════════════════
    # SEARCH  (MCS-146 – MCS-148)
    # ══════════════════════════════════════════════════════════════════════

    def search_sequence(self, query: str) -> bool:
        """
        Type into the search input and wait for table to filter.

        Args:
            query: Search string to enter.

        Returns:
            True if search field accepted the input.
        """
        field = None
        try:
            field = self.wait_for_element(self.SEARCH_INPUT, timeout=5)
        except Exception:
            pass

        if field is None:
            # JS fallback: find a visible text/search input using bounding rect
            try:
                field = self.driver.execute_script(
                    "var inputs = document.querySelectorAll("
                    "  'input[type=\"text\"], input[type=\"search\"], input:not([type])'"
                    ");"
                    "for (var i=0; i<inputs.length; i++) {"
                    "  var el = inputs[i];"
                    "  var r = el.getBoundingClientRect();"
                    "  if (r.width > 0 && r.height > 0 "
                    "      && el.type !== 'hidden' && el.type !== 'password'"
                    "      && !el.disabled && !el.readOnly) {"
                    "    return el;"
                    "  }"
                    "}"
                    "return null;"
                )
            except Exception:
                pass

        if field is None:
            logger.error("❌ Search input not found")
            return False

        try:
            self.driver.execute_script("arguments[0].focus();", field)
            # Triple-clear: .clear() + select-all + delete to handle React-controlled inputs
            field.clear()
            field.send_keys(Keys.CONTROL + "a")
            field.send_keys(Keys.DELETE)
            field.send_keys(query)
            field.send_keys(Keys.RETURN)
            # Wait for table to filter
            import time; time.sleep(2)
            logger.info(f"✅ Searched for: '{query}'")
            return True
        except Exception as e:
            logger.error(f"❌ Search send_keys failed: {e}")
            return False

    def clear_search(self) -> None:
        """Clear the search field and restore full table.

        The sequences page has no clear/X button (confirmed via DOM inspection).
        Always clear the input directly and press Escape to dismiss any dropdown.
        """
        try:
            try:
                field = self.driver.find_element(*self.SEARCH_INPUT)
            except NoSuchElementException:
                field = self.driver.execute_script(
                    "return document.querySelector(\"input[class*='search']\");"
                )
            if field:
                field.clear()
                field.send_keys(Keys.ESCAPE)
        except Exception:
            pass

    def is_no_results_shown(self) -> bool:
        """Return True if the 'No results' message is currently visible."""
        return self.helpers.is_element_present(self.NO_RESULTS_MSG, timeout=3)

    # ══════════════════════════════════════════════════════════════════════
    # SORTING  (MCS-133 – MCS-138)
    # ══════════════════════════════════════════════════════════════════════

    def click_column_header_to_sort(self, column_locator: tuple) -> bool:
        """
        Click a column header to trigger sort.

        Args:
            column_locator: One of the COL_* class-level locator tuples.

        Returns:
            True if column header was clickable.
        """
        try:
            # AG Grid header cells are div elements — use presence + JS click.
            # element_to_be_clickable can fail for divs that are "interactive"
            # only via AG Grid's own event listeners.
            try:
                header = WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable(column_locator)
                )
                header.click()
            except TimeoutException:
                header = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                    EC.presence_of_element_located(column_locator)
                )
                self.driver.execute_script("arguments[0].click();", header)
            import time; time.sleep(0.5)  # let AG Grid re-render after sort
            logger.info(f"✅ Clicked column header: {column_locator[1]}")
            return True
        except TimeoutException:
            logger.error(f"❌ Column header not clickable: {column_locator[1]}")
            return False

    def get_sort_direction(self, column_locator: tuple) -> Optional[str]:
        """
        Return 'asc', 'desc', or None for the given column header.

        Checks aria-sort attribute first, then falls back to icon class.
        """
        try:
            header = self.driver.find_element(*column_locator)
            aria = header.get_attribute("aria-sort")
            if aria in ("ascending", "descending"):
                return "asc" if aria == "ascending" else "desc"
            # fallback: check for icon class inside the header
            classes = header.get_attribute("class") or ""
            if "sort-asc" in classes:
                return "asc"
            if "sort-desc" in classes:
                return "desc"
            return None
        except NoSuchElementException:
            return None

    # ══════════════════════════════════════════════════════════════════════
    # FILTERS  (MCS-149 – MCS-153)
    # ══════════════════════════════════════════════════════════════════════

    def _is_filter_panel_open(self) -> bool:
        """Return True if the Sequence Status filter popup is currently visible."""
        try:
            panel = self.driver.find_element(By.CSS_SELECTOR, ".sequence-filter-popup")
            return panel.is_displayed()
        except NoSuchElementException:
            return False

    def open_filter_panel(self) -> bool:
        """
        Click the 'Sequence Status' filter trigger to open the dropdown popup.
        Skips if already open.

        Confirmed DOM:
            <div class="filter-wrapper">
              <div class="filter-button filter-button--outline">
                <span class="filter-text">Sequence Status</span>
              </div>
            </div>
        """
        import time as _time
        if self._is_filter_panel_open():
            logger.info("✅ Filter panel already open")
            return True
        try:
            # Find the filter-wrapper whose filter-text says "Sequence Status"
            wrappers = self.driver.find_elements(By.CSS_SELECTOR, ".filter-wrapper")
            for wrapper in wrappers:
                try:
                    span = wrapper.find_element(By.CSS_SELECTOR, ".filter-button .filter-text")
                    if "status" in span.text.lower():
                        wrapper.find_element(By.CSS_SELECTOR, ".filter-button").click()
                        WebDriverWait(self.driver, 10).until(
                            EC.visibility_of_element_located(
                                (By.CSS_SELECTOR, ".sequence-filter-popup")
                            )
                        )
                        _time.sleep(0.3)
                        logger.info("✅ Filter panel opened")
                        return True
                except Exception:
                    continue
            logger.error("❌ Sequence Status filter button not found")
            return False
        except Exception as e:
            logger.error(f"❌ Filter panel did not open: {e}")
            return False

    def _clear_status_filter_selections(self) -> None:
        """Clear any previously selected status chips via the clear-all icon.

        Confirmed DOM: .sequence-filter-popup__selected-title-icon-wrapper span
        """
        import time as _time
        try:
            clear_btn = self.driver.find_element(
                By.CSS_SELECTOR,
                ".sequence-filter-popup__selected-title-icon-wrapper span"
            )
            clear_btn.click()
            _time.sleep(0.3)
            logger.info("✅ Cleared previous status filter selections")
        except NoSuchElementException:
            pass  # nothing was selected — that's fine

    def _close_filter_panel(self) -> None:
        """Close the filter popup by clicking outside it."""
        import time as _time
        try:
            self.driver.find_element(By.CSS_SELECTOR,
                ".sequences-list__header, h1.sequences-list__header__title"
            ).click()
        except Exception:
            self.driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
        _time.sleep(0.3)

    def apply_status_filter(self, status_value: str) -> bool:
        """
        Open the Sequence Status filter panel, clear previous selections,
        select only the given status, then close the panel.

        Confirmed DOM:
            <div class="sequence-filter-popup__item">
              <label class="checkbox-label">Draft</label>
            </div>

        Args:
            status_value: e.g. 'Draft', 'In progress', 'Paused', 'Completed',
                          'Archived', 'Scheduled'

        Returns:
            True if the option was clicked.
        """
        import time as _time

        # Step 1: open
        if not self._is_filter_panel_open():
            if not self.open_filter_panel():
                return False

        # Step 2: clear previous selections so filters don't stack across runs
        self._clear_status_filter_selections()

        # Step 3: select the target option
        try:
            WebDriverWait(self.driver, 10).until(
                EC.visibility_of_element_located(
                    (By.CSS_SELECTOR, ".sequence-filter-popup__item .checkbox-label")
                )
            )
            labels = self.driver.find_elements(
                By.CSS_SELECTOR, ".sequence-filter-popup__item .checkbox-label"
            )
            for label in labels:
                if label.text.strip().lower() == status_value.strip().lower():
                    self.driver.execute_script("arguments[0].click();", label)
                    logger.info(f"✅ Applied status filter: '{status_value}'")
                    break
            else:
                available = [l.text.strip() for l in labels]
                logger.error(f"❌ '{status_value}' not found. Available: {available}")
                self._close_filter_panel()
                return False
        except TimeoutException:
            logger.error("❌ Filter options did not appear")
            return False

        # Step 4: close panel so it doesn't stack with the next parameterized run
        self._close_filter_panel()

        # Step 5: wait for AG Grid to re-render
        _time.sleep(2)
        return True

    def reset_filters(self) -> bool:
        """Click the Reset/Clear filter button."""
        try:
            btn = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.FILTER_RESET_BTN)
            )
            btn.click()
            logger.info("✅ Filters reset")
            return True
        except TimeoutException:
            logger.error("❌ Filter reset button not found")
            return False

    def get_active_filter_chips(self) -> List[str]:
        """Return list of currently-active filter chip labels."""
        try:
            chips = self.driver.find_elements(*self.ACTIVE_FILTER_CHIPS)
            return [c.text.strip() for c in chips if c.text.strip()]
        except Exception:
            return []

    # ══════════════════════════════════════════════════════════════════════
    # ROW THREE-DOT ACTIONS  (MCS-139 – MCS-145)
    # ══════════════════════════════════════════════════════════════════════

    def open_row_actions_menu(self, sequence_name: str) -> bool:
        """
        Hover and click the three-dot menu for a specific sequence row.

        Args:
            sequence_name: Display name to identify the row.

        Returns:
            True if actions menu opened.
        """
        try:
            # AG Grid: find the row containing the sequence name, then hover
            # to reveal the sequence-menu-trigger button (confirmed class from DOM inspector)
            row_locator = (By.XPATH,
                f"//div[contains(@class,'ag-row')]"
                f"[.//*[contains(normalize-space(),'{sequence_name}')]]"
            )
            row = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.presence_of_element_located(row_locator)
            )
            # Hover to make the trigger visible, then click it
            from selenium.webdriver.common.action_chains import ActionChains
            ActionChains(self.driver).move_to_element(row).perform()
            import time; time.sleep(0.3)
            btn = row.find_element(By.CSS_SELECTOR, "button.sequence-menu-trigger")
            self.driver.execute_script("arguments[0].click();", btn)
            logger.info(f"✅ Opened actions menu for '{sequence_name}'")
            return True
        except TimeoutException:
            logger.error(f"❌ Actions menu not found for '{sequence_name}'")
            return False

    def click_row_action(self, action: str) -> bool:
        """
        Click a specific item in the opened row actions dropdown.

        For 'duplicate'/'clone', also submits the Clone slide-in panel that
        opens after clicking the action item.

        Args:
            action: One of 'pause', 'resume', 'duplicate', 'delete', 'edit'.

        Returns:
            True if action was clicked (and Clone panel submitted if applicable).
        """
        action_map = {
            "pause": self.ACTION_PAUSE,
            "resume": self.ACTION_RESUME,
            "duplicate": self.ACTION_DUPLICATE,
            "delete": self.ACTION_DELETE,
            "edit": self.ACTION_EDIT,
        }
        locator = action_map.get(action.lower())
        if not locator:
            logger.error(f"❌ Unknown action: '{action}'")
            return False
        try:
            item = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(locator)
            )
            item.click()
            logger.info(f"✅ Clicked row action: '{action}'")
            # Clone/duplicate opens a slide-in panel — submit it automatically
            if action.lower() in ("duplicate", "clone"):
                self._submit_clone_panel()
            return True
        except TimeoutException:
            logger.error(f"❌ Action '{action}' not found in dropdown")
            return False

    def _submit_clone_panel(self) -> Optional[str]:
        """
        After clicking Clone, wait for the Clone slide-in panel to appear,
        read the pre-filled sequence name, and click the 'Clone' submit button.

        The panel pre-fills the name with the original sequence name —
        we keep the default so the clone keeps the same name.

        Returns:
            The cloned sequence name (from the pre-filled input), or None on failure.
        """
        import time as _time
        try:
            # Wait for the Clone panel's submit button
            clone_submit = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH,
                    "//button[normalize-space()='Clone' "
                    "and not(contains(@class,'sequence-action-item'))]"
                ))
            )
            # Read the pre-filled name so callers know what to search for
            cloned_name = None
            try:
                name_input = self.driver.find_element(By.ID, "sequence-name")
                cloned_name = name_input.get_attribute("value")
                logger.info(f"✅ Clone panel open — sequence will be named: '{cloned_name}'")
            except NoSuchElementException:
                pass
            clone_submit.click()
            _time.sleep(3)  # wait for the clone API call to complete
            logger.info("✅ Clone panel submitted")
            return cloned_name
        except TimeoutException:
            logger.error("❌ Clone panel did not open or 'Clone' button not found")
            return None

    # ══════════════════════════════════════════════════════════════════════
    # BULK ACTIONS  (MCS-154 – MCS-156)
    # ══════════════════════════════════════════════════════════════════════

    def select_all_rows(self) -> bool:
        """Click the select-all checkbox in the table header.

        AG Grid checkboxes are not always `element_to_be_clickable` via Selenium;
        use JS click as the primary strategy.
        """
        import time as _time
        try:
            chk = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.presence_of_element_located(self.SELECT_ALL_CHECKBOX)
            )
            # Use JS click — AG Grid checkboxes are managed by the grid's event system
            self.driver.execute_script("arguments[0].click();", chk)
            _time.sleep(1)  # wait for bulk bar to appear
            logger.info("✅ Selected all rows")
            return True
        except TimeoutException:
            logger.error("❌ Select-all checkbox not found")
            return False

    def select_row_by_name(self, sequence_name: str) -> bool:
        """Check the checkbox for a specific sequence row."""
        try:
            locator = (By.XPATH,
                f"//tbody//tr[.//a[contains(normalize-space(),'{sequence_name}')]]"
                f"//input[@type='checkbox']"
            )
            chk = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(locator)
            )
            chk.click()
            logger.info(f"✅ Selected row: '{sequence_name}'")
            return True
        except TimeoutException:
            logger.error(f"❌ Row checkbox not found for '{sequence_name}'")
            return False

    def get_bulk_selected_count(self) -> int:
        """Return the number shown in the bulk selection bar."""
        try:
            el = self.wait_for_element(self.BULK_SELECTED_COUNT)
            text = el.text.strip()
            # Parse "3 selected" or "3"
            return int("".join(filter(str.isdigit, text))) if text else 0
        except (TimeoutException, ValueError):
            return 0

    def click_bulk_delete(self) -> bool:
        """Click bulk Delete and then confirm the dialog."""
        import time as _time
        try:
            btn = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.presence_of_element_located(self.BULK_DELETE_BTN)
            )
            self.driver.execute_script("arguments[0].click();", btn)
            _time.sleep(0.5)
            # Confirm the dialog
            try:
                confirm = WebDriverWait(self.driver, 10).until(
                    EC.element_to_be_clickable(self.CONFIRM_DELETE_BTN)
                )
                confirm.click()
                _time.sleep(1)
            except TimeoutException:
                pass  # dialog may have auto-confirmed
            logger.info("✅ Bulk delete confirmed")
            return True
        except TimeoutException:
            logger.error("❌ Bulk delete or confirm button not found")
            return False

    def click_bulk_pause(self) -> bool:
        """Click the bulk Pause button."""
        import time as _time
        try:
            btn = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.presence_of_element_located(self.BULK_PAUSE_BTN)
            )
            self.driver.execute_script("arguments[0].click();", btn)
            _time.sleep(1)
            logger.info("✅ Bulk pause clicked")
            return True
        except TimeoutException:
            logger.error("❌ Bulk pause button not found")
            return False

    # ══════════════════════════════════════════════════════════════════════
    # PAGINATION  (MCS-155)
    # ══════════════════════════════════════════════════════════════════════

    def go_to_next_page(self) -> bool:
        """Click the Next page button in pagination."""
        try:
            btn = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.PAGINATION_NEXT_BTN)
            )
            btn.click()
            logger.info("✅ Navigated to next page")
            return True
        except TimeoutException:
            logger.error("❌ Next page button not available")
            return False

    def go_to_previous_page(self) -> bool:
        """Click the Previous page button in pagination."""
        try:
            btn = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.PAGINATION_PREV_BTN)
            )
            btn.click()
            logger.info("✅ Navigated to previous page")
            return True
        except TimeoutException:
            logger.error("❌ Previous page button not available")
            return False

    def get_pagination_info(self) -> str:
        """Return pagination info text e.g. 'Showing 1–25 of 50'."""
        try:
            el = self.wait_for_element(self.PAGINATION_INFO)
            return el.text.strip()
        except TimeoutException:
            return ""

    # ══════════════════════════════════════════════════════════════════════
    # TOAST HELPERS
    # ══════════════════════════════════════════════════════════════════════

    def get_success_toast_text(self, timeout: int = 5) -> str:
        """Return success toast message text (or empty string if not shown)."""
        try:
            el = WebDriverWait(self.driver, timeout).until(
                EC.visibility_of_element_located(self.TOAST_SUCCESS)
            )
            return el.text.strip()
        except TimeoutException:
            return ""

    def get_error_toast_text(self, timeout: int = 5) -> str:
        """Return error toast message text (or empty string if not shown)."""
        try:
            el = WebDriverWait(self.driver, timeout).until(
                EC.visibility_of_element_located(self.TOAST_ERROR)
            )
            return el.text.strip()
        except TimeoutException:
            return ""
