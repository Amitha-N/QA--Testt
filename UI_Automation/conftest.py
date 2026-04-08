import pytest
import os
import time
from typing import List

# Load environment variables from .env file FIRST
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("ℹ️  python-dotenv not installed, loading from system environment variables only")

# Import necessary modules
from src.core.logging_config import TestLogger
from src.core.driver_factory import DriverFactory
from src.core.error_handling import ErrorContext
from data.tenant_config import TenantManager, TenantConfig
from data.test_data import test_credentials
from tests.helpers.helper_methods import SoftAssert

# Initialize logger
logger = TestLogger()

# Constants for driver configuration
ELEMENT_WAIT = 1
DEFAULT_TIMEOUT = 3

# ============================================================================
# PYTEST HOOKS - Register custom command-line options
# ============================================================================

def pytest_addoption(parser):
    """Add custom command-line options to pytest"""
    parser.addoption(
        "--tenants",
        action="store",
        default="prod",
        help="Comma-separated list of tenant IDs to test (e.g., 'prod', 'eu03,eu04', or 'all')"
    )
    parser.addoption(
        "--api-key",
        action="store",
        default=None,
        help="API key for testing (can also use API_KEY environment variable)"
    )

def pytest_generate_tests(metafunc):
    """Generate tests for multiple tenants if specified"""
    if "tenant_config" in metafunc.fixturenames:
        tenants_arg = metafunc.config.getoption("--tenants")
        
        if tenants_arg == "all":
            # Get all enabled tenants
            tenants = TenantManager.get_enabled_tenants()
        else:
            # Parse comma-separated tenant IDs
            tenant_ids = [t.strip() for t in tenants_arg.split(",")]
            tenants = []
            
            for tenant_id in tenant_ids:
                tenant = TenantManager.get_tenant(tenant_id)
                if tenant:
                    tenants.append(tenant)
                else:
                    logger.warning(f"⚠️ Tenant '{tenant_id}' not found, skipping")
        
        if not tenants:
            logger.error("❌ No valid tenants found")
            # Fallback to default production tenant
            tenants = [TenantManager.get_tenant("prod")]
        
        # Parametrize tests with tenant configs
        metafunc.parametrize("tenant_config", tenants, ids=[t.id for t in tenants], scope="module")

# ============================================================================
# DRIVER FIXTURES
# ============================================================================

@pytest.fixture(scope="module")
def driver_local_chrome():
    """Enhanced fixture to initialize and manage the WebDriver instance for local, visible Chrome"""
    factory = DriverFactory()
    _driver = None
    
    try:
        logger.info("🚀 Creating local VISIBLE Chrome driver using DriverFactory...")
        
        with ErrorContext("Chrome driver creation", logger):
            _driver = factory.create_driver(
                browser_type="chrome",
                headless=False,
                enable_logging=False,
                block_urls=[
                    "https://app.getbeamer.com/*",
                    "*/analytics/*",
                    "*/tracking/*",
                    "*/ads/*",
                    "*/facebook.com/*",
                    "*/google-analytics.com/*",
                    "*/googletagmanager.com/*",
                    "*/doubleclick.net/*"
                ],
                disable_images=True,
                disable_css=False,
                disable_javascript=False,
                disable_plugins=True,
                disable_extensions=True,
                implicit_wait=ELEMENT_WAIT,
                page_load_timeout=60,
                script_timeout=15
            )
        
        logger.info("✅ Successfully created local VISIBLE Chrome driver")
        yield _driver
        
    except Exception as e:
        logger.log_exception(e, "Chrome driver creation failed")
        raise
    finally:
        if _driver:
            try:
                _driver.quit()
                logger.info("✅ Chrome driver cleanup completed")
            except Exception as cleanup_err:
                logger.error(f"❌ Error during driver cleanup: {cleanup_err}")
        factory.cleanup()

