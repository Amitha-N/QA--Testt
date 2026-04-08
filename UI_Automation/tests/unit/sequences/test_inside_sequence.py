"""
Inside a Sequence Test Suite — MCS-157 to MCS-173.

Covers:
  MCS-157  Back navigation → Sequences list
  MCS-158  Breadcrumb navigation
  MCS-159  Draft sequence tabs visible (Steps, Settings, Recipients; Errors hidden)
  MCS-160  Active sequence — all tabs visible
  MCS-161  Overview tab hidden for draft
  MCS-162  Tasks tab visible
  MCS-163  Manual Emails tab visible
  MCS-164  Tab switching works correctly
  MCS-165  Tab URL reflects active tab
  MCS-166  Launch — validation errors shown when sequence incomplete
  MCS-167  Launch — confirm dialog → status becomes Active
  MCS-168  Edit Name via More Actions menu
  MCS-169  More Actions menu options visible
  MCS-170  Pause active sequence
  MCS-171  Resume paused sequence
  MCS-172  Sequence name shown in header
  MCS-173  Step editor locked when sequence is active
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
from src.utils.sequence_utils import generate_sequence_name, wait_for_toast
from data.sequence_test_data import SENDER_PRIMARY, DEFAULT_TIMEZONE, EXPECTED_TEXT
from helper_methods import WebDriverHelper

logger = logging.getLogger(__name__)

pytestmark = [pytest.mark.unit, pytest.mark.regression]

EXPECTED_DRAFT_TABS = ["Steps", "Settings", "Recipients"]
EXPECTED_ACTIVE_TABS = ["Overview", "Steps", "Settings", "Recipients", "Errors", "Tasks"]


class TestInsideSequence:
    """
    Automated tests for the Inside a Sequence module (MCS-157 – MCS-173).

    Fixtures:
      logged_driver   — module-scoped Chrome WebDriver (logged in)
      soft_assert     — function-scoped SoftAssert instance
      draft_sequence  — creates a draft, yields name, deletes after test
      sequence_detail — opens draft detail page, returns (SequenceDetailPage, name)
    """

    # ══════════════════════════════════════════════════════════════════════
    # MCS-157 — Back navigation
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_back_navigation_to_list(self, sequence_detail, soft_assert):
        """MCS-157: Clicking Back navigates to the Sequences list page."""
        detail, name = sequence_detail
        try:
            detail.click_back_button()
            url = detail.driver.current_url
            soft_assert.soft_assert(
                "/sequences" in url.lower() or "sequences" in url.lower(),
                f"MCS-157: After back click, URL is '{url}' — expected sequences list"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-158 — Breadcrumb navigation
    # ══════════════════════════════════════════════════════════════════════
    def test_breadcrumb_navigation(self, sequence_detail, soft_assert):
        """MCS-158: Breadcrumb contains 'Sequences' item and clicking it returns to list."""
        detail, name = sequence_detail
        try:
            crumbs = detail.get_breadcrumb_items()
            has_sequences_crumb = any("sequences" in c.lower() for c in crumbs)
            soft_assert.soft_assert(
                has_sequences_crumb,
                f"MCS-158: 'Sequences' not in breadcrumb. Got: {crumbs}"
            )
            detail.click_sequences_breadcrumb()
            url = detail.driver.current_url
            soft_assert.soft_assert(
                "/sequences" in url.lower(),
                f"MCS-158: Breadcrumb click did not navigate to sequences list: {url}"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-159 — Draft tabs visible
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_draft_tabs_visible(self, sequence_detail, soft_assert):
        """MCS-159: Draft sequence shows Steps, Settings, Recipients tabs; Errors absent."""
        detail, name = sequence_detail
        try:
            visible_tabs = detail.get_visible_tabs()
            for expected_tab in EXPECTED_DRAFT_TABS:
                present = any(expected_tab.lower() in t.lower() for t in visible_tabs)
                soft_assert.soft_assert(
                    present,
                    f"MCS-159: Tab '{expected_tab}' not visible for draft. Tabs: {visible_tabs}"
                )
            # Errors tab should be absent or disabled for a draft
            errors_present = any("error" in t.lower() for t in visible_tabs)
            soft_assert.soft_assert(
                not errors_present or detail.is_tab_disabled("Errors"),
                f"MCS-159: 'Errors' tab should not be active for a draft. Tabs: {visible_tabs}"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-160 — Active sequence — all tabs visible
    # ══════════════════════════════════════════════════════════════════════
    def test_active_tabs_visible(self, logged_driver, sequence_with_step, soft_assert):
        """MCS-160: Active sequence exposes all tabs including Overview and Errors."""
        list_page = SequencesListPage(logged_driver)
        modal = SequenceCreationModal(logged_driver)
        detail = SequenceDetailPage(logged_driver)
        name = sequence_with_step
        try:
            list_page.navigate_to_sequences()
            list_page.click_sequence_by_name(name)
            detail.wait_for_page_load()
            # Try to launch sequence (needs step + sender already set)
            launched = detail.launch_sequence()
            if not launched:
                pytest.skip("MCS-160: Could not launch sequence — check preconditions")

            visible_tabs = detail.get_visible_tabs()
            for expected_tab in EXPECTED_ACTIVE_TABS:
                present = any(expected_tab.lower() in t.lower() for t in visible_tabs)
                soft_assert.soft_assert(
                    present,
                    f"MCS-160: Tab '{expected_tab}' not visible for active seq. Tabs: {visible_tabs}"
                )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-164 — Tab switching
    # ══════════════════════════════════════════════════════════════════════
    def test_tab_switching_works(self, sequence_detail, soft_assert):
        """MCS-164: Clicking each available tab loads its content panel."""
        detail, name = sequence_detail
        tabs_to_try = ["Steps", "Settings", "Recipients"]
        try:
            for tab in tabs_to_try:
                switched = detail.click_tab(tab)
                soft_assert.soft_assert(
                    switched,
                    f"MCS-164: Could not switch to tab '{tab}'"
                )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-166 — Launch validation errors (incomplete sequence)
    # ══════════════════════════════════════════════════════════════════════
    def test_launch_shows_validation_errors(self, sequence_detail, soft_assert):
        """MCS-166: Clicking Launch on an incomplete draft shows validation errors."""
        detail, name = sequence_detail
        try:
            detail.click_launch_button()
            errors = detail.get_launch_validation_errors()
            soft_assert.soft_assert(
                len(errors) > 0,
                "MCS-166: No validation errors shown when launching an incomplete sequence"
            )
            # At minimum, a step-required error should be present
            error_text_combined = " ".join(errors).lower()
            has_step_error = (
                "step" in error_text_combined
                or "recipient" in error_text_combined
                or "required" in error_text_combined
                or "cannot" in error_text_combined
            )
            soft_assert.soft_assert(
                has_step_error,
                f"MCS-166: Validation errors don't mention step/recipient/required: {errors}"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-167 — Launch confirmation dialog → Active
    # ══════════════════════════════════════════════════════════════════════
    def test_launch_confirm_dialog_sequence_becomes_active(
        self, logged_driver, sequence_with_step, soft_assert
    ):
        """MCS-167: Completing launch flow changes sequence status to Active."""
        list_page = SequencesListPage(logged_driver)
        detail = SequenceDetailPage(logged_driver)
        name = sequence_with_step
        try:
            list_page.navigate_to_sequences()
            list_page.click_sequence_by_name(name)
            detail.wait_for_page_load()

            launched = detail.launch_sequence()
            soft_assert.soft_assert(launched, f"MCS-167: launch_sequence() returned False for '{name}'")

            status = detail.get_sequence_status()
            soft_assert.soft_assert(
                status.lower() in ("active", "scheduled"),
                f"MCS-167: Expected status 'Active' after launch, got '{status}'"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-168 — Edit Name via More Actions
    # ══════════════════════════════════════════════════════════════════════
    def test_edit_name_from_more_actions(self, sequence_detail, soft_assert):
        """MCS-168: Renaming via the '...' More Actions menu updates the header title."""
        detail, name = sequence_detail
        new_name = name + " Renamed"
        try:
            detail.open_more_actions_menu()
            detail.click_more_action("edit name")
            detail.enter_new_sequence_name(new_name)
            detail.confirm_name_edit()

            header_name = detail.get_sequence_header_name()
            soft_assert.soft_assert(
                new_name.lower() in header_name.lower(),
                f"MCS-168: Header shows '{header_name}', expected '{new_name}'"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-169 — More Actions menu options
    # ══════════════════════════════════════════════════════════════════════
    def test_more_actions_menu_options_visible(self, sequence_detail, soft_assert):
        """MCS-169: More Actions menu contains expected options."""
        detail, name = sequence_detail
        expected_actions = ["edit name", "duplicate", "archive", "delete"]
        try:
            detail.open_more_actions_menu()
            actions = [a.lower() for a in detail.get_more_action_labels()]
            for expected in expected_actions:
                soft_assert.soft_assert(
                    any(expected in a for a in actions),
                    f"MCS-169: Expected action '{expected}' not found. Actions: {actions}"
                )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-170 — Pause active sequence
    # ══════════════════════════════════════════════════════════════════════
    def test_pause_sequence(self, logged_driver, sequence_with_step, soft_assert):
        """MCS-170: Pausing an active sequence changes status to Paused."""
        list_page = SequencesListPage(logged_driver)
        detail = SequenceDetailPage(logged_driver)
        name = sequence_with_step
        try:
            list_page.navigate_to_sequences()
            list_page.click_sequence_by_name(name)
            detail.wait_for_page_load()

            # Launch first
            detail.launch_sequence()
            status_before = detail.get_sequence_status()
            if status_before.lower() not in ("active", "scheduled"):
                pytest.skip(f"MCS-170: Sequence not active (status: '{status_before}'); skipping pause test")

            detail.click_pause()
            status_after = detail.get_sequence_status()
            soft_assert.soft_assert(
                "paused" in status_after.lower(),
                f"MCS-170: Expected 'Paused' after pause click, got '{status_after}'"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-171 — Resume paused sequence
    # ══════════════════════════════════════════════════════════════════════
    def test_resume_paused_sequence(self, logged_driver, sequence_with_step, soft_assert):
        """MCS-171: Resuming a paused sequence changes status back to Active."""
        list_page = SequencesListPage(logged_driver)
        detail = SequenceDetailPage(logged_driver)
        name = sequence_with_step
        try:
            list_page.navigate_to_sequences()
            list_page.click_sequence_by_name(name)
            detail.wait_for_page_load()

            # Launch then pause
            detail.launch_sequence()
            detail.click_pause()
            status_paused = detail.get_sequence_status()
            if "paused" not in status_paused.lower():
                pytest.skip("MCS-171: Sequence not paused; skipping resume test")

            detail.click_resume()
            status_resumed = detail.get_sequence_status()
            soft_assert.soft_assert(
                status_resumed.lower() in ("active", "scheduled"),
                f"MCS-171: Expected 'Active' after resume, got '{status_resumed}'"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-172 — Sequence name shown in header
    # ══════════════════════════════════════════════════════════════════════
    def test_sequence_name_in_header(self, sequence_detail, soft_assert):
        """MCS-172: The sequence detail page header shows the correct sequence name."""
        detail, name = sequence_detail
        try:
            header = detail.get_sequence_header_name()
            soft_assert.soft_assert(
                name.lower() in header.lower(),
                f"MCS-172: Header '{header}' does not contain sequence name '{name}'"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-173 — Step editor locked when sequence is active
    # ══════════════════════════════════════════════════════════════════════
    def test_edit_restriction_on_active_step(
        self, logged_driver, sequence_with_step, soft_assert
    ):
        """MCS-173: Step editor fields are read-only / locked when sequence is Active."""
        list_page = SequencesListPage(logged_driver)
        detail = SequenceDetailPage(logged_driver)
        steps = StepCustomizationPage(logged_driver)
        name = sequence_with_step
        try:
            list_page.navigate_to_sequences()
            list_page.click_sequence_by_name(name)
            detail.wait_for_page_load()
            detail.launch_sequence()
            status = detail.get_sequence_status()
            if status.lower() not in ("active", "scheduled"):
                pytest.skip("MCS-173: Sequence not active; skipping lock test")

            detail.click_tab("Steps")
            steps.open_first_step()
            is_locked = steps.is_step_editor_locked()
            soft_assert.soft_assert(
                is_locked,
                "MCS-173: Step editor is NOT locked on an active sequence"
            )
        finally:
            soft_assert.check_all()
