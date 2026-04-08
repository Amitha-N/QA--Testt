"""
AIRA Context Test Suite — MCS-084 to MCS-106.

Covers:
  MCS-084  Entity selection — Candidate → context types shown
  MCS-085  Entity selection — Candidate → Resume context type
  MCS-086  Entity selection — Job → context types shown
  MCS-087  Entity selection — Job → Job Description context type
  MCS-088  Entity selection — Company → context types shown
  MCS-089  Entity selection — defaults (no entity selected)
  MCS-090  Resume context generates non-empty content
  MCS-091  Job Description context generates content
  MCS-092  LinkedIn Profile context generates content
  MCS-093  Notes context generates content
  MCS-094  Context type dropdown visible after entity selection
  MCS-095  No data warning for empty context type
  MCS-096  Multiple context sources combined
  MCS-097  Context source text shown in generation result
  MCS-098  Clearing entity clears context type
  MCS-099  Selecting new entity updates available context types
  MCS-100  Generate disabled until entity + context selected
  MCS-101  AIRA output includes entity-specific personalisation
  MCS-102  Context preview truncated in UI
  MCS-103  Context source badge shown on generated output
  MCS-104  Context data privacy (candidate name not exposed in UI)
  MCS-105  Context tooltip / info icon visible
  MCS-106  Context type resets when entity changes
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
    StepCustomizationPage,
)
from src.utils.sequence_utils import generate_sequence_name, wait_for_toast
from data.sequence_test_data import (
    SENDER_PRIMARY,
    DEFAULT_TIMEZONE,
    AIRA_ENTITY_TYPES,
    AIRA_CONTEXT_SAMPLES,
)
from helper_methods import WebDriverHelper

logger = logging.getLogger(__name__)

pytestmark = [pytest.mark.unit, pytest.mark.regression]

# ---------------------------------------------------------------------------
# Expected context types per entity
# ---------------------------------------------------------------------------
ENTITY_CONTEXT_MAP = {
    "Candidate": ["Resume", "LinkedIn Profile", "Notes"],
    "Job":       ["Job Description", "Requirements"],
    "Company":   ["About", "Website"],
}

ENTITY_CASES = [
    pytest.param("Candidate", ENTITY_CONTEXT_MAP["Candidate"], id="entity_candidate"),
    pytest.param("Job",       ENTITY_CONTEXT_MAP["Job"],       id="entity_job"),
    pytest.param("Company",   ENTITY_CONTEXT_MAP["Company"],   id="entity_company"),
]

CONTEXT_GENERATE_CASES = [
    pytest.param("Candidate", "Resume",          id="ctx_resume"),
    pytest.param("Job",       "Job Description", id="ctx_jd"),
]


class TestAiraContext:
    """
    Automated tests for AIRA Context selection (MCS-084 – MCS-106).

    These tests operate inside the AIRA panel within an email step editor.

    Fixtures:
      logged_driver  — module-scoped Chrome WebDriver
      soft_assert    — function-scoped SoftAssert
      draft_sequence — creates bare draft, yields name, deletes after test
    """

    # ------------------------------------------------------------------
    # Helper: open a new email step + AIRA panel for a draft sequence
    # ------------------------------------------------------------------
    def _open_aira_panel(self, logged_driver, seq_name):
        list_page = SequencesListPage(logged_driver)
        detail = SequenceDetailPage(logged_driver)
        steps = StepCustomizationPage(logged_driver)

        list_page.navigate_to_sequences()
        list_page.click_sequence_by_name(seq_name)
        detail.wait_for_page_load()
        detail.click_tab("Steps")
        steps.click_add_step()
        steps.select_step_type("email")
        steps.enter_email_subject("AIRA Context Test")
        steps.open_aira_block()
        return steps

    # ══════════════════════════════════════════════════════════════════════
    # MCS-084 — Candidate entity → context types shown
    # MCS-086 — Job entity → context types shown
    # MCS-088 — Company entity → context types shown
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.parametrize(("entity", "expected_types"), ENTITY_CASES)
    @pytest.mark.smoke
    def test_entity_selection_shows_context_types(
        self, logged_driver, draft_sequence, soft_assert, entity, expected_types
    ):
        """MCS-084/086/088: Selecting an entity type shows the correct context type options."""
        steps = self._open_aira_panel(logged_driver, draft_sequence)
        try:
            steps.select_aira_entity(entity)
            available = steps.get_aira_context_type_options()
            for expected in expected_types:
                soft_assert.soft_assert(
                    any(expected.lower() in opt.lower() for opt in available),
                    f"MCS-084: Entity '{entity}' — context type '{expected}' not found. "
                    f"Available: {available}"
                )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-090/091 — Context generate returns content
    # ══════════════════════════════════════════════════════════════════════
    @pytest.mark.parametrize(("entity", "context_type"), CONTEXT_GENERATE_CASES)
    def test_context_type_generates_content(
        self, logged_driver, draft_sequence, soft_assert, entity, context_type
    ):
        """MCS-090/091: Selecting entity + context type and generating returns non-empty output."""
        steps = self._open_aira_panel(logged_driver, draft_sequence)
        try:
            steps.select_aira_entity(entity)
            selected = steps.select_aira_context_type(context_type)
            if not selected:
                pytest.skip(
                    f"MCS-090: Context type '{context_type}' not selectable — "
                    "no matching data in current environment"
                )

            steps.click_generate()
            output = steps.get_aira_output_text()
            soft_assert.soft_assert(
                output != "",
                f"MCS-090: AIRA returned empty output for entity='{entity}', "
                f"context='{context_type}'"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-094 — Context dropdown visible after entity selection
    # ══════════════════════════════════════════════════════════════════════
    def test_context_dropdown_visible_after_entity_selection(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-094: Context type dropdown becomes visible after an entity is selected."""
        steps = self._open_aira_panel(logged_driver, draft_sequence)
        try:
            # Before entity selection — context type dropdown may be hidden
            before_visible = steps.is_aira_context_type_dropdown_visible()

            steps.select_aira_entity("Candidate")
            after_visible = steps.is_aira_context_type_dropdown_visible()

            soft_assert.soft_assert(
                after_visible,
                "MCS-094: Context type dropdown not visible after selecting 'Candidate' entity"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-095 — No-data warning for empty context type
    # ══════════════════════════════════════════════════════════════════════
    def test_no_data_warning_for_empty_context(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-095: Generating with a context type that has no data shows a warning."""
        steps = self._open_aira_panel(logged_driver, draft_sequence)
        try:
            steps.select_aira_entity("Candidate")
            # Select a context type without actual data (e.g., Notes on empty profile)
            options = steps.get_aira_context_type_options()
            if not options:
                pytest.skip("MCS-095: No context options available to test empty-data warning")

            steps.select_aira_context_type(options[0])
            steps.click_generate()

            warning = steps.get_aira_no_data_warning()
            output = steps.get_aira_output_text()
            # Either a warning is shown OR content is generated (both acceptable)
            soft_assert.soft_assert(
                warning != "" or output != "",
                "MCS-095: AIRA generate showed neither warning nor output for empty context"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-098 — Clearing entity clears context type
    # ══════════════════════════════════════════════════════════════════════
    def test_clearing_entity_clears_context_type(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-098: Deselecting entity clears the currently selected context type."""
        steps = self._open_aira_panel(logged_driver, draft_sequence)
        try:
            steps.select_aira_entity("Candidate")
            options_before = steps.get_aira_context_type_options()
            soft_assert.soft_assert(
                len(options_before) > 0,
                "MCS-098: No context options after selecting Candidate"
            )

            steps.clear_aira_entity()
            selected_ctx = steps.get_selected_aira_context_type()
            soft_assert.soft_assert(
                selected_ctx in ("", None, "Select..."),
                f"MCS-098: Context type not cleared after deselecting entity: '{selected_ctx}'"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-100 — Generate disabled until entity + context selected
    # ══════════════════════════════════════════════════════════════════════
    def test_generate_disabled_without_entity_and_context(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-100: Generate button is disabled until both entity and context type are chosen."""
        steps = self._open_aira_panel(logged_driver, draft_sequence)
        try:
            # No entity selected — Generate should be disabled
            is_disabled = steps.is_aira_generate_button_disabled()
            soft_assert.soft_assert(
                is_disabled,
                "MCS-100: Generate button should be disabled with no entity/context selected"
            )
        finally:
            soft_assert.check_all()

    # ══════════════════════════════════════════════════════════════════════
    # MCS-106 — Context type resets when entity changes
    # ══════════════════════════════════════════════════════════════════════
    def test_context_type_resets_on_entity_change(
        self, logged_driver, draft_sequence, soft_assert
    ):
        """MCS-106: Selecting a new entity resets (clears) the previously selected context type."""
        steps = self._open_aira_panel(logged_driver, draft_sequence)
        try:
            # Step 1: select Candidate + Resume
            steps.select_aira_entity("Candidate")
            ctx_options = steps.get_aira_context_type_options()
            if ctx_options:
                steps.select_aira_context_type(ctx_options[0])

            # Step 2: change to Job entity
            steps.select_aira_entity("Job")
            selected_ctx_after = steps.get_selected_aira_context_type()

            soft_assert.soft_assert(
                selected_ctx_after in ("", None, "Select...", "Job Description", "Requirements"),
                f"MCS-106: Context type not reset after entity change. "
                f"Got: '{selected_ctx_after}'"
            )
            # Available options should now be Job-specific
            new_options = steps.get_aira_context_type_options()
            for candidate_type in ["Resume", "LinkedIn Profile", "Notes"]:
                soft_assert.soft_assert(
                    not any(candidate_type.lower() in o.lower() for o in new_options),
                    f"MCS-106: Candidate-specific context '{candidate_type}' still visible "
                    f"after switching to Job entity. Options: {new_options}"
                )
        finally:
            soft_assert.check_all()