@pytest.fixture(scope="module")
def driver_headless_chrome():
    """Enhanced fixture to initialize and manage the WebDriver instance for local headless Chrome"""
    factory = DriverFactory()
    _driver = None
    
    try:
        logger.info("🚀 Creating local HEADLESS Chrome driver using DriverFactory...")
        
        with ErrorContext("Headless Chrome driver creation", logger):
            _driver = factory.create_driver(
                browser_type="chrome",
                headless=True,
                window_size=(1920, 1080),
                enable_logging=False,
                block_urls=[
                    "https://app.getbeamer.com/*"
                ],
                disable_images=False,
                disable_css=False,
                disable_javascript=False,
                implicit_wait=10,
                page_load_timeout=60,
                script_timeout=60
            )
        
        logger.info("✅ Successfully created local HEADLESS Chrome driver")
        yield _driver
        
    except Exception as e:
        logger.log_exception(e, "Headless Chrome driver creation failed")
        raise
    finally:
        if _driver:
            try:
                _driver.quit()
                logger.info("✅ Headless Chrome driver cleanup completed")
            except Exception as cleanup_err:
                logger.error(f"❌ Error during driver cleanup: {cleanup_err}")
        factory.cleanup()

@pytest.fixture(scope="module")
def driver(request):
    """Enhanced main driver fixture that chooses based on environment variable"""
    headless_env = os.getenv('RUN_HEADLESS_BROWSER', '').lower() in {"1", "true", "yes"}
    
    if headless_env:
        logger.info("🤖 Using HEADLESS Chrome driver (RUN_HEADLESS_BROWSER=true)")
        driver_fixture = request.getfixturevalue('driver_headless_chrome')
        yield driver_fixture
        return
    
    try:
        from rhq import ENV, DEV
        if ENV != DEV:
            logger.info("🤖 Using HEADLESS Chrome driver (non-DEV environment)")
            driver_fixture = request.getfixturevalue('driver_headless_chrome')
            yield driver_fixture
        else:
            logger.info("🖥️  Using local VISIBLE Chrome driver (DEV environment)")
            driver_fixture = request.getfixturevalue('driver_local_chrome')
            yield driver_fixture
    except ImportError:
        logger.info("🖥️  Using local VISIBLE Chrome driver (rhq not available, assuming local dev)")
        driver_fixture = request.getfixturevalue('driver_local_chrome')
        yield driver_fixture

# ============================================================================
# TEST DATA FIXTURES
# ============================================================================

@pytest.fixture(scope="module")
def test_data():
    """Fixture to load test data from test_data.py"""
    return test_credentials

@pytest.fixture(scope="function")
def api_key(request):
    """Fixture to provide API key from command line or environment"""
    # Try command-line argument first
    api_key_arg = request.config.getoption("--api-key")
    if api_key_arg:
        return api_key_arg
    
    # Fall back to environment variable
    api_key_env = os.getenv('API_KEY', '')
    if api_key_env:
        return api_key_env
    
    # Log warning if no API key found
    logger.warning("⚠️ No API key provided. Set API_KEY environment variable or use --api-key argument")
    return ''

@pytest.fixture(scope="function")
def soft_assert():
    """Fixture that provides a soft assertion instance for test methods"""
    return SoftAssert()

# ============================================================================
# SETUP/TEARDOWN FIXTURES
# ============================================================================

@pytest.fixture(autouse=True)
def setup_teardown():
    """Setup and teardown for each test"""
    yield

@pytest.fixture(scope="module", autouse=True)
def module_teardown(driver):
    """Module-level teardown that runs once after all tests in this module"""
    yield
    logger.info("\n--- Module Teardown: Test execution completed ---")

# ============================================================================
# PYTEST HOOKS - Session management
# ============================================================================

def pytest_sessionstart(session):
    """Called at the start of test session"""
    logger.info("=" * 90)
    logger.info("🚀 TEST SESSION STARTED")
    logger.info("=" * 90)
    
    # Display configured tenants
    tenants_arg = session.config.getoption("--tenants", default="prod")
    logger.info(f"📋 Configured tenants: {tenants_arg}")
    
    # Display environment variables
    headless = os.getenv('RUN_HEADLESS_BROWSER', 'false')
    fast_mode = os.getenv('FAST_E2E', 'false')
    logger.info(f"🔧 Headless mode: {headless}")
    logger.info(f"⚡ Fast mode: {fast_mode}")
    logger.info("=" * 90)

def pytest_sessionfinish(session, exitstatus):
    """Called at the end of test session"""
    logger.info("=" * 90)
    logger.info(f"✅ TEST SESSION FINISHED - Exit Status: {exitstatus}")
    logger.info("=" * 90)