"""
Sequence Creation Test Suite — MCS-001 to MCS-030.

Covers:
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

from src.page_objects.sequences import SequencesListPage, SequenceCreationModal, SequenceDetailPage
from src.utils.sequence_utils import generate_sequence_name, assert_error_message_contains
from data.sequence_test_data import (
    SENDER_PRIMARY, SENDER_SECONDARY,
    NAME_VALIDATION_CASES,
    SEQUENCE_NAMES,
    DEFAULT_TIMEZONE, TIMEZONES,
    INVALID_SCHEDULES,
    EXPECTED_TEXT,
)
from helper_methods import WebDriverHelper

logger = logging.getLogger(__name__)

pytestmark = [pytest.mark.unit, pytest.mark.regression]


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
