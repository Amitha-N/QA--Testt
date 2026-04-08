import os
import sys
import time
import pytest

# tests/ and UI_Automation repo root for data/, src/, tests.helpers
_tests_root = os.path.dirname(os.path.abspath(__file__))
_ui_automation_root = os.path.dirname(_tests_root)
for _p in (_ui_automation_root, _tests_root):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def pytest_addoption(parser):
    """CLI options when rootdir is tests/ (mirrors UI_Automation/conftest.py)."""
    # Note: use --tenants=prod (two dashes). Single -tenants= is invalid. Short form: -T prod (uppercase).
    parser.addoption(
        "-T",
        "--tenants",
        action="store",
        default="prod",
        metavar="IDS",
        help="Comma-separated tenant IDs: prod, eu03,eu04, or all (short: -T prod)",
    )
    parser.addoption(
        "--api-key",
        action="store",
        default=None,
        help="API key for tests (or set API_KEY env var)",
    )


def pytest_generate_tests(metafunc):
    """Parametrize tenant_config from --tenants."""
    if "tenant_config" not in metafunc.fixturenames:
        return
    from data.tenant_config import TenantManager

    tenants_arg = metafunc.config.getoption("--tenants")
    if tenants_arg == "all":
        tenants = TenantManager.get_enabled_tenants()
    else:
        tenant_ids = [t.strip() for t in tenants_arg.split(",")]
        tenants = []
        for tenant_id in tenant_ids:
            tenant = TenantManager.get_tenant(tenant_id)
            if tenant:
                tenants.append(tenant)
            else:
                print(f"⚠️ Tenant '{tenant_id}' not found, skipping")

    if not tenants:
        print("❌ No valid tenants found; falling back to prod")
        tenants = [TenantManager.get_tenant("prod")]

    metafunc.parametrize("tenant_config", tenants, ids=[t.id for t in tenants], scope="module")

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager


def _resolve_chromedriver() -> str:
    """Return the path to the chromedriver executable.

    webdriver-manager often returns THIRD_PARTY_NOTICES.chromedriver instead of the
    real binary. Walk the cache extract (same folder and its parent) for a file
    named exactly ``chromedriver``.
    """
    resolved = ChromeDriverManager().install()
    driver_dir = os.path.dirname(resolved)
    roots = [driver_dir]
    parent = os.path.dirname(driver_dir)
    if parent and parent not in roots:
        roots.append(parent)

    binary_names = ("chromedriver", "chromedriver.exe")
    for root in roots:
        for walk_root, _dirs, files in os.walk(root):
            for name in binary_names:
                if name not in files:
                    continue
                candidate = os.path.join(walk_root, name)
                if os.path.isfile(candidate):
                    try:
                        os.chmod(candidate, 0o755)
                    except OSError:
                        pass
                    return candidate

    return resolved


@pytest.fixture(scope="session")
def created_sequences():
    """Session-scoped registry of sequence names created during the test run.

    Step definitions call ``created_sequences.add(name)`` whenever they create
    a sequence so the session teardown can delete them all afterwards.
    """
    return set()


@pytest.fixture(scope="session")
def driver(created_sequences):
    """Shared WebDriver fixture used by both BDD step definitions and regular pytest tests."""
    options = webdriver.ChromeOptions()
    options.add_experimental_option("prefs", {
        "profile.managed_default_content_settings.javascript": 1,
        "profile.default_content_setting_values.notifications": 2,
    })
    options.add_argument("--disable-extensions")
    options.add_argument("--start-maximized")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.set_capability("goog:loggingPrefs", {"performance": "ALL", "browser": "ALL"})

    _driver = webdriver.Chrome(
        service=Service(_resolve_chromedriver()),
        options=options,
    )
    _driver.implicitly_wait(10)

    yield _driver

    # ── Session teardown: delete all sequences created during this run ──────
    if created_sequences:
        try:
            from page_objects.sequences.sequences_list_page import SequencesListPage
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC

            list_page = SequencesListPage(_driver)
            list_page.navigate_to_sequences()
            time.sleep(1)

            confirm_xpath = (
                "//button[@data-testid='confirm-delete'] | "
                "//div[@role='dialog']//button[normalize-space()='Delete'] | "
                "//div[@role='dialog']//button[normalize-space()='Yes, Delete'] | "
                "//div[contains(@class,'modal')]//button[normalize-space()='Delete']"
            )

            for name in list(created_sequences):
                try:
                    list_page.search_sequence(name)
                    time.sleep(1)
                    # Delete all rows matching this name (handles original + clone duplicates)
                    while list_page.is_sequence_row_visible(name):
                        list_page.open_row_actions_menu(name)
                        list_page.click_row_action("delete")
                        time.sleep(0.5)
                        try:
                            confirm = WebDriverWait(_driver, 5).until(
                                EC.element_to_be_clickable((By.XPATH, confirm_xpath))
                            )
                            confirm.click()
                            time.sleep(1)
                        except Exception:
                            pass
                        print(f"[teardown] Deleted sequence: '{name}'")
                        time.sleep(0.5)
                    list_page.clear_search()
                except Exception as e:
                    print(f"[teardown] Could not delete '{name}': {e}")
        except Exception as e:
            print(f"[teardown] Sequence cleanup failed: {e}")

    _driver.quit()


@pytest.fixture(scope="session")
def login_page(driver):
    """LoginPage page-object fixture, injected into BDD step functions by name."""
    from page_objects.login_page import LoginPage
    return LoginPage(driver)


@pytest.fixture(scope="module")
def test_data():
    """Credentials from data.test_data (e2e workflow tests)."""
    from data.test_data import test_credentials
    return test_credentials


@pytest.fixture(scope="function")
def api_key(request):
    """API key from --api-key or API_KEY env."""
    arg = request.config.getoption("--api-key")
    if arg:
        return arg
    return os.getenv("API_KEY", "")


@pytest.fixture(scope="function")
def soft_assert():
    """Soft assertion helper for e2e workflow tests."""
    from tests.helpers.helper_methods import SoftAssert
    return SoftAssert()


@pytest.fixture(autouse=True)
def dismiss_open_modals(driver):
    """Teardown: press Escape after each test to close any open panel/modal.

    Prevents ElementClickInterceptedException in subsequent tests when a
    panel (e.g. the Create Sequence slide-in) is left open by the previous test.
    """
    yield
    try:
        driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
        time.sleep(0.3)
    except Exception:
        pass
