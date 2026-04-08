"""
Sequence Module Utilities.

Generic, reusable helpers that sit above the page objects and below tests.
They provide:
  - High-level composite flows (login → navigate → create)
  - Data generation helpers
  - Assertion helpers (rate math, column checks)
  - Wait strategies specific to sequence UI patterns
  - Soft-assertion wrapper for multi-step UI validation
  - Table inspection utilities
  - API-level quick setup (stub for future API helper calls)

These utilities are framework-agnostic: they receive either a `driver`
or a page-object instance and delegate to it, keeping test code clean.
"""

import logging
import re
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, StaleElementReferenceException

logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════════════════════
# ASSERTION HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def assert_columns_present(actual: List[str], expected: List[str]) -> Tuple[bool, List[str]]:
    """
    Assert that all expected column names exist in the actual list.

    Args:
        actual:   Column headers retrieved from the UI.
        expected: List of column names that must be present.

    Returns:
        Tuple (all_present: bool, missing_columns: List[str])

    Example::

        ok, missing = assert_columns_present(
            page.get_table_column_headers(),
            SequencesListPage.EXPECTED_COLUMNS
        )
        assert ok, f"Missing columns: {missing}"
    """
    missing = [col for col in expected if col not in actual]
    return (len(missing) == 0), missing


def assert_rate_calculation(count: int, total: int, displayed_rate: float, tolerance: float = 0.5) -> bool:
    """
    Verify that a displayed percentage rate matches the expected calculation.

    Args:
        count:          Numerator (e.g. opened count).
        total:          Denominator (e.g. contacted count).
        displayed_rate: The rate value shown in the UI (0–100 float).
        tolerance:      Acceptable difference in percentage points (default 0.5).

    Returns:
        True if the UI rate is within tolerance of count/total * 100.

    Example::

        assert assert_rate_calculation(25, 100, overview.get_metric_rate("Opened"))
    """
    if total == 0:
        return displayed_rate == 0.0
    expected = round((count / total) * 100, 1)
    diff = abs(expected - displayed_rate)
    if diff > tolerance:
        logger.warning(
            f"⚠️ Rate mismatch: expected {expected}% (={count}/{total}*100), "
            f"got {displayed_rate}% — diff={diff:.2f}%"
        )
    return diff <= tolerance


def assert_string_max_length(value: str, max_len: int) -> bool:
    """
    Assert a string does not exceed a maximum character length.

    Args:
        value:   The string to check.
        max_len: Maximum allowed character count.

    Returns:
        True if len(value) <= max_len.
    """
    result = len(value) <= max_len
    if not result:
        logger.warning(f"⚠️ String length {len(value)} exceeds max {max_len}: '{value[:40]}...'")
    return result


def assert_error_message_contains(actual_message: str, expected_fragment: str) -> bool:
    """
    Assert that an error message contains the expected text (case-insensitive).

    Args:
        actual_message:    Full error text from the UI.
        expected_fragment: Substring to look for.

    Returns:
        True if expected_fragment is found in actual_message.
    """
    result = expected_fragment.lower() in actual_message.lower()
    if not result:
        logger.warning(
            f"⚠️ Error message mismatch:\n"
            f"  Expected to contain: '{expected_fragment}'\n"
            f"  Actual: '{actual_message}'"
        )
    return result


# ══════════════════════════════════════════════════════════════════════════════
# WAIT STRATEGIES
# ══════════════════════════════════════════════════════════════════════════════

def wait_for_table_to_update(
    driver: WebDriver,
    row_locator: Tuple,
    previous_count: int,
    timeout: int = 10,
) -> bool:
    """
    Wait until the number of table rows changes from a known previous count.

    Useful after search/filter operations where you need to confirm the table
    refreshed before asserting row content.

    Args:
        driver:         WebDriver instance.
        row_locator:    CSS/XPath tuple for table row elements.
        previous_count: Row count before the triggering action.
        timeout:        Max wait in seconds.

    Returns:
        True if the row count changed within the timeout.
    """
    try:
        WebDriverWait(driver, timeout).until(
            lambda d: len(d.find_elements(*row_locator)) != previous_count
        )
        return True
    except TimeoutException:
        logger.warning(f"⚠️ Table row count did not change from {previous_count} within {timeout}s")
        return False


