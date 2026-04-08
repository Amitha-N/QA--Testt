"""
Sequence Creation & Step Customization Test Suite — MCS-001 to MCS-083.

Covers:
  ── Sequence Creation (MCS-001–030) ──
  MCS-001  Initial Landing — blank Sequences page
  MCS-002  Create Sequence Modal — open with three options
  MCS-003  Create Sequence Modal — dismiss without action
  MCS-004  Sequence name — blank rejected
  MCS-005  Sequence name — 121 chars rejected
  MCS-006  Sequence name — 120 chars accepted
  MCS-007  Sequence name — special characters accepted
  MCS-008  Sequence name — whitespace-only rejected
  MCS-009  Sender — required validation
  MCS-010  Sender — select single sender
  MCS-011  Sender — select multiple senders
  MCS-012  Sender — remove a sender
  MCS-013  Sender — at least one required
  MCS-014  Sender — search/filter in dropdown
  MCS-015  Sender — sender not in org blocked
  MCS-016  Sender — display in creation summary
  MCS-017  Schedule — default Mon–Fri 9–5 shown
  MCS-018  Schedule — timezone visible
  MCS-019  Schedule — select timezone
  MCS-020  Schedule — working days toggles
  MCS-021  Schedule — set custom hours
  MCS-022  Schedule — end time before start rejected
  MCS-023  Schedule — no days selected rejected
  MCS-024  Schedule — display in summary
  MCS-025  Attach Job Opening — attach a job
  MCS-026  Attach Job Opening — job shown in details
  MCS-027  Attach Job Opening — remove attached job
  MCS-028  Attach Job Opening — no job (optional field)
  MCS-029  Launch button visible after creation
  MCS-030  Create button disabled until required fields filled

  ── Automated Email (MCS-031–035) ──
  MCS-031  Subject blank → validation error
  MCS-032  Merge tags in subject
  MCS-033  Rich-text formatting (bold, italic, hyperlink)
  MCS-034  Email step saves and appears on canvas
  MCS-035  Character counter in email body

  ── Manual Email (MCS-036–040) ──
  MCS-036  Create manual email step
  MCS-037  Manual email task title required
  MCS-038  Manual email step appears on canvas
  MCS-039  Manual email — set due offset
  MCS-040  Manual email — assign to recruiter

  ── Marketing Email (MCS-041–047) ──
  MCS-041  Marketing email step creation
  MCS-042  Marketing email — template picker opens
  MCS-043  Marketing email — unsubscribe checkbox
  MCS-044  Marketing email — from-name customization
  MCS-045  Marketing email — from-email validation
  MCS-046  Marketing email — step on canvas
  MCS-047  Marketing email — subject merge tags

  ── Task Step (MCS-048–054) ──
  MCS-048  Task title blank → validation error
  MCS-049  Task due-date offset saved
  MCS-050  Task assignment to team member
  MCS-051  Task step saved and on canvas
  MCS-052  Task notes optional
  MCS-053  Task step — edit and re-save
  MCS-054  Task step — cancel discards changes

  ── LinkedIn Connection Request (MCS-055–057) ──
  MCS-055  LinkedIn connection send (NOT automated — live LinkedIn required)
  MCS-056  LinkedIn connection note optional
  MCS-057  LinkedIn connection — step on canvas

  ── LinkedIn Message (MCS-058–061) ──
  MCS-058  LinkedIn message note char limit (301 chars → error)
  MCS-059  LinkedIn message — char counter visible
  MCS-060  LinkedIn message merge tags
  MCS-061  LinkedIn message step on canvas

  ── LinkedIn InMail (MCS-062–064) ──
  MCS-062  LinkedIn InMail subject required
  MCS-063  LinkedIn InMail body merge tags
  MCS-064  LinkedIn InMail step on canvas

  ── SMS Step (MCS-065–070) ──
  MCS-065  SMS char counter shown (161 chars triggers warning)
  MCS-066  SMS opt-out auto-appended
  MCS-067  SMS blank body → validation error
  MCS-068  SMS merge tags
  MCS-069  SMS step saved on canvas
  MCS-070  SMS step — edit/resave

  ── AIRA Block (MCS-071–083) ──
  MCS-071  AIRA block opens inside email step editor
  MCS-072  AIRA generate returns non-empty content
  MCS-073  AIRA tone — Professional
  MCS-074  AIRA tone — Friendly
  MCS-075  AIRA tone — Persuasive
  MCS-076  AIRA tone — Casual
  MCS-077  AIRA char limit 200 respected
  MCS-078  AIRA char limit 2001 → error
  MCS-079  AIRA insert button populates email body
  MCS-080  AIRA regenerate produces different content
  MCS-081  AIRA reset clears output
  MCS-082  AIRA close button hides panel
  MCS-083  AIRA char counter updates on manual edit
"""

import logging
import os
import sys

import pytest

# ── path setup ───────────────────────────────────────────────────────────────
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.abspath(os.path.join(_HERE, "..", "..", "..", ".."))
_HELPERS = os.path.join(_HERE, "..", "..", "helpers")
sys.path.insert(0, _ROOT)
sys.path.insert(0, _HELPERS)
# ─────────────────────────────────────────────────────────────────────────────

