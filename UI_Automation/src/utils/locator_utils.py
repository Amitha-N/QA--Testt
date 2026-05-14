"""
Robust locator utilities for handling dynamic web elements.

This module provides fallback locator strategies to reduce test flakiness
caused by changing DOM structures or element attributes.
"""

from typing import List, Tuple, Optional
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException, TimeoutException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import logging

logger = logging.getLogger(__name__)


class SmartLocator:
    """
    A locator that tries multiple strategies to find an element.
    
    This class implements the fallback pattern where if the primary locator
    fails, it tries alternative locators in order of preference.
    """
    
    def __init__(self, primary: Tuple[str, str], fallbacks: List[Tuple[str, str]] = None, description: str = ""):
        """
        Initialize SmartLocator.
        
        Args:
            primary: Primary locator tuple (By.*, value)
            fallbacks: List of fallback locator tuples
            description: Human-readable description of the element
        """
        self.primary = primary
        self.fallbacks = fallbacks or []
        self.description = description
        self._last_successful_locator = None
    
    def find_element(self, driver: WebDriver, timeout: int = 10) -> object:
        """
        Find element using primary locator with fallbacks.
        
        Args:
            driver: WebDriver instance
            timeout: Maximum wait time for each locator
            
        Returns:
            WebElement when found
            
        Raises:
            NoSuchElementException: If element not found with any locator
        """
        all_locators = [self.primary] + self.fallbacks
        
        # Try last successful locator first if available
        if self._last_successful_locator and self._last_successful_locator in all_locators:
            try:
                element = WebDriverWait(driver, timeout).until(
                    EC.presence_of_element_located(self._last_successful_locator)
                )
                logger.debug(f"Found element using cached locator: {self._last_successful_locator}")
                return element
            except TimeoutException:
                logger.debug(f"Cached locator failed: {self._last_successful_locator}")
        
        # Try all locators in order
        for i, locator in enumerate(all_locators):
            try:
                logger.debug(f"Trying locator {i+1}/{len(all_locators)}: {locator}")
                element = WebDriverWait(driver, timeout).until(
                    EC.presence_of_element_located(locator)
                )
                
                # Cache successful locator for next time
                self._last_successful_locator = locator
                
                locator_type = "primary" if locator == self.primary else f"fallback {i}"
                logger.info(f"Found element '{self.description}' using {locator_type} locator: {locator}")
                return element
                
            except TimeoutException:
                logger.debug(f"Locator {i+1} failed: {locator}")
                continue
        
        # All locators failed
        error_msg = f"Element '{self.description}' not found with any locator. Tried: {all_locators}"
        logger.error(error_msg)
        raise NoSuchElementException(error_msg)
    
    def find_elements(self, driver: WebDriver, timeout: int = 10) -> List[object]:
        """
        Find multiple elements using locator strategies.
        
        Args:
            driver: WebDriver instance
            timeout: Maximum wait time
            
        Returns:
            List of WebElements
        """
        all_locators = [self.primary] + self.fallbacks
        
        for i, locator in enumerate(all_locators):
            try:
                elements = WebDriverWait(driver, timeout).until(
                    EC.presence_of_all_elements_located(locator)
                )
                if elements:
                    logger.info(f"Found {len(elements)} elements using locator {i+1}: {locator}")
                    return elements
            except TimeoutException:
                continue
        
        logger.warning(f"No elements found for '{self.description}' with any locator")
        return []
    
    def is_present(self, driver: WebDriver, timeout: int = 5) -> bool:
        """
        Check if element is present without raising exception.
        
        Args:
            driver: WebDriver instance
            timeout: Maximum wait time
            
        Returns:
            True if element is found, False otherwise
        """
        try:
            self.find_element(driver, timeout)
            return True
        except NoSuchElementException:
            return False


