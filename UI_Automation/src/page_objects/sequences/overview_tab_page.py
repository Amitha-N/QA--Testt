"""
Overview Tab Page Object.

Covers MCS-267 to MCS-279 (Overview Tab module):
  - Metric cards: Contacted, Opened, Clicked, Responded,
    Meetings Booked, Errors  (MCS-267 – MCS-272)
  - Rate calculations  (MCS-269 – MCS-272)
  - Time-series chart visibility  (MCS-273 – MCS-276)
  - Step-wise snapshot table  (MCS-277 – MCS-279)
"""

import logging
from typing import Dict, Optional

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from src.page_objects.base_page import UserProfile
from src.page_objects.utils import SeleniumHelpers

logger = logging.getLogger(__name__)


class OverviewTabPage(UserProfile):
    """
    Page Object for the Overview tab within a sequence detail view.

    Provides access to metric cards, time-series charts, and the
    step-wise performance snapshot table.

    Usage::

        overview = OverviewTabPage(driver)
        overview.wait_for_tab_load()
        contacted = overview.get_metric_count("Contacted")
        open_rate = overview.get_metric_rate("Opened")
    """

    # ──────────────────────────────────────────────────────────────────────
    # TAB PANEL
    # ──────────────────────────────────────────────────────────────────────
    TAB_PANEL = (By.CSS_SELECTOR,
        "[data-testid='overview-panel'], .overview-tab, [role='tabpanel']"
    )

    # ──────────────────────────────────────────────────────────────────────
    # METRIC CARDS  (MCS-267 – MCS-272)
    # ──────────────────────────────────────────────────────────────────────
    METRIC_CARDS_CONTAINER = (By.CSS_SELECTOR,
        "[data-testid='metric-cards'], .metric-cards, .overview-metrics"
    )
    METRIC_CARD = (By.CSS_SELECTOR,
        "[data-testid='metric-card'], .metric-card, .stat-card"
    )

    # Individual metric card locators by data-metric attribute (preferred)
    # Fallback: XPath matching the label text
    def _metric_card_locator(self, metric_name: str) -> tuple:
        """Build a locator for a specific metric card by name."""
        return (By.XPATH,
            f"//*[@data-metric='{metric_name.lower().replace(' ', '_')}'] "
            f"| //*[contains(@class,'metric-card') or contains(@class,'stat-card')]"
            f"[.//*[normalize-space()='{metric_name}']]"
        )

    def _metric_count_locator(self, metric_name: str) -> tuple:
        return (By.XPATH,
            f"//*[@data-metric='{metric_name.lower().replace(' ', '_')}']"
            f"//*[@data-testid='metric-count' or contains(@class,'metric-count') or contains(@class,'stat-count')]"
            f"| //*[contains(@class,'metric-card') or contains(@class,'stat-card')]"
            f"[.//*[normalize-space()='{metric_name}']]"
            f"//*[contains(@class,'count') or contains(@class,'number')]"
        )

    def _metric_rate_locator(self, metric_name: str) -> tuple:
        return (By.XPATH,
            f"//*[@data-metric='{metric_name.lower().replace(' ', '_')}']"
            f"//*[@data-testid='metric-rate' or contains(@class,'metric-rate') or contains(@class,'rate')]"
            f"| //*[contains(@class,'metric-card') or contains(@class,'stat-card')]"
            f"[.//*[normalize-space()='{metric_name}']]"
            f"//*[contains(@class,'rate') or contains(@class,'percentage')]"
        )

    # All metric names we expect to see
    EXPECTED_METRICS = [
        "Contacted", "Opened", "Clicked", "Responded", "Meetings Booked", "Errors"
    ]

    # ──────────────────────────────────────────────────────────────────────
    # TIME-SERIES CHART  (MCS-273 – MCS-276)
    # ──────────────────────────────────────────────────────────────────────
    CHART_CONTAINER  = (By.CSS_SELECTOR,
        "[data-testid='time-series-chart'], .time-series-chart, canvas, .recharts-wrapper"
    )
    CHART_LEGEND     = (By.CSS_SELECTOR,
        "[data-testid='chart-legend'], .chart-legend, .recharts-legend-wrapper"
    )
    CHART_DATE_RANGE = (By.CSS_SELECTOR,
        "[data-testid='chart-date-range'], .date-range-selector, .date-filter"
    )
    CHART_DATE_OPTIONS = (By.CSS_SELECTOR,
        "[data-testid='date-option'], .date-option, [role='option']"
    )

    # ──────────────────────────────────────────────────────────────────────
    # STEP-WISE SNAPSHOT TABLE  (MCS-277 – MCS-279)
    # ──────────────────────────────────────────────────────────────────────
    STEPWISE_TABLE     = (By.CSS_SELECTOR,
        "[data-testid='stepwise-table'], .stepwise-snapshot, .step-performance-table"
    )
    STEPWISE_ROWS      = (By.CSS_SELECTOR,
        "[data-testid='stepwise-table'] tbody tr, .stepwise-snapshot tbody tr"
    )
    STEPWISE_HEADERS   = (By.CSS_SELECTOR,
        "[data-testid='stepwise-table'] thead th, .stepwise-snapshot thead th"
    )

    # ──────────────────────────────────────────────────────────────────────
    # AUTO-REFRESH  (MCS-280)
    # ──────────────────────────────────────────────────────────────────────
    LAST_UPDATED_LABEL = (By.CSS_SELECTOR,
        "[data-testid='last-updated'], .last-refreshed, .last-updated"
    )

    # ──────────────────────────────────────────────────────────────────────
    # INIT
    # ──────────────────────────────────────────────────────────────────────
    def __init__(self, driver):
        super().__init__(driver)
        self.helpers = SeleniumHelpers(driver)
        self.wait = WebDriverWait(driver, self.DEFAULT_TIMEOUT)

    # ══════════════════════════════════════════════════════════════════════
    # TAB LOAD
    # ══════════════════════════════════════════════════════════════════════

    def wait_for_tab_load(self, timeout: int = None) -> bool:
        """Wait for the Overview tab panel and metric cards to be visible."""
        t = timeout or self.DEFAULT_TIMEOUT
        try:
            WebDriverWait(self.driver, t).until(
                EC.visibility_of_element_located(self.METRIC_CARDS_CONTAINER)
            )
            logger.info("✅ Overview tab loaded")
            return True
        except TimeoutException:
            logger.error("❌ Overview tab panel / metric cards not visible")
            return False

    # ══════════════════════════════════════════════════════════════════════
    # METRIC CARDS  (MCS-267 – MCS-272)
    # ══════════════════════════════════════════════════════════════════════

    def get_visible_metric_names(self) -> list:
        """Return the list of metric labels visible in the cards container."""
        try:
            cards = self.driver.find_elements(*self.METRIC_CARD)
            names = []
            for card in cards:
                # Try data-metric attribute first, then first child text
                label = card.get_attribute("data-metric") or ""
                if not label:
                    children = card.find_elements(By.CSS_SELECTOR, ".metric-label, .card-label, h3, h4")
                    label = children[0].text.strip() if children else card.text.strip().split("\n")[0]
                if label:
                    names.append(label)
            return names
        except Exception:
            return []

    def are_all_metric_cards_visible(self) -> bool:
        """Assert all six expected metric cards are present (MCS-267)."""
        visible = self.get_visible_metric_names()
        missing = [m for m in self.EXPECTED_METRICS if m not in visible]
        if missing:
            logger.warning(f"⚠️ Missing metric cards: {missing}")
        return len(missing) == 0

    def get_metric_count(self, metric_name: str) -> Optional[int]:
        """
        Return the integer count for a named metric card.

        Args:
            metric_name: e.g. 'Contacted', 'Opened', 'Responded'.

        Returns:
            Integer count, or None if not found/parseable.
        """
        try:
            el = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.presence_of_element_located(self._metric_count_locator(metric_name))
            )
            text = el.text.strip()
            return int("".join(filter(str.isdigit, text))) if text else None
        except (TimeoutException, ValueError):
            logger.warning(f"⚠️ Could not get count for metric '{metric_name}'")
            return None

    def get_metric_rate(self, metric_name: str) -> Optional[float]:
        """
        Return the percentage rate for a named metric card as a float.

        e.g. '25.0%' → 25.0

        Args:
            metric_name: e.g. 'Opened', 'Responded'.

        Returns:
            Float percentage, or None if not parseable.
        """
        try:
            el = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.presence_of_element_located(self._metric_rate_locator(metric_name))
            )
            text = el.text.strip().replace("%", "").strip()
            return float(text) if text else None
        except (TimeoutException, ValueError):
            logger.warning(f"⚠️ Could not get rate for metric '{metric_name}'")
            return None

    def get_all_metric_data(self) -> Dict[str, dict]:
        """
        Return a dict of all metric cards with their count and rate values.

        Returns:
            {
              'Contacted': {'count': 100, 'rate': None},
              'Opened':    {'count': 25, 'rate': 25.0},
              ...
            }
        """
        result = {}
        for name in self.EXPECTED_METRICS:
            result[name] = {
                "count": self.get_metric_count(name),
                "rate": self.get_metric_rate(name),
            }
        return result

    def is_metric_card_visible(self, metric_name: str) -> bool:
        """Return True if the named metric card is present."""
        return self.helpers.is_element_present(
            self._metric_card_locator(metric_name), timeout=3
        )

    # ══════════════════════════════════════════════════════════════════════
    # TIME-SERIES CHART  (MCS-273 – MCS-276)
    # ══════════════════════════════════════════════════════════════════════

    def is_chart_visible(self) -> bool:
        """Return True if the time-series chart canvas/wrapper is present."""
        return self.helpers.is_element_present(self.CHART_CONTAINER, timeout=5)

    def is_chart_legend_visible(self) -> bool:
        """Return True if the chart legend is visible."""
        return self.helpers.is_element_present(self.CHART_LEGEND, timeout=3)

    def select_chart_date_range(self, range_label: str) -> bool:
        """
        Select a date range option for the chart.

        Args:
            range_label: e.g. 'Last 7 days', 'Last 30 days', 'All time'.

        Returns:
            True if option was selected.
        """
        try:
            dd = WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(self.CHART_DATE_RANGE)
            )
            dd.click()
            option_locator = (By.XPATH,
                f"//*[@role='option' or contains(@class,'date-option')]"
                f"[contains(normalize-space(),'{range_label}')]"
            )
            WebDriverWait(self.driver, self.DEFAULT_TIMEOUT).until(
                EC.element_to_be_clickable(option_locator)
            ).click()
            logger.info(f"✅ Chart date range: '{range_label}'")
            return True
        except TimeoutException:
            logger.error(f"❌ Date range '{range_label}' not found")
            return False

    # ══════════════════════════════════════════════════════════════════════
    # STEP-WISE SNAPSHOT TABLE  (MCS-277 – MCS-279)
    # ══════════════════════════════════════════════════════════════════════

    def is_stepwise_table_visible(self) -> bool:
        """Return True if the step-wise snapshot table is present."""
        return self.helpers.is_element_present(self.STEPWISE_TABLE, timeout=5)

    def get_stepwise_row_count(self) -> int:
        """Return number of rows in the step-wise snapshot table."""
        try:
            return len(self.driver.find_elements(*self.STEPWISE_ROWS))
        except Exception:
            return 0

    def get_stepwise_column_headers(self) -> list:
        """Return list of step-wise table column headers."""
        try:
            headers = self.driver.find_elements(*self.STEPWISE_HEADERS)
            return [h.text.strip() for h in headers if h.text.strip()]
        except Exception:
            return []

    # ══════════════════════════════════════════════════════════════════════
    # LAST UPDATED  (MCS-280)
    # ══════════════════════════════════════════════════════════════════════

    def get_last_updated_text(self) -> str:
        """Return the 'Last updated at ...' label text."""
        try:
            return self.wait_for_element(self.LAST_UPDATED_LABEL).text.strip()
        except TimeoutException:
            return ""
