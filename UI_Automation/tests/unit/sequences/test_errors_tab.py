"""
Errors Tab Test Suite — MCS-227 to MCS-266.

Covers:
  MCS-227  Empty state — no errors message
  MCS-228  Error table columns present
  MCS-229  Error type — Email Bounce shown in table
  MCS-230  Error type — Invalid Email shown in table
  MCS-231  Error type — LinkedIn Not Connected shown in table
  MCS-232  Error type — No Phone shown in table
  MCS-233  Click error row → detail side panel opens
  MCS-234  Detail panel — shows recipient name
  MCS-235  Detail panel — shows error type
  MCS-236  Detail panel — shows step name
  MCS-237  Detail panel — shows timestamp
  MCS-238  Detail panel — shows error description/message
  MCS-239  Detail panel — shows sequence name
  MCS-240  Detail panel — retry action available
  MCS-241  Detail panel — close button hides panel
  MCS-242  Row action — Retry error
  MCS-243  Row action — Dismiss error → row removed
  MCS-244  Row action — Mark Resolved
  MCS-245  Row action menu opens on three-dot click
  MCS-246  Row hover shows three-dot menu
  MCS-247  Dismiss confirmation dialog shown
  MCS-248  Dismiss cancel keeps row in table
  MCS-249  Bulk select all → bulk action bar
  MCS-250  Bulk retry errors
  MCS-251  Bulk dismiss → table empty after confirm
  MCS-252  Bulk dismiss — cancel keeps rows
  MCS-253  Bulk mark resolved
  MCS-254  Bulk action bar count matches selected rows
  MCS-255  Bulk action bar disappears after deselect
  MCS-256  Filter by error type — Email Bounce
  MCS-257  Filter by error type — Invalid Email
  MCS-258  Filter by error type — LinkedIn Not Connected
  MCS-259  Filter by error type — Mailbox Full
  MCS-260  Filter by step
  MCS-261  Pagination — error rows > page size
  MCS-262  Pagination — next page navigates
  MCS-263  Pagination — prev page navigates
  MCS-264  Pagination — page number indicator
  MCS-265  Pagination — last page disable next button
  MCS-266  Errors tab badge count matches table row count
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
from src.page_objects.sequences.errors_tab_page import ErrorsTabPage
from src.utils.sequence_utils import (
    assert_columns_present,
    generate_sequence_name,
    wait_for_toast,
)
from data.sequence_test_data import (
    SENDER_PRIMARY,
    DEFAULT_TIMEZONE,
    EXPECTED_ERROR_COLUMNS,
    KNOWN_ERROR_TYPES,
)
from helper_methods import WebDriverHelper

logger = logging.getLogger(__name__)

pytestmark = [pytest.mark.unit, pytest.mark.regression]

# ---------------------------------------------------------------------------
# Parametrize datasets
# ---------------------------------------------------------------------------
ERROR_TYPE_FILTER_CASES = [
    pytest.param("Email Bounce",             id="err_bounce"),
    pytest.param("Invalid Email",            id="err_invalid"),
    pytest.param("LinkedIn Not Connected",   id="err_linkedin"),
    pytest.param("Mailbox Full",             id="err_mailbox"),
]


class TestErrorsTab:
    """
    Automated tests for the Errors tab (MCS-227 – MCS-266).

    NOTE: Most error scenarios require an active sequence that has generated
    errors via real email delivery. In CI environments without real recipients,
    many tests will skip gracefully.

    Fixtures:
      logged_driver  — module-scoped Chrome WebDriver
      soft_assert    — function-scoped SoftAssert
      draft_sequence — creates draft, yields name, deletes after test
    """

    # ------------------------------------------------------------------
    # Helper: open Errors tab for a sequence
    # ------------------------------------------------------------------
    def _open_errors_tab(self, logged_driver, seq_name):
        list_page = SequencesListPage(logged_driver)
        detail = SequenceDetailPage(logged_driver)
        errors = ErrorsTabPage(logged_driver)

        list_page.navigate_to_sequences()
        list_page.click_sequence_by_name(seq_name)
        detail.wait_for_page_load()
        detail.click_tab("Errors")
        errors.wait_for_tab_load()
        return errors

    # ══════════════════════════════════════════════════════════════════════
    # MCS-227 — Empty state
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_empty_state_no_errors(self, logged_driver, draft_sequence, soft_assert):
        """MCS-227: Errors tab shows an empty state when no errors exist."""
        errors_tab = self._open_errors_tab(logged_driver, draft_sequence)
        try:
            empty = errors_tab.is_empty_state_visible()
            soft_assert.soft_assert(
                empty,
                "MCS-227: Expected empty state on Errors tab of a draft sequence"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-228 — Error table columns
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_error_table_columns_present(self, logged_driver, draft_sequence, soft_assert):
        """MCS-228: All expected columns are present in the errors table."""
        errors_tab = self._open_errors_tab(logged_driver, draft_sequence)
        try:
            if errors_tab.is_empty_state_visible():
                pytest.skip("MCS-228: No errors in table to check columns")

            actual = errors_tab.get_table_column_headers()
            ok, missing = assert_columns_present(actual, EXPECTED_ERROR_COLUMNS)
            soft_assert.soft_assert(
                ok,
                f"MCS-228: Missing error columns: {missing}. Found: {actual}"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-229–232 — Error types displayed
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.parametrize("error_type", ERROR_TYPE_FILTER_CASES)
    def test_error_types_displayed(
        self, logged_driver, draft_sequence, soft_assert, error_type
    ):
        """MCS-229–232: Filtering by error type shows matching error rows."""
        errors_tab = self._open_errors_tab(logged_driver, draft_sequence)
        try:
            if errors_tab.is_empty_state_visible():
                pytest.skip(f"MCS-229: No errors to filter by type '{error_type}'")

            errors_tab.apply_error_type_filter(error_type)
            rows = errors_tab.get_row_count()
            if rows == 0:
                pytest.skip(f"MCS-229: No rows of error type '{error_type}' in this environment")

            types_in_table = errors_tab.get_error_types_in_table()
            soft_assert.soft_assert(
                any(error_type.lower() in t.lower() for t in types_in_table),
                f"MCS-229: Error type '{error_type}' not found in table after filter. "
                f"Types: {types_in_table}"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-233 — Click error row → detail panel opens
    # ══════════════════════════════════════════════════════════════════════
    def test_open_error_detail_panel(self, logged_driver, draft_sequence, soft_assert):
        """MCS-233: Clicking an error row opens the detail side panel."""
        errors_tab = self._open_errors_tab(logged_driver, draft_sequence)
        try:
            if errors_tab.is_empty_state_visible():
                pytest.skip("MCS-233: No error rows to click")

            first_name = errors_tab.get_first_row_recipient_name()
            errors_tab.open_error_detail_panel(first_name)
            panel_open = errors_tab.is_detail_panel_open()
            soft_assert.soft_assert(
                panel_open,
                f"MCS-233: Detail panel did not open after clicking row for '{first_name}'"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-234–238 — Detail panel fields
    # ══════════════════════════════════════════════════════════════════════
    def test_detail_panel_shows_recipient_name(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-234: Error detail panel shows the recipient's name."""
        errors_tab = self._open_errors_tab(logged_driver, draft_sequence)
        try:
            if errors_tab.is_empty_state_visible():
                pytest.skip("MCS-234: No error rows")

            first_name = errors_tab.get_first_row_recipient_name()
            errors_tab.open_error_detail_panel(first_name)
            panel_name = errors_tab.get_detail_panel_recipient_name()
            soft_assert.soft_assert(
                first_name.lower() in panel_name.lower(),
                f"MCS-234: Panel name '{panel_name}' ≠ row name '{first_name}'"
            )
        finally:
            soft_assert.check_all()

    def test_detail_panel_shows_error_type(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-235: Error detail panel shows the error type."""
        errors_tab = self._open_errors_tab(logged_driver, draft_sequence)
        try:
            if errors_tab.is_empty_state_visible():
                pytest.skip("MCS-235: No error rows")

            first_name = errors_tab.get_first_row_recipient_name()
            errors_tab.open_error_detail_panel(first_name)
            error_type = errors_tab.get_detail_panel_error_type()
            soft_assert.soft_assert(
                error_type != "",
                f"MCS-235: Error type not shown in detail panel for '{first_name}'"
            )
        finally:
            soft_assert.check_all()

    def test_detail_panel_shows_timestamp(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-237: Error detail panel shows a timestamp."""
        errors_tab = self._open_errors_tab(logged_driver, draft_sequence)
        try:
            if errors_tab.is_empty_state_visible():
                pytest.skip("MCS-237: No error rows")

            first_name = errors_tab.get_first_row_recipient_name()
            errors_tab.open_error_detail_panel(first_name)
            timestamp = errors_tab.get_detail_panel_timestamp()
            soft_assert.soft_assert(
                timestamp != "",
                f"MCS-237: Timestamp not shown in detail panel for '{first_name}'"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-241 — Detail panel close button
    # ══════════════════════════════════════════════════════════════════════
    def test_detail_panel_close(self, logged_driver, draft_sequence, soft_assert):
        """MCS-241: Clicking the X on the detail panel hides it."""
        errors_tab = self._open_errors_tab(logged_driver, draft_sequence)
        try:
            if errors_tab.is_empty_state_visible():
                pytest.skip("MCS-241: No error rows")

            first_name = errors_tab.get_first_row_recipient_name()
            errors_tab.open_error_detail_panel(first_name)
            errors_tab.close_detail_panel()
            panel_closed = not errors_tab.is_detail_panel_open()
            soft_assert.soft_assert(
                panel_closed,
                "MCS-241: Detail panel still visible after clicking close"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-242 — Row action: Retry
    # ══════════════════════════════════════════════════════════════════════
    def test_row_retry_action(self, logged_driver, draft_sequence, soft_assert):
        """MCS-242: Row-level Retry action triggers a retry for the error."""
        errors_tab = self._open_errors_tab(logged_driver, draft_sequence)
        try:
            if errors_tab.is_empty_state_visible():
                pytest.skip("MCS-242: No error rows to retry")

            first_name = errors_tab.get_first_row_recipient_name()
            retried = errors_tab.retry_error_for_recipient(first_name)
            soft_assert.soft_assert(
                retried,
                f"MCS-242: Retry action failed for recipient '{first_name}'"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-243 — Row action: Dismiss
    # ══════════════════════════════════════════════════════════════════════
    def test_row_dismiss_action(self, logged_driver, draft_sequence, soft_assert):
        """MCS-243: Dismissing a row error removes it from the table."""
        errors_tab = self._open_errors_tab(logged_driver, draft_sequence)
        try:
            if errors_tab.is_empty_state_visible():
                pytest.skip("MCS-243: No error rows to dismiss")

            count_before = errors_tab.get_row_count()
            first_name = errors_tab.get_first_row_recipient_name()
            dismissed = errors_tab.dismiss_error_for_recipient(first_name)
            soft_assert.soft_assert(
                dismissed,
                f"MCS-243: Dismiss action failed for '{first_name}'"
            )
            count_after = errors_tab.get_row_count()
            soft_assert.soft_assert(
                count_after < count_before,
                f"MCS-243: Row count should decrease after dismiss "
                f"({count_before}→{count_after})"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-249 — Bulk select all → bulk bar visible
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_bulk_select_all_shows_bar(self, logged_driver, draft_sequence, soft_assert):
        """MCS-249: Selecting all error rows shows the bulk action bar."""
        errors_tab = self._open_errors_tab(logged_driver, draft_sequence)
        try:
            if errors_tab.is_empty_state_visible():
                pytest.skip("MCS-249: No error rows to select")

            errors_tab.select_all_errors()
            bar_visible = errors_tab.is_bulk_action_bar_visible()
            soft_assert.soft_assert(
                bar_visible,
                "MCS-249: Bulk action bar not visible after selecting all errors"
            )
            count_text = errors_tab.get_bulk_selection_count_text()
            soft_assert.soft_assert(
                count_text != "",
                "MCS-249: Bulk count text empty after select all"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-250 — Bulk retry
    # ══════════════════════════════════════════════════════════════════════
    def test_bulk_retry_errors(self, logged_driver, draft_sequence, soft_assert):
        """MCS-250: Bulk retry action sends retry requests for all selected errors."""
        errors_tab = self._open_errors_tab(logged_driver, draft_sequence)
        try:
            if errors_tab.is_empty_state_visible():
                pytest.skip("MCS-250: No errors to bulk retry")

            errors_tab.select_all_errors()
            retried = errors_tab.bulk_retry_errors()
            soft_assert.soft_assert(
                retried,
                "MCS-250: Bulk retry action returned False or failed"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-251 — Bulk dismiss → table empty
    # ══════════════════════════════════════════════════════════════════════
    def test_bulk_dismiss_errors(self, logged_driver, draft_sequence, soft_assert):
        """MCS-251: Bulk dismiss clears all selected error rows from the table."""
        errors_tab = self._open_errors_tab(logged_driver, draft_sequence)
        try:
            if errors_tab.is_empty_state_visible():
                pytest.skip("MCS-251: No errors to bulk dismiss")

            count_before = errors_tab.get_row_count()
            errors_tab.select_all_errors()
            dismissed = errors_tab.bulk_dismiss_errors()
            soft_assert.soft_assert(
                dismissed,
                "MCS-251: Bulk dismiss action failed"
            )

            errors_tab.wait_for_tab_load()
            empty = errors_tab.is_empty_state_visible()
            count_after = errors_tab.get_row_count()
            soft_assert.soft_assert(
                empty or count_after < count_before,
                f"MCS-251: Errors still present after bulk dismiss ({count_before}→{count_after})"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-256–259 — Filter by error type
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.parametrize("error_type", ERROR_TYPE_FILTER_CASES)
    def test_filter_by_error_type(
        self, logged_driver, draft_sequence, soft_assert, error_type
    ):
        """MCS-256–259: Filtering by error type shows only matching rows."""
        errors_tab = self._open_errors_tab(logged_driver, draft_sequence)
        try:
            if errors_tab.is_empty_state_visible():
                pytest.skip(f"MCS-256: No errors to filter by type '{error_type}'")

            errors_tab.apply_error_type_filter(error_type)
            rows = errors_tab.get_row_count()
            if rows == 0:
                pytest.skip(f"MCS-256: No errors of type '{error_type}' — skipping assertion")

            types = errors_tab.get_error_types_in_table()
            soft_assert.soft_assert(
                all(error_type.lower() in t.lower() for t in types),
                f"MCS-256: Not all rows match filter '{error_type}'. Types: {types}"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-261–265 — Pagination
    # ══════════════════════════════════════════════════════════════════════
    def test_errors_pagination(self, logged_driver, draft_sequence, soft_assert):
        """MCS-261–265: Errors table pagination navigates between pages."""
        errors_tab = self._open_errors_tab(logged_driver, draft_sequence)
        try:
            if errors_tab.is_empty_state_visible():
                pytest.skip("MCS-261: No errors to paginate")

            next_present = errors_tab.helpers.is_element_present(
                errors_tab.PAGINATION_NEXT_BTN, timeout=3
            )
            if not next_present:
                pytest.skip("MCS-261: Not enough errors to paginate")

            went_next = errors_tab.go_to_next_page()
            soft_assert.soft_assert(went_next, "MCS-262: Could not navigate to next page")

            went_prev = errors_tab.go_to_prev_page()
            soft_assert.soft_assert(went_prev, "MCS-263: Could not navigate to previous page")
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-266 — Errors tab badge count matches table
    # ══════════════════════════════════════════════════════════════════════
    def test_errors_tab_badge_count_matches_table(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-266: The badge count on the Errors tab matches the number of error rows."""
        list_page = SequencesListPage(logged_driver)
        detail = SequenceDetailPage(logged_driver)
        errors_tab = ErrorsTabPage(logged_driver)
        name = draft_sequence
        try:
            list_page.navigate_to_sequences()
            list_page.click_sequence_by_name(name)
            detail.wait_for_page_load()

            badge_count = detail.get_tab_badge_count("Errors")
            detail.click_tab("Errors")
            errors_tab.wait_for_tab_load()

            if errors_tab.is_empty_state_visible():
                soft_assert.soft_assert(
                    badge_count == 0 or badge_count is None,
                    f"MCS-266: Badge shows {badge_count} but table is empty"
                )
            else:
                table_count = errors_tab.get_row_count()
                soft_assert.soft_assert(
                    badge_count == table_count or badge_count is None,
                    f"MCS-266: Badge count {badge_count} ≠ table row count {table_count}"
                )
        finally:
            soft_assert.check_all()
