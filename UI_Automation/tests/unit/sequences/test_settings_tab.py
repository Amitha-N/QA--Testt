"""
Settings Tab Test Suite — MCS-174 to MCS-188.

Covers:
  MCS-174  Edit sequence name from Settings tab
  MCS-175  Schedule / timezone displayed
  MCS-176  Add a sender from Settings
  MCS-177  Remove last sender — blocked (at-least-one validation)
  MCS-178  Sender priority — move sender up
  MCS-179  Sender priority — move sender down
  MCS-180  Sender priority — saved after reorder
  MCS-181  Sender priority — order persists after page refresh
  MCS-182  Candidate stage on meeting booked (NOT automated — backend trigger)
  MCS-183  Advanced settings — opt-out link toggle
  MCS-184  Advanced settings — unsubscribe link toggle
  MCS-185  Advanced settings — both toggles saved
  MCS-186  Save & Launch from Settings tab
  MCS-187  Validation prevents save with no sender
  MCS-188  All settings sections visible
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
    SequenceDetailPage,
)
from src.page_objects.sequences.settings_tab_page import SettingsTabPage
from src.utils.sequence_utils import (
    generate_sequence_name,
    wait_for_toast,
)
from data.sequence_test_data import (
    SENDER_PRIMARY,
    SENDER_SECONDARY,
    DEFAULT_TIMEZONE,
    TIMEZONES,
    EXPECTED_TEXT,
)
from helper_methods import WebDriverHelper

logger = logging.getLogger(__name__)

pytestmark = [pytest.mark.unit, pytest.mark.regression]


class TestSettingsTab:
    """
    Automated tests for the Settings tab (MCS-174 – MCS-188).

    Fixtures:
      logged_driver   — module-scoped Chrome WebDriver
      soft_assert     — function-scoped SoftAssert
      sequence_detail — opens detail page, returns (SequenceDetailPage, name)
      draft_sequence  — creates draft, yields name, deletes after
    """

    # ------------------------------------------------------------------
    # Helper: navigate to Settings tab for a sequence
    # ------------------------------------------------------------------
    def _open_settings_tab(self, logged_driver, seq_name):
        list_page = SequencesListPage(logged_driver)
        detail = SequenceDetailPage(logged_driver)
        settings = SettingsTabPage(logged_driver)

        list_page.navigate_to_sequences()
        list_page.click_sequence_by_name(seq_name)
        detail.wait_for_page_load()
        detail.click_tab("Settings")
        settings.wait_for_tab_load()
        return settings

    # ══════════════════════════════════════════════════════════════════════
    # MCS-188 — All settings sections visible
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_settings_sections_visible(self, logged_driver, draft_sequence, soft_assert):
        """MCS-188: All required settings sections are visible on the Settings tab."""
        settings = self._open_settings_tab(logged_driver, draft_sequence)
        try:
            sections = settings.get_visible_section_titles()
            expected = ["name", "sender", "schedule", "advanced"]
            for expected_section in expected:
                soft_assert.soft_assert(
                    any(expected_section in s.lower() for s in sections),
                    f"MCS-188: Section '{expected_section}' not found. Sections: {sections}"
                )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-174 — Edit sequence name from Settings
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_edit_sequence_name(self, logged_driver, draft_sequence, soft_assert):
        """MCS-174: Editing the sequence name in Settings and saving updates the header."""
        settings = self._open_settings_tab(logged_driver, draft_sequence)
        detail = SequenceDetailPage(logged_driver)
        new_name = draft_sequence + " Updated"
        try:
            updated = settings.update_sequence_name(new_name)
            soft_assert.soft_assert(updated, f"MCS-174: Could not update sequence name to '{new_name}'")

            # After save, header should reflect new name
            header = detail.get_sequence_header_name()
            soft_assert.soft_assert(
                new_name.lower() in header.lower(),
                f"MCS-174: Header '{header}' does not show updated name '{new_name}'"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-175 — Schedule / timezone displayed
    # ══════════════════════════════════════════════════════════════════════
    def test_schedule_timezone_displayed(self, logged_driver, draft_sequence, soft_assert):
        """MCS-175: The Settings tab shows the current schedule / timezone."""
        settings = self._open_settings_tab(logged_driver, draft_sequence)
        try:
            tz_text = settings.get_timezone_display()
            soft_assert.soft_assert(
                tz_text != "",
                "MCS-175: Timezone display text is empty on Settings tab"
            )
            schedule_text = settings.get_schedule_display_text()
            soft_assert.soft_assert(
                schedule_text != "",
                "MCS-175: Schedule display text is empty on Settings tab"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-176 — Add sender from Settings
    # ══════════════════════════════════════════════════════════════════════
    def test_add_sender_from_settings(self, logged_driver, draft_sequence, soft_assert):
        """MCS-176: Adding a secondary sender in Settings shows it in the sender list."""
        settings = self._open_settings_tab(logged_driver, draft_sequence)
        try:
            senders_before = settings.get_sender_list()
            if SENDER_SECONDARY in senders_before:
                pytest.skip(
                    f"MCS-176: Secondary sender '{SENDER_SECONDARY}' already in list"
                )

            added = settings.add_sender(SENDER_SECONDARY)
            soft_assert.soft_assert(
                added,
                f"MCS-176: Could not add sender '{SENDER_SECONDARY}'"
            )
            senders_after = settings.get_sender_list()
            soft_assert.soft_assert(
                any(SENDER_SECONDARY.lower() in s.lower() for s in senders_after),
                f"MCS-176: Sender '{SENDER_SECONDARY}' not in list after adding. "
                f"List: {senders_after}"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-177 — Remove last sender blocked
    # ══════════════════════════════════════════════════════════════════════
    def test_remove_last_sender_blocked(self, logged_driver, draft_sequence, soft_assert):
        """MCS-177: Removing the only sender shows a 'minimum 1 sender required' error."""
        settings = self._open_settings_tab(logged_driver, draft_sequence)
        try:
            senders = settings.get_sender_list()
            if len(senders) != 1:
                # Reduce to 1 sender first if multiple exist
                for s in senders[1:]:
                    settings.remove_sender(s)

            # Now try to remove the last sender
            settings.remove_sender(senders[0])
            err = settings.get_min_sender_error()
            soft_assert.soft_assert(
                err != "",
                "MCS-177: No error shown when removing the last sender"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-178–180 — Sender priority reorder
    # ══════════════════════════════════════════════════════════════════════
    def test_sender_priority_reorder(self, logged_driver, draft_sequence, soft_assert):
        """MCS-178–180: Moving a sender up/down saves the new priority order."""
        settings = self._open_settings_tab(logged_driver, draft_sequence)
        try:
            # Ensure 2 senders exist
            senders = settings.get_sender_list()
            if len(senders) < 2:
                added = settings.add_sender(SENDER_SECONDARY)
                if not added:
                    pytest.skip(
                        "MCS-178: Could not add second sender for reorder test"
                    )
                senders = settings.get_sender_list()

            first_before = senders[0]
            settings.move_sender_down(first_before)
            settings.save_settings()

            settings2 = self._open_settings_tab(logged_driver, draft_sequence)
            senders_after = settings2.get_sender_list()
            soft_assert.soft_assert(
                senders_after[0] != first_before or len(senders_after) == 1,
                f"MCS-178: Sender order did not change after move-down. "
                f"Before: {senders}, After: {senders_after}"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-182 — Candidate stage (NOT automated)
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.skip(
        reason="MCS-182: Candidate stage on meeting booked requires backend trigger — not UI-automatable"
    )
    def test_candidate_stage_setting(self, logged_driver, soft_assert):
        """MCS-182: Candidate stage changes on meeting booked (backend — not automated)."""
        pass

    # ══════════════════════════════════════════════════════════════════════
    # MCS-183 — Opt-out link toggle
    # ══════════════════════════════════════════════════════════════════════
    def test_opt_out_link_toggle(self, logged_driver, draft_sequence, soft_assert):
        """MCS-183: The opt-out link toggle can be enabled and saved."""
        settings = self._open_settings_tab(logged_driver, draft_sequence)
        try:
            settings.toggle_opt_out(enable=True)
            saved = settings.save_advanced_settings()
            soft_assert.soft_assert(saved, "MCS-183: Advanced settings did not save after opt-out toggle")

            # Reload and verify state persists
            settings2 = self._open_settings_tab(logged_driver, draft_sequence)
            state = settings2.get_opt_out_toggle_state()
            soft_assert.soft_assert(
                state is True,
                f"MCS-183: Opt-out toggle not persisted (state={state}) after save"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-184 — Unsubscribe link toggle
    # ══════════════════════════════════════════════════════════════════════
    def test_unsubscribe_link_toggle(self, logged_driver, draft_sequence, soft_assert):
        """MCS-184: The unsubscribe link toggle can be enabled and saved."""
        settings = self._open_settings_tab(logged_driver, draft_sequence)
        try:
            settings.toggle_unsubscribe_link(enable=True)
            saved = settings.save_advanced_settings()
            soft_assert.soft_assert(
                saved,
                "MCS-184: Advanced settings did not save after unsubscribe toggle"
            )

            settings2 = self._open_settings_tab(logged_driver, draft_sequence)
            state = settings2.get_unsubscribe_toggle_state()
            soft_assert.soft_assert(
                state is True,
                f"MCS-184: Unsubscribe toggle not persisted (state={state}) after save"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-185 — Both advanced toggles save
    # ══════════════════════════════════════════════════════════════════════
    def test_advanced_settings_both_toggles_saved(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-185: Both opt-out and unsubscribe toggles can be enabled simultaneously."""
        settings = self._open_settings_tab(logged_driver, draft_sequence)
        try:
            settings.toggle_opt_out(enable=True)
            settings.toggle_unsubscribe_link(enable=True)
            saved = settings.save_advanced_settings()
            soft_assert.soft_assert(saved, "MCS-185: Advanced settings save failed")

            settings2 = self._open_settings_tab(logged_driver, draft_sequence)
            opt_out_state = settings2.get_opt_out_toggle_state()
            unsub_state = settings2.get_unsubscribe_toggle_state()
            soft_assert.soft_assert(
                opt_out_state is True,
                f"MCS-185: Opt-out toggle not persisted (state={opt_out_state})"
            )
            soft_assert.soft_assert(
                unsub_state is True,
                f"MCS-185: Unsubscribe toggle not persisted (state={unsub_state})"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-186 — Save & Launch from Settings
    # ══════════════════════════════════════════════════════════════════════
    def test_save_and_launch_from_settings(
        self, logged_driver, sequence_with_step, soft_assert
    ):
        """MCS-186: Save & Launch from Settings tab launches the sequence."""
        list_page = SequencesListPage(logged_driver)
        detail = SequenceDetailPage(logged_driver)
        name = sequence_with_step
        try:
            settings = self._open_settings_tab(logged_driver, name)
            launched = settings.click_save_and_launch()
            if not launched:
                pytest.skip(
                    "MCS-186: Save & Launch not available or sequence not ready to launch"
                )

            # Confirm dialog
            detail.confirm_launch()
            status = detail.get_sequence_status()
            soft_assert.soft_assert(
                status.lower() in ("active", "scheduled"),
                f"MCS-186: Expected Active after Save & Launch, got '{status}'"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-187 — Validation prevents save with no sender
    # ══════════════════════════════════════════════════════════════════════
    def test_validation_prevents_save_with_no_sender(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-187: Attempting to save Settings with no sender shows a validation error."""
        settings = self._open_settings_tab(logged_driver, draft_sequence)
        try:
            senders = settings.get_sender_list()
            if len(senders) == 0:
                pytest.skip("MCS-187: No senders present; cannot test removal")

            # Remove all senders
            for sender in list(senders):
                settings.remove_sender(sender)
                err = settings.get_min_sender_error()
                if err:
                    soft_assert.soft_assert(
                        err != "",
                        "MCS-187: Error shown when trying to remove last sender — expected"
                    )
                    break
            else:
                # Try to save with no sender
                saved = settings.save_settings()
                err = settings.get_min_sender_error()
                soft_assert.soft_assert(
                    not saved or err != "",
                    "MCS-187: Settings saved without any sender — expected validation error"
                )
        finally:
            soft_assert.check_all()