class LocatorBuilder:
    """Builder class for creating robust locators."""
    
    @staticmethod
    def for_button(text: str, description: str = "") -> SmartLocator:
        """
        Create locator for button elements.
        
        Args:
            text: Button text
            description: Element description
            
        Returns:
            SmartLocator for button
        """
        return SmartLocator(
            primary=(By.CSS_SELECTOR, f"button[data-testid*='{text.lower().replace(' ', '-')}']"),
            fallbacks=[
                (By.XPATH, f"//button[contains(text(), '{text}')]"),
                (By.XPATH, f"//input[@type='button' and @value='{text}']"),
                (By.XPATH, f"//input[@type='submit' and @value='{text}']"),
                (By.XPATH, f"//*[@role='button' and contains(text(), '{text}')]"),
                (By.CSS_SELECTOR, f"button[title*='{text}']"),
                (By.CSS_SELECTOR, f"a[role='button'][title*='{text}']")
            ],
            description=description or f"Button with text '{text}'"
        )
    
    @staticmethod
    def for_input(field_type: str, label: str = "", placeholder: str = "", description: str = "") -> SmartLocator:
        """
        Create locator for input elements.
        
        Args:
            field_type: Input type (email, password, text, etc.)
            label: Associated label text
            placeholder: Placeholder text
            description: Element description
            
        Returns:
            SmartLocator for input
        """
        fallbacks = [
            (By.CSS_SELECTOR, f"input[type='{field_type}']"),
        ]
        
        if placeholder:
            fallbacks.extend([
                (By.CSS_SELECTOR, f"input[placeholder*='{placeholder}']"),
                (By.XPATH, f"//input[@placeholder='{placeholder}']")
            ])
        
        if label:
            fallbacks.extend([
                (By.XPATH, f"//label[contains(text(), '{label}')]/following-sibling::input"),
                (By.XPATH, f"//label[contains(text(), '{label}')]/../input"),
                (By.XPATH, f"//input[@aria-label='{label}']")
            ])
        
        return SmartLocator(
            primary=(By.CSS_SELECTOR, f"input[data-testid*='{field_type}']"),
            fallbacks=fallbacks,
            description=description or f"{field_type.title()} input field"
        )
    
    @staticmethod
    def for_link(text: str, description: str = "") -> SmartLocator:
        """
        Create locator for link elements.
        
        Args:
            text: Link text
            description: Element description
            
        Returns:
            SmartLocator for link
        """
        return SmartLocator(
            primary=(By.CSS_SELECTOR, f"a[data-testid*='{text.lower().replace(' ', '-')}']"),
            fallbacks=[
                (By.LINK_TEXT, text),
                (By.PARTIAL_LINK_TEXT, text),
                (By.XPATH, f"//a[contains(text(), '{text}')]"),
                (By.CSS_SELECTOR, f"a[title*='{text}']"),
                (By.CSS_SELECTOR, f"a[aria-label*='{text}']")
            ],
            description=description or f"Link with text '{text}'"
        )
    
    @staticmethod
    def for_text_element(text: str, tag: str = "*", description: str = "") -> SmartLocator:
        """
        Create locator for elements containing specific text.
        
        Args:
            text: Text to search for
            tag: HTML tag to search within (default: any)
            description: Element description
            
        Returns:
            SmartLocator for text element
        """
        return SmartLocator(
            primary=(By.XPATH, f"//{tag}[normalize-space(text())='{text}']"),
            fallbacks=[
                (By.XPATH, f"//{tag}[contains(text(), '{text}')]"),
                (By.XPATH, f"//{tag}[contains(normalize-space(), '{text}')]"),
                (By.CSS_SELECTOR, f"{tag}[title*='{text}']"),
                (By.CSS_SELECTOR, f"{tag}[aria-label*='{text}']")
            ],
            description=description or f"Element containing text '{text}'"
        )
    
    @staticmethod
    def for_dropdown(label: str = "", description: str = "") -> SmartLocator:
        """
        Create locator for dropdown/select elements.
        
        Args:
            label: Associated label text
            description: Element description
            
        Returns:
            SmartLocator for dropdown
        """
        fallbacks = [
            (By.TAG_NAME, "select"),
            (By.CSS_SELECTOR, "[role='combobox']"),
            (By.CSS_SELECTOR, "[role='listbox']"),
            (By.CSS_SELECTOR, ".dropdown"),
            (By.CSS_SELECTOR, "[class*='select']")
        ]
        
        if label:
            fallbacks.extend([
                (By.XPATH, f"//label[contains(text(), '{label}')]/following-sibling::select"),
                (By.XPATH, f"//label[contains(text(), '{label}')]/../select")
            ])
        
        return SmartLocator(
            primary=(By.CSS_SELECTOR, "select[data-testid*='dropdown']"),
            fallbacks=fallbacks,
            description=description or "Dropdown element"
        )