def wait_for_toast(
    driver: WebDriver,
    success_locator: Tuple,
    error_locator: Optional[Tuple] = None,
    timeout: int = 6,
) -> Tuple[bool, str]:
    """
    Wait for either a success or error toast/banner to appear.

    Args:
        driver:           WebDriver instance.
        success_locator:  Locator for the success toast.
        error_locator:    Locator for the error toast (optional).
        timeout:          Max wait in seconds.

    Returns:
        Tuple (success: bool, message_text: str)
          success=True  → success toast appeared
          success=False → error toast appeared or timeout
    """
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        success_els = driver.find_elements(*success_locator)
        if success_els and success_els[0].is_displayed():
            return True, success_els[0].text.strip()
        if error_locator:
            error_els = driver.find_elements(*error_locator)
            if error_els and error_els[0].is_displayed():
                return False, error_els[0].text.strip()
        time.sleep(0.25)
    logger.warning("⚠️ No toast appeared within timeout")
    return False, ""


def wait_for_url_pattern(driver: WebDriver, pattern: str, timeout: int = 10) -> bool:
    """
    Wait until the current URL matches a regex pattern.

    Args:
        driver:  WebDriver instance.
        pattern: Regex pattern string e.g. r'/sequences/\\d+'.
        timeout: Max wait in seconds.

    Returns:
        True if URL matched within timeout.
    """
    try:
        WebDriverWait(driver, timeout).until(
            lambda d: bool(re.search(pattern, d.current_url))
        )
        return True
    except TimeoutException:
        logger.warning(f"⚠️ URL did not match pattern '{pattern}' within {timeout}s. Current: {driver.current_url}")
        return False


def wait_for_spinner_to_disappear(
    driver: WebDriver,
    spinner_locator: Tuple = (By.CSS_SELECTOR, ".loading-spinner, .spinner, [data-testid*='loading']"),
    timeout: int = 15,
) -> bool:
    """
    Wait for a loading spinner to vanish. Safe to call even if no spinner is present.

    Args:
        driver:           WebDriver instance.
        spinner_locator:  Locator for the spinner element.
        timeout:          Max wait in seconds.

    Returns:
        True when spinner is gone (or was never present).
    """
    try:
        WebDriverWait(driver, timeout).until(
            EC.invisibility_of_element_located(spinner_locator)
        )
        return True
    except TimeoutException:
        logger.warning(f"⚠️ Spinner still visible after {timeout}s")
        return False


def retry_on_stale(
    action: Callable[[], Any],
    retries: int = 3,
    delay: float = 0.5,
) -> Any:
    """
    Retry an action if a StaleElementReferenceException is raised.

    Args:
        action:  Zero-argument callable to execute.
        retries: Number of retry attempts.
        delay:   Seconds to wait between retries.

    Returns:
        Return value of the action on success.

    Raises:
        StaleElementReferenceException: If all retries exhausted.
    """
    for attempt in range(retries):
        try:
            return action()
        except StaleElementReferenceException:
            if attempt < retries - 1:
                logger.debug(f"🔄 StaleElementReference — retrying ({attempt + 1}/{retries})")
                time.sleep(delay)
    raise StaleElementReferenceException(
        f"Action failed after {retries} retries due to stale element"
    )


# ══════════════════════════════════════════════════════════════════════════════
# TABLE INSPECTION UTILITIES
# ══════════════════════════════════════════════════════════════════════════════

def get_table_data(driver: WebDriver, table_locator: Tuple) -> List[Dict[str, str]]:
    """
    Extract all rows from an HTML table as a list of dicts (header → cell value).

    Args:
        driver:         WebDriver instance.
        table_locator:  Locator for the <table> element.

    Returns:
        List of dicts where keys are column headers and values are cell text.

    Example::

        rows = get_table_data(driver, (By.CSS_SELECTOR, ".sequences-table"))
        assert rows[0]["Status"] == "Active"
    """
    try:
        table = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located(table_locator)
        )
        headers = [
            th.text.strip()
            for th in table.find_elements(By.CSS_SELECTOR, "thead th")
            if th.text.strip()
        ]
        rows = []
        for tr in table.find_elements(By.CSS_SELECTOR, "tbody tr"):
            cells = tr.find_elements(By.CSS_SELECTOR, "td")
            row_dict = {
                headers[i]: cells[i].text.strip()
                for i in range(min(len(headers), len(cells)))
            }
            rows.append(row_dict)
        return rows
    except (TimeoutException, Exception) as e:
        logger.warning(f"⚠️ Could not extract table data: {e}")
        return []


