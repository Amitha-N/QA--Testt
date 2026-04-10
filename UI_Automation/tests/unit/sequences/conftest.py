"""
Shared fixtures for the Sequences test package.

Provides:
  - logged_driver   : module-scoped — login once per test module per tenant
  - sequences_page  : function-scoped — navigate to sequences list
  - draft_sequence  : function-scoped — create a draft, teardown deletes it
  - sequence_with_step : function-scoped — create draft + one email step
  - sequence_detail : function-scoped — open a named sequence detail page

Multi-tenant support
────────────────────
`logged_driver` declares `tenant_config` so pytest_generate_tests() in the
root conftest picks it up and parametrises every sequence test against every
tenant supplied via --tenants.

Run commands (mirror existing patterns exactly):
    # Smoke on prod
    RUN_HEADLESS_BROWSER=true pytest tests/unit/sequences/ --tenants=prod -v -m smoke

    # Full sequences suite on prod
    RUN_HEADLESS_BROWSER=true pytest tests/unit/sequences/ --tenants=prod -v

    # All tenants
    RUN_HEADLESS_BROWSER=true pytest tests/unit/sequences/ --tenants=all -v

    # Single file
    RUN_HEADLESS_BROWSER=true pytest tests/unit/sequences/test_sequence_creation.py --tenants=prod -v

    # Regression suite across all tenants
    RUN_HEADLESS_BROWSER=true pytest tests/unit/sequences/ --tenants=all -v -m regression

    # Parallel (4 workers)
    RUN_HEADLESS_BROWSER=true pytest tests/unit/sequences/ --tenants=prod -n 4 --dist=loadfile -v
"""

import logging
import os
import sys

import pytest

# ── path setup ───────────────────────────────────────────────────────────────
_HERE    = os.path.dirname(os.path.abspath(__file__))
_ROOT    = os.path.abspath(os.path.join(_HERE, "..", "..", "..", ".."))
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
from src.utils.sequence_utils import generate_sequence_name
from data.sequence_test_data import SENDER_PRIMARY, DEFAULT_TIMEZONE
from helper_methods import WebDriverHelper

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# MODULE-SCOPED: login once per (test-module × tenant)
# ──────────────────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def logged_driver(driver, test_data, tenant_config):
    """
    Navigate to the tenant's login URL, log in once for all tests in the
    module, and yield the authenticated driver.

    Declaring `tenant_config` here causes pytest_generate_tests() in the root
    conftest to parametrise every test in this module against each tenant
    passed via  --tenants=prod | --tenants=eu03,eu04 | --tenants=all.

    Credentials priority:
      1. tenant_config.api_key (if set) — unused for UI login, informational only
      2. test_data[0]["email"] / test_data[0]["password"] — from .env / test_data.py
    """
    creds = test_data[0]

    # Navigate to this tenant's login page before handing off to WebDriverHelper.
    # Normalise: if base_url doesn't already end with /login, append it so we
    # land on the login form rather than a marketing/redirect page (e.g. prod
    # uses "https://recruiterflow.com/" while staging tenants use ".../login").
    login_url = getattr(tenant_config, "base_url", None)
    if login_url:
        stripped = login_url.rstrip("/")
        if not stripped.endswith("/login"):
            login_url = stripped + "/login"
        logger.info(f"🌐 [conftest] Navigating to tenant login: {login_url} ({tenant_config.id})")
        driver.get(login_url)
    else:
        logger.warning("⚠️ [conftest] tenant_config has no base_url — skipping pre-navigation")

    WebDriverHelper.login(driver, creds["email"], creds["password"])

    # WebDriverHelper.login() lands on /candidates after login.
    # Navigate straight to the Sequences list so every fixture and test
    # starts from the right place without an extra round-trip.
    base_url = getattr(tenant_config, "base_url", "https://recruiterflow.com")
    origin = base_url.rstrip("/")
    if origin.endswith("/login"):
        origin = origin[: -len("/login")]
    sequences_url = origin + "/sequences/all"
    driver.get(sequences_url)
    logger.info(f"🗂️ [conftest] Navigated post-login to: {sequences_url}")

    logger.info(
        f"✅ [conftest] Logged in for sequences module "
        f"(tenant={getattr(tenant_config, 'id', 'unknown')})"
    )

    yield driver

    # ── Teardown: logout before the browser closes ─────────────────────────
    # Performing an explicit logout prevents the "Multiple Logins Detected"
    # modal on the *next* test run that reuses the same account credentials.
    try:
        WebDriverHelper.logout(driver)
        logger.info(
            f"✅ [conftest] Logged out successfully "
            f"(tenant={getattr(tenant_config, 'id', 'unknown')})"
        )
    except Exception as exc:
        logger.warning(
            f"⚠️ [conftest] Logout failed (non-fatal): {exc} "
            f"(tenant={getattr(tenant_config, 'id', 'unknown')})"
        )

    logger.info(
        f"✅ [conftest] Module teardown complete "
        f"(tenant={getattr(tenant_config, 'id', 'unknown')})"
    )


