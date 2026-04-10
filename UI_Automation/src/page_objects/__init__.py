"""
Page Objects Module

This module contains all page object classes for the Recruiterflow automation framework.
"""

from .base_page import UserProfile
from .candidates_page import CandidatesPage
from .login_page import LoginPage
from .settings_page import SettingsPage

__all__ = [
    'UserProfile',
    'CandidatesPage', 
    'LoginPage',
    'SettingsPage'
]