def get_column_values(
    driver: WebDriver,
    table_locator: Tuple,
    column_name: str,
) -> List[str]:
    """
    Extract all values from a specific column in a table.

    Args:
        driver:          WebDriver instance.
        table_locator:   Locator for the <table> element.
        column_name:     Header text of the target column.

    Returns:
        List of cell text values for that column.
    """
    rows = get_table_data(driver, table_locator)
    return [row.get(column_name, "") for row in rows]


def is_column_sorted_ascending(values: List[str]) -> bool:
    """
    Check if a list of string values is sorted in ascending order.

    Handles both numeric strings and plain strings.
    """
    if not values:
        return True
    try:
        nums = [float(v.replace(",", "").replace("%", "")) for v in values if v]
        return nums == sorted(nums)
    except ValueError:
        clean = [v.lower().strip() for v in values if v]
        return clean == sorted(clean)


def is_column_sorted_descending(values: List[str]) -> bool:
    """Check if a list of string values is sorted in descending order."""
    return is_column_sorted_ascending(list(reversed(values)))


# ══════════════════════════════════════════════════════════════════════════════
# DATA GENERATION HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def generate_sequence_name(prefix: str = "Test Seq", max_len: int = 120) -> str:
    """
    Generate a unique sequence name for tests.

    Args:
        prefix:  Name prefix string.
        max_len: Maximum character length (default 120 = field max).

    Returns:
        Unique sequence name string.
    """
    timestamp = str(int(time.time()))
    name = f"{prefix} {timestamp}"
    return name[:max_len]


def generate_string_of_length(length: int, char: str = "A") -> str:
    """
    Generate a string of exactly `length` characters.

    Args:
        length: Target string length.
        char:   Character to repeat (default 'A').

    Returns:
        String of exact length.
    """
    return (char * length)[:length]


def generate_boundary_names() -> Dict[str, str]:
    """
    Return a dict of boundary-test sequence name strings.

    Keys:
      'blank'          → empty string  (MCS-004)
      'whitespace_only'→ 5 spaces      (MCS-008)
      'exactly_120'    → 120 chars     (MCS-006)
      'exactly_121'    → 121 chars     (MCS-005)
      'special_chars'  → special chars (MCS-007)

    Returns:
        Dict[str, str] of test name values.
    """
    return {
        "blank": "",
        "whitespace_only": "     ",
        "exactly_120": "A" * 120,
        "exactly_121": "A" * 120 + "Z",   # 121 chars
        "special_chars": "Outreach #1 – Q1 2025 (Tech & SaaS)!",
    }


# ══════════════════════════════════════════════════════════════════════════════
# COMPOSITE FLOW HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def navigate_to_sequence_detail(
    driver: WebDriver,
    sequences_list_page,
    sequence_name: str,
) -> bool:
    """
    Navigate to a sequence's detail page from the sequences list.

    Args:
        driver:               WebDriver instance.
        sequences_list_page:  SequencesListPage instance.
        sequence_name:        Name of the sequence to open.

    Returns:
        True if navigation to detail page succeeded.
    """
    if not sequences_list_page.is_on_sequences_page():
        if not sequences_list_page.navigate_to_sequences():
            return False

    clicked = sequences_list_page.click_sequence_by_name(sequence_name)
    if not clicked:
        logger.error(f"❌ Could not open sequence '{sequence_name}'")
        return False

    return wait_for_url_pattern(driver, r"/sequences/\d+|/sequences/[a-zA-Z0-9_-]+")


def full_sequence_creation_flow(
    sequences_list_page,
    creation_modal,
    name: str,
    sender: str,
    timezone: str = "America/New_York",
) -> bool:
    """
    End-to-end helper: open the list → click Create → complete the wizard.

    Args:
        sequences_list_page: SequencesListPage instance.
        creation_modal:      SequenceCreationModal instance.
        name:                Sequence name.
        sender:              Sender email.
        timezone:            Timezone identifier.

    Returns:
        True if sequence was created and modal closed.
    """
    if not sequences_list_page.navigate_to_sequences():
        return False
    if not sequences_list_page.click_create_sequence_button():
        return False
    return creation_modal.create_sequence_manually(
        name=name,
        sender=sender,
        timezone=timezone,
    )


def get_sequence_id_from_url(driver: WebDriver) -> Optional[str]:
    """
    Extract the sequence ID from the current URL.

    Handles URL patterns like:
      /sequences/12345
      /sequences/abc-def-123

    Args:
        driver: WebDriver instance.

    Returns:
        Sequence ID string, or None if not found.
    """
    url = driver.current_url
    match = re.search(r"/sequences/([a-zA-Z0-9_-]+)", url)
    return match.group(1) if match else None


