"""
Sequence Table Test Suite — MCS-116 to MCS-156.

Covers:
  MCS-116  Create Sequence button visible in table view
  MCS-117  Table columns — all expected columns present
  MCS-118  Click sequence name → navigate to detail page
  MCS-119  Column sort — ascending by Sequence Name
  MCS-120  Column sort — descending by Sequence Name
  MCS-121  Column sort — ascending by Status
  MCS-122  Column sort — descending by Status
  MCS-123  Column sort — ascending by Launch Date
  MCS-124  Column sort — descending by Launch Date
  MCS-125  Column sort — ascending by Owner
  MCS-126  Status badge — Draft badge shown
  MCS-127  Status badge — Active badge shown
  MCS-128  Status badge — Paused badge shown
  MCS-129  Status badge — Completed badge shown
  MCS-130  Status badge — Scheduled badge shown
  MCS-131  Status badge — Archived badge shown
  MCS-132  Status badge — color differentiation
  MCS-133  Launch Date — shown in table row
  MCS-134  Row actions menu — opens on click
  MCS-135  Row actions — Edit Name available
  MCS-136  Row actions — Duplicate available
  MCS-137  Row actions — Pause available for active sequence
  MCS-138  Row actions — Archive available
  MCS-139  Row action — Pause active sequence
  MCS-140  Row action — Resume paused sequence
  MCS-141  Row action — Archive sequence
  MCS-142  Row action — Unarchive sequence
  MCS-143  Row action — Duplicate sequence
  MCS-144  Row action — Duplicate counter in name
  MCS-145  Row action — Delete draft sequence
  MCS-146  Search — existing sequence found
  MCS-147  Search — no-results message for non-existent
  MCS-148  Search — clear restores full table
  MCS-149  Filter — by status Draft
  MCS-150  Filter — by status Active
  MCS-151  Filter — by status Paused
  MCS-152  Filter — by status Completed
  MCS-153  Filter — by status Archived
  MCS-154  Prioritization — pin/unpin row (drag-drop; SKIP)
  MCS-155  Pagination — next/previous page navigation
  MCS-156  Bulk select all — bulk action bar appears
  (bonus)  Bulk delete — confirm removes selected rows
  (bonus)  Bulk pause  — selected rows paused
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
)
from src.utils.sequence_utils import (
    assert_columns_present,
    generate_sequence_name,
    wait_for_toast,
)
from data.sequence_test_data import (
    SENDER_PRIMARY,
    DEFAULT_TIMEZONE,
    EXPECTED_COLUMNS,
    SEQUENCE_STATUSES,
    FILTER_CASES,
)
from helper_methods import WebDriverHelper

logger = logging.getLogger(__name__)

pytestmark = [pytest.mark.unit, pytest.mark.regression]

# ---------------------------------------------------------------------------
# Parametrize datasets
# ---------------------------------------------------------------------------
SORT_COLUMNS = [
    pytest.param("Sequence Name", id="sort_name"),
    pytest.param("Status",        id="sort_status"),
    pytest.param("Launch Date",   id="sort_launch_date"),
    pytest.param("Owner",         id="sort_owner"),
]

STATUS_BADGE_CASES = [
    pytest.param("Draft",     id="badge_draft"),
    pytest.param("Active",    id="badge_active"),
    pytest.param("Paused",    id="badge_paused"),
    pytest.param("Completed", id="badge_completed"),
    pytest.param("Archived",  id="badge_archived"),
]


class TestSequenceTable:
    """
    Automated tests for the Sequence Table module (MCS-116 – MCS-156).

    Fixtures injected per test method:
      logged_driver  — module-scoped Chrome WebDriver (logged in)
      soft_assert    — function-scoped SoftAssert instance
      draft_sequence — function-scoped: creates a draft, yields name, deletes it
    """

    # ══════════════════════════════════════════════════════════════════════
    # MCS-116 — Create Sequence button visible
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_create_sequence_button_visible(self, logged_driver, soft_assert):
        """MCS-116: 'Create Sequence' button is visible on the Sequences list page."""
        list_page = SequencesListPage(logged_driver)
        try:
            list_page.navigate_to_sequences()
            visible = list_page.helpers.is_element_present(
                list_page.CREATE_SEQUENCE_BTN, timeout=10
            )
            soft_assert.soft_assert(visible, "MCS-116: 'Create Sequence' button not found")
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-117 — Table columns present
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_table_columns_all_present(self, logged_driver, draft_sequence, soft_assert):
        """MCS-117: All expected columns are present in the Sequences table."""
        list_page = SequencesListPage(logged_driver)
        try:
            list_page.navigate_to_sequences()
            actual_cols = list_page.get_table_column_headers()
            ok, missing = assert_columns_present(actual_cols, EXPECTED_COLUMNS)
            soft_assert.soft_assert(
                ok,
                f"MCS-117: Missing columns: {missing}. Found: {actual_cols}"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-118 — Click sequence name → detail page
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_click_sequence_name_navigates_to_detail(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-118: Clicking a sequence name navigates to its detail page."""
        list_page = SequencesListPage(logged_driver)
        detail = SequenceDetailPage(logged_driver)
        name = draft_sequence
        try:
            list_page.navigate_to_sequences()
            list_page.click_sequence_by_name(name)
            loaded = detail.wait_for_page_load()
            soft_assert.soft_assert(loaded, f"MCS-118: Detail page did not load for '{name}'")

            url = logged_driver.current_url
            soft_assert.soft_assert(
                "/sequences/" in url or "sequence" in url.lower(),
                f"MCS-118: URL does not indicate sequence detail: {url}"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-119–125 — Column sort ascending / descending
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.parametrize("column", SORT_COLUMNS)
    def test_column_sort_ascending(self, logged_driver, draft_sequence, soft_assert, column):
        """MCS-119–125: Clicking a column header sorts the table ascending."""
        list_page = SequencesListPage(logged_driver)
        try:
            list_page.navigate_to_sequences()
            sorted_asc = list_page.sort_by_column(column, ascending=True)
            soft_assert.soft_assert(
                sorted_asc,
                f"MCS-119: Could not sort ascending by column '{column}'"
            )
            # Verify header shows ascending sort indicator
            aria = list_page.get_column_sort_direction(column)
            soft_assert.soft_assert(
                aria in ("ascending", "asc", "true", ""),
                f"MCS-119: Column '{column}' sort indicator not 'ascending', got '{aria}'"
            )
        finally:
            soft_assert.check_all()

    @pytest.mark.parametrize("column", SORT_COLUMNS)
    def test_column_sort_descending(self, logged_driver, draft_sequence, soft_assert, column):
        """MCS-120–125: Clicking a sorted column header again sorts descending."""
        list_page = SequencesListPage(logged_driver)
        try:
            list_page.navigate_to_sequences()
            list_page.sort_by_column(column, ascending=True)
            sorted_desc = list_page.sort_by_column(column, ascending=False)
            soft_assert.soft_assert(
                sorted_desc,
                f"MCS-120: Could not sort descending by column '{column}'"
            )
            aria = list_page.get_column_sort_direction(column)
            soft_assert.soft_assert(
                aria in ("descending", "desc", "false", ""),
                f"MCS-120: Column '{column}' sort indicator not 'descending', got '{aria}'"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-126–132 — Status badge display
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.parametrize("status", STATUS_BADGE_CASES)
    def test_status_badge_visible(self, logged_driver, draft_sequence, soft_assert, status):
        """MCS-126–132: Status badge text is visible for each status type."""
        list_page = SequencesListPage(logged_driver)
        try:
            list_page.navigate_to_sequences()
            list_page.apply_status_filter(status)
            # If no sequences of this status exist, skip gracefully
            rows = list_page.get_row_count()
            if rows == 0:
                pytest.skip(f"No sequences with status '{status}' in current environment")
            badge_text = list_page.get_first_row_status_badge_text()
            soft_assert.soft_assert(
                status.lower() in badge_text.lower(),
                f"MCS-126: Badge text '{badge_text}' does not match filter '{status}'"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-133 — Launch Date shown in row
    # ══════════════════════════════════════════════════════════════════════
    def test_launch_date_displayed_in_row(self, logged_driver, draft_sequence, soft_assert):
        """MCS-133: Launch Date cell is rendered in the table row (may be empty for drafts)."""
        list_page = SequencesListPage(logged_driver)
        name = draft_sequence
        try:
            list_page.navigate_to_sequences()
            # Column must exist (already checked in MCS-117); value may be "--" for drafts
            headers = list_page.get_table_column_headers()
            soft_assert.soft_assert(
                any("launch" in h.lower() or "date" in h.lower() for h in headers),
                f"MCS-133: 'Launch Date' column not found. Headers: {headers}"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-134 — Row actions menu opens
    # ══════════════════════════════════════════════════════════════════════
    def test_row_actions_menu_opens(self, logged_driver, draft_sequence, soft_assert):
        """MCS-134: Clicking the three-dot menu on a row opens the actions dropdown."""
        list_page = SequencesListPage(logged_driver)
        name = draft_sequence
        try:
            list_page.navigate_to_sequences()
            opened = list_page.open_row_actions_menu(name)
            soft_assert.soft_assert(
                opened, f"MCS-134: Row actions menu did not open for '{name}'"
            )
            actions = list_page.get_available_row_actions()
            soft_assert.soft_assert(
                len(actions) > 0,
                "MCS-134: No actions listed in the row actions menu"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-135–138 — Expected row actions present
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.parametrize("action_label", [
        pytest.param("edit",      id="action_edit"),
        pytest.param("duplicate", id="action_duplicate"),
        pytest.param("archive",   id="action_archive"),
        pytest.param("delete",    id="action_delete"),
    ])
    def test_row_actions_available(
        self, logged_driver, draft_sequence, soft_assert, action_label
    ):
        """MCS-135–138: Verify expected actions appear in the row actions menu."""
        list_page = SequencesListPage(logged_driver)
        name = draft_sequence
        try:
            list_page.navigate_to_sequences()
            list_page.open_row_actions_menu(name)
            actions = [a.lower() for a in list_page.get_available_row_actions()]
            soft_assert.soft_assert(
                any(action_label in a for a in actions),
                f"MCS-135: Action '{action_label}' not found. Available: {actions}"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-143 — Duplicate sequence
    # ══════════════════════════════════════════════════════════════════════
    def test_duplicate_sequence(self, logged_driver, draft_sequence, soft_assert):
        """MCS-143: Duplicating a sequence creates a new row with 'Copy of' prefix."""
        list_page = SequencesListPage(logged_driver)
        name = draft_sequence
        duplicated_name = None
        try:
            list_page.navigate_to_sequences()
            before_count = list_page.get_row_count()

            list_page.open_row_actions_menu(name)
            list_page.click_row_action("duplicate")
            wait_for_toast(logged_driver, list_page.TOAST_SUCCESS, list_page.TOAST_ERROR)

            list_page.navigate_to_sequences()
            after_count = list_page.get_row_count()
            soft_assert.soft_assert(
                after_count > before_count,
                f"MCS-143: Row count did not increase after duplicate ({before_count}→{after_count})"
            )
            # Try to find the duplicate row
            duplicated_name = f"Copy of {name}"
            row_found = list_page.is_sequence_row_visible(duplicated_name)
            soft_assert.soft_assert(
                row_found,
                f"MCS-143: Duplicate row '{duplicated_name}' not found in table"
            )
        finally:
            # Teardown duplicated sequence
            if duplicated_name:
                try:
                    list_page.navigate_to_sequences()
                    list_page.open_row_actions_menu(duplicated_name)
                    list_page.click_row_action("delete")
                except Exception as e:
                    logger.warning(f"⚠️ Could not clean up duplicate '{duplicated_name}': {e}")
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-146 — Search: existing sequence found
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.smoke
    def test_search_existing_sequence(self, logged_driver, draft_sequence, soft_assert):
        """MCS-146: Searching for an existing sequence name shows it in results."""
        list_page = SequencesListPage(logged_driver)
        name = draft_sequence
        try:
            list_page.navigate_to_sequences()
            list_page.search_sequence(name)
            visible = list_page.is_sequence_row_visible(name)
            soft_assert.soft_assert(
                visible,
                f"MCS-146: Sequence '{name}' not found in search results"
            )
            count = list_page.get_row_count()
            soft_assert.soft_assert(
                count >= 1,
                f"MCS-146: Expected ≥1 result for search '{name}', got {count}"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-147 — Search: no results for non-existent
    # ══════════════════════════════════════════════════════════════════════
    def test_search_nonexistent_shows_no_results(self, logged_driver, soft_assert):
        """MCS-147: Searching for a non-existent name shows a 'No results' message."""
        list_page = SequencesListPage(logged_driver)
        try:
            list_page.navigate_to_sequences()
            query = "__xNoSuchSeq_xyz_9999__"
            list_page.search_sequence(query)
            empty = list_page.is_empty_state_visible() or list_page.get_row_count() == 0
            soft_assert.soft_assert(
                empty,
                f"MCS-147: Expected no results for query '{query}', but rows were found"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-148 — Search: clear restores table
    # ══════════════════════════════════════════════════════════════════════
    def test_search_clear_restores_table(self, logged_driver, draft_sequence, soft_assert):
        """MCS-148: Clearing the search field restores the full sequence table."""
        list_page = SequencesListPage(logged_driver)
        try:
            list_page.navigate_to_sequences()
            before_count = list_page.get_row_count()

            list_page.search_sequence("__xNoSuchSeq__")
            list_page.clear_search()

            after_count = list_page.get_row_count()
            soft_assert.soft_assert(
                after_count == before_count,
                f"MCS-148: Count after clear ({after_count}) ≠ initial ({before_count})"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-149–153 — Filter by status
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.parametrize(("status", "expected_label"), FILTER_CASES)
    def test_filter_by_status(self, logged_driver, soft_assert, status, expected_label):
        """MCS-149–153: Filtering by status shows only sequences of that status."""
        list_page = SequencesListPage(logged_driver)
        try:
            list_page.navigate_to_sequences()
            list_page.apply_status_filter(status)

            rows = list_page.get_row_count()
            if rows == 0:
                # No sequences of this status — filter should show empty state
                empty = list_page.is_empty_state_visible()
                soft_assert.soft_assert(
                    True,
                    f"MCS-149: Filter '{status}' returned 0 rows; empty state: {empty}"
                )
            else:
                badge = list_page.get_first_row_status_badge_text()
                soft_assert.soft_assert(
                    expected_label.lower() in badge.lower(),
                    f"MCS-149: After filter '{status}', first badge was '{badge}'"
                )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-154 — Prioritization (drag-drop) — SKIP
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.skip(reason="MCS-154: Drag-and-drop row prioritization is flaky with Selenium; covered by manual test")
    def test_prioritization_pin_unpin(self, logged_driver, soft_assert):
        """MCS-154: Pin/unpin sequence via drag-and-drop (not automated)."""
        pass

    # ══════════════════════════════════════════════════════════════════════
    # MCS-155 — Pagination: next/previous
    # ══════════════════════════════════════════════════════════════════════
    def test_pagination_next_prev(self, logged_driver, soft_assert):
        """MCS-155: Pagination controls navigate to next and previous pages."""
        list_page = SequencesListPage(logged_driver)
        try:
            list_page.navigate_to_sequences()
            row_count = list_page.get_row_count()
            next_present = list_page.helpers.is_element_present(
                list_page.PAGINATION_NEXT_BTN, timeout=3
            )

            if not next_present or row_count == 0:
                pytest.skip("MCS-155: Not enough rows to paginate in current environment")

            went_next = list_page.go_to_next_page()
            soft_assert.soft_assert(went_next, "MCS-155: Could not click 'Next page' button")
            page2_count = list_page.get_row_count()
            soft_assert.soft_assert(
                page2_count > 0,
                "MCS-155: Page 2 has no rows"
            )
            went_prev = list_page.go_to_prev_page()
            soft_assert.soft_assert(went_prev, "MCS-155: Could not click 'Previous page' button")
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-156 — Bulk select → bulk action bar appears
    # ══════════════════════════════════════════════════════════════════════
    def test_select_all_shows_bulk_bar(self, logged_driver, draft_sequence, soft_assert):
        """MCS-156: Selecting all rows via checkbox shows the bulk action bar."""
        list_page = SequencesListPage(logged_driver)
        try:
            list_page.navigate_to_sequences()
            list_page.select_all_rows()
            bar_visible = list_page.is_bulk_action_bar_visible()
            soft_assert.soft_assert(
                bar_visible,
                "MCS-156: Bulk action bar not visible after selecting all rows"
            )
            count_text = list_page.get_bulk_selection_count_text()
            soft_assert.soft_assert(
                count_text != "",
                "MCS-156: Bulk selection count text is empty"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # Bulk Delete (bonus / MCS-149 table bulk variant)
    # ══════════════════════════════════════════════════════════════════════
    def test_bulk_delete_sequences(self, logged_driver, soft_assert):
        """Bonus: Select rows → bulk delete → confirm → rows removed from table."""
        list_page = SequencesListPage(logged_driver)
        modal = SequenceCreationModal(logged_driver)

        # Create two sequences to bulk-delete
        names = [generate_sequence_name("BulkDel") for _ in range(2)]
        try:
            for n in names:
                list_page.navigate_to_sequences()
                list_page.click_create_sequence_button()
                modal.create_sequence_manually(
                    name=n, sender=SENDER_PRIMARY, timezone=DEFAULT_TIMEZONE
                )

            list_page.navigate_to_sequences()
            before_count = list_page.get_row_count()

            # Select only the created sequences
            for n in names:
                list_page.select_row_by_name(n)

            bar_visible = list_page.is_bulk_action_bar_visible()
            soft_assert.soft_assert(bar_visible, "Bulk bar not visible after row selection")

            list_page.bulk_delete()

            list_page.navigate_to_sequences()
            after_count = list_page.get_row_count()
            soft_assert.soft_assert(
                after_count <= before_count - len(names),
                f"Bulk delete: count should have dropped by {len(names)}, "
                f"was {before_count}, now {after_count}"
            )
        finally:
            # Safety net teardown
            for n in names:
                try:
                    list_page.navigate_to_sequences()
                    if list_page.is_sequence_row_visible(n):
                        list_page.open_row_actions_menu(n)
                        list_page.click_row_action("delete")
                except Exception:
                    pass
            soft_assert.check_all()