# ──────────────────────────────────────────────────────────────────────────────
# FUNCTION-SCOPED: sequences list page (navigate before each test)
# ──────────────────────────────────────────────────────────────────────────────

@pytest.fixture(scope="function")
def sequences_page(logged_driver):
    """
    Navigate to the Sequences list page and return a SequencesListPage instance.
    Called before each test that needs the list view.
    """
    page = SequencesListPage(logged_driver)
    page.navigate_to_sequences()
    return page


# ──────────────────────────────────────────────────────────────────────────────
# FUNCTION-SCOPED: draft sequence (create → yield name → delete)
# ──────────────────────────────────────────────────────────────────────────────

@pytest.fixture(scope="function")
def draft_sequence(logged_driver):
    """
    Create a draft sequence via the UI, yield its name, then delete it.

    Ensures test isolation — each test gets a fresh sequence.

    Yields:
        str: The generated sequence name.
    """
    name      = generate_sequence_name("Draft Seq")
    list_page = SequencesListPage(logged_driver)
    modal     = SequenceCreationModal(logged_driver)

    list_page.navigate_to_sequences()
    list_page.click_create_sequence_button()
    modal.create_sequence_manually(
        name=name,
        sender=SENDER_PRIMARY,
        timezone=DEFAULT_TIMEZONE,
    )
    logger.info(f"✅ [fixture] Draft sequence created: '{name}'")

    yield name

    # Teardown
    try:
        list_page.navigate_to_sequences()
        list_page.open_row_actions_menu(name)
        list_page.click_row_action("delete")
        logger.info(f"✅ [fixture] Draft sequence deleted: '{name}'")
    except Exception as e:
        logger.warning(f"⚠️ [fixture] Could not delete sequence '{name}': {e}")


# ──────────────────────────────────────────────────────────────────────────────
# FUNCTION-SCOPED: sequence with one email step (step editor tests)
# ──────────────────────────────────────────────────────────────────────────────

@pytest.fixture(scope="function")
def sequence_with_step(logged_driver):
    """
    Create a draft sequence, add one automated email step, yield name.
    Deletes on teardown.
    """
    name      = generate_sequence_name("Step Test Seq")
    list_page = SequencesListPage(logged_driver)
    modal     = SequenceCreationModal(logged_driver)
    detail    = SequenceDetailPage(logged_driver)
    steps     = StepCustomizationPage(logged_driver)

    # 1. Create bare sequence — lands directly on the step builder page
    #    URL becomes /sequence/edit/{id}#sequence/sequences/all
    list_page.navigate_to_sequences()
    list_page.click_create_sequence_button()
    modal.create_sequence_manually(name=name, sender=SENDER_PRIMARY)

    # 2. Already on step builder — confirm page load, then activate Sequence tab
    detail.wait_for_page_load()
    detail.click_tab("Sequence")
    steps.add_email_step(
        subject="Test Subject {{first_name}}",
        body="Hi {{first_name}}, this is a test email.",
    )
    logger.info(f"✅ [fixture] Sequence with step created: '{name}'")

    yield name

    # Teardown
    try:
        list_page.navigate_to_sequences()
        list_page.open_row_actions_menu(name)
        list_page.click_row_action("delete")
        logger.info(f"✅ [fixture] Sequence with step deleted: '{name}'")
    except Exception as e:
        logger.warning(f"⚠️ [fixture] Teardown failed for '{name}': {e}")


# ──────────────────────────────────────────────────────────────────────────────
# FUNCTION-SCOPED: open a named sequence's detail page
# ──────────────────────────────────────────────────────────────────────────────

@pytest.fixture(scope="function")
def sequence_detail(logged_driver, draft_sequence):
    """
    Open the detail page for the draft_sequence fixture and return
    a (SequenceDetailPage, sequence_name) tuple.

    Depends on draft_sequence for creation + teardown.
    """
    name      = draft_sequence
    list_page = SequencesListPage(logged_driver)
    detail    = SequenceDetailPage(logged_driver)

    list_page.navigate_to_sequences()
    list_page.click_sequence_by_name(name)
    detail.wait_for_page_load()

    return detail, name