# ══════════════════════════════════════════════════════════════════════════════
# SOFT ASSERTION COLLECTOR
# ══════════════════════════════════════════════════════════════════════════════

class SequenceSoftAssert:
    """
    Collect multiple assertion failures within a single test without stopping.

    Designed for UI tests where multiple related UI elements need to be
    verified together (e.g. all metric cards, all table columns).

    Usage::

        sa = SequenceSoftAssert()
        sa.check("Contacted card visible", overview.is_metric_card_visible("Contacted"))
        sa.check("Opened card visible",    overview.is_metric_card_visible("Opened"))
        sa.assert_all()   # raises AssertionError summarising all failures
    """

    def __init__(self):
        self._failures: List[str] = []

    def check(self, description: str, condition: bool, msg: str = "") -> None:
        """
        Record a soft assertion.

        Args:
            description: Human-readable label for this check.
            condition:   Boolean result of the assertion.
            msg:         Optional extra detail on failure.
        """
        if not condition:
            detail = f" | {msg}" if msg else ""
            failure = f"FAIL: {description}{detail}"
            self._failures.append(failure)
            logger.warning(f"⚠️ Soft assert {failure}")
        else:
            logger.debug(f"✅ Soft assert PASS: {description}")

    def check_equals(self, description: str, actual: Any, expected: Any) -> None:
        """Record a soft equality assertion."""
        self.check(
            description,
            actual == expected,
            f"expected='{expected}', actual='{actual}'"
        )

    def check_contains(self, description: str, container: Any, item: Any) -> None:
        """Record a soft 'contains' assertion."""
        self.check(
            description,
            item in container,
            f"'{item}' not found in {container}"
        )

    def check_not_empty(self, description: str, value: Any) -> None:
        """Record a soft 'not empty' assertion."""
        self.check(description, bool(value), f"value was empty: {repr(value)}")

    def has_failures(self) -> bool:
        """Return True if any soft assertions failed."""
        return bool(self._failures)

    def get_failures(self) -> List[str]:
        """Return the list of failure messages."""
        return list(self._failures)

    def assert_all(self) -> None:
        """
        Raise AssertionError if any soft assertions failed, with full summary.

        Call this at the end of the test method.
        """
        if self._failures:
            summary = "\n  ".join(self._failures)
            raise AssertionError(
                f"{len(self._failures)} soft assertion(s) failed:\n  {summary}"
            )

    def reset(self) -> None:
        """Clear all recorded failures (useful in parametrize loops)."""
        self._failures = []


# ══════════════════════════════════════════════════════════════════════════════
# VALIDATION HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def validate_status_badge(
    actual_status: str,
    expected_status: str,
    allowed_statuses: Optional[List[str]] = None,
) -> bool:
    """
    Validate a sequence or recipient status badge value.

    Args:
        actual_status:    Text read from the UI badge.
        expected_status:  Expected status string.
        allowed_statuses: Optional list of all valid statuses for extra validation.

    Returns:
        True if actual matches expected (case-insensitive).
    """
    if allowed_statuses and actual_status not in allowed_statuses:
        logger.warning(f"⚠️ Status '{actual_status}' not in allowed list: {allowed_statuses}")
        return False
    result = actual_status.lower() == expected_status.lower()
    if not result:
        logger.warning(f"⚠️ Status mismatch: expected '{expected_status}', got '{actual_status}'")
    return result


def validate_merge_tag_inserted(body_text: str, tag_name: str) -> bool:
    """
    Check that a merge tag placeholder appears in the email body text.

    Handles both resolved (e.g. 'John') and token forms ('{{first_name}}').

    Args:
        body_text: Text content of the email body editor.
        tag_name:  Tag name e.g. 'first_name', 'company'.

    Returns:
        True if either the tag token or any non-empty content exists after insertion.
    """
    # Accept either the literal token or any non-empty body (tag may be resolved)
    return bool(body_text.strip()) and (
        f"{{{{{tag_name}}}}}" in body_text or tag_name.lower() in body_text.lower()
    )


# ══════════════════════════════════════════════════════════════════════════════
# LOGGING HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def log_test_step(step_number: int, description: str) -> None:
    """Log a numbered test step for traceability in CI output."""
    logger.info(f"  Step {step_number}: {description}")


def log_assertion(assertion_label: str, result: bool, details: str = "") -> None:
    """Log an assertion result with optional details."""
    icon = "✅" if result else "❌"
    detail = f" — {details}" if details else ""
    logger.info(f"  {icon} Assert: {assertion_label}{detail}")