# Predefined locators for common elements
class CommonLocators:
    """Common locators for frequently used elements."""
    
    LOGIN_EMAIL = LocatorBuilder.for_input("email", placeholder="Email", description="Login email field")
    LOGIN_PASSWORD = LocatorBuilder.for_input("password", placeholder="Password", description="Login password field")
    LOGIN_BUTTON = LocatorBuilder.for_button("Sign in", description="Login submit button")
    LOGOUT_BUTTON = LocatorBuilder.for_link("Sign Out", description="Logout button")
    
    USER_PROFILE = SmartLocator(
        primary=(By.CSS_SELECTOR, "[data-testid='user-profile']"),
        fallbacks=[
            (By.CSS_SELECTOR, ".user-profile"),
            (By.CSS_SELECTOR, ".user-avatar"),
            (By.CSS_SELECTOR, ".user-menu"),
            (By.XPATH, "//div[contains(@class, 'user-img')]"),
            (By.XPATH, "//div[@class='user-img-first-letter']"),
            (By.CSS_SELECTOR, "[class*='user'][class*='img']")
        ],
        description="User profile dropdown trigger"
    )
    
    SETTINGS_BUTTON = SmartLocator(
        primary=(By.CSS_SELECTOR, "a[data-testid='settings']"),
        fallbacks=[
            (By.LINK_TEXT, "Settings"),
            (By.PARTIAL_LINK_TEXT, "Settings"),
            (By.CSS_SELECTOR, "a[href*='settings']"),
            (By.XPATH, "//a[contains(text(), 'Settings')]"),
            (By.CSS_SELECTOR, "a[title*='Settings']")
        ],
        description="Settings navigation link"
    )

    # Header settings (new-header / header): class settings-icon + cog SVG; some builds use fa-gear.
    SETTINGS_GEAR_CLICKABLE = (
        By.XPATH,
        "//a[contains(@class,'settings-icon') and contains(@href,'settings')]"
        " | //a[.//svg[contains(@class,'fa-gear') or contains(@class,'fa-cog') or @data-icon='gear' or @data-icon='cog']]"
        " | //button[.//svg[contains(@class,'fa-gear') or contains(@class,'fa-cog')]]"
        " | //*[@role='button'][.//svg[contains(@class,'fa-gear') or contains(@class,'fa-cog')]]",
    )
    SETTINGS_CUSTOM_FIELDS_NAV = (
        By.XPATH,
        "//nav[@data-testid='rf-settings-nav']//span[contains(@class,'rf-settings-tab__label')][normalize-space()='Custom fields']/ancestor::button[1]"
        " | //span[contains(@class,'rf-settings-tab__label')][normalize-space()='Custom fields']/ancestor::button[1]"
        " | //nav[@data-testid='rf-settings-nav']//li[@data-settings-tab-key='custom-fields']//button"
        " | //nav[@data-testid='rf-settings-nav']//button[.//span[contains(normalize-space(.),'Custom fields')]]"
        " | //a[contains(@href,'custom-fields')]"
        " | //a[@data-testid='custom-fields']"
        " | //ul//li//a[normalize-space()='Custom fields']"
        " | //ul//li//a[contains(normalize-space(.),'Custom fields')]",
    )
    
    CUSTOM_FIELDS_BUTTON = SmartLocator(
        primary=(By.CSS_SELECTOR, "a[data-testid='custom-fields']"),
        fallbacks=[
            (By.LINK_TEXT, "Custom fields"),
            (By.PARTIAL_LINK_TEXT, "Custom fields"),
            (By.XPATH, "//li[contains(text(),'Custom fields')]"),
            (By.XPATH, "//a[contains(text(),'Custom fields')]"),
            (By.CSS_SELECTOR, "a[href*='custom-fields']"),
            (By.XPATH, "//*[contains(@class,'custom-field')]//a"),
            (By.XPATH, "//nav//li[contains(text(),'Custom')]")
        ],
        description="Custom fields navigation button"
    )


def create_locator_for_element(element_type: str, **kwargs) -> SmartLocator:
    """
    Factory function to create appropriate locator based on element type.
    
    Args:
        element_type: Type of element (button, input, link, etc.)
        **kwargs: Additional parameters for locator creation
        
    Returns:
        SmartLocator for the element
        
    Example:
        button_locator = create_locator_for_element('button', text='Submit')
        input_locator = create_locator_for_element('input', field_type='email', placeholder='Email')
    """
    builders = {
        'button': LocatorBuilder.for_button,
        'input': LocatorBuilder.for_input,
        'link': LocatorBuilder.for_link,
        'text': LocatorBuilder.for_text_element,
        'dropdown': LocatorBuilder.for_dropdown
    }
    
    if element_type not in builders:
        raise ValueError(f"Unsupported element type: {element_type}")
    
    return builders[element_type](**kwargs)


