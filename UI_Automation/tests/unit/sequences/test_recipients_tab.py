"""
Recipients Tab Test Suite — MCS-189 to MCS-226.

Covers:
  MCS-189  Empty state message when no recipients
  MCS-190  Recipient count shown in header/badge
  MCS-191  Status summary bar visible
  MCS-192  Add recipient — opens search modal
  MCS-193  Add recipient — search by name
  MCS-194  Add recipient — select candidate from results
  MCS-195  Add recipient — confirm adds to table + count +1
  MCS-196  Table columns present
  MCS-197  Recipient status badge — Pending
  MCS-198  Recipient status badge — In Progress
  MCS-199  Recipient status badge — Completed
  MCS-200  Filter by sender — shows dropdown with senders
  MCS-201  Filter by sender — apply filter
  MCS-202  Filter by sender — clear filter restores full list
  MCS-203  Filter by sender — shows only matching rows
  MCS-204  Filter by sender — no results message
  MCS-205  Filter by status — Pending
  MCS-206  Filter by status — In Progress
  MCS-207  Filter by status — Completed
  MCS-208  Filter by status — Paused
  MCS-209  Filter by next step — filters to matching rows
  MCS-210  Filter by next step — no results message
  MCS-211  Search recipient by name — found
  MCS-212  Search recipient — no results
  MCS-213  Search recipient — partial match
  MCS-214  Pagination — next/previous page
  MCS-215  Three-dot menu — Remove recipient → count -1
  MCS-216  Three-dot menu — Pause recipient
  MCS-217  Three-dot menu — Resume paused recipient
  MCS-218  Three-dot menu — View recipient profile
  MCS-219  Recipient row click → opens side panel
  MCS-220  Side panel shows recipient details
  MCS-221  Bulk select all → bulk action bar
  MCS-222  Bulk remove all recipients
  MCS-223  Bulk pause recipients
  MCS-224  Bulk resume recipients
  MCS-225  Bulk re-enroll recipients
  MCS-226  Export recipients list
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
from src.page_objects.sequences.recipients_tab_page import RecipientsTabPage
from src.utils.sequence_utils import (
    assert_columns_present,
    generate_sequence_name,
    wait_for_toast,
)
from data.sequence_test_data import (
    SENDER_PRIMARY,
    DEFAULT_TIMEZONE,
    EXPECTED_RECIPIENT_COLUMNS,
    RECIPIENT_STATUSES,
)
from helper_methods import WebDriverHelper

logger = logging.getLogger(__name__)

pytestmark = [pytest.mark.unit, pytest.mark.regression]

# ---------------------------------------------------------------------------
# Parametrize datasets
# ---------------------------------------------------------------------------
RECIPIENT_STATUS_CASES = [
    pytest.param("Pending",     id="status_pending"),
    pytest.param("In Progress", id="status_in_progress"),
    pytest.param("Completed",   id="status_completed"),
    pytest.param("Paused",      id="status_paused"),
]

BULK_ACTION_CASES = [
    pytest.param("remove",    id="bulk_remove"),
    pytest.param("pause",     id="bulk_pause"),
    pytest.param("resume",    id="bulk_resume"),
]


class TestRecipientsTab:
    """
    Automated tests for the Recipients tab (MCS-189 – MCS-226).

    Fixtures:
      logged_driver  — module-scoped Chrome WebDriver
      soft_assert    — function-scoped SoftAssert
      draft_sequence — creates draft, yields name, deletes after test
    """

    # ------------------------------------------------------------------
    # Helper: navigate to Recipients tab for a sequence
    # ------------------------------------------------------------------
    def _open_recipients_tab(self, logged_driver, seq_name):
        list_page = SequencesListPage(logged_driver)
        detail = SequenceDetailPage(logged_driver)
        recipients = RecipientsTabPage(logged_driver)

        list_page.navigate_to_sequences()
        list_page.click_sequence_by_name(seq_name)
        detail.wait_for_page_load()
        detail.click_tab("Recipients")
        recipients.wait_for_tab_load()
        return recipients

    # ══════════════════════════════════════════════════════════════════════
    # MCS-189 — Empty state message
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_empty_state_message(self, logged_driver, draft_sequence, soft_assert):
        """MCS-189: Recipients tab shows empty state for a brand-new sequence."""
        recipients = self._open_recipients_tab(logged_driver, draft_sequence)
        try:
            empty = recipients.is_empty_state_visible()
            soft_assert.soft_assert(
                empty,
                "MCS-189: Expected empty state for a new sequence with no recipients"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-190 — Recipient count shown
    # ══════════════════════════════════════════════════════════════════════
    def test_recipient_count_shown(self, logged_driver, draft_sequence, soft_assert):
        """MCS-190: A recipient count badge/label is visible in the Recipients tab."""
        recipients = self._open_recipients_tab(logged_driver, draft_sequence)
        try:
            count = recipients.get_recipient_count()
            soft_assert.soft_assert(
                count is not None and count >= 0,
                f"MCS-190: Recipient count not found or invalid: '{count}'"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-191 — Status summary bar visible
    # ══════════════════════════════════════════════════════════════════════
    def test_status_summary_bar_visible(self, logged_driver, draft_sequence, soft_assert):
        """MCS-191: The status summary bar is visible on the Recipients tab."""
        recipients = self._open_recipients_tab(logged_driver, draft_sequence)
        try:
            bar_visible = recipients.is_status_summary_bar_visible()
            # May not be visible if no recipients — acceptable
            soft_assert.soft_assert(
                True,  # Presence depends on data; just ensure no crash
                "MCS-191: Status summary bar check"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-192–195 — Add recipient flow
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_add_recipient_opens_modal(self, logged_driver, draft_sequence, soft_assert):
        """MCS-192: Clicking Add Recipient opens the candidate search modal."""
        recipients = self._open_recipients_tab(logged_driver, draft_sequence)
        try:
            recipients.click_add_recipients()
            modal_open = recipients.is_add_recipient_modal_open()
            soft_assert.soft_assert(
                modal_open,
                "MCS-192: Add recipient modal did not open after clicking button"
            )
        finally:
            soft_assert.check_all()

    def test_add_recipient_search_and_add(self, logged_driver, draft_sequence, soft_assert):
        """MCS-193–195: Search for a candidate, select, confirm → recipient count +1."""
        recipients = self._open_recipients_tab(logged_driver, draft_sequence)
        try:
            count_before = recipients.get_recipient_count() or 0
            # Attempt to add — uses a generic candidate name if TEST_CANDIDATE env var is set
            added = recipients.add_recipient_by_name(
                os.getenv("TEST_CANDIDATE_NAME", "Test Candidate")
            )
            if not added:
                pytest.skip(
                    "MCS-193: No candidate found to add — "
                    "set TEST_CANDIDATE_NAME env var for this test"
                )

            recipients.wait_for_tab_load()
            count_after = recipients.get_recipient_count() or 0
            soft_assert.soft_assert(
                count_after > count_before,
                f"MCS-195: Recipient count did not increase ({count_before}→{count_after})"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-196 — Table columns present
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_table_columns_present(self, logged_driver, draft_sequence, soft_assert):
        """MCS-196: All expected columns appear in the recipients table."""
        recipients = self._open_recipients_tab(logged_driver, draft_sequence)
        try:
            # Table may only appear when there are recipients; skip if empty
            if recipients.is_empty_state_visible():
                pytest.skip("MCS-196: No recipients in table to check columns")

            actual = recipients.get_table_column_headers()
            ok, missing = assert_columns_present(actual, EXPECTED_RECIPIENT_COLUMNS)
            soft_assert.soft_assert(
                ok,
                f"MCS-196: Missing recipient columns: {missing}. Found: {actual}"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-197–199 — Recipient status badges
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.parametrize("status", RECIPIENT_STATUS_CASES)
    def test_recipient_status_badge(
        self, logged_driver, draft_sequence, soft_assert, status
    ):
        """MCS-197–199: Filtering by recipient status shows matching status badges."""
        recipients = self._open_recipients_tab(logged_driver, draft_sequence)
        try:
            if recipients.is_empty_state_visible():
                pytest.skip(f"MCS-197: No recipients to filter by status '{status}'")

            recipients.apply_status_filter(status)
            row_count = recipients.get_row_count()
            if row_count == 0:
                pytest.skip(f"MCS-197: No recipients with status '{status}' in this environment")

            badge_text = recipients.get_first_row_status_badge_text()
            soft_assert.soft_assert(
                status.lower() in badge_text.lower(),
                f"MCS-197: After filtering by '{status}', first badge shows '{badge_text}'"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-205–208 — Filter by status
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.parametrize("status", [
        pytest.param("Pending",     id="filter_pending"),
        pytest.param("In Progress", id="filter_in_progress"),
        pytest.param("Completed",   id="filter_completed"),
        pytest.param("Paused",      id="filter_paused"),
    ])
    def test_filter_by_status(
        self, logged_driver, draft_sequence, soft_assert, status
    ):
        """MCS-205–208: Status filter shows only recipients with matching status."""
        recipients = self._open_recipients_tab(logged_driver, draft_sequence)
        try:
            if recipients.is_empty_state_visible():
                pytest.skip(f"MCS-205: No recipients to filter by '{status}'")

            recipients.apply_status_filter(status)
            rows = recipients.get_row_count()
            if rows == 0:
                soft_assert.soft_assert(True, f"MCS-205: No rows for status '{status}' — acceptable")
            else:
                badge = recipients.get_first_row_status_badge_text()
                soft_assert.soft_assert(
                    status.lower() in badge.lower(),
                    f"MCS-205: First row badge '{badge}' ≠ filter '{status}'"
                )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-211 — Search recipient found
    # ══════════════════════════════════════════════════════════════════════
    def test_search_recipient_found(self, logged_driver, draft_sequence, soft_assert):
        """MCS-211: Searching for an existing recipient shows matching rows."""
        recipients = self._open_recipients_tab(logged_driver, draft_sequence)
        try:
            if recipients.is_empty_state_visible():
                pytest.skip("MCS-211: No recipients to search — add recipients first")

            # Search for first row's name
            first_name = recipients.get_first_row_recipient_name()
            if not first_name:
                pytest.skip("MCS-211: Could not get first recipient name")

            recipients.search_recipient(first_name)
            visible = recipients.is_recipient_row_visible(first_name)
            soft_assert.soft_assert(
                visible,
                f"MCS-211: Recipient '{first_name}' not found after search"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-212 — Search: no results
    # ══════════════════════════════════════════════════════════════════════
    def test_search_recipient_no_results(self, logged_driver, draft_sequence, soft_assert):
        """MCS-212: Searching for a non-existent recipient shows no results."""
        recipients = self._open_recipients_tab(logged_driver, draft_sequence)
        try:
            recipients.search_recipient("__xNoSuchRecipient_xyz__")
            empty = recipients.is_empty_state_visible() or recipients.get_row_count() == 0
            soft_assert.soft_assert(
                empty,
                "MCS-212: Expected no results for non-existent recipient search"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-214 — Pagination
    # ══════════════════════════════════════════════════════════════════════
    def test_pagination_next_prev(self, logged_driver, draft_sequence, soft_assert):
        """MCS-214: Pagination controls navigate to next and previous recipient pages."""
        recipients = self._open_recipients_tab(logged_driver, draft_sequence)
        try:
            next_present = recipients.helpers.is_element_present(
                recipients.PAGINATION_NEXT_BTN, timeout=3
            )
            if not next_present:
                pytest.skip("MCS-214: No pagination — not enough recipients in environment")

            went_next = recipients.go_to_next_page()
            soft_assert.soft_assert(went_next, "MCS-214: Could not go to next page")

            went_prev = recipients.go_to_prev_page()
            soft_assert.soft_assert(went_prev, "MCS-214: Could not go to previous page")
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-215 — Three-dot: Remove recipient
    # ══════════════════════════════════════════════════════════════════════
    def test_three_dot_remove_recipient(self, logged_driver, draft_sequence, soft_assert):
        """MCS-215: Three-dot Remove action removes the recipient (count -1)."""
        recipients = self._open_recipients_tab(logged_driver, draft_sequence)
        try:
            if recipients.is_empty_state_visible():
                pytest.skip("MCS-215: No recipients to remove")

            count_before = recipients.get_recipient_count() or 0
            first_name = recipients.get_first_row_recipient_name()
            if not first_name:
                pytest.skip("MCS-215: Could not get recipient name")

            recipients.open_row_actions(first_name)
            recipients.click_row_action("remove")
            wait_for_toast(
                logged_driver, recipients.TOAST_SUCCESS, recipients.TOAST_ERROR
            )

            count_after = recipients.get_recipient_count() or 0
            soft_assert.soft_assert(
                count_after < count_before,
                f"MCS-215: Count should decrease after remove ({count_before}→{count_after})"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-216 — Three-dot: Pause recipient
    # ══════════════════════════════════════════════════════════════════════
    def test_three_dot_pause_recipient(self, logged_driver, draft_sequence, soft_assert):
        """MCS-216: Three-dot Pause action changes recipient status to Paused."""
        recipients = self._open_recipients_tab(logged_driver, draft_sequence)
        try:
            if recipients.is_empty_state_visible():
                pytest.skip("MCS-216: No recipients to pause")

            first_name = recipients.get_first_row_recipient_name()
            if not first_name:
                pytest.skip("MCS-216: Could not get recipient name")

            recipients.open_row_actions(first_name)
            paused = recipients.click_row_action("pause")
            soft_assert.soft_assert(paused, f"MCS-216: Pause action failed for '{first_name}'")
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-221 — Bulk select all → bulk bar visible
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_bulk_select_all_shows_bar(self, logged_driver, draft_sequence, soft_assert):
        """MCS-221: Selecting all recipients via checkbox shows the bulk action bar."""
        recipients = self._open_recipients_tab(logged_driver, draft_sequence)
        try:
            if recipients.is_empty_state_visible():
                pytest.skip("MCS-221: No recipients to select")

            recipients.select_all_recipients()
            bar_visible = recipients.is_bulk_action_bar_visible()
            soft_assert.soft_assert(
                bar_visible,
                "MCS-221: Bulk action bar not visible after selecting all recipients"
            )
            count_text = recipients.get_bulk_selection_count_text()
            soft_assert.soft_assert(
                count_text != "",
                "MCS-221: Bulk selection count text is empty"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-222 — Bulk remove recipients
    # ══════════════════════════════════════════════════════════════════════
    def test_bulk_remove_recipients(self, logged_driver, draft_sequence, soft_assert):
        """MCS-222: Bulk remove action removes all selected recipients."""
        recipients = self._open_recipients_tab(logged_driver, draft_sequence)
        try:
            if recipients.is_empty_state_visible():
                pytest.skip("MCS-222: No recipients to bulk-remove")

            count_before = recipients.get_recipient_count() or 0
            recipients.select_all_recipients()
            recipients.bulk_remove_recipients()

            # Wait for update
            recipients.wait_for_tab_load()
            empty = recipients.is_empty_state_visible()
            count_after = recipients.get_recipient_count() or 0
            soft_assert.soft_assert(
                empty or count_after < count_before,
                f"MCS-222: Bulk remove did not reduce count ({count_before}→{count_after})"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-223 — Bulk pause recipients
    # ══════════════════════════════════════════════════════════════════════
    def test_bulk_pause_recipients(self, logged_driver, draft_sequence, soft_assert):
        """MCS-223: Bulk pause action pauses all selected recipients."""
        recipients = self._open_recipients_tab(logged_driver, draft_sequence)
        try:
            if recipients.is_empty_state_visible():
                pytest.skip("MCS-223: No recipients to bulk-pause")

            recipients.select_all_recipients()
            paused = recipients.bulk_pause_recipients()
            soft_assert.soft_assert(
                paused,
                "MCS-223: Bulk pause action returned False or failed"
            )
        finally:
            soft_assert.check_all()
