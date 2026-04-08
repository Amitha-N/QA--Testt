"""
Settings Tab Page Object.

Covers MCS-174 to MCS-188 (Settings tab module):
  - Sequence name editing  (MCS-174)
  - Schedule display and timezone  (MCS-175)
  - Sender management: add, remove, prioritize  (MCS-176 – MCS-181)
  - Advanced settings: opt-out, unsubscribe, notifications  (MCS-182 – MCS-188)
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


class SettingsTabPage(UserProfile):
    """
    Page Object for the Settings tab within a sequence detail view.

    Assumes the caller has already navigated to the sequence detail and
    clicked the 'Settings' tab.

    Usage::

        settings = SettingsTabPage(driver)
        settings.wait_for_tab_load()
        settings.update_sequence_name("New Name Q2 2025")
        settings.add_sender("new.sender@company.com")
    """

    # ──────────────────────────────────────────────────────────────────────
    # TAB PANEL
    # ──────────────────────────────────────────────────────────────────────
    TAB_PANEL = (By.CSS_SELECTOR,
        "[data-testid='settings-panel'], .settings-tab, [role='tabpanel']"
    )

    # ──────────────────────────────────────────────────────────────────────
    # SEQUENCE NAME  (MCS-174)
    # ──────────────────────────────────────────────────────────────────────
    NAME_SECTION     = (By.CSS_SELECTOR,
        "[data-testid='settings-name-section'], .settings-name-section"
    )
    NAME_EDIT_BTN    = (By.XPATH,
        "//*[@data-testid='settings-name-section']//button[normalize-space()='Edit'] "
        "| //*[@class[contains(.,'settings-name')]]//button[normalize-space()='Edit']"
    )
    NAME_INPUT       = (By.CSS_SELECTOR,
        "[data-testid='settings-name-input'], input[name='sequence_name'], "
        "input[placeholder*='Sequence name' i]"
    )
    NAME_SAVE_BTN    = (By.XPATH,
        "//*[@data-testid='settings-name-section']//button[normalize-space()='Save']"
        "| //*[@class[contains(.,'settings-name')]]//button[normalize-space()='Save']"
    )
    NAME_CANCEL_BTN  = (By.XPATH,
        "//*[@data-testid='settings-name-section']//button[normalize-space()='Cancel']"
    )
    NAME_ERROR_MSG   = (By.CSS_SELECTOR,
        "[data-testid='settings-name-error'], .settings-name-error"
    )
    NAME_DISPLAY     = (By.CSS_SELECTOR,
        "[data-testid='settings-name-display'], .settings-name-value"
    )

    # ──────────────────────────────────────────────────────────────────────
    # SCHEDULE  (MCS-175)
    # ──────────────────────────────────────────────────────────────────────
    SCHEDULE_SECTION      = (By.CSS_SELECTOR,
        "[data-testid='settings-schedule'], .schedule-section"
    )
    SCHEDULE_DISPLAY      = (By.CSS_SELECTOR,
        "[data-testid='schedule-display'], .schedule-summary"
    )
    SCHEDULE_EDIT_BTN     = (By.XPATH,
        "//*[@data-testid='settings-schedule']//button[normalize-space()='Edit'] "
        "| //*[@class[contains(.,'schedule')]]//button[normalize-space()='Edit']"
    )
    TIMEZONE_DISPLAY      = (By.CSS_SELECTOR,
        "[data-testid='timezone-display'], .timezone-value, .schedule-timezone"
    )
    TIMEZONE_DROPDOWN     = (By.CSS_SELECTOR,
        "[data-testid='timezone-dropdown'], select[name='timezone']"
    )
    WORKING_DAYS_DISPLAY  = (By.CSS_SELECTOR,
        "[data-testid='working-days'], .working-days-display"
    )
    WORKING_HOURS_DISPLAY = (By.CSS_SELECTOR,
        "[data-testid='working-hours'], .working-hours-display"
    )
    SCHEDULE_SAVE_BTN     = (By.XPATH,
        "//*[@data-testid='settings-schedule']//button[normalize-space()='Save']"
    )

    # ──────────────────────────────────────────────────────────────────────
    # SENDERS  (MCS-176 – MCS-181)
    # ──────────────────────────────────────────────────────────────────────
    SENDERS_SECTION       = (By.CSS_SELECTOR,
        "[data-testid='settings-senders'], .senders-section"
    )
    SENDERS_EDIT_BTN      = (By.XPATH,
        "//*[@data-testid='settings-senders']//button[normalize-space()='Edit'] "
        "| //*[@class[contains(.,'senders')]]//button[normalize-space()='Edit']"
    )
    SENDER_LIST_ITEMS     = (By.CSS_SELECTOR,
        "[data-testid='sender-item'], .sender-item, [data-testid='settings-senders'] li, "
        ".senders-field__multi-value-name, [class*='senders-field__multi-value'], "
        "[class*='sender-chip'], [class*='sender-tag'], [class*='sender-name']"
    )
    ADD_SENDER_BTN        = (By.XPATH,
        "//button[normalize-space()='Add Sender' or normalize-space()='+ Add Sender']"
    )
    SENDER_DROPDOWN       = (By.CSS_SELECTOR,
        "[data-testid='sender-add-dropdown'], .sender-add-select"
    )
    REMOVE_SENDER_BTN     = (By.CSS_SELECTOR,
        "[data-testid='remove-sender'], .remove-sender-btn, button[aria-label*='remove sender' i]"
    )
    SENDER_PRIORITY_UP    = (By.CSS_SELECTOR,
        "[data-testid='sender-priority-up'], .priority-up, button[aria-label='Move up']"
    )
    SENDER_PRIORITY_DOWN  = (By.CSS_SELECTOR,
        "[data-testid='sender-priority-down'], .priority-down, button[aria-label='Move down']"
    )
    SENDERS_SAVE_BTN      = (By.XPATH,
        "//*[@data-testid='settings-senders']//button[normalize-space()='Save']"
    )
    SENDERS_CANCEL_BTN    = (By.XPATH,
        "//*[@data-testid='settings-senders']//button[normalize-space()='Cancel']"
    )
    MIN_SENDER_ERROR      = (By.CSS_SELECTOR,
        "[data-testid='sender-min-error'], .sender-min-error"
    )

    # ──────────────────────────────────────────────────────────────────────
    # ADVANCED SETTINGS  (MCS-182 – MCS-188)
    # ──────────────────────────────────────────────────────────────────────
    ADVANCED_SECTION          = (By.CSS_SELECTOR,
        "[data-testid='settings-advanced'], .advanced-settings"
    )
    ADVANCED_EDIT_BTN         = (By.XPATH,
        "//*[@data-testid='settings-advanced']//button[normalize-space()='Edit']"
    )
    OPT_OUT_TOGGLE            = (By.CSS_SELECTOR,
        "[data-testid='opt-out-toggle'], input[name='opt_out'], label[for*='opt-out'] input"
    )
    UNSUBSCRIBE_TOGGLE        = (By.CSS_SELECTOR,
        "[data-testid='unsubscribe-toggle'], input[name='unsubscribe_link']"
    )
    NOTIFY_ON_REPLY_TOGGLE    = (By.CSS_SELECTOR,
        "[data-testid='notify-reply-toggle'], input[name='notify_on_reply']"
    )
    NOTIFY_ON_MEETING_TOGGLE  = (By.CSS_SELECTOR,
        "[data-testid='notify-meeting-toggle'], input[name='notify_on_meeting']"
    )
    JOB_ATTACH_SECTION        = (By.CSS_SELECTOR,
        "[data-testid='job-attachment'], .job-attachment-section"
    )
    ATTACH_JOB_BTN            = (By.XPATH,
        "//button[contains(normalize-space(),'Attach Job') or normalize-space()='+ Attach Job']"
    )
    ADVANCED_SAVE_BTN         = (By.XPATH,
        "//*[@data-testid='settings-advanced']//button[normalize-space()='Save']"
    )

    # ──────────────────────────────────────────────────────────────────────
    # TOAST / SUCCESS MESSAGES
    # ──────────────────────────────────────────────────────────────────────
    SAVE_SUCCESS_MSG = (By.CSS_SELECTOR,
        ".toast-success, .alert-success, [data-testid='toast-success']"
    )
    SAVE_ERROR_MSG   = (By.CSS_SELECTOR,
        ".toast-error, .alert-danger, [data-testid='toast-error']"
    )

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
        """Wait for the Settings tab panel to be visible."""
        t = timeout or self.DEFAULT_TIMEOUT
        try:
            WebDriverWait(self.driver, t).until(
                EC.visibility_of_element_located(self.TAB_PANEL)
            )
            logger.info("✅ Settings tab loaded")
            return True
        except TimeoutException:
            logger.error("❌ Settings tab panel not found")
            return False

    # ══════════════════════════════════════════════════════════════════════
    # SEQUENCE NAME  (MCS-174)
    # ══════════════════════════════════════════════════════════════════════

    def get_displayed_name(self) -> str:
        """Return the currently-displayed sequence name in settings."""
        try:
            return self.wait_for_element(self.NAME_DISPLAY).text.strip()
        except TimeoutException:
            return ""

    def click_edit_name(self) -> bool:
        """Click the Edit button for the sequence name section."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.NAME_EDIT_BTN)
            ).click()
            self.wait.until(EC.element_to_be_clickable(self.NAME_INPUT))
            logger.info("✅ Name edit mode activated")
            return True
        except TimeoutException:
            logger.error("❌ Name Edit button not found")
            return False

    def update_sequence_name(self, new_name: str) -> bool:
        """
        Edit → clear → type new name → Save (MCS-174).

        Args:
            new_name: The new name to set.

        Returns:
            True if name was saved successfully.
        """
        if not self.click_edit_name():
            return False
        try:
            field = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.NAME_INPUT)
            )
            field.clear()
            field.send_keys(new_name)
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.NAME_SAVE_BTN)
            ).click()
            # Wait for success toast or name to update
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                lambda d: (
                    d.find_elements(*self.SAVE_SUCCESS_MSG) or
                    self.get_displayed_name() == new_name
                )
            )
            logger.info(f"✅ Sequence name updated to '{new_name}'")
            return True
        except TimeoutException:
            logger.error("❌ Sequence name update failed or save timed out")
            return False

    def get_name_validation_error(self) -> str:
        """Return the name field validation error text."""
        try:
            return WebDriverWait(self.driver, 4).until(
                EC.visibility_of_element_located(self.NAME_ERROR_MSG)
            ).text.strip()
        except TimeoutException:
            return ""

    # ══════════════════════════════════════════════════════════════════════
    # SCHEDULE  (MCS-175)
    # ══════════════════════════════════════════════════════════════════════

    def get_schedule_display_text(self) -> str:
        """Return the full schedule summary text (e.g. 'Mon–Fri 9am–5pm (America/New_York)')."""
        try:
            return self.wait_for_element(self.SCHEDULE_DISPLAY).text.strip()
        except TimeoutException:
            return ""

    def get_timezone_display(self) -> str:
        """Return the timezone string shown in settings."""
        try:
            return self.wait_for_element(self.TIMEZONE_DISPLAY).text.strip()
        except TimeoutException:
            return ""

    def get_working_days_display(self) -> str:
        """Return the working days display text."""
        try:
            return self.wait_for_element(self.WORKING_DAYS_DISPLAY).text.strip()
        except TimeoutException:
            return ""

    def get_working_hours_display(self) -> str:
        """Return the working hours display text."""
        try:
            return self.wait_for_element(self.WORKING_HOURS_DISPLAY).text.strip()
        except TimeoutException:
            return ""

    def click_edit_schedule(self) -> bool:
        """Enter edit mode for the schedule section."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.SCHEDULE_EDIT_BTN)
            ).click()
            logger.info("✅ Schedule edit mode activated")
            return True
        except TimeoutException:
            logger.error("❌ Schedule Edit button not found")
            return False

    def update_timezone(self, timezone: str) -> bool:
        """Edit schedule → select timezone → Save."""
        if not self.click_edit_schedule():
            return False
        try:
            result = self.helpers.select_dropdown_item_by_text(
                self.TIMEZONE_DROPDOWN[1], timezone
            )
            if result:
                WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                    EC.element_to_be_clickable(self.SCHEDULE_SAVE_BTN)
                ).click()
                logger.info(f"✅ Timezone updated to '{timezone}'")
            return result
        except Exception:
            logger.error(f"❌ Could not update timezone to '{timezone}'")
            return False

    # ══════════════════════════════════════════════════════════════════════
    # SENDERS  (MCS-176 – MCS-181)
    # ══════════════════════════════════════════════════════════════════════

    def get_current_senders(self) -> List[str]:
        """Return list of sender email/name strings currently in the senders list."""
        try:
            items = self.driver.find_elements(*self.SENDER_LIST_ITEMS)
            return [i.text.strip() for i in items if i.text.strip()]
        except Exception:
            return []

    def click_edit_senders(self) -> bool:
        """Enter edit mode for the senders section."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.SENDERS_EDIT_BTN)
            ).click()
            self.wait.until(EC.element_to_be_clickable(self.ADD_SENDER_BTN))
            logger.info("✅ Senders edit mode activated")
            return True
        except TimeoutException:
            logger.error("❌ Senders Edit button not found")
            return False

    def add_sender(self, sender_email: str) -> bool:
        """
        Add a new sender to the sequence (MCS-176).

        Args:
            sender_email: Email address or name of the sender to add.

        Returns:
            True if sender was added.
        """
        if not self.click_edit_senders():
            return False
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.ADD_SENDER_BTN)
            ).click()
            result = self.helpers.select_dropdown_item_by_text(
                self.SENDER_DROPDOWN[1], sender_email
            )
            if result:
                WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                    EC.element_to_be_clickable(self.SENDERS_SAVE_BTN)
                ).click()
                logger.info(f"✅ Sender '{sender_email}' added")
            return result
        except TimeoutException:
            logger.error(f"❌ Could not add sender '{sender_email}'")
            return False

    def remove_sender(self, sender_email: str) -> bool:
        """
        Remove a sender from the sequence (MCS-178).

        Args:
            sender_email: Email or name identifying the sender row.

        Returns:
            True if removal succeeded.
        """
        if not self.click_edit_senders():
            return False
        try:
            remove_locator = (By.XPATH,
                f"//*[@data-testid='sender-item' or contains(@class,'sender-item')]"
                f"[contains(.,'{sender_email}')]"
                f"//button[@data-testid='remove-sender' or contains(@aria-label,'remove') "
                f"or contains(@class,'remove')]"
            )
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(remove_locator)
            ).click()
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.SENDERS_SAVE_BTN)
            ).click()
            logger.info(f"✅ Sender '{sender_email}' removed")
            return True
        except TimeoutException:
            logger.error(f"❌ Could not remove sender '{sender_email}'")
            return False

    def get_min_sender_error(self) -> str:
        """Return the error shown when trying to remove the only sender (MCS-179)."""
        try:
            return WebDriverWait(self.driver, 4).until(
                EC.visibility_of_element_located(self.MIN_SENDER_ERROR)
            ).text.strip()
        except TimeoutException:
            return ""

    def save_senders(self) -> bool:
        """Click the Save button in the senders edit section."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.SENDERS_SAVE_BTN)
            ).click()
            logger.info("✅ Senders saved")
            return True
        except TimeoutException:
            logger.error("❌ Senders Save button not found")
            return False

    def cancel_senders_edit(self) -> bool:
        """Click Cancel in the senders edit section."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.SENDERS_CANCEL_BTN)
            ).click()
            return True
        except TimeoutException:
            return False

    # ══════════════════════════════════════════════════════════════════════
    # ADVANCED SETTINGS  (MCS-182 – MCS-188)
    # ══════════════════════════════════════════════════════════════════════

    def click_edit_advanced(self) -> bool:
        """Enter edit mode for advanced settings."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.ADVANCED_EDIT_BTN)
            ).click()
            return True
        except TimeoutException:
            return False

    def toggle_opt_out(self, enable: bool = True) -> bool:
        """Toggle the opt-out link setting."""
        return self.helpers.toggle_switch("opt_out", enable=enable)

    def toggle_unsubscribe_link(self, enable: bool = True) -> bool:
        """Toggle the unsubscribe link setting."""
        return self.helpers.toggle_switch("unsubscribe_link", enable=enable)

    def toggle_notify_on_reply(self, enable: bool = True) -> bool:
        """Toggle the 'notify on reply' setting."""
        return self.helpers.toggle_switch("notify_on_reply", enable=enable)

    def toggle_notify_on_meeting(self, enable: bool = True) -> bool:
        """Toggle the 'notify on meeting booked' setting."""
        return self.helpers.toggle_switch("notify_on_meeting", enable=enable)

    def is_opt_out_enabled(self) -> bool:
        """Return current state of the opt-out toggle."""
        return self.helpers.verify_toggle_state("opt_out", expected_state=True, timeout=3)

    def save_advanced_settings(self) -> bool:
        """Click Save for the advanced settings section."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.ADVANCED_SAVE_BTN)
            ).click()
            logger.info("✅ Advanced settings saved")
            return True
        except TimeoutException:
            logger.error("❌ Advanced settings Save button not found")
            return False

    # ══════════════════════════════════════════════════════════════════════
    # TOAST HELPERS
    # ══════════════════════════════════════════════════════════════════════

    def get_save_success_text(self, timeout: int = 5) -> str:
        """Return success toast text (or empty string if not shown)."""
        try:
            el = WebDriverWait(self.driver, timeout).until(
                EC.visibility_of_element_located(self.SAVE_SUCCESS_MSG)
            )
            return el.text.strip()
        except TimeoutException:
            return ""

    def get_save_error_text(self, timeout: int = 5) -> str:
        """Return error toast text (or empty string if not shown)."""
        try:
            el = WebDriverWait(self.driver, timeout).until(
                EC.visibility_of_element_located(self.SAVE_ERROR_MSG)
            )
            return el.text.strip()
        except TimeoutException:
            return ""
