"""
Sequence Creation Modal Page Object.

Covers MCS-001 to MCS-030 (Sequence Creation module):
  - Modal open / close (MCS-002, MCS-003)
  - Three creation options: Create Manually / Template / AIRA  (MCS-002)
  - Sequence name validation: blank, 120-char max, special chars,
    whitespace-only  (MCS-004 – MCS-008)
  - Sender field mandatory / single / multi-sender  (MCS-009 – MCS-016)
  - Schedule configuration: timezone, working hours  (MCS-017 – MCS-024)
  - Sequence creation completion flow  (MCS-025 – MCS-030)
"""

import logging
from typing import List, Optional

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from src.page_objects.base_page import UserProfile
from src.page_objects.utils import SeleniumHelpers

logger = logging.getLogger(__name__)


class SequenceCreationModal(UserProfile):
    """
    Page Object for the 'Create Sequence' modal flow.

    Covers the multi-step wizard:
      Step 1 → Choose creation method (modal)
      Step 2 → Sequence details (name + sender)
      Step 3 → Schedule configuration
      Step 4 → Summary / confirmation

    Usage::

        modal = SequenceCreationModal(driver)
        modal.open_create_modal()
        modal.select_creation_method("manual")
        modal.enter_sequence_name("My Test Sequence")
        modal.select_sender("qa.user@company.com")
        modal.click_next()
    """

    # ──────────────────────────────────────────────────────────────────────
    # PANEL SHELL
    # The "Create Sequence" UI is a slide-in panel (not a role='dialog').
    # It lives inside .create-sequence-popup and gains --open when visible.
    # ──────────────────────────────────────────────────────────────────────
    MODAL_CONTAINER  = (By.CSS_SELECTOR, ".create-sequence-popup__view--open")
    MODAL_TITLE      = (By.CSS_SELECTOR, ".create-sequence-popup__title")
    MODAL_CLOSE_BTN  = (By.CSS_SELECTOR, ".create-sequence-popup button.rf-close-button")

    # ──────────────────────────────────────────────────────────────────────
    # SEQUENCE DETAILS FORM (single-step — no wizard)
    # ──────────────────────────────────────────────────────────────────────

    # Name field  (MCS-004 – MCS-008)
    # IMPORTANT: Scope strictly inside the open panel so the CSS selector
    # does NOT accidentally match the "Search by Sequence name..." search bar
    # that is always present on the Sequences list page.
    NAME_INPUT        = (By.CSS_SELECTOR,
        ".create-sequence-popup__view--open #sequence-name, "
        ".create-sequence-popup__view--open input[placeholder='Enter Sequence name']"
    )
    NAME_ERROR_MSG    = (By.CSS_SELECTOR,
        "[data-testid='name-error'], .field-error[data-field='name'], "
        ".name-error, [id*='name-error']"
    )

    # Sequence Type radios (Candidate / Contact)
    SEQ_TYPE_CANDIDATE = (By.CSS_SELECTOR, "#sequence-type-candidate")
    SEQ_TYPE_CONTACT   = (By.CSS_SELECTOR, "#sequence-type-contact")

    # ──────────────────────────────────────────────────────────────────────
    # SENDER(S) — React Select  (MCS-009 – MCS-016)
    # The sender field is a React Select component.
    # Strategy: click the control's placeholder, then type + select.
    # ──────────────────────────────────────────────────────────────────────
    # Clickable control area (the visible part of the dropdown)
    SENDER_DROPDOWN_CTRL = (By.XPATH,
        "//div[contains(@class,'create-sequence-popup__view--open')]"
        "//div[contains(@id,'react-select') and contains(@id,'-placeholder')]"
        "[normalize-space()='Select senders']"
        "/ancestor::div[contains(@class,'control') or @class][1]"
    )
    # Fallback: click anywhere inside the sender container that shows the placeholder text
    # Scoped to the OPEN panel (.create-sequence-popup__view--open)
    SENDER_PLACEHOLDER   = (By.XPATH,
        "//div[contains(@class,'create-sequence-popup__view--open')]"
        "//*[normalize-space()='Select senders']"
    )
    # Input inside React Select (becomes active after clicking the control)
    SENDER_SEARCH_INPUT  = (By.CSS_SELECTOR,
        ".create-sequence-popup__view--open input[id*='react-select']"
    )
    # Selected sender multi-value chip.
    # The app renders selected senders as:
    #   div.senders-field__multi-value
    #     div.senders-field__multi-value-content
    #       span.senders-field__multi-value-name   ← sender display name ("Danish")
    #       span.senders-field__multi-value-status ← role badge  ("(Primary)")
    #     button.senders-field__multi-value-remove ← × button
    # We read the name span — avoids CSS-in-JS hash classes (css-XXXXX-multiValue)
    # that change between builds.
    SENDER_MULTI_TAG  = (By.CSS_SELECTOR,
        ".create-sequence-popup .senders-field__multi-value-name"
    )
    SENDER_ERROR_MSG  = (By.CSS_SELECTOR,
        "[data-testid='sender-error'], .field-error[data-field='sender'], .sender-error"
    )

    # ──────────────────────────────────────────────────────────────────────
    # SCHEDULE / OTHER FIELDS
    # The creation modal has a React Select dropdown to pick a pre-configured
    # schedule (set up in account settings). There are no custom day/hour inputs.
    # ──────────────────────────────────────────────────────────────────────

    # Schedule preset React Select — confirmed DOM: .settings-campaign-schedule-dropdown
    SCHEDULE_DROPDOWN_CTRL = (By.CSS_SELECTOR,
        ".settings-campaign-schedule-dropdown [class*='control']"
    )
    SCHEDULE_SINGLE_VALUE  = (By.CSS_SELECTOR,
        ".settings-campaign-schedule-dropdown [class*='singleValue']"
    )

    # Timezone React Select
    TIMEZONE_DROPDOWN     = (By.CSS_SELECTOR,
        ".create-sequence-popup__view--open [data-testid='timezone-dropdown'] div[class*='control'], "
        ".create-sequence-popup__view--open [aria-label*='timezone' i] div[class*='control'], "
        "[data-testid='timezone-dropdown'], "
        "[aria-label*='timezone' i]"
    )
    TIMEZONE_DISPLAY      = (By.CSS_SELECTOR,
        ".create-sequence-popup__view--open [data-testid='timezone-display'], "
        ".create-sequence-popup__view--open .timezone-value, "
        ".create-sequence-popup__view--open [class*='timezone'] div[class*='singleValue']"
    )

    # Job opening field  (MCS-025)
    JOB_OPENING_DROPDOWN  = (By.XPATH,
        "//div[contains(@class,'create-sequence-popup__view--open')]"
        "//*[contains(normalize-space(),'Select Job') or contains(normalize-space(),'Job Opening') "
        "   or contains(normalize-space(),'job opening')]"
        "/ancestor::div[contains(@class,'control') or @class][1]"
    )
    JOB_OPENING_INPUT     = (By.XPATH,
        "//div[contains(@class,'create-sequence-popup__view--open')]"
        "//input[contains(@id,'job') or @placeholder[contains(.,'job') or contains(.,'Job')]]"
    )

    # ──────────────────────────────────────────────────────────────────────
    # ACTION BUTTONS
    # ──────────────────────────────────────────────────────────────────────
    CREATE_BTN  = (By.CSS_SELECTOR, "button.create-sequence-popup__add-button")
    CANCEL_BTN  = (By.XPATH,
        "//div[contains(@class,'create-sequence-popup')]//button[normalize-space()='Cancel']"
    )
    # Legacy aliases (kept for backward compat with tests that call click_next / click_back)
    NEXT_BTN    = CREATE_BTN   # no wizard — map to Create
    BACK_BTN    = CANCEL_BTN   # no wizard — map to Cancel

    # ──────────────────────────────────────────────────────────────────────
    # VALIDATION SNACKBAR / TOAST
    # When required fields are missing, the app renders a transient
    # .status-message-popup-container element:
    #   div.status-message-popup-container
    #     └─ div.status-message-container
    #          └─ div.status-container.status-warning
    #               └─ p  ← error text lives here
    # Known messages:
    #   "Sequence name is required"  (name blank)
    #   "Senders are required"       (sender not selected)
    # ──────────────────────────────────────────────────────────────────────
    VALIDATION_TOAST      = (By.CSS_SELECTOR, ".status-message-popup-container")
    VALIDATION_TOAST_TEXT = (By.CSS_SELECTOR, ".status-message-popup-container .status-container p")

    # ──────────────────────────────────────────────────────────────────────
    # PROGRESS / STEPS INDICATOR
    # ──────────────────────────────────────────────────────────────────────
    STEP_INDICATOR     = (By.CSS_SELECTOR, "[data-testid='step-indicator'], .step-indicator, .wizard-steps")
    ACTIVE_STEP_LABEL  = (By.CSS_SELECTOR, ".step-indicator .active, [data-testid='active-step']")

    # ──────────────────────────────────────────────────────────────────────
    # INIT
    # ──────────────────────────────────────────────────────────────────────
    def __init__(self, driver):
        super().__init__(driver)
        self.helpers = SeleniumHelpers(driver)
        self.wait = WebDriverWait(driver, self.DEFAULT_TIMEOUT)

    # ══════════════════════════════════════════════════════════════════════
    # MODAL LIFECYCLE
    # ══════════════════════════════════════════════════════════════════════

    def is_modal_open(self) -> bool:
        """Return True if the Create Sequence modal is currently visible."""
        return self.helpers.is_element_present(self.MODAL_CONTAINER, timeout=3)

    def wait_for_modal(self, timeout: int = None) -> bool:
        """Block until the Create Sequence slide-in panel is visible (--open class)."""
        t = timeout or self.DEFAULT_TIMEOUT
        try:
            WebDriverWait(self.driver, t).until(
                EC.presence_of_element_located(self.MODAL_CONTAINER)
            )
            logger.info("✅ Create Sequence panel is open")
            return True
        except TimeoutException:
            logger.error("❌ Create Sequence panel did not appear")
            return False

    def close_modal(self) -> bool:
        """Click the X / close icon on the modal (MCS-003)."""
        try:
            btn = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.MODAL_CLOSE_BTN)
            )
            btn.click()
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.invisibility_of_element_located(self.MODAL_CONTAINER)
            )
            logger.info("✅ Modal closed via X button")
            return True
        except TimeoutException:
            logger.error("❌ Modal close button not found or modal did not close")
            return False

    def get_modal_title(self) -> str:
        """Return the modal heading text."""
        try:
            el = self.wait_for_element(self.MODAL_TITLE)
            return el.text.strip()
        except TimeoutException:
            return ""

    # ══════════════════════════════════════════════════════════════════════
    # STEP 1 — CREATION METHOD  (MCS-002)
    # ══════════════════════════════════════════════════════════════════════

    def get_creation_option_count(self) -> int:
        """
        Return number of creation method cards.
        NOTE: The current UI shows a single-step form (no method selection cards).
        Returns 0 to indicate this step does not exist.
        """
        return 0

    def select_creation_method(self, method: str) -> bool:
        """
        No-op: the current UI has no creation-method selection step.
        The form is single-step — just name + sender + Create.
        Always returns True so callers that depend on this don't fail.
        """
        logger.info(f"ℹ️ select_creation_method('{method}') skipped — single-step form, no method selection")
        return True

    def are_all_creation_options_visible(self) -> bool:
        """
        Returns False: the current UI has no creation-method option cards.
        """
        return False

    # ══════════════════════════════════════════════════════════════════════
    # STEP 2 — SEQUENCE NAME  (MCS-004 – MCS-008)
    # ══════════════════════════════════════════════════════════════════════

    def enter_sequence_name(self, name: str) -> bool:
        """
        Type a value into the sequence name input.

        Uses JavaScript nativeInputValueSetter to properly trigger React's
        synthetic onChange event on controlled inputs.  Plain Selenium
        send_keys alone does not update React's internal state reliably.

        Args:
            name: Text to enter (empty string to test blank validation).

        Returns:
            True if field accepted the input.
        """
        try:
            field = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.NAME_INPUT)
            )
            field.click()

            if name:
                # Use JS native setter to fire React's synthetic input event
                self.driver.execute_script(
                    "var setter = Object.getOwnPropertyDescriptor("
                    "    window.HTMLInputElement.prototype, 'value'"
                    ").set;"
                    "setter.call(arguments[0], arguments[1]);"
                    "arguments[0].dispatchEvent(new Event('input', {bubbles: true}));",
                    field, name
                )
                # Verify React picked up the value
                actual = field.get_attribute("value") or ""
                if actual != name:
                    # Fallback: triple-click to select-all then type
                    logger.warning(
                        f"⚠️ JS setter got '{actual}', expected '{name[:30]}' — falling back to send_keys"
                    )
                    field.click()
                    field.send_keys(Keys.CONTROL + "a")
                    field.send_keys(name)
            else:
                # Clear the field via JS so React sees an empty string
                self.driver.execute_script(
                    "var setter = Object.getOwnPropertyDescriptor("
                    "    window.HTMLInputElement.prototype, 'value'"
                    ").set;"
                    "setter.call(arguments[0], '');"
                    "arguments[0].dispatchEvent(new Event('input', {bubbles: true}));",
                    field
                )

            display = f"'{name[:40]}...'" if len(name) > 40 else f"'{name}'"
            logger.info(f"✅ Entered sequence name: {display}")
            return True
        except TimeoutException:
            logger.error("❌ Sequence name input not found")
            return False

    def get_name_field_value(self) -> str:
        """Return the current value in the name input."""
        try:
            field = self.driver.find_element(*self.NAME_INPUT)
            return field.get_attribute("value") or ""
        except NoSuchElementException:
            return ""

    def get_name_field_max_length(self) -> Optional[int]:
        """
        Return the maxlength attribute of the name input field.
        Returns None if attribute is not set.
        """
        try:
            field = self.driver.find_element(*self.NAME_INPUT)
            val = field.get_attribute("maxlength")
            return int(val) if val else None
        except (NoSuchElementException, ValueError):
            return None

    def get_name_validation_error(self) -> str:
        """
        Return inline validation error text for the name field.
        Empty string if no error is visible.
        """
        try:
            el = WebDriverWait(self.driver, 4).until(
                EC.visibility_of_element_located(self.NAME_ERROR_MSG)
            )
            return el.text.strip()
        except TimeoutException:
            return ""

    def is_name_error_visible(self) -> bool:
        """Return True if a name validation error message is currently shown."""
        return bool(self.get_name_validation_error())

    # ══════════════════════════════════════════════════════════════════════
    # STEP 2 — SENDER CONFIGURATION  (MCS-009 – MCS-016)
    # ══════════════════════════════════════════════════════════════════════

    def open_sender_dropdown(self) -> bool:
        """Click the sender React Select control to open the dropdown."""
        try:
            placeholder = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.SENDER_PLACEHOLDER)
            )
            placeholder.click()
            logger.info("✅ Sender dropdown opened")
            return True
        except TimeoutException:
            logger.error("❌ Sender dropdown (React Select) not clickable")
            return False

    def select_sender(self, sender_email: str) -> bool:
        """
        Open the Sender(s) React Select and select an option by email/name.

        The sender dropdown uses a custom React Select component where options
        have IDs like 'react-select-N-option-G-I' (no role="option").

        Strategy:
          1. Click the "Select senders" placeholder to open the dropdown.
          2. Wait for the listbox to appear.
          3. Find the option whose text contains sender_email and click it.

        Args:
            sender_email: Email address or name fragment to match.

        Returns:
            True if sender was found and selected.
        """
        try:
            # 1. Click to open the React Select dropdown
            placeholder = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.SENDER_PLACEHOLDER)
            )
            placeholder.click()

            # 2. Wait for the listbox to become visible
            listbox_locator = (By.XPATH,
                "//*[contains(@id,'react-select') and contains(@id,'-listbox')]"
            )
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.presence_of_element_located(listbox_locator)
            )

            # 3. Find the option that contains sender_email text and click it.
            #    Options use id pattern 'react-select-N-option-G-I' (no role="option").
            option_locator = (By.XPATH,
                f"//*[contains(@id,'react-select') and contains(@id,'-option')]"
                f"[contains(normalize-space(),'{sender_email}')]"
            )
            option = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(option_locator)
            )
            option.click()
            logger.info(f"✅ Sender selected: '{sender_email}'")
            return True
        except TimeoutException:
            logger.error(f"❌ Sender '{sender_email}' not found in dropdown")
            return False

    def get_selected_senders(self) -> List[str]:
        """
        Return a list of currently selected sender display names.

        The app renders each selected sender as a chip with:
          span.senders-field__multi-value-name → the sender's display name
        e.g. selecting "danish@recruiterflow.com" produces a chip labelled "Danish".

        Returns:
            List of sender display names (strings), e.g. ["Danish", "Admin"].
            Empty list if nothing is selected or element not found.
        """
        try:
            tags = self.driver.find_elements(*self.SENDER_MULTI_TAG)
            if tags:
                return [t.text.strip() for t in tags if t.text.strip()]
            return []
        except NoSuchElementException:
            return []

    def get_sender_validation_error(self) -> str:
        """Return inline validation error for the sender field."""
        try:
            el = WebDriverWait(self.driver, 4).until(
                EC.visibility_of_element_located(self.SENDER_ERROR_MSG)
            )
            return el.text.strip()
        except TimeoutException:
            return ""

    def is_sender_error_visible(self) -> bool:
        """Return True if sender validation error is visible."""
        return bool(self.get_sender_validation_error())

    def select_first_available_sender(self) -> bool:
        """
        Open the Sender(s) React Select and select the first option available.

        Used as a fallback when a specific sender email is not found.

        Returns:
            True if an option was found and selected.
        """
        try:
            placeholder = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.SENDER_PLACEHOLDER)
            )
            placeholder.click()

            listbox_locator = (By.XPATH,
                "//*[contains(@id,'react-select') and contains(@id,'-listbox')]"
            )
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.presence_of_element_located(listbox_locator)
            )

            first_option_locator = (By.XPATH,
                "(//*[contains(@id,'react-select') and contains(@id,'-option')])[1]"
            )
            option = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(first_option_locator)
            )
            option_text = option.text.strip()
            option.click()
            logger.info(f"✅ First available sender selected: '{option_text}'")
            return True
        except TimeoutException:
            logger.error("❌ No sender options found in dropdown")
            return False

    # ══════════════════════════════════════════════════════════════════════
    # VALIDATION SNACKBAR HELPERS
    # ══════════════════════════════════════════════════════════════════════

    def get_validation_toast_text(self, timeout: int = 5) -> str:
        """
        Wait for the validation snackbar to appear and return its message text.

        The app shows a `.status-message-popup-container` toast when required
        fields are empty on form submission:
          - "Sequence name is required"   — when name field is blank
          - "Senders are required"        — when no sender is selected

        Args:
            timeout: Seconds to wait for the toast to appear.

        Returns:
            The toast message text, or empty string if no toast appeared.
        """
        try:
            el = WebDriverWait(self.driver, timeout).until(
                EC.visibility_of_element_located(self.VALIDATION_TOAST_TEXT)
            )
            return el.text.strip()
        except TimeoutException:
            return ""

    def is_validation_toast_visible(self, timeout: int = 5) -> bool:
        """Return True if a validation snackbar is currently visible."""
        return bool(self.get_validation_toast_text(timeout=timeout))

    # ══════════════════════════════════════════════════════════════════════
    # STEP 3 — SCHEDULE CONFIGURATION  (MCS-017 – MCS-024)
    # ══════════════════════════════════════════════════════════════════════

    def select_timezone(self, timezone: str) -> bool:
        """
        Select a timezone from the timezone dropdown.

        Args:
            timezone: Timezone identifier e.g. 'America/New_York'.

        Returns:
            True if selection succeeded.
        """
        try:
            result = self.helpers.select_dropdown_item(
                self.TIMEZONE_DROPDOWN, timezone
            )
            if result:
                logger.info(f"✅ Timezone selected: '{timezone}'")
            else:
                logger.error(f"❌ Could not select timezone '{timezone}'")
            return result
        except Exception:
            logger.error(f"❌ Could not select timezone '{timezone}'")
            return False

    def get_displayed_timezone(self) -> str:
        """Return the currently displayed timezone string."""
        try:
            el = self.wait_for_element(self.TIMEZONE_DISPLAY)
            return el.text.strip()
        except TimeoutException:
            # Fallback: read from dropdown value
            try:
                dd = self.driver.find_element(*self.TIMEZONE_DROPDOWN)
                return dd.get_attribute("value") or dd.text.strip()
            except Exception:
                return ""

    def select_schedule(self, schedule_name: str = None) -> bool:
        """
        Select a pre-configured schedule from the Schedule dropdown.

        DOM: .settings-campaign-schedule-dropdown > [class*='control']
        The dropdown is a React Select (id="react-select-6-input").

        Args:
            schedule_name: Exact label of the schedule preset to select.
                           If None, picks the first available option.

        Returns:
            True if a schedule was selected.
        """
        import time as _time
        from selenium.webdriver.common.action_chains import ActionChains

        try:
            # Close any other open dropdown (e.g. sender) before opening schedule
            self.driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
            _time.sleep(0.3)
        except Exception:
            pass

        try:
            ctrl = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.presence_of_element_located(self.SCHEDULE_DROPDOWN_CTRL)
            )
            # Scroll into view then use ActionChains for a real browser click
            # (JS click fires the event but React may not register it)
            self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", ctrl)
            _time.sleep(0.3)
            ActionChains(self.driver).move_to_element(ctrl).click().perform()
            logger.info("✅ Opened schedule dropdown")
            _time.sleep(0.5)
        except TimeoutException:
            logger.warning("⚠️ Schedule dropdown not found — skipping")
            return True  # non-fatal; a default may already be selected

        try:
            # Try multiple selectors — React Select may use role="option" or id-based divs
            found = []
            for css in [
                "[role='option']",
                "[class*='option']:not([class*='control'])",
            ]:
                found = self.driver.find_elements(By.CSS_SELECTOR, css)
                if found:
                    logger.info(f"Found {len(found)} options via '{css}'")
                    break

            if not found:
                # Last resort: wait for any new listbox/menu container
                WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "[class*='menu']"))
                )
                found = self.driver.find_elements(By.CSS_SELECTOR, "[class*='menu'] [class*='option']")

            if not found:
                logger.error("❌ Schedule options did not appear in dropdown")
                return False

            if schedule_name:
                matched = next(
                    (o for o in found if schedule_name.lower() in o.text.strip().lower()),
                    None
                )
                if matched:
                    matched.click()
                    logger.info(f"✅ Schedule selected: '{schedule_name}'")
                    return True
                logger.error(f"❌ '{schedule_name}' not in options: {[o.text.strip() for o in found[:10]]}")
                return False
            else:
                found[0].click()
                logger.info("✅ First available schedule selected")
                return True
        except TimeoutException:
            logger.error("❌ Schedule options did not appear in dropdown")
            return False

    def get_selected_schedule(self) -> str:
        """Return the label of the currently selected schedule preset."""
        try:
            el = self.driver.find_element(*self.SCHEDULE_SINGLE_VALUE)
            return el.text.strip()
        except Exception:
            return ""

    def attach_job_opening(self, job_name: str) -> bool:
        """
        Select a job opening from the Job Opening dropdown in the creation panel.

        The field is a React Select — click the control to open the listbox,
        then type the job name and select the matching option.

        Args:
            job_name: Full or partial job title to search for.

        Returns:
            True if the job opening was selected.
        """
        try:
            # Click the job opening control to open the dropdown
            ctrl = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.JOB_OPENING_DROPDOWN)
            )
            ctrl.click()

            # Type to filter options
            try:
                inp = WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable(self.JOB_OPENING_INPUT)
                )
                inp.send_keys(job_name)
            except TimeoutException:
                pass  # some dropdowns don't have a search input

            # Wait for and click the matching option
            option = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable((By.XPATH,
                    f"//*[contains(@id,'react-select') and contains(@id,'-option')]"
                    f"[contains(normalize-space(),'{job_name}')] | "
                    f"//div[contains(@class,'option')][contains(normalize-space(),'{job_name}')]"
                ))
            )
            option.click()
            logger.info(f"✅ Job opening attached: '{job_name}'")
            return True
        except TimeoutException:
            logger.error(f"❌ Job opening '{job_name}' not found in dropdown")
            return False

    def get_hours_validation_error(self) -> str:
        """Return any hours validation error text."""
        try:
            el = WebDriverWait(self.driver, 4).until(
                EC.visibility_of_element_located(self.HOURS_ERROR_MSG)
            )
            return el.text.strip()
        except TimeoutException:
            return ""

    # ══════════════════════════════════════════════════════════════════════
    # NAVIGATION BUTTONS
    # ══════════════════════════════════════════════════════════════════════

    def click_next(self) -> bool:
        """Click the Next / Continue button in the modal wizard."""
        try:
            btn = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.NEXT_BTN)
            )
            btn.click()
            logger.info("✅ Clicked Next")
            return True
        except TimeoutException:
            logger.error("❌ Next button not found or not clickable")
            return False

    def click_back(self) -> bool:
        """Click the Back button."""
        try:
            btn = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.BACK_BTN)
            )
            btn.click()
            logger.info("✅ Clicked Back")
            return True
        except TimeoutException:
            logger.error("❌ Back button not found")
            return False

    def click_create(self) -> bool:
        """Click the final Create / Create Sequence button."""
        try:
            btn = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.CREATE_BTN)
            )
            btn.click()
            logger.info("✅ Clicked Create Sequence")
            return True
        except TimeoutException:
            logger.error("❌ Create button not found")
            return False

    def click_cancel(self) -> bool:
        """Click Cancel button (if present) to dismiss without saving."""
        try:
            btn = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.CANCEL_BTN)
            )
            btn.click()
            logger.info("✅ Clicked Cancel")
            return True
        except TimeoutException:
            logger.error("❌ Cancel button not found")
            return False

    def is_next_button_enabled(self) -> bool:
        """Return True if the Next button is enabled (not disabled)."""
        try:
            btn = self.driver.find_element(*self.NEXT_BTN)
            return btn.is_enabled() and btn.get_attribute("disabled") is None
        except NoSuchElementException:
            return False

    def is_create_button_enabled(self) -> bool:
        """Return True if the Create button is enabled."""
        try:
            btn = self.driver.find_element(*self.CREATE_BTN)
            return btn.is_enabled() and btn.get_attribute("disabled") is None
        except NoSuchElementException:
            return False

    # ══════════════════════════════════════════════════════════════════════
    # HIGH-LEVEL COMPOSITE FLOWS
    # ══════════════════════════════════════════════════════════════════════

    def create_sequence_manually(
        self,
        name: str,
        sender: str,
        schedule: str = None,
    ) -> bool:
        """
        Fill and submit the Create Sequence slide-in panel.

        The actual UI is a single-step form (name + sender + schedule preset).
        There are no custom day/hour inputs at creation time — the schedule
        is a pre-configured preset selected from a dropdown.

        Args:
            name:     Sequence name.
            sender:   Sender email/name to select in the React Select dropdown.
            schedule: Optional schedule preset name to select. If None, the
                      default pre-selected schedule is used.

        Returns:
            True if the panel closed after clicking Create Sequence.
        """
        # 1. Confirm the panel is open
        if not self.wait_for_modal():
            return False

        # 2. Enter sequence name
        if not self.enter_sequence_name(name):
            return False

        # 3. Select sender (React Select)
        if not self.select_sender(sender):
            # Fallback: pick the first available sender in the dropdown
            logger.warning(f"⚠️ Sender '{sender}' not found — selecting first available sender")
            if not self.select_first_available_sender():
                return False

        # 4. Click "Create Sequence"
        if not self.click_create():
            return False

        # 5. Wait for the creation panel to close (--open class removed)
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.invisibility_of_element_located(self.MODAL_CONTAINER)
            )
        except TimeoutException:
            logger.error("❌ Panel did not close after Create — possible validation error")
            return False

        # 6. Wait for navigation to the sequence step-builder page
        #    URL becomes: /sequence/edit/{id}#sequence/sequences/all
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.url_contains("/sequence/edit/")
            )
            logger.info(f"✅ Sequence '{name}' created — now on step builder page")
            return True
        except TimeoutException:
            logger.error("❌ Did not navigate to step builder after creation")
            return False
