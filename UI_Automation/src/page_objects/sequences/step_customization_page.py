"""
Step Customization Page Object.

Covers MCS-031 to MCS-115 (Step Customization + AIRA Block modules):
  - Automated Email step  (MCS-031–047): subject, body, merge tags, rich text,
    attachments, scheduling, delays
  - LinkedIn steps  (MCS-048–064): connection, message, InMail
  - SMS step  (MCS-065–070): body, character limit, merge tags
  - Task step  (MCS-096–106): title, description, due-date offset, assignment
  - AIRA block  (MCS-071–095): tone, context, entity, generate, insert
  - Branching trigger  (MCS-107–115)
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


class StepCustomizationPage(UserProfile):
    """
    Page Object for the Sequence Steps builder and all step-type editors.

    This PO is active when the 'Steps' tab is selected inside a sequence.
    It provides methods for:
      - Adding new steps (via + Add Step button)
      - Editing each step type's configuration panel
      - Saving / discarding step changes
      - AIRA content-generation block

    Usage::

        steps = StepCustomizationPage(driver)
        steps.click_add_step()
        steps.select_step_type("email")
        steps.enter_email_subject("Exciting opportunity at {{company}}")
        steps.enter_email_body("Hi {{first_name}},\\n\\nLet's connect...")
        steps.save_step()
    """

    # ──────────────────────────────────────────────────────────────────────
    # STEP CANVAS / BUILDER SHELL
    # ──────────────────────────────────────────────────────────────────────
    STEP_CANVAS       = (By.CSS_SELECTOR, "[data-testid='step-canvas'], .step-canvas, .steps-builder")
    ADD_STEP_BTN      = (By.XPATH,
        "//button[normalize-space()='+ Add Step' or normalize-space()='Add Step']"
        "| //*[@data-testid='add-step-btn']"
    )
    ADD_BRANCH_BTN    = (By.XPATH,
        "//button[normalize-space()='Add Branch' or normalize-space()='+ Branch']"
        "| //*[@data-testid='add-branch-btn']"
    )
    STEP_CARDS        = (By.CSS_SELECTOR,
        "[data-testid='step-card'], .step-card, .sequence-step, "
        "[class*='step-card'], [class*='sequence-step'], [class*='step-item'], "
        "[class*='step-node'], [class*='sequence-node'], [class*='step__card'], "
        "[class*='stepCard'], [class*='sequenceStep']"
    )
    EMPTY_STEPS_STATE = (By.CSS_SELECTOR, "[data-testid='steps-empty'], .steps-empty-state")

    # Step type selector (dropdown/panel shown after clicking Add Step)
    STEP_TYPE_PANEL         = (By.CSS_SELECTOR, "[data-testid='step-type-panel'], .step-type-selector")
    STEP_TYPE_EMAIL         = (By.XPATH, "//*[@data-step-type='email'] | //button[normalize-space()='Automated Email']")
    STEP_TYPE_LINKEDIN_CONN = (By.XPATH, "//*[@data-step-type='linkedin_connection'] | //button[normalize-space()='LinkedIn Connection']")
    STEP_TYPE_LINKEDIN_MSG  = (By.XPATH, "//*[@data-step-type='linkedin_message'] | //button[normalize-space()='LinkedIn Message']")
    STEP_TYPE_LINKEDIN_INMAIL=(By.XPATH, "//*[@data-step-type='linkedin_inmail'] | //button[normalize-space()='LinkedIn InMail']")
    STEP_TYPE_SMS           = (By.XPATH, "//*[@data-step-type='sms'] | //button[normalize-space()='SMS']")
    STEP_TYPE_TASK          = (By.XPATH, "//*[@data-step-type='task'] | //button[normalize-space()='Task']")
    STEP_TYPE_MANUAL_EMAIL  = (By.XPATH, "//*[@data-step-type='manual_email'] | //button[normalize-space()='Manual Email']")
    STEP_TYPE_CALL          = (By.XPATH, "//*[@data-step-type='call'] | //button[normalize-space()='Call']")

    # ──────────────────────────────────────────────────────────────────────
    # STEP EDITOR PANEL (shared)
    # ──────────────────────────────────────────────────────────────────────
    STEP_EDITOR_PANEL = (By.CSS_SELECTOR,
        "[data-testid='step-editor'], .step-editor, .step-config-panel, "
        "[class*='step-editor'], [class*='step-config'], [class*='stepEditor'], "
        "[class*='step-panel'], [class*='stepPanel']"
    )
    SAVE_STEP_BTN     = (By.XPATH,
        "//*[@data-testid='step-editor']//button[normalize-space()='Save']"
        "| //*[contains(@class,'step-editor')]//button[normalize-space()='Save']"
        "| //*[contains(@class,'step-config')]//button[normalize-space()='Save']"
        "| //*[contains(@class,'step-panel')]//button[normalize-space()='Save']"
        "| //button[normalize-space()='Save']"
    )
    DISCARD_STEP_BTN  = (By.XPATH,
        "//*[@data-testid='step-editor']//button[normalize-space()='Discard' or normalize-space()='Cancel']"
        "| //*[contains(@class,'step-editor')]//button[normalize-space()='Cancel']"
        "| //button[normalize-space()='Discard' or normalize-space()='Cancel']"
    )
    STEP_DELAY_INPUT  = (By.CSS_SELECTOR,
        "input[name='delay_days'], [data-testid='step-delay'], input[aria-label*='delay' i]"
    )
    STEP_DELAY_UNIT   = (By.CSS_SELECTOR,
        "select[name='delay_unit'], [data-testid='delay-unit']"
    )

    # ──────────────────────────────────────────────────────────────────────
    # AUTOMATED EMAIL STEP  (MCS-031 – MCS-047)
    # ──────────────────────────────────────────────────────────────────────
    EMAIL_SUBJECT_INPUT  = (By.CSS_SELECTOR,
        "input[name='subject'], [data-testid='email-subject'], input[placeholder*='subject' i]"
    )
    EMAIL_SUBJECT_ERROR  = (By.CSS_SELECTOR, "[data-testid='subject-error'], .subject-error")
    EMAIL_BODY_EDITOR    = (By.CSS_SELECTOR,
        "[data-testid='email-body'], .email-body .ql-editor, .ProseMirror, "
        ".tiptap-editor[contenteditable='true'], div[role='textbox']"
    )
    EMAIL_BODY_ERROR     = (By.CSS_SELECTOR, "[data-testid='body-error'], .body-error")
    EMAIL_CHAR_COUNTER   = (By.CSS_SELECTOR, "[data-testid='char-counter'], .character-count")

    # Merge tags
    MERGE_TAG_TRIGGER    = (By.XPATH,
        "//button[contains(normalize-space(),'Merge') or contains(normalize-space(),'{{')]"
        "| //*[@data-testid='merge-tag-btn']"
    )
    MERGE_TAG_OPTIONS    = (By.CSS_SELECTOR,
        "[data-testid='merge-tag-option'], .merge-tag-item, [role='option']"
    )
    MERGE_TAG_TOKENS     = (By.CSS_SELECTOR,
        ".merge-tag-token, [data-testid='merge-token'], .token-chip"
    )

    # Rich text toolbar actions
    RTB_BOLD      = (By.XPATH, "//button[@title='Bold' or @aria-label='Bold']")
    RTB_ITALIC    = (By.XPATH, "//button[@title='Italic' or @aria-label='Italic']")
    RTB_UNDERLINE = (By.XPATH, "//button[@title='Underline' or @aria-label='Underline']")
    RTB_LINK      = (By.XPATH, "//button[@title='Link' or @aria-label='Insert link']")
    LINK_URL_INPUT= (By.CSS_SELECTOR, "input[placeholder*='URL' i], input[placeholder*='http' i], [data-testid='link-url-input']")
    LINK_CONFIRM  = (By.XPATH, "//button[normalize-space()='Save' or normalize-space()='Apply' or normalize-space()='Insert']")

    # Attachment
    ATTACH_BTN        = (By.XPATH, "//button[contains(normalize-space(),'Attach') or @aria-label='Attach file']")
    ATTACH_FILE_INPUT = (By.CSS_SELECTOR, "input[type='file'][accept*='pdf'], input[type='file']")
    ATTACHED_FILES    = (By.CSS_SELECTOR, "[data-testid='attached-file'], .attachment-chip, .file-attachment")

    # Sender override per step
    STEP_SENDER_DD    = (By.CSS_SELECTOR, "[data-testid='step-sender'], select[name='step_sender']")

    # Send As Reply (threading)  (MCS-320 – MCS-323)
    SEND_AS_REPLY_TOGGLE = (By.CSS_SELECTOR,
        "[data-testid='send-as-reply-toggle'], input[name='send_as_reply'], "
        "label[for*='send-as-reply'] input"
    )

    # ──────────────────────────────────────────────────────────────────────
    # LINKEDIN STEPS  (MCS-048 – MCS-064)
    # ──────────────────────────────────────────────────────────────────────
    LI_MESSAGE_BODY     = (By.CSS_SELECTOR,
        "textarea[name='linkedin_message'], [data-testid='li-message-body'], "
        ".linkedin-message textarea"
    )
    LI_INMAIL_SUBJECT   = (By.CSS_SELECTOR,
        "input[name='inmail_subject'], [data-testid='inmail-subject']"
    )
    LI_INMAIL_BODY      = (By.CSS_SELECTOR,
        "textarea[name='inmail_body'], [data-testid='inmail-body']"
    )
    LI_CONN_MESSAGE     = (By.CSS_SELECTOR,
        "textarea[name='connection_message'], [data-testid='connection-note']"
    )
    LI_CHAR_COUNTER     = (By.CSS_SELECTOR, "[data-testid='li-char-count'], .linkedin-char-count")
    LI_VALIDATION_ERROR = (By.CSS_SELECTOR, "[data-testid='li-error'], .linkedin-error")

    # ──────────────────────────────────────────────────────────────────────
    # SMS STEP  (MCS-065 – MCS-070)
    # ──────────────────────────────────────────────────────────────────────
    SMS_BODY_INPUT   = (By.CSS_SELECTOR,
        "textarea[name='sms_body'], [data-testid='sms-body'], .sms-editor textarea"
    )
    SMS_CHAR_COUNTER = (By.CSS_SELECTOR, "[data-testid='sms-char-count'], .sms-char-count")
    SMS_ERROR_MSG    = (By.CSS_SELECTOR, "[data-testid='sms-error'], .sms-error")

    # ──────────────────────────────────────────────────────────────────────
    # TASK STEP  (MCS-096 – MCS-106)
    # ──────────────────────────────────────────────────────────────────────
    TASK_TITLE_INPUT    = (By.CSS_SELECTOR,
        "input[name='task_title'], [data-testid='task-title'], input[placeholder*='Task title' i]"
    )
    TASK_DESC_INPUT     = (By.CSS_SELECTOR,
        "textarea[name='task_description'], [data-testid='task-description']"
    )
    TASK_DUE_OFFSET     = (By.CSS_SELECTOR,
        "input[name='due_days'], [data-testid='task-due-offset']"
    )
    TASK_ASSIGNEE_DD    = (By.CSS_SELECTOR,
        "[data-testid='task-assignee'], select[name='assignee']"
    )
    TASK_TITLE_ERROR    = (By.CSS_SELECTOR, "[data-testid='task-title-error'], .task-title-error")

    # ──────────────────────────────────────────────────────────────────────
    # AIRA BLOCK  (MCS-071 – MCS-095)
    # ──────────────────────────────────────────────────────────────────────
    AIRA_BLOCK_TOGGLE   = (By.XPATH,
        "//button[contains(normalize-space(),'AIRA') and not(@disabled)]"
        "| //*[@data-testid='aira-block-btn']"
    )
    AIRA_PANEL          = (By.CSS_SELECTOR, "[data-testid='aira-panel'], .aira-block, .aira-generator")
    AIRA_TONE_DD        = (By.CSS_SELECTOR,
        "[data-testid='aira-tone'], select[name='tone'], .tone-selector"
    )
    AIRA_TONE_OPTION    = (By.CSS_SELECTOR,
        "[data-testid='aira-tone-option'], .tone-option, [role='option']"
    )
    AIRA_CONTEXT_INPUT  = (By.CSS_SELECTOR,
        "textarea[name='aira_context'], [data-testid='aira-context'], "
        ".aira-context textarea"
    )
    AIRA_ENTITY_DD      = (By.CSS_SELECTOR,
        "[data-testid='aira-entity'], select[name='entity_type'], .entity-selector"
    )
    AIRA_GENERATE_BTN   = (By.XPATH,
        "//button[normalize-space()='Generate' or normalize-space()='Generate with AIRA']"
    )
    AIRA_REGENERATE_BTN = (By.XPATH, "//button[normalize-space()='Regenerate']")
    AIRA_OUTPUT_AREA    = (By.CSS_SELECTOR,
        "[data-testid='aira-output'], .aira-output, .generated-content"
    )
    AIRA_INSERT_BTN     = (By.XPATH,
        "//button[normalize-space()='Insert' or normalize-space()='Use this content']"
    )
    AIRA_DISCARD_BTN    = (By.XPATH, "//button[normalize-space()='Discard']")
    AIRA_CHAR_COUNTER   = (By.CSS_SELECTOR, "[data-testid='aira-char-count'], .aira-char-count")
    AIRA_LOADING_SPINNER = (By.CSS_SELECTOR, "[data-testid='aira-loading'], .aira-spinner, .generating-spinner")
    AIRA_ERROR_MSG      = (By.CSS_SELECTOR, "[data-testid='aira-error'], .aira-error-msg")
    # AIRA char limit input + validation error (MCS-077, MCS-078)
    AIRA_CHAR_LIMIT_INPUT = (By.CSS_SELECTOR,
        "input[name='char_limit'], [data-testid='aira-char-limit'], "
        "input[placeholder*='char' i], input[aria-label*='character limit' i]"
    )
    AIRA_CHAR_LIMIT_ERROR = (By.CSS_SELECTOR,
        "[data-testid='aira-char-limit-error'], .aira-limit-error, .char-limit-error"
    )

    # AIRA tone options (for data-driven tests)
    AIRA_TONES = ["Professional", "Friendly", "Persuasive", "Casual", "Formal"]

    # ──────────────────────────────────────────────────────────────────────
    # BRANCHING  (MCS-107 – MCS-115)
    # ──────────────────────────────────────────────────────────────────────
    BRANCH_NODE         = (By.CSS_SELECTOR, "[data-testid='branch-node'], .branch-node")
    BRANCH_YES_PATH     = (By.CSS_SELECTOR, "[data-testid='branch-yes'], .branch-yes-path")
    BRANCH_NO_PATH      = (By.CSS_SELECTOR, "[data-testid='branch-no'], .branch-no-path")
    BRANCH_CONDITION_DD = (By.CSS_SELECTOR,
        "[data-testid='branch-condition'], select[name='condition'], .condition-selector"
    )
    BRANCH_CONDITION_ERROR = (By.CSS_SELECTOR, "[data-testid='branch-condition-error'], .branch-error")

    # ──────────────────────────────────────────────────────────────────────
    # INIT
    # ──────────────────────────────────────────────────────────────────────
    def __init__(self, driver):
        super().__init__(driver)
        self.helpers = SeleniumHelpers(driver)
        self.wait = WebDriverWait(driver, self.DEFAULT_TIMEOUT)

    # ══════════════════════════════════════════════════════════════════════
    # STEP MANAGEMENT
    # ══════════════════════════════════════════════════════════════════════

    def click_add_step(self) -> bool:
        """Click the '+ Add Step' button to open the step type panel."""
        try:
            btn = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.ADD_STEP_BTN)
            )
            btn.click()
            self.wait.until(EC.visibility_of_element_located(self.STEP_TYPE_PANEL))
            logger.info("✅ Add Step panel opened")
            return True
        except TimeoutException:
            logger.error("❌ Add Step button not found")
            return False

    def select_step_type(self, step_type: str) -> bool:
        """
        Choose a step type from the step-type selector panel.

        Args:
            step_type: 'email' | 'linkedin_connection' | 'linkedin_message' |
                       'linkedin_inmail' | 'sms' | 'task' | 'manual_email' | 'call'

        Returns:
            True if type was selected and editor panel opened.
        """
        type_map = {
            "email":               self.STEP_TYPE_EMAIL,
            "automated_email":     self.STEP_TYPE_EMAIL,
            "linkedin_connection": self.STEP_TYPE_LINKEDIN_CONN,
            "linkedin_message":    self.STEP_TYPE_LINKEDIN_MSG,
            "linkedin_inmail":     self.STEP_TYPE_LINKEDIN_INMAIL,
            "sms":                 self.STEP_TYPE_SMS,
            "task":                self.STEP_TYPE_TASK,
            "manual_email":        self.STEP_TYPE_MANUAL_EMAIL,
            "call":                self.STEP_TYPE_CALL,
        }
        locator = type_map.get(step_type.lower())
        if not locator:
            logger.error(f"❌ Unknown step type: '{step_type}'")
            return False
        try:
            btn = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(locator)
            )
            btn.click()
            self.wait.until(EC.visibility_of_element_located(self.STEP_EDITOR_PANEL))
            logger.info(f"✅ Step type selected: '{step_type}'")
            return True
        except TimeoutException:
            logger.error(f"❌ Step type '{step_type}' not clickable or editor did not open")
            return False

    def get_step_count(self) -> int:
        """Return the number of step cards currently on the canvas."""
        try:
            return len(self.driver.find_elements(*self.STEP_CARDS))
        except Exception:
            return 0

    def save_step(self) -> bool:
        """Click Save in the step editor panel."""
        try:
            btn = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.SAVE_STEP_BTN)
            )
            btn.click()
            self.wait.until(EC.invisibility_of_element_located(self.STEP_EDITOR_PANEL))
            logger.info("✅ Step saved")
            return True
        except TimeoutException:
            logger.error("❌ Save step button not found or editor did not close")
            return False

    def discard_step(self) -> bool:
        """Click Discard/Cancel in the step editor panel."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.DISCARD_STEP_BTN)
            ).click()
            logger.info("✅ Step discarded")
            return True
        except TimeoutException:
            logger.error("❌ Discard button not found")
            return False

    def set_step_delay(self, days: int, unit: str = "days") -> bool:
        """
        Set the delay before this step executes.

        Args:
            days: Number of delay units.
            unit: 'days' | 'hours' (default 'days').

        Returns:
            True if inputs accepted values.
        """
        try:
            field = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.STEP_DELAY_INPUT)
            )
            field.clear()
            field.send_keys(str(days))
            if self.helpers.is_element_present(self.STEP_DELAY_UNIT, timeout=2):
                self.helpers.select_dropdown_item_by_text(self.STEP_DELAY_UNIT[1], unit)
            logger.info(f"✅ Step delay set: {days} {unit}")
            return True
        except TimeoutException:
            logger.error("❌ Step delay input not found")
            return False

    # ══════════════════════════════════════════════════════════════════════
    # AUTOMATED EMAIL STEP  (MCS-031 – MCS-047)
    # ══════════════════════════════════════════════════════════════════════

    def enter_email_subject(self, subject: str) -> bool:
        """Enter text into the email subject field (MCS-031, MCS-032)."""
        try:
            field = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.EMAIL_SUBJECT_INPUT)
            )
            field.clear()
            field.send_keys(subject)
            logger.info(f"✅ Email subject entered: '{subject[:60]}'")
            return True
        except TimeoutException:
            logger.error("❌ Email subject input not found")
            return False

    def get_email_subject_value(self) -> str:
        """Return current value in the subject field."""
        try:
            return self.driver.find_element(*self.EMAIL_SUBJECT_INPUT).get_attribute("value") or ""
        except NoSuchElementException:
            return ""

    def get_email_subject_error(self) -> str:
        """Return inline subject validation error (MCS-031)."""
        try:
            return WebDriverWait(self.driver, 4).until(
                EC.visibility_of_element_located(self.EMAIL_SUBJECT_ERROR)
            ).text.strip()
        except TimeoutException:
            return ""

    def enter_email_body(self, text: str) -> bool:
        """Type text into the email body rich-text editor (MCS-033)."""
        try:
            editor = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.EMAIL_BODY_EDITOR)
            )
            editor.click()
            editor.send_keys(text)
            logger.info("✅ Email body entered")
            return True
        except TimeoutException:
            logger.error("❌ Email body editor not found")
            return False

    def get_email_body_text(self) -> str:
        """Return the plain text content of the email body editor."""
        try:
            editor = self.driver.find_element(*self.EMAIL_BODY_EDITOR)
            return editor.text.strip()
        except NoSuchElementException:
            return ""

    def insert_merge_tag(self, tag: str) -> bool:
        """
        Open the merge tag picker and insert a specific tag.

        Args:
            tag: e.g. '{{first_name}}', '{{company}}', 'first_name'.

        Returns:
            True if tag was inserted.
        """
        # Normalise: strip {{ }}
        clean_tag = tag.strip("{} ")
        try:
            trigger = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.MERGE_TAG_TRIGGER)
            )
            trigger.click()
            option_locator = (By.XPATH,
                f"//*[@role='option' or contains(@class,'merge-tag-item') "
                f"or contains(@class,'option')][contains(normalize-space(),'{clean_tag}')]"
            )
            option = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(option_locator)
            )
            option.click()
            logger.info(f"✅ Merge tag inserted: '{clean_tag}'")
            return True
        except TimeoutException:
            logger.error(f"❌ Merge tag '{clean_tag}' not found")
            return False

    def apply_bold(self) -> bool:
        """Click the Bold toolbar button (MCS-033)."""
        return self._click_rich_text_btn(self.RTB_BOLD, "Bold")

    def apply_italic(self) -> bool:
        """Click the Italic toolbar button (MCS-033)."""
        return self._click_rich_text_btn(self.RTB_ITALIC, "Italic")

    def apply_underline(self) -> bool:
        """Click the Underline toolbar button."""
        return self._click_rich_text_btn(self.RTB_UNDERLINE, "Underline")

    def insert_hyperlink(self, url: str) -> bool:
        """Insert a hyperlink via the toolbar (MCS-033)."""
        try:
            self._click_rich_text_btn(self.RTB_LINK, "Link")
            url_input = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.LINK_URL_INPUT)
            )
            url_input.clear()
            url_input.send_keys(url)
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.LINK_CONFIRM)
            ).click()
            logger.info(f"✅ Hyperlink inserted: '{url}'")
            return True
        except TimeoutException:
            logger.error("❌ Hyperlink insertion failed")
            return False

    def _click_rich_text_btn(self, locator: tuple, name: str) -> bool:
        """Internal helper to click a rich-text toolbar button."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(locator)
            ).click()
            logger.info(f"✅ Rich text '{name}' applied")
            return True
        except TimeoutException:
            logger.error(f"❌ Rich text button '{name}' not found")
            return False

    def toggle_send_as_reply(self, enable: bool = True) -> bool:
        """Toggle the 'Send as reply' (thread) option (MCS-320 – MCS-323)."""
        return self.helpers.toggle_switch("send_as_reply", enable=enable)

    # ══════════════════════════════════════════════════════════════════════
    # SMS STEP  (MCS-065 – MCS-070)
    # ══════════════════════════════════════════════════════════════════════

    def enter_sms_body(self, text: str) -> bool:
        """Type text into the SMS body field."""
        try:
            field = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.SMS_BODY_INPUT)
            )
            field.clear()
            field.send_keys(text)
            logger.info(f"✅ SMS body entered ({len(text)} chars)")
            return True
        except TimeoutException:
            logger.error("❌ SMS body input not found")
            return False

    def get_sms_char_count(self) -> str:
        """Return the SMS character counter text e.g. '120/160'."""
        try:
            return self.wait_for_element(self.SMS_CHAR_COUNTER).text.strip()
        except TimeoutException:
            return ""

    def get_sms_error(self) -> str:
        """Return SMS validation error text."""
        try:
            return WebDriverWait(self.driver, 4).until(
                EC.visibility_of_element_located(self.SMS_ERROR_MSG)
            ).text.strip()
        except TimeoutException:
            return ""

    # ══════════════════════════════════════════════════════════════════════
    # TASK STEP  (MCS-096 – MCS-106)
    # ══════════════════════════════════════════════════════════════════════

    def enter_task_title(self, title: str) -> bool:
        """Enter a task step title."""
        try:
            field = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.TASK_TITLE_INPUT)
            )
            field.clear()
            field.send_keys(title)
            logger.info(f"✅ Task title: '{title}'")
            return True
        except TimeoutException:
            logger.error("❌ Task title input not found")
            return False

    def enter_task_description(self, desc: str) -> bool:
        """Enter task description."""
        try:
            field = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.TASK_DESC_INPUT)
            )
            field.clear()
            field.send_keys(desc)
            return True
        except TimeoutException:
            return False

    def set_task_due_offset(self, days: int) -> bool:
        """Set task due-date offset in days."""
        try:
            field = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.TASK_DUE_OFFSET)
            )
            field.clear()
            field.send_keys(str(days))
            logger.info(f"✅ Task due offset: {days} days")
            return True
        except TimeoutException:
            logger.error("❌ Task due offset field not found")
            return False

    def get_task_title_error(self) -> str:
        """Return task title validation error."""
        try:
            return WebDriverWait(self.driver, 4).until(
                EC.visibility_of_element_located(self.TASK_TITLE_ERROR)
            ).text.strip()
        except TimeoutException:
            return ""

    # ══════════════════════════════════════════════════════════════════════
    # AIRA BLOCK  (MCS-071 – MCS-095)
    # ══════════════════════════════════════════════════════════════════════

    def open_aira_block(self) -> bool:
        """Click the AIRA toggle/button to open the AIRA generation panel."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.AIRA_BLOCK_TOGGLE)
            ).click()
            self.wait.until(EC.visibility_of_element_located(self.AIRA_PANEL))
            logger.info("✅ AIRA block opened")
            return True
        except TimeoutException:
            logger.error("❌ AIRA block button not found or panel did not open")
            return False

    def select_aira_tone(self, tone: str) -> bool:
        """
        Select a tone in the AIRA panel.

        Args:
            tone: One of AIRA_TONES list e.g. 'Professional', 'Friendly'.

        Returns:
            True if tone was selected.
        """
        try:
            result = self.helpers.select_dropdown_item_by_text(self.AIRA_TONE_DD[1], tone)
            logger.info(f"✅ AIRA tone selected: '{tone}'")
            return result
        except Exception:
            logger.error(f"❌ Could not select AIRA tone '{tone}'")
            return False

    def enter_aira_context(self, context: str) -> bool:
        """Type additional context into the AIRA context textarea."""
        try:
            field = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.AIRA_CONTEXT_INPUT)
            )
            field.clear()
            field.send_keys(context)
            logger.info("✅ AIRA context entered")
            return True
        except TimeoutException:
            logger.error("❌ AIRA context input not found")
            return False

    def select_aira_entity(self, entity_type: str) -> bool:
        """
        Select the entity type in the AIRA panel.

        Args:
            entity_type: e.g. 'Candidate', 'Company', 'Job'.

        Returns:
            True if entity was selected.
        """
        try:
            return self.helpers.select_dropdown_item_by_text(self.AIRA_ENTITY_DD[1], entity_type)
        except Exception:
            return False

    def click_generate(self) -> bool:
        """Click Generate and wait for AIRA output to appear."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.AIRA_GENERATE_BTN)
            ).click()
            # Wait for spinner to disappear, then output to appear
            WebDriverWait(self.driver, 30).until(
                EC.invisibility_of_element_located(self.AIRA_LOADING_SPINNER)
            )
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.visibility_of_element_located(self.AIRA_OUTPUT_AREA)
            )
            logger.info("✅ AIRA content generated")
            return True
        except TimeoutException:
            logger.error("❌ AIRA generation timed out or output did not appear")
            return False

    def get_aira_output_text(self) -> str:
        """Return the text of the generated AIRA content."""
        try:
            return self.wait_for_element(self.AIRA_OUTPUT_AREA).text.strip()
        except TimeoutException:
            return ""

    def click_insert_aira_content(self) -> bool:
        """Click Insert to push AIRA content into the email body."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.AIRA_INSERT_BTN)
            ).click()
            logger.info("✅ AIRA content inserted into body")
            return True
        except TimeoutException:
            logger.error("❌ AIRA Insert button not found")
            return False

    def click_regenerate(self) -> bool:
        """Click Regenerate to get a new AIRA output."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.AIRA_REGENERATE_BTN)
            ).click()
            WebDriverWait(self.driver, 30).until(
                EC.invisibility_of_element_located(self.AIRA_LOADING_SPINNER)
            )
            logger.info("✅ AIRA content regenerated")
            return True
        except TimeoutException:
            logger.error("❌ Regenerate button not found or generation timed out")
            return False

    def get_aira_error(self) -> str:
        """Return AIRA error message text if generation failed."""
        try:
            return WebDriverWait(self.driver, 4).until(
                EC.visibility_of_element_located(self.AIRA_ERROR_MSG)
            ).text.strip()
        except TimeoutException:
            return ""

    # ══════════════════════════════════════════════════════════════════════
    # BRANCHING  (MCS-107 – MCS-115)
    # ══════════════════════════════════════════════════════════════════════

    def click_add_branch(self) -> bool:
        """Click the 'Add Branch' button between steps (MCS-107)."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.ADD_BRANCH_BTN)
            ).click()
            self.wait.until(EC.visibility_of_element_located(self.BRANCH_NODE))
            logger.info("✅ Branch node added")
            return True
        except TimeoutException:
            logger.error("❌ Add Branch button not found")
            return False

    def set_branch_condition(self, condition: str) -> bool:
        """
        Select a branch condition.

        Args:
            condition: e.g. 'Email Opened', 'Is a LinkedIn connection', 'Responded'.

        Returns:
            True if condition selected.
        """
        try:
            return self.helpers.select_dropdown_item_by_text(
                self.BRANCH_CONDITION_DD[1], condition
            )
        except Exception:
            logger.error(f"❌ Branch condition '{condition}' not found")
            return False

    def get_branch_condition_error(self) -> str:
        """Return branch condition validation error (MCS-108)."""
        try:
            return WebDriverWait(self.driver, 4).until(
                EC.visibility_of_element_located(self.BRANCH_CONDITION_ERROR)
            ).text.strip()
        except TimeoutException:
            return ""

    def is_branch_node_present(self) -> bool:
        """Return True if a branch node exists on the step canvas."""
        return self.helpers.is_element_present(self.BRANCH_NODE, timeout=3)

    # ══════════════════════════════════════════════════════════════════════
    # ALIASES — method names used by test_step_customization.py
    # ══════════════════════════════════════════════════════════════════════

    def get_subject_validation_error(self) -> str:
        """Alias for get_email_subject_error() — used by MCS-031."""
        return self.get_email_subject_error()

    def get_step_count_on_canvas(self) -> int:
        """Alias for get_step_count() — used throughout test_step_customization.py."""
        return self.get_step_count()

    def get_task_title_validation_error(self) -> str:
        """Alias for get_task_title_error() — used by MCS-048."""
        return self.get_task_title_error()

    def cancel_step_editor(self) -> bool:
        """Alias for discard_step() — used by MCS-054."""
        return self.discard_step()

    def get_sms_body_validation_error(self) -> str:
        """Alias for get_sms_error() — used by MCS-067."""
        return self.get_sms_error()

    def get_sms_char_counter(self) -> str:
        """Alias for get_sms_char_count() — used by MCS-065."""
        return self.get_sms_char_count()

    # ══════════════════════════════════════════════════════════════════════
    # NEW METHODS — additional functionality for test_step_customization.py
    # ══════════════════════════════════════════════════════════════════════

    def is_merge_tag_chip_visible(self, tag: str) -> bool:
        """
        Check whether a merge tag is rendered as a visible token/chip element.

        Args:
            tag: e.g. '{{first_name}}' or 'first_name'.

        Returns:
            True if a chip element containing the tag name is found (MCS-032).
        """
        clean = tag.strip("{} ")
        try:
            tokens = self.driver.find_elements(*self.MERGE_TAG_TOKENS)
            for token in tokens:
                if clean.lower() in (token.text or "").lower():
                    return True
            # Fallback: any element with chip/token/merge-tag class containing the text
            locator = (By.XPATH,
                f"//*[contains(@class,'token') or contains(@class,'chip') or "
                f"contains(@class,'merge-tag')][contains(normalize-space(),'{clean}')]"
            )
            return self.helpers.is_element_present(locator, timeout=2)
        except Exception:
            return False

    def get_email_body_char_counter(self) -> str:
        """Return the email body character counter text (MCS-035)."""
        try:
            return WebDriverWait(self.driver, 4).until(
                EC.visibility_of_element_located(self.EMAIL_CHAR_COUNTER)
            ).text.strip()
        except TimeoutException:
            return ""

    def enter_linkedin_note(self, note: str) -> bool:
        """Enter text into the LinkedIn connection note/message field (MCS-058)."""
        try:
            field = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.LI_CONN_MESSAGE)
            )
            field.clear()
            field.send_keys(note)
            logger.info(f"✅ LinkedIn note entered ({len(note)} chars)")
            return True
        except TimeoutException:
            logger.error("❌ LinkedIn connection note field not found")
            return False

    def get_linkedin_note_char_error(self) -> str:
        """Return LinkedIn connection note character-limit validation error (MCS-058)."""
        try:
            return WebDriverWait(self.driver, 4).until(
                EC.visibility_of_element_located(self.LI_VALIDATION_ERROR)
            ).text.strip()
        except TimeoutException:
            return ""

    def enter_linkedin_message(self, message: str) -> bool:
        """Enter text into the LinkedIn message body (MCS-060)."""
        try:
            field = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.LI_MESSAGE_BODY)
            )
            field.clear()
            field.send_keys(message)
            logger.info("✅ LinkedIn message entered")
            return True
        except TimeoutException:
            logger.error("❌ LinkedIn message body not found")
            return False

    def get_linkedin_message_value(self) -> str:
        """Return current value in the LinkedIn message body textarea."""
        try:
            return (
                self.driver.find_element(*self.LI_MESSAGE_BODY).get_attribute("value") or ""
            )
        except NoSuchElementException:
            return ""

    def get_sms_body_value(self) -> str:
        """Return current value in the SMS body textarea (MCS-068)."""
        try:
            return (
                self.driver.find_element(*self.SMS_BODY_INPUT).get_attribute("value") or ""
            )
        except NoSuchElementException:
            return ""

    def set_aira_char_limit(self, limit: int) -> bool:
        """
        Set the AIRA output character limit (MCS-077, MCS-078).

        Args:
            limit: Maximum number of characters for generated output.

        Returns:
            True if the limit field was found and set; False if field absent.
        """
        try:
            field = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.AIRA_CHAR_LIMIT_INPUT)
            )
            field.clear()
            field.send_keys(str(limit))
            logger.info(f"✅ AIRA char limit set: {limit}")
            return True
        except TimeoutException:
            logger.warning(
                "⚠️ AIRA char limit input not found — field may not exist in this build"
            )
            return False

    def get_aira_char_limit_error(self) -> str:
        """Return AIRA char limit validation error text (MCS-078)."""
        try:
            return WebDriverWait(self.driver, 4).until(
                EC.visibility_of_element_located(self.AIRA_CHAR_LIMIT_ERROR)
            ).text.strip()
        except TimeoutException:
            return ""

    def close_aira_panel(self) -> bool:
        """Click the Discard/Close button to hide the AIRA panel (MCS-082)."""
        try:
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.AIRA_DISCARD_BTN)
            ).click()
            logger.info("✅ AIRA panel closed")
            return True
        except TimeoutException:
            logger.error("❌ AIRA close/discard button not found")
            return False

    def get_aira_output_char_counter(self) -> str:
        """Return the AIRA output character counter text (MCS-083)."""
        try:
            return WebDriverWait(self.driver, 4).until(
                EC.visibility_of_element_located(self.AIRA_CHAR_COUNTER)
            ).text.strip()
        except TimeoutException:
            return ""

    def manually_edit_aira_output(self, text: str) -> bool:
        """
        Append text into the editable AIRA output area (MCS-083).

        Args:
            text: Text to append to the current AIRA output.

        Returns:
            True if the output area was found and text was entered.
        """
        try:
            output = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.AIRA_OUTPUT_AREA)
            )
            output.click()
            output.send_keys(Keys.END)
            output.send_keys(text)
            logger.info(f"✅ Manually edited AIRA output: '{text[:40]}'")
            return True
        except TimeoutException:
            logger.error("❌ AIRA output area not editable")
            return False

    # ══════════════════════════════════════════════════════════════════════
    # HIGH-LEVEL COMPOSITE: add a complete email step
    # ══════════════════════════════════════════════════════════════════════

    def add_email_step(
        self,
        subject: str,
        body: str,
        delay_days: int = 1,
        merge_tags: Optional[List[str]] = None,
    ) -> bool:
        """
        High-level: add a complete Automated Email step.

        Args:
            subject:    Subject line text (may include merge tags as literal strings).
            body:       Body text.
            delay_days: Delay in days before this step runs.
            merge_tags: List of merge tag names to insert into subject
                        e.g. ['first_name','company'].

        Returns:
            True if step was saved successfully.
        """
        if not self.click_add_step():
            return False
        if not self.select_step_type("email"):
            return False
        if not self.enter_email_subject(subject):
            return False
        if merge_tags:
            for tag in merge_tags:
                self.insert_merge_tag(tag)
        if not self.enter_email_body(body):
            return False
        if delay_days:
            self.set_step_delay(delay_days)
        return self.save_step()