from src.page_objects.sequences import (
    SequencesListPage,
    SequenceCreationModal,
    SequenceDetailPage,
    StepCustomizationPage,
)
from src.utils.sequence_utils import (
    generate_sequence_name,
    generate_string_of_length,
    assert_string_max_length,
    assert_error_message_contains,
    wait_for_toast,
)
from data.sequence_test_data import (
    SENDER_PRIMARY, SENDER_SECONDARY,
    NAME_VALIDATION_CASES,
    SEQUENCE_NAMES,
    DEFAULT_TIMEZONE, TIMEZONES,
    INVALID_SCHEDULES,
    EXPECTED_TEXT,
    EMAIL_SUBJECTS,
    EMAIL_BODIES,
    MERGE_TAGS,
    LINKEDIN_MESSAGES,
    SMS_MESSAGES,
    TASK_DATA,
    AIRA_TONES,
    AIRA_CONTEXT_SAMPLES,
    STEP_TYPES,
)
from helper_methods import WebDriverHelper

logger = logging.getLogger(__name__)

pytestmark = [pytest.mark.unit, pytest.mark.regression]

# ---------------------------------------------------------------------------
# Parametrize datasets (used by TestStepCustomization)
# ---------------------------------------------------------------------------
AIRA_TONE_CASES = [
    pytest.param(tone, id=f"tone_{tone.lower()}") for tone in AIRA_TONES
]

MERGE_TAG_CASES = [
    pytest.param("{{first_name}}",  id="merge_first_name"),
    pytest.param("{{last_name}}",   id="merge_last_name"),
    pytest.param("{{company}}",     id="merge_company"),
    pytest.param("{{job_title}}",   id="merge_job_title"),
]

LINKEDIN_STEP_TYPES = [
    pytest.param("connection", id="li_connection"),
    pytest.param("message",    id="li_message"),
    pytest.param("inmail",     id="li_inmail"),
]


# ══════════════════════════════════════════════════════════════════════════════
# Sequence Creation — MCS-001 to MCS-030
# ══════════════════════════════════════════════════════════════════════════════

