"""
Sequences Page Objects Package.

Provides all Page Object Model classes for the MCS (Mail/Candidate Sequences) module.

Modules:
    sequences_list_page       — Sequence table, search, filters, bulk actions
    sequence_creation_modal   — Create Sequence modal (manual / template / AIRA)
    sequence_detail_page      — Inside-a-sequence shell: tabs, breadcrumbs, launch
    step_customization_page   — Step builder: Email, LinkedIn, SMS, Task, AIRA block
    recipients_tab_page       — Recipients tab: add, table, filters, bulk/row actions
    errors_tab_page           — Errors tab: table, detail panel, retry/dismiss actions
    overview_tab_page         — Overview tab: metric cards, time-series chart
    settings_tab_page         — Settings tab: name, schedule, senders, advanced
"""

from .sequences_list_page import SequencesListPage
from .sequence_creation_modal import SequenceCreationModal
from .sequence_detail_page import SequenceDetailPage
from .step_customization_page import StepCustomizationPage
from .recipients_tab_page import RecipientsTabPage
from .errors_tab_page import ErrorsTabPage
from .overview_tab_page import OverviewTabPage
from .settings_tab_page import SettingsTabPage

__all__ = [
    "SequencesListPage",
    "SequenceCreationModal",
    "SequenceDetailPage",
    "StepCustomizationPage",
    "RecipientsTabPage",
    "ErrorsTabPage",
    "OverviewTabPage",
    "SettingsTabPage",
]
