"""
Sequence Detail Page Object — "Inside a Sequence" shell.

Covers MCS-157 to MCS-173 (Inside a Sequence module):
  - Back navigation / breadcrumbs  (MCS-157 – MCS-158)
  - Tab visibility based on sequence state  (MCS-159 – MCS-165)
  - Launch button state and validation  (MCS-166 – MCS-173)
  - Sequence status badge inside the detail view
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


class SequenceDetailPage(UserProfile):
    """
    Page Object for the Sequence Detail View (inside a sequence).

    This page is the shell container that houses all sub-tabs:
    Overview, Steps, Settings, Recipients, Errors, Tasks, Manual Emails.

    Tab visibility rules:
      Draft sequence   → Overview (disabled), Steps, Settings, Recipients
      Active sequence  → Overview, Steps, Settings, Recipients, Errors, Tasks
      Completed/Paused → All tabs visible

    Usage::

        detail = SequenceDetailPage(driver)
        detail.wait_for_page_load()
        detail.click_tab("Steps")
        detail.click_launch_button()
    """

    # ──────────────────────────────────────────────────────────────────────
    # PAGE SHELL
    # ──────────────────────────────────────────────────────────────────────
    PAGE_HEADER        = (By.CSS_SELECTOR, "[data-testid='sequence-detail-header'], .sequence-header, .page-header")
    SEQUENCE_TITLE     = (By.CSS_SELECTOR,
        "[data-testid='sequence-title'], h1.sequence-name, .sequence-detail-title"
    )
    SEQUENCE_STATUS_BADGE = (By.CSS_SELECTOR,
        "[data-testid='sequence-status'], .sequence-status .badge, .status-badge"
    )

    # ──────────────────────────────────────────────────────────────────────
    # BREADCRUMBS  (MCS-157 – MCS-158)
    # ──────────────────────────────────────────────────────────────────────
    BREADCRUMB_CONTAINER  = (By.CSS_SELECTOR, "nav[aria-label='breadcrumb'], .breadcrumb, [data-testid='breadcrumb']")
    BREADCRUMB_SEQUENCES  = (By.XPATH,
        "//nav[@aria-label='breadcrumb']//a[normalize-space()='Sequences'] "
        "| //nav[@aria-label='breadcrumb']//*[normalize-space()='Sequences']"
        "| //*[@data-testid='breadcrumb']//*[normalize-space()='Sequences']"
    )
    # Back button — the "<" arrow shown in the header next to the sequence title.
    # URL after creation: /sequence/edit/{id}#sequence/sequences/all
    BACK_BUTTON           = (By.CSS_SELECTOR,
        "a[href*='sequences/all'], a[href*='/sequences'], "
        "button[aria-label='Back'], [data-testid='back-btn'], .back-arrow, "
        "button.go-back"
    )

    # ──────────────────────────────────────────────────────────────────────
    # TABS  (MCS-159 – MCS-165)
    # ──────────────────────────────────────────────────────────────────────
    TAB_CONTAINER = (By.CSS_SELECTOR,
        "[role='tablist'], .sequence-tabs, [data-testid='sequence-tabs']"
    )
    # Individual tab locators (for direct clicks and state checks)
    # NOTE: The actual UI labels are "Sequence", "Recipients", "Settings".
    # "Sequence" tab is the step builder — it replaces the old "Steps" label.
    # Tab locators: standalone [role='tab'], anchor links, CSS class fallbacks
    TAB_OVERVIEW   = (By.XPATH, "//*[@role='tab'][normalize-space()='Overview'] | //a[normalize-space()='Overview'] | //*[contains(@class,'tab')][normalize-space()='Overview'] | //*[@data-tab='overview']")
    TAB_STEPS      = (By.XPATH, "//*[@role='tab'][normalize-space()='Sequence' or normalize-space()='Steps'] | //a[normalize-space()='Sequence' or normalize-space()='Steps'] | //*[contains(@class,'tab')][normalize-space()='Sequence' or normalize-space()='Steps'] | //*[@data-tab='sequence'] | //*[@data-tab='steps']")
    TAB_SETTINGS   = (By.XPATH, "//*[@role='tab'][normalize-space()='Settings'] | //a[normalize-space()='Settings'] | //*[contains(@class,'tab')][normalize-space()='Settings'] | //*[@data-tab='settings']")
    TAB_RECIPIENTS = (By.XPATH, "//*[@role='tab'][normalize-space()='Recipients'] | //a[normalize-space()='Recipients'] | //*[contains(@class,'tab')][normalize-space()='Recipients'] | //*[@data-tab='recipients']")
    TAB_ERRORS     = (By.XPATH, "//*[@role='tab'][normalize-space()='Errors'] | //a[normalize-space()='Errors'] | //*[contains(@class,'tab')][normalize-space()='Errors'] | //*[@data-tab='errors']")
    TAB_TASKS      = (By.XPATH, "//*[@role='tab'][normalize-space()='Tasks'] | //a[normalize-space()='Tasks'] | //*[contains(@class,'tab')][normalize-space()='Tasks'] | //*[@data-tab='tasks']")
    TAB_MANUAL_EMAILS = (By.XPATH, "//*[@role='tab'][normalize-space()='Manual Emails'] | //a[normalize-space()='Manual Emails'] | //*[contains(@class,'tab')][normalize-space()='Manual Emails'] | //*[@data-tab='manual-emails']")

    # All tabs selector — used to get visible tab labels
    ALL_TABS = (By.CSS_SELECTOR,
        "[role='tab'], .sequence-tabs .tab, [data-testid='sequence-tabs'] .tab, "
        "[class*='sequence-tab'] a, [class*='tabs'] a[href^='#']"
    )

    # Tab state: aria-selected or class-based active
    ACTIVE_TAB = (By.CSS_SELECTOR,
        "[role='tab'][aria-selected='true'], .tab.active, [data-testid='tab'].active, "
        "[class*='tab--active'], [class*='tab'][class*='active']"
    )

    # ──────────────────────────────────────────────────────────────────────
    # TAB CONTENT PANEL (generic active-panel selector)
    # ──────────────────────────────────────────────────────────────────────
    ACTIVE_TAB_PANEL = (By.CSS_SELECTOR,
        "[role='tabpanel']:not([hidden]), .tab-content.active, [data-testid='tab-panel'], "
        ".tab-pane.active, [class*='tab-content'], [class*='sequence-content']"
    )

    # ──────────────────────────────────────────────────────────────────────
    # INIT
    # ──────────────────────────────────────────────────────────────────────
    def __init__(self, driver):
        super().__init__(driver)
        self.helpers = SeleniumHelpers(driver)
        self.wait = WebDriverWait(driver, self.DEFAULT_TIMEOUT)

    # ══════════════════════════════════════════════════════════════════════
    # PAGE LOAD
    # ══════════════════════════════════════════════════════════════════════

    def wait_for_page_load(self, timeout: int = None) -> bool:
        """
        Wait until the sequence detail page header is visible.

        Returns:
            True if page loaded, False if timed out.
        """
        t = timeout or self.DEFAULT_TIMEOUT
        try:
            # After creation the URL is /sequence/edit/{id}
            WebDriverWait(self.driver, t).until(
                EC.url_contains("/sequence/edit/")
            )
            # Soft-wait for the tab bar — different builds may use different markup
            # (some use [role='tablist'], others use custom CSS classes).
            # A tab-bar absence here is non-fatal; click_tab() will report
            # specifically if a tab cannot be clicked.
            try:
                WebDriverWait(self.driver, min(t, 5)).until(
                    EC.visibility_of_element_located(self.TAB_STEPS)
                )
            except TimeoutException:
                logger.warning(
                    "⚠️ Tab bar not visible via [role='tablist'] selector — "
                    "page may still be usable"
                )
            logger.info("✅ Sequence detail page loaded")
            return True
        except TimeoutException:
            logger.error("❌ Sequence detail page did not load")
            return False

    def get_sequence_title(self) -> str:
        """Return the sequence name as shown in the page header."""
        try:
            el = self.wait_for_element(self.SEQUENCE_TITLE)
            return el.text.strip()
        except TimeoutException:
            return ""

    def get_sequence_status(self) -> str:
        """Return the status badge text: 'Draft', 'Active', 'Paused', 'Completed'."""
        try:
            el = self.wait_for_element(self.SEQUENCE_STATUS_BADGE)
            return el.text.strip()
        except TimeoutException:
            return ""

    # ══════════════════════════════════════════════════════════════════════
    # NAVIGATION  (MCS-157 – MCS-158)
    # ══════════════════════════════════════════════════════════════════════

    def click_back_button(self) -> bool:
        """
        Click the back arrow / back button to return to the sequences list (MCS-157).

        Returns:
            True if navigation back succeeded.
        """
        try:
            btn = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.BACK_BUTTON)
            )
            btn.click()
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.url_contains("/sequences")
            )
            logger.info("✅ Navigated back to Sequences list via back button")
            return True
        except TimeoutException:
            logger.error("❌ Back button not found or navigation failed")
            return False

    def click_sequences_breadcrumb(self) -> bool:
        """
        Click 'Sequences' in the breadcrumb trail to return to the list (MCS-157–158).

        Returns:
            True if navigation back succeeded.
        """
        try:
            link = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.BREADCRUMB_SEQUENCES)
            )
            link.click()
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.url_contains("/sequences")
            )
            logger.info("✅ Navigated back via Sequences breadcrumb")
            return True
        except TimeoutException:
            logger.error("❌ Sequences breadcrumb not found or navigation failed")
            return False

    def get_breadcrumb_items(self) -> List[str]:
        """Return all breadcrumb item texts as a list (MCS-158)."""
        try:
            container = self.wait_for_element(self.BREADCRUMB_CONTAINER)
            items = container.find_elements(By.CSS_SELECTOR, "li, a, span[aria-current]")
            return [i.text.strip() for i in items if i.text.strip()]
        except TimeoutException:
            return []

    # ══════════════════════════════════════════════════════════════════════
    # TABS  (MCS-159 – MCS-165)
    # ══════════════════════════════════════════════════════════════════════

    def get_visible_tabs(self) -> List[str]:
        """
        Return the text labels of all visible (non-hidden) tabs.

        Returns:
            List of tab label strings.
        """
        try:
            tabs = self.driver.find_elements(*self.ALL_TABS)
            return [t.text.strip() for t in tabs if t.is_displayed() and t.text.strip()]
        except Exception:
            return []

    def click_tab(self, tab_name: str) -> bool:
        """
        Click a tab by name.

        Args:
            tab_name: One of 'Overview','Steps','Settings','Recipients',
                      'Errors','Tasks','Manual Emails'.

        Returns:
            True if tab was found and clicked.
        """
        tab_map = {
            "overview":      self.TAB_OVERVIEW,
            "steps":         self.TAB_STEPS,
            "sequence":      self.TAB_STEPS,   # actual label in current UI
            "settings":      self.TAB_SETTINGS,
            "recipients":    self.TAB_RECIPIENTS,
            "errors":        self.TAB_ERRORS,
            "tasks":         self.TAB_TASKS,
            "manual emails": self.TAB_MANUAL_EMAILS,
            "manual_emails": self.TAB_MANUAL_EMAILS,
        }
        locator = tab_map.get(tab_name.lower())
        if not locator:
            # Generic fallback: search by text
            locator = (By.XPATH,
                f"//*[@role='tablist']//*[normalize-space()='{tab_name}']"
            )
        try:
            tab = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(locator)
            )
            tab.click()
            # Wait for active tab panel to update
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.presence_of_element_located(self.ACTIVE_TAB_PANEL)
            )
            logger.info(f"✅ Clicked tab: '{tab_name}'")
            return True
        except TimeoutException:
            logger.error(f"❌ Tab '{tab_name}' not found or not clickable")
            return False

    def get_active_tab_name(self) -> str:
        """Return the name of the currently active tab."""
        try:
            active = self.wait_for_element(self.ACTIVE_TAB)
            return active.text.strip()
        except TimeoutException:
            return ""

    def is_tab_visible(self, tab_name: str) -> bool:
        """Return True if the named tab exists in the tab bar."""
        return tab_name in self.get_visible_tabs()

    def is_tab_disabled(self, tab_name: str) -> bool:
        """
        Return True if the named tab is visible but disabled (aria-disabled or class).

        Args:
            tab_name: Tab label text.

        Returns:
            True if tab is disabled.
        """
        try:
            locator = (By.XPATH,
                f"//*[@role='tablist']//*[normalize-space()='{tab_name}']"
            )
            tab_el = self.driver.find_element(*locator)
            aria = tab_el.get_attribute("aria-disabled") or ""
            classes = tab_el.get_attribute("class") or ""
            return aria == "true" or "disabled" in classes
        except NoSuchElementException:
            return False

    # ══════════════════════════════════════════════════════════════════════
    # LAUNCH BUTTON  (MCS-166 – MCS-173)
    # ══════════════════════════════════════════════════════════════════════

    def is_launch_button_visible(self) -> bool:
        """Return True if the Launch button is present on the page."""
        return self.helpers.is_element_present(self.LAUNCH_BTN, timeout=3)

    def is_launch_button_enabled(self) -> bool:
        """Return True if the Launch button is enabled (not disabled)."""
        try:
            btn = self.driver.find_element(*self.LAUNCH_BTN)
            return btn.is_enabled() and btn.get_attribute("disabled") is None
        except NoSuchElementException:
            return False

    def click_launch_button(self) -> bool:
        """
        Click the Launch / Launch Sequence button (MCS-166).

        Returns:
            True if button was clicked.
        """
        try:
            btn = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.LAUNCH_BTN)
            )
            btn.click()
            logger.info("✅ Clicked Launch button")
            return True
        except TimeoutException:
            logger.error("❌ Launch button not found or not clickable")
            return False

    def confirm_launch(self) -> bool:
        """Confirm the launch dialog if it appears (MCS-167)."""
        try:
            btn = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.LAUNCH_CONFIRM_BTN)
            )
            btn.click()
            logger.info("✅ Launch confirmed")
            return True
        except TimeoutException:
            logger.error("❌ Launch confirm button not found")
            return False

    def cancel_launch(self) -> bool:
        """Cancel the launch dialog (MCS-167)."""
        try:
            btn = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.LAUNCH_CANCEL_BTN)
            )
            btn.click()
            logger.info("✅ Launch cancelled")
            return True
        except TimeoutException:
            logger.error("❌ Launch cancel button not found")
            return False

    def get_launch_validation_errors(self) -> List[str]:
        """
        Return a list of validation error messages blocking launch (MCS-168 – MCS-172).
        e.g. ['At least one step is required', 'At least one recipient is required']
        """
        try:
            errors = self.driver.find_elements(*self.LAUNCH_VALIDATION_ERRORS)
            return [e.text.strip() for e in errors if e.text.strip()]
        except Exception:
            return []

    def launch_sequence(self) -> bool:
        """
        High-level: click Launch + confirm dialog.

        Returns:
            True if sequence successfully launched (status changes to 'Active').
        """
        if not self.click_launch_button():
            return False
        # Some flows show a confirm dialog, others launch immediately
        if self.helpers.is_element_present(self.LAUNCH_CONFIRM_BTN, timeout=3):
            if not self.confirm_launch():
                return False
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                lambda d: self.get_sequence_status() in ("Active", "active", "Launched", "launched")
            )
            logger.info("✅ Sequence launched successfully")
            return True
        except TimeoutException:
            logger.warning("⚠️ Sequence status did not update after launch")
            return False

    # ══════════════════════════════════════════════════════════════════════
    # HEADER QUICK ACTIONS
    # ══════════════════════════════════════════════════════════════════════

    def click_pause(self) -> bool:
        """Click the Pause button in the sequence header."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.PAUSE_BTN)
            ).click()
            logger.info("✅ Sequence paused")
            return True
        except TimeoutException:
            logger.error("❌ Pause button not found")
            return False

    def click_resume(self) -> bool:
        """Click the Resume button in the sequence header."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.RESUME_BTN)
            ).click()
            logger.info("✅ Sequence resumed")
            return True
        except TimeoutException:
            logger.error("❌ Resume button not found")
            return False