class MoneyMoneyRangeLocators:
    """
    XPath tuples for Money / Money Range **candidate** custom fields E2E.

    Settings: Candidate tab + ``Candidate field`` add button. Profile: entity
    popup custom fields (``entity-popup-custom-field-container``), not JCCF modal.

    Used by ``tests/unit/test_money_and_money_range.py`` (candidate Money list E2E). Prefer these over
    duplicating long XPath strings in test modules.
    """

    # Sidebar: prefer gear / href (no direct driver.get to /settings#… in tests).
    SETTINGS_HREF = (By.XPATH, "//a[contains(@href,'/settings')][not(contains(@href,'custom-fields'))]")
    SETTINGS_GEAR_SVG = (
        By.XPATH,
        "//svg[contains(@class,'fa-gear') or contains(@class,'fa-cog') or @data-icon='gear' or @data-icon='cog']",
    )
    SETTINGS_CLICKABLE_WITH_GEAR = CommonLocators.SETTINGS_GEAR_CLICKABLE
    CUSTOM_FIELDS_SIDEBAR_LINK = CommonLocators.SETTINGS_CUSTOM_FIELDS_NAV
    # Same as first branch of CUSTOM_FIELDS_SIDEBAR_LINK: ``<span class="rf-settings-tab__label">Custom fields</span>`` → parent ``button``.
    CUSTOM_FIELDS_TAB_BY_LABEL = (
        By.XPATH,
        "//nav[@data-testid='rf-settings-nav']//span[contains(@class,'rf-settings-tab__label')][normalize-space()='Custom fields']/ancestor::button[1]",
    )

    # "Multiple Logins Detected!" — must click Proceed to continue on this device.
    MULTIPLE_LOGINS_PROCEED = (
        By.XPATH,
        "//button[normalize-space()='Proceed'][ancestor::*[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'multiple logins')]]",
    )

    LABEL_ALLOW_DECIMAL = (
        By.XPATH,
        "//label[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'decimal')]",
    )
    LABEL_ALLOW_NEGATIVE = (
        By.XPATH,
        "//label[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'negative')]",
    )

    # Candidate profile: Custom fields block (EntityPopupCustomFields), not job-card JCCF.
    ENTITY_POPUP_CUSTOM_FIELD_CONTAINER = (
        By.XPATH,
        "//div[@data-testid='entity-popup-custom-field-container']",
    )
    CANDIDATE_CF_PROFILE_EDIT_ICON = (
        By.XPATH,
        "//div[@data-testid='entity-popup-custom-field-container']"
        "//div[contains(@class,'custom-field-action-icon-container')]"
        "//span[@data-testid='edit-button']",
    )
    CANDIDATE_CF_EDIT_MODE = (By.XPATH, "//div[@data-testid='edit-mode']")
    CANDIDATE_CF_SAVE_BTN = (
        By.XPATH,
        "//div[@data-testid='action-footer']//button[@data-testid='button-common.save']",
    )

    # Legacy / job-card JCCF (unused by candidate-field money E2E).
    EXPAND_JOB_CANDIDATE_SECTION = (
        By.XPATH,
        ".//div[contains(@class,'expand-icon')]",
    )
    JCCF_EDIT_BUTTON = (By.XPATH, ".//span[@data-testid='edit-button']")

    EDIT_JCCF_MAIN = (By.XPATH, "//div[@data-testid='rfEditJobCandidateCustomFieldsMain']")
    JCCF_FOOTER_UPDATE_BTN = (
        By.XPATH,
        "//div[contains(@class,'rf-edit-job-candidate-custom-fields-footer')]//button",
    )

    ENTITY_POPUP_CLOSE_ICON = (
        By.XPATH,
        "//div[contains(@class,'entity-popup-container')]//div[contains(@class,'close-button')]//*[contains(@class,'close-icon')]",
    )

    EDIT_COLUMNS_HEADER = (By.XPATH, "//div[contains(@class,'choose-column-container')]")
    EDIT_COLUMNS_MODAL_BODY = (By.XPATH, "//div[contains(@class,'modal')]//div[contains(@class,'system-field-view')]")
    EDIT_COLUMNS_SAVE = (
        By.XPATH,
        "//div[contains(@class,'modal-footer')]//button[contains(@class,'create-button')]",
    )

    @staticmethod
    def job_card_root_by_job_title(job_title: str):
        return (
            By.XPATH,
            f"//div[contains(@class,'job-card')]//a[contains(@class,'job-name')][contains(.,\"{job_title}\")]/ancestor::div[contains(@class,'job-card')]",
        )

    @staticmethod
    def jccf_field_row(field_title: str):
        return (
            By.XPATH,
            f"//div[@data-testid='rfEditJobCandidateCustomFieldsMain']//li[@data-custom-field-title=\"{field_title}\"]",
        )

    @staticmethod
    def candidate_profile_cf_field_row(field_title: str):
        """Row inside profile custom-fields edit mode (``#edit-mode``)."""
        return (
            By.XPATH,
            f"//div[@data-testid='edit-mode']//li[@data-custom-field-title=\"{field_title}\"]",
        )

    @staticmethod
    def edit_columns_checkbox_label(field_name: str):
        return (
            By.XPATH,
            f"//label[contains(@class,'checkbox-label') and normalize-space()=\"{field_name}\"]",
        )