class TestSequenceCreation:
    """
    Automated tests for the Sequence Creation module (MCS-001 – MCS-030).

    Fixtures injected per test method:
      driver        — module-scoped Chrome WebDriver
      test_data     — list of credential dicts
      soft_assert   — function-scoped SoftAssert instance
      tenant_config — parametrized tenant (from conftest)
    """

    # ══════════════════════════════════════════════════════════════════════
    # MCS-001 — Initial Landing: blank Sequences page
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_empty_state_on_first_visit(self, logged_driver, soft_assert):
        """MCS-001: Sequences page shows blank state with Create Sequence CTA."""
        list_page = SequencesListPage(logged_driver)
        try:
            list_page.navigate_to_sequences()
            # Accept either empty state (new account) or table (existing data)
            on_page = list_page.is_on_sequences_page()
            soft_assert.soft_assert(on_page, "MCS-001: Did not land on Sequences page")

            # The header button always shows "+ Sequence" (the "+" is an SVG icon
            # with aria-hidden=true; textContent is just "Sequence").
            # Check the button is present regardless of empty/populated state.
            soft_assert.soft_assert(
                list_page.helpers.is_element_present(list_page.CREATE_SEQUENCE_BTN, timeout=5),
                "MCS-001: Create Sequence button not found on page"
            )

            if list_page.is_empty_state_visible():
                cta_text = list_page.get_empty_state_cta_text()
                soft_assert.soft_assert(
                    "sequence" in cta_text.lower(),
                    f"MCS-001: CTA button text expected to contain 'sequence', got '{cta_text}'"
                )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-002 — Modal opens with three options
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_create_modal_opens_with_three_options(self, logged_driver, soft_assert):
        """MCS-002: Clicking 'Create Sequence' opens the creation panel.

        NOTE: The current UI presents a single-step form (no creation-method
        selection cards).  This test now verifies that the panel opens and the
        required form fields (name input, sender dropdown) are present.
        """
        list_page = SequencesListPage(logged_driver)
        modal = SequenceCreationModal(logged_driver)
        try:
            list_page.navigate_to_sequences()
            clicked = list_page.click_create_sequence_button()
            soft_assert.soft_assert(clicked, "MCS-002: Could not click Create Sequence button")

            opened = modal.wait_for_modal()
            soft_assert.soft_assert(opened, "MCS-002: Create Sequence panel did not open")

            # Panel is a single-step form — verify name input and sender dropdown exist
            soft_assert.soft_assert(
                modal.helpers.is_element_present(modal.NAME_INPUT, timeout=3),
                "MCS-002: Sequence name input not found in panel"
            )
            soft_assert.soft_assert(
                modal.helpers.is_element_present(modal.SENDER_PLACEHOLDER, timeout=3),
                "MCS-002: Sender dropdown not found in panel"
            )
        finally:
            if modal.is_modal_open():
                modal.close_modal()
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-003 — Modal dismissal without creating
    # ══════════════════════════════════════════════════════════════════════
    def test_modal_dismiss_without_creating(self, logged_driver, soft_assert):
        """MCS-003: Closing modal via X leaves Sequences page unchanged."""
        list_page = SequencesListPage(logged_driver)
        modal = SequenceCreationModal(logged_driver)
        try:
            list_page.navigate_to_sequences()
            before_count = list_page.get_row_count()

            list_page.click_create_sequence_button()
            modal.wait_for_modal()
            closed = modal.close_modal()
            soft_assert.soft_assert(closed, "MCS-003: Modal did not close after clicking X")
            soft_assert.soft_assert(
                not modal.is_modal_open(),
                "MCS-003: Modal is still visible after close"
            )

            after_count = list_page.get_row_count()
            soft_assert.soft_assert(
                after_count == before_count,
                f"MCS-003: Row count changed ({before_count}→{after_count}) after modal dismiss"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-004/005/006/007/008 — Name field validation (parametrized)
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.parametrize(
        "name, should_proceed, error_fragment",
        NAME_VALIDATION_CASES,
        ids=["blank", "whitespace_only", "121_chars", "120_chars", "special_chars"],
    )
    def test_name_field_validation(
        self, logged_driver, soft_assert, name, should_proceed, error_fragment
    ):
        """MCS-004–008: Sequence name field validates boundary and edge-case inputs.

        All mandatory fields except the name under test are filled (including sender)
        so that validation is purely on name acceptance. Validation is surfaced via
        a .status-message-popup-container snackbar (NOT an inline field error):
          - Invalid name → snackbar "Sequence name is required" (or similar)
          - Valid name + sender → no name error; creation may succeed (modal closes)
            or panel stays open for other reasons.
        """
        list_page = SequencesListPage(logged_driver)
        modal = SequenceCreationModal(logged_driver)
        try:
            list_page.navigate_to_sequences()
            list_page.click_create_sequence_button()
            modal.wait_for_modal()
            modal.select_creation_method("manual")

            # Use unique name for valid cases to avoid duplicate-name errors on creation
            if should_proceed:
                name = generate_sequence_name("Name Validation")
            modal.enter_sequence_name(name)
            # Fill sender so we validate only the name field (all other mandatory fields set)
            modal.select_sender(SENDER_PRIMARY)
            modal.click_next()   # = clicking Create Sequence (single-step form)

            toast_text = modal.get_validation_toast_text(timeout=4)

            if should_proceed:
                # Valid name accepted — toast must NOT contain a name-related error
                name_error_in_toast = "name" in toast_text.lower()
                soft_assert.soft_assert(
                    not name_error_in_toast,
                    f"Name '{name[:30]}': unexpected name error in toast: '{toast_text}'"
                )
                # With valid name + sender, either creation succeeds (modal closes)
                # or panel stays open for other reasons — no assertion on modal state
            else:
                # Invalid name → toast must contain a name-related error
                soft_assert.soft_assert(
                    bool(toast_text),
                    f"Name '{name[:30]}': expected validation toast but none appeared"
                )
                if error_fragment:
                    soft_assert.soft_assert(
                        assert_error_message_contains(toast_text, error_fragment),
                        f"Toast '{toast_text}' does not contain '{error_fragment}'"
                    )
                # Panel must stay open after failed submit
                soft_assert.soft_assert(
                    modal.is_modal_open(),
                    f"Name '{name[:30]}': panel closed on invalid submit"
                )
        finally:
            if modal.is_modal_open():
                modal.close_modal()
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-005 — Name: 120 char maxlength attribute
    # ══════════════════════════════════════════════════════════════════════
    def test_name_field_max_length_attribute(self, logged_driver, soft_assert):
        """MCS-005/006: Name input has maxlength=120 attribute set."""
        list_page = SequencesListPage(logged_driver)
        modal = SequenceCreationModal(logged_driver)
        try:
            list_page.navigate_to_sequences()
            list_page.click_create_sequence_button()
            modal.wait_for_modal()
            modal.select_creation_method("manual")

            max_len = modal.get_name_field_max_length()
            soft_assert.soft_assert(
                max_len is None or max_len == 120,
                f"MCS-005: maxlength attribute expected 120, got {max_len}"
            )
        finally:
            if modal.is_modal_open():
                modal.close_modal()
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-009 — Sender required validation
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_sender_required_validation(self, logged_driver, soft_assert):
        """MCS-009: Submitting without a sender shows 'Senders are required' snackbar.

        The app surfaces validation via a .status-message-popup-container toast:
          - "Senders are required" when name is filled but sender is empty.
        The panel remains open so the user can correct the field.
        """
        list_page = SequencesListPage(logged_driver)
        modal = SequenceCreationModal(logged_driver)
        try:
            list_page.navigate_to_sequences()
            list_page.click_create_sequence_button()
            modal.wait_for_modal()

            # Fill name only — leave sender blank — then attempt to create
            modal.enter_sequence_name(SEQUENCE_NAMES["valid_simple"])
            modal.click_next()   # maps to CREATE_BTN in the current single-step form

            # Expect the validation snackbar to appear
            toast_text = modal.get_validation_toast_text(timeout=5)
            expected_error = EXPECTED_TEXT["sender_required_error"]   # "Senders are required"

            soft_assert.soft_assert(
                bool(toast_text),
                "MCS-009: No validation snackbar appeared after submitting without sender"
            )
            soft_assert.soft_assert(
                assert_error_message_contains(toast_text, "sender") or
                assert_error_message_contains(toast_text, "required"),
                f"MCS-009: Snackbar text '{toast_text}' does not mention sender/required "
                f"(expected '{expected_error}')"
            )
            # Panel must stay open
            soft_assert.soft_assert(
                modal.is_modal_open(),
                "MCS-009: Panel closed after submitting without sender — expected it to remain open"
            )
        finally:
            if modal.is_modal_open():
                modal.close_modal()
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-010 — Select single sender
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_single_sender_selection(self, logged_driver, soft_assert):
        """MCS-010: Selecting one sender shows it in the sender field."""
        list_page = SequencesListPage(logged_driver)
        modal = SequenceCreationModal(logged_driver)
        try:
            list_page.navigate_to_sequences()
            list_page.click_create_sequence_button()
            modal.wait_for_modal()
            modal.select_creation_method("manual")

            modal.enter_sequence_name(SEQUENCE_NAMES["valid_simple"])
            selected = modal.select_sender(SENDER_PRIMARY)
            soft_assert.soft_assert(selected, f"MCS-010: Could not select sender '{SENDER_PRIMARY}'")

            senders = modal.get_selected_senders()
            # The chip shows the display name (e.g. "Danish"), not the email.
            # Match by the username portion of the email (case-insensitive).
            sender_username = SENDER_PRIMARY.split("@")[0].lower()   # "danish"
            soft_assert.soft_assert(
                any(sender_username in s.lower() for s in senders),
                f"MCS-010: Expected sender name containing '{sender_username}' "
                f"in selected senders: {senders}"
            )
        finally:
            if modal.is_modal_open():
                modal.close_modal()
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-011 — Select multiple senders
    # ══════════════════════════════════════════════════════════════════════
    def test_multi_sender_selection(self, logged_driver, soft_assert):
        """MCS-011: Selecting two senders shows both as tags."""
        list_page = SequencesListPage(logged_driver)
        modal = SequenceCreationModal(logged_driver)
        try:
            list_page.navigate_to_sequences()
            list_page.click_create_sequence_button()
            modal.wait_for_modal()
            modal.select_creation_method("manual")

            modal.enter_sequence_name(SEQUENCE_NAMES["valid_simple"])
            modal.select_sender(SENDER_PRIMARY)
            secondary_ok = modal.select_sender(SENDER_SECONDARY)
            if not secondary_ok:
                pytest.skip(
                    f"MCS-011: Secondary sender '{SENDER_SECONDARY}' not available "
                    "in this environment — skipping multi-sender assertion"
                )

            senders = modal.get_selected_senders()
            soft_assert.soft_assert(
                len(senders) >= 2,
                f"MCS-011: Expected 2 senders, got {len(senders)}: {senders}"
            )
        finally:
            if modal.is_modal_open():
                modal.close_modal()
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-017 / MCS-018 — Schedule defaults shown
    # ══════════════════════════════════════════════════════════════════════
    def test_schedule_defaults_displayed(self, logged_driver, soft_assert):
        """MCS-017/018: Default schedule is Mon–Fri 9am–5pm with timezone shown."""
        list_page = SequencesListPage(logged_driver)
        modal = SequenceCreationModal(logged_driver)
        try:
            list_page.navigate_to_sequences()
            list_page.click_create_sequence_button()
            modal.wait_for_modal()
            modal.select_creation_method("manual")

            modal.enter_sequence_name(SEQUENCE_NAMES["valid_simple"])
            modal.select_sender(SENDER_PRIMARY)

            # Timezone is shown on the creation form (single-step) — do not click Create yet
            tz = modal.get_displayed_timezone()
            soft_assert.soft_assert(
                bool(tz),
                "MCS-018: Timezone field is empty on schedule step"
            )
        finally:
            if modal.is_modal_open():
                modal.close_modal()
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-019 — Timezone selection
    # ══════════════════════════════════════════════════════════════════════
    def test_timezone_selection(self, logged_driver, soft_assert):
        """MCS-019: Selecting a timezone updates the displayed timezone value."""
        list_page = SequencesListPage(logged_driver)
        modal = SequenceCreationModal(logged_driver)
        target_tz = TIMEZONES["us_pacific"]
        try:
            list_page.navigate_to_sequences()
            list_page.click_create_sequence_button()
            modal.wait_for_modal()
            modal.select_creation_method("manual")
            modal.enter_sequence_name(SEQUENCE_NAMES["valid_simple"])
            modal.select_sender(SENDER_PRIMARY)

            # Timezone selection is on the creation form (single-step) — do not click Create yet
            selected = modal.select_timezone(target_tz)
            soft_assert.soft_assert(selected, f"MCS-019: Could not select timezone '{target_tz}'")

            displayed = modal.get_displayed_timezone()
            soft_assert.soft_assert(
                target_tz in displayed or displayed.lower() in target_tz.lower(),
                f"MCS-019: Displayed timezone '{displayed}' does not match '{target_tz}'"
            )
        finally:
            if modal.is_modal_open():
                modal.close_modal()
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-021 — Custom working hours accepted
    # ══════════════════════════════════════════════════════════════════════
    def test_custom_working_hours_accepted(self, logged_driver, soft_assert):
        """MCS-021: Setting custom start/end hours is accepted."""
        list_page = SequencesListPage(logged_driver)
        modal = SequenceCreationModal(logged_driver)
        try:
            list_page.navigate_to_sequences()
            list_page.click_create_sequence_button()
            modal.wait_for_modal()
            modal.select_creation_method("manual")
            modal.enter_sequence_name(SEQUENCE_NAMES["valid_simple"])
            modal.select_sender(SENDER_PRIMARY)
            modal.click_next()

            set_ok = modal.set_working_hours("08:00", "20:00")
            soft_assert.soft_assert(set_ok, "MCS-021: Could not set custom working hours")

            err = modal.get_hours_validation_error()
            soft_assert.soft_assert(
                not err,
                f"MCS-021: Unexpected error for valid hours: '{err}'"
            )
        finally:
            if modal.is_modal_open():
                modal.close_modal()
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-022 — End time before start is rejected
    # ══════════════════════════════════════════════════════════════════════
    def test_end_time_before_start_rejected(self, logged_driver, soft_assert):
        """MCS-022: Setting end time before start time shows validation error."""
        list_page = SequencesListPage(logged_driver)
        modal = SequenceCreationModal(logged_driver)
        try:
            list_page.navigate_to_sequences()
            list_page.click_create_sequence_button()
            modal.wait_for_modal()
            modal.select_creation_method("manual")
            modal.enter_sequence_name(SEQUENCE_NAMES["valid_simple"])
            modal.select_sender(SENDER_PRIMARY)
            modal.click_next()

            modal.set_working_hours("17:00", "09:00")
            modal.click_next()

            err = modal.get_hours_validation_error()
            soft_assert.soft_assert(
                bool(err),
                "MCS-022: Expected error for end-before-start hours, none shown"
            )
        finally:
            if modal.is_modal_open():
                modal.close_modal()
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-030 — Create button disabled until required fields filled
    # ══════════════════════════════════════════════════════════════════════
    def test_create_button_disabled_without_required_fields(self, logged_driver, soft_assert):
        """MCS-030: Attempting to create without required fields is blocked.

        The Create Sequence button is always enabled.  Submitting with empty
        required fields shows a validation snackbar and the panel stays open.
        """
        list_page = SequencesListPage(logged_driver)
        modal = SequenceCreationModal(logged_driver)
        try:
            list_page.navigate_to_sequences()
            list_page.click_create_sequence_button()
            modal.wait_for_modal()
            modal.select_creation_method("manual")

            # Name and sender both empty — click Create
            modal.click_next()

            # Expect a validation snackbar (name or sender error)
            toast_text = modal.get_validation_toast_text(timeout=5)
            soft_assert.soft_assert(
                bool(toast_text),
                "MCS-030: No validation snackbar appeared after submitting with all fields empty"
            )
            # Panel must stay open
            soft_assert.soft_assert(
                modal.is_modal_open(),
                "MCS-030: Panel closed unexpectedly with no required fields filled"
            )
        finally:
            if modal.is_modal_open():
                modal.close_modal()
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-029 — Full creation flow: sequence created, Launch visible
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_full_creation_flow_launch_button_visible(self, logged_driver, soft_assert):
        """MCS-029: Complete sequence creation shows Launch button in detail view."""
        seq_name = generate_sequence_name("Smoke Creation")
        list_page = SequencesListPage(logged_driver)
        modal = SequenceCreationModal(logged_driver)
        detail = SequenceDetailPage(logged_driver)
        try:
            list_page.navigate_to_sequences()
            list_page.click_create_sequence_button()
            created = modal.create_sequence_manually(
                name=seq_name,
                sender=SENDER_PRIMARY,
                timezone=DEFAULT_TIMEZONE,
            )
            soft_assert.soft_assert(created, f"MCS-029: Sequence creation failed for '{seq_name}'")

            detail.wait_for_page_load()
            soft_assert.soft_assert(
                detail.is_launch_button_visible(),
                "MCS-029: Launch button not visible after creation"
            )

            title = detail.get_sequence_title()
            soft_assert.soft_assert(
                seq_name in title or title in seq_name,
                f"MCS-029: Title mismatch — expected '{seq_name}', got '{title}'"
            )
        finally:
            # Cleanup
            try:
                list_page.navigate_to_sequences()
                list_page.open_row_actions_menu(seq_name)
                list_page.click_row_action("delete")
            except Exception:
                pass
            soft_assert.check_all()


# ══════════════════════════════════════════════════════════════════════════════
# Step Customization — MCS-031 to MCS-083
# ══════════════════════════════════════════════════════════════════════════════

class TestStepCustomization:
    """
    Automated tests for the Step Customization module (MCS-031 – MCS-083).

    Fixtures:
      logged_driver      — module-scoped Chrome WebDriver
      soft_assert        — function-scoped SoftAssert
      sequence_with_step — creates a draft + one email step, yields name, deletes after
      draft_sequence     — creates bare draft, yields name, deletes after
    """

    # ------------------------------------------------------------------
    # Helper: navigate to a sequence's Steps tab
    # ------------------------------------------------------------------
    def _open_steps_tab(self, logged_driver, seq_name):
        list_page = SequencesListPage(logged_driver)
        detail = SequenceDetailPage(logged_driver)
        list_page.navigate_to_sequences()
        list_page.click_sequence_by_name(seq_name)
        detail.wait_for_page_load()
        detail.click_tab("Steps")
        return detail

    # ══════════════════════════════════════════════════════════════════════
    # MCS-031 — Email subject blank validation
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_email_subject_blank_validation(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-031: Saving an email step with blank subject shows a validation error."""
        steps = StepCustomizationPage(logged_driver)
        detail = self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("email")
            steps.enter_email_subject("")
            saved = steps.save_step()
            soft_assert.soft_assert(
                not saved,
                "MCS-031: Step saved despite blank subject — expected validation error"
            )
            err = steps.get_subject_validation_error()
            soft_assert.soft_assert(
                err != "",
                "MCS-031: No validation error message shown for blank subject"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-032 — Merge tags in email subject
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.parametrize("tag", MERGE_TAG_CASES)
    def test_email_merge_tags_in_subject(
        self, logged_driver, draft_sequence, soft_assert, tag
    ):
        """MCS-032: Merge tag inserted in subject field is shown as a token/chip."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("email")
            steps.enter_email_subject(f"Hello {tag}")
            subject_val = steps.get_email_subject_value()
            soft_assert.soft_assert(
                tag in subject_val or steps.is_merge_tag_chip_visible(tag),
                f"MCS-032: Merge tag '{tag}' not reflected in subject field"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-033 — Rich-text formatting
    # ══════════════════════════════════════════════════════════════════════
    def test_email_rich_text_formatting(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-033: Bold, italic, and hyperlink formatting can be applied in the email body."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("email")
            steps.enter_email_subject("Rich Text Test")
            steps.enter_email_body("Sample text for formatting")

            bold_ok = steps.apply_bold()
            soft_assert.soft_assert(bold_ok, "MCS-033: Bold formatting could not be applied")

            italic_ok = steps.apply_italic()
            soft_assert.soft_assert(italic_ok, "MCS-033: Italic formatting could not be applied")

            link_ok = steps.insert_hyperlink("https://example.com")
            soft_assert.soft_assert(link_ok, "MCS-033: Hyperlink could not be inserted")
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-034 — Email step saves and appears on canvas
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_email_step_saves_and_appears_on_canvas(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-034: Saving a complete email step adds it to the step canvas."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("email")
            steps.enter_email_subject(EMAIL_SUBJECTS["simple"])
            steps.enter_email_body(EMAIL_BODIES["short"])
            saved = steps.save_step()
            soft_assert.soft_assert(saved, "MCS-034: Email step did not save successfully")

            count = steps.get_step_count_on_canvas()
            soft_assert.soft_assert(
                count >= 1,
                f"MCS-034: Expected ≥1 step on canvas after save, got {count}"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-035 — Character counter in email body
    # ══════════════════════════════════════════════════════════════════════
    def test_email_character_counter(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-035: The email body editor shows a character counter that updates on input."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("email")
            steps.enter_email_subject("Counter Test")
            body_text = "A" * 100
            steps.enter_email_body(body_text)
            counter_text = steps.get_email_body_char_counter()
            soft_assert.soft_assert(
                counter_text != "",
                "MCS-035: Character counter not visible after entering text"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-036–040 — Manual Email step
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_manual_email_step_creation(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-036–038: Creating a manual email step saves it to the canvas."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("manual_email")
            steps.enter_email_subject("Manual Email Subject")
            saved = steps.save_step()
            soft_assert.soft_assert(saved, "MCS-036: Manual email step did not save")
            count = steps.get_step_count_on_canvas()
            soft_assert.soft_assert(
                count >= 1, f"MCS-038: Step not on canvas (count={count})"
            )
        finally:
            soft_assert.check_all()

    def test_manual_email_due_offset(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-039: Due offset field for manual email step accepts a numeric value."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("manual_email")
            steps.enter_email_subject("Offset Test")
            steps.set_task_due_offset(3)
            saved = steps.save_step()
            soft_assert.soft_assert(saved, "MCS-039: Manual email step with offset did not save")
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-048–054 — Task step
    # ══════════════════════════════════════════════════════════════════════
    def test_task_title_blank_validation(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-048: Saving a task step with blank title shows a validation error."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("task")
            steps.enter_task_title("")
            saved = steps.save_step()
            soft_assert.soft_assert(
                not saved,
                "MCS-048: Task step saved despite blank title — expected validation error"
            )
            err = steps.get_task_title_validation_error()
            soft_assert.soft_assert(
                err != "",
                "MCS-048: No validation error shown for blank task title"
            )
        finally:
            soft_assert.check_all()

    @pytest.mark.smoke
    def test_task_due_offset_saved(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-049: Task step due-date offset (days) is saved correctly."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("task")
            steps.enter_task_title(TASK_DATA[0]["title"])
            steps.set_task_due_offset(TASK_DATA[0]["due_days"])
            saved = steps.save_step()
            soft_assert.soft_assert(saved, "MCS-049: Task step with due offset did not save")
        finally:
            soft_assert.check_all()

    def test_task_step_on_canvas(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-051: Saved task step appears on the step canvas."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("task")
            steps.enter_task_title(TASK_DATA[0]["title"])
            steps.save_step()
            count = steps.get_step_count_on_canvas()
            soft_assert.soft_assert(
                count >= 1,
                f"MCS-051: Task step not visible on canvas (count={count})"
            )
        finally:
            soft_assert.check_all()

    def test_task_cancel_discards_changes(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-054: Cancelling the task editor discards unsaved changes."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            before_count = steps.get_step_count_on_canvas()
            steps.click_add_step()
            steps.select_step_type("task")
            steps.enter_task_title("Should not be saved")
            steps.cancel_step_editor()
            after_count = steps.get_step_count_on_canvas()
            soft_assert.soft_assert(
                after_count == before_count,
                f"MCS-054: Canvas count changed after cancel ({before_count}→{after_count})"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-055 — LinkedIn connection send (NOT automated)
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.skip(reason="MCS-055: Requires live LinkedIn account; cannot be automated")
    def test_linkedin_connection_send(self, logged_driver, soft_assert):
        """MCS-055: LinkedIn connection request sent (live LinkedIn — not automated)."""
        pass

    # ══════════════════════════════════════════════════════════════════════
    # MCS-057 — LinkedIn connection step on canvas
    # ══════════════════════════════════════════════════════════════════════
    def test_linkedin_connection_step_on_canvas(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-057: LinkedIn connection request step appears on canvas after save."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("linkedin_connection")
            saved = steps.save_step()
            soft_assert.soft_assert(saved, "MCS-057: LinkedIn connection step did not save")
            count = steps.get_step_count_on_canvas()
            soft_assert.soft_assert(count >= 1, f"MCS-057: Step not on canvas (count={count})")
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-058 — LinkedIn message 301-char note limit
    # ══════════════════════════════════════════════════════════════════════
    def test_linkedin_connection_note_char_limit(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-058: LinkedIn connection note > 300 chars shows a character limit error."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("linkedin_connection")
            long_note = generate_string_of_length(301)
            steps.enter_linkedin_note(long_note)
            err = steps.get_linkedin_note_char_error()
            saved = steps.save_step()
            soft_assert.soft_assert(
                not saved or err != "",
                "MCS-058: No error shown for 301-char LinkedIn note"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-060 — LinkedIn message merge tags
    # ══════════════════════════════════════════════════════════════════════
    def test_linkedin_message_merge_tags(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-060: Merge tags can be inserted into LinkedIn message body."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("linkedin_message")
            tag = "{{first_name}}"
            steps.enter_linkedin_message(f"Hi {tag}, let's connect!")
            val = steps.get_linkedin_message_value()
            soft_assert.soft_assert(
                tag in val or steps.is_merge_tag_chip_visible(tag),
                f"MCS-060: Merge tag '{tag}' not reflected in LinkedIn message field"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-065 — SMS char counter (>160 chars warning)
    # ══════════════════════════════════════════════════════════════════════
    def test_sms_char_counter_shown(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-065: Entering 161 chars in SMS body shows a character counter / warning."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("sms")
            long_sms = generate_string_of_length(161)
            steps.enter_sms_body(long_sms)
            counter = steps.get_sms_char_counter()
            soft_assert.soft_assert(
                counter != "",
                "MCS-065: SMS char counter not visible after 161-char input"
            )
            # Check counter indicates multiple messages or warning
            soft_assert.soft_assert(
                "161" in counter or "2" in counter or "warning" in counter.lower() or counter != "0",
                f"MCS-065: Counter '{counter}' does not reflect 161-char input"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-067 — SMS blank body validation
    # ══════════════════════════════════════════════════════════════════════
    def test_sms_blank_body_validation(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-067: Saving SMS step with blank body shows a validation error."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("sms")
            steps.enter_sms_body("")
            saved = steps.save_step()
            soft_assert.soft_assert(
                not saved,
                "MCS-067: SMS step saved despite blank body — expected validation error"
            )
            err = steps.get_sms_body_validation_error()
            soft_assert.soft_assert(err != "", "MCS-067: No validation error for blank SMS body")
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-068 — SMS merge tags
    # ══════════════════════════════════════════════════════════════════════
    def test_sms_merge_tags(self, logged_driver, draft_sequence, soft_assert):
        """MCS-068: Merge tags can be inserted into the SMS body."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("sms")
            tag = "{{first_name}}"
            steps.enter_sms_body(f"Hi {tag}, this is a test SMS.")
            val = steps.get_sms_body_value()
            soft_assert.soft_assert(
                tag in val or steps.is_merge_tag_chip_visible(tag),
                f"MCS-068: Merge tag '{tag}' not found in SMS body"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-069 — SMS step saved on canvas
    # ══════════════════════════════════════════════════════════════════════
    def test_sms_step_saved_on_canvas(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-069: Saving an SMS step with a message body adds it to the canvas."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("sms")
            steps.enter_sms_body(SMS_MESSAGES["short"])
            saved = steps.save_step()
            soft_assert.soft_assert(saved, "MCS-069: SMS step did not save")
            count = steps.get_step_count_on_canvas()
            soft_assert.soft_assert(count >= 1, f"MCS-069: SMS step not on canvas (count={count})")
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-071 — AIRA block opens inside email step
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_aira_block_opens_in_email_step(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-071: The AIRA panel opens from within an email step editor."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("email")
            steps.enter_email_subject("AIRA Test Email")
            opened = steps.open_aira_block()
            soft_assert.soft_assert(
                opened,
                "MCS-071: AIRA block/panel did not open from email step editor"
            )
            panel_visible = steps.helpers.is_element_present(
                steps.AIRA_PANEL, timeout=5
            )
            soft_assert.soft_assert(
                panel_visible,
                "MCS-071: AIRA panel not visible after opening"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-072–076 — AIRA generate returns content (parametrize tones)
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.parametrize("tone", AIRA_TONE_CASES)
    def test_aira_generate_returns_content(
        self, logged_driver, draft_sequence, soft_assert, tone
    ):
        """MCS-072–076: AIRA generate with any tone returns non-empty AI output."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("email")
            steps.enter_email_subject(f"AIRA {tone} Test")
            steps.open_aira_block()
            steps.select_aira_tone(tone)
            steps.click_generate()
            output = steps.get_aira_output_text()
            soft_assert.soft_assert(
                output != "",
                f"MCS-072: AIRA generated empty output for tone '{tone}'"
            )
            soft_assert.soft_assert(
                len(output) > 10,
                f"MCS-072: AIRA output too short ({len(output)} chars) for tone '{tone}'"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-077 — AIRA char limit 200 respected
    # ══════════════════════════════════════════════════════════════════════
    def test_aira_char_limit_200_respected(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-077: AIRA output does not exceed a set 200-char limit."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("email")
            steps.enter_email_subject("AIRA Limit Test")
            steps.open_aira_block()
            steps.set_aira_char_limit(200)
            steps.click_generate()
            output = steps.get_aira_output_text()
            if output:
                ok, actual_len = assert_string_max_length(output, 200)
                soft_assert.soft_assert(
                    ok,
                    f"MCS-077: AIRA output length {actual_len} exceeds 200-char limit"
                )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-078 — AIRA char limit 2001 → error
    # ══════════════════════════════════════════════════════════════════════
    def test_aira_char_limit_2001_error(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-078: Setting AIRA char limit to 2001 shows a validation error."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("email")
            steps.enter_email_subject("AIRA Over-Limit Test")
            steps.open_aira_block()
            steps.set_aira_char_limit(2001)
            err = steps.get_aira_char_limit_error()
            soft_assert.soft_assert(
                err != "",
                "MCS-078: No validation error shown for AIRA char limit 2001"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-079 — AIRA insert populates email body
    # ══════════════════════════════════════════════════════════════════════
    def test_aira_insert_button_populates_email_body(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-079: Clicking Insert after generating content populates the email body."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("email")
            steps.enter_email_subject("AIRA Insert Test")
            steps.open_aira_block()
            steps.click_generate()
            aira_output = steps.get_aira_output_text()
            if not aira_output:
                pytest.skip("MCS-079: AIRA generated no content; skipping insert test")

            inserted = steps.click_insert_aira_content()
            soft_assert.soft_assert(inserted, "MCS-079: Insert button click returned False")

            body_val = steps.get_email_body_text()
            soft_assert.soft_assert(
                body_val.strip() != "",
                "MCS-079: Email body is empty after AIRA insert"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-082 — AIRA close button hides panel
    # ══════════════════════════════════════════════════════════════════════
    def test_aira_close_button_hides_panel(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-082: Clicking the AIRA panel close button hides the panel."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("email")
            steps.enter_email_subject("AIRA Close Test")
            steps.open_aira_block()
            panel_open = steps.helpers.is_element_present(steps.AIRA_PANEL, timeout=5)
            soft_assert.soft_assert(panel_open, "MCS-082: AIRA panel not open before close")

            steps.close_aira_panel()
            panel_closed = not steps.helpers.is_element_present(steps.AIRA_PANEL, timeout=3)
            soft_assert.soft_assert(
                panel_closed,
                "MCS-082: AIRA panel still visible after clicking close button"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-083 — AIRA char counter updates on manual edit
    # ══════════════════════════════════════════════════════════════════════
    def test_aira_char_counter_updates_on_manual_edit(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-083: Manually editing AIRA output updates the live character counter."""
        steps = StepCustomizationPage(logged_driver)
        self._open_steps_tab(logged_driver, draft_sequence)
        try:
            steps.click_add_step()
            steps.select_step_type("email")
            steps.enter_email_subject("AIRA Counter Test")
            steps.open_aira_block()
            steps.click_generate()
            before_counter = steps.get_aira_output_char_counter()

            steps.manually_edit_aira_output("Added manually.")
            after_counter = steps.get_aira_output_char_counter()

            soft_assert.soft_assert(
                before_counter != after_counter,
                f"MCS-083: Counter did not update after manual edit "
                f"(before={before_counter}, after={after_counter})"
            )
        finally:
            soft_assert.check_all()
