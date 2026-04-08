"""
Sequence Module Test Data.

Centralises all test data for the MCS (Mail/Candidate Sequences) test suite.
Values here are referenced by test files — never hardcoded inline.

Sections:
  1. Credentials / Sender emails
  2. Sequence name boundary values  (MCS-004 – MCS-008)
  3. Schedule / timezone data       (MCS-017 – MCS-024)
  4. Step configuration data        (MCS-031 – MCS-115)
  5. Recipient test data
  6. Error types
  7. Filter / search values
  8. Expected UI text constants
  9. Parametrize datasets (for @pytest.mark.parametrize)
"""

import os
from typing import Any, Dict, List

# ──────────────────────────────────────────────────────────────────────────────
# 1. CREDENTIALS / SENDERS
# ──────────────────────────────────────────────────────────────────────────────

SENDER_PRIMARY   = os.getenv("TEST_SENDER_EMAIL",   "danish@recruiterflow.com")
SENDER_SECONDARY = os.getenv("TEST_SENDER_EMAIL_2", "admin@recruiterflow.com")
SENDER_INVALID   = "not-a-real-sender@nonexistent.invalid"

SENDERS_ALL = [SENDER_PRIMARY, SENDER_SECONDARY]

# ──────────────────────────────────────────────────────────────────────────────
# 2. SEQUENCE NAME BOUNDARY VALUES  (MCS-004 – MCS-008)
# ──────────────────────────────────────────────────────────────────────────────

NAME_MAX_LENGTH = 120

SEQUENCE_NAMES: Dict[str, str] = {
    # Valid names
    "valid_simple":       "QA Automation Test Sequence",
    "valid_special_chars":"Outreach #1 – Q1 2025 (Tech & SaaS)!",      # MCS-007
    "valid_exactly_120":  "A" * 120,                                     # MCS-006
    "valid_with_numbers": "Tech Outreach 2025 v2",

    # Invalid names
    "blank":              "",                                             # MCS-004
    "whitespace_only":    "     ",                                        # MCS-008
    "exceeds_120":        "A" * 120 + "Z",                               # MCS-005 (121 chars)

    # Edge cases
    "single_char":        "X",
    "unicode":            "Outreach – Ümlauts & Accénts",
    "numbers_only":       "123456",
    "html_attempt":       "<script>alert('xss')</script>",
}

# ──────────────────────────────────────────────────────────────────────────────
# 3. SCHEDULE / TIMEZONE DATA  (MCS-017 – MCS-024)
# ──────────────────────────────────────────────────────────────────────────────

TIMEZONES: Dict[str, str] = {
    "us_eastern":   "America/New_York",
    "us_pacific":   "America/Los_Angeles",
    "us_central":   "America/Chicago",
    "uk":           "Europe/London",
    "india":        "Asia/Kolkata",
    "australia":    "Australia/Sydney",
}

DEFAULT_TIMEZONE  = "America/New_York"
DEFAULT_SCHEDULE  = {"days": ["Mon", "Tue", "Wed", "Thu", "Fri"], "start": "09:00", "end": "17:00"}

SCHEDULE_CONFIGS: List[Dict[str, Any]] = [
    # ID        days                    start    end
    {"id": "default",  "days": ["Mon","Tue","Wed","Thu","Fri"], "start": "09:00", "end": "17:00"},
    {"id": "extended", "days": ["Mon","Tue","Wed","Thu","Fri"], "start": "08:00", "end": "20:00"},
    {"id": "weekend",  "days": ["Sat","Sun"],                   "start": "10:00", "end": "14:00"},
    {"id": "full_week","days": ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"], "start": "09:00", "end": "18:00"},
]

# Invalid schedules for negative tests
INVALID_SCHEDULES: List[Dict[str, Any]] = [
    {"id": "end_before_start", "start": "17:00", "end": "09:00", "expected_error": "end time must be after start"},
    {"id": "same_time",        "start": "09:00", "end": "09:00", "expected_error": "start and end cannot be the same"},
    {"id": "no_days",          "days": [],                        "expected_error": "at least one day"},
]

# ──────────────────────────────────────────────────────────────────────────────
# 4. STEP CONFIGURATION DATA  (MCS-031 – MCS-115)
# ──────────────────────────────────────────────────────────────────────────────

# ── Email step data  (MCS-031 – MCS-047) ──────────────────────────────────────

EMAIL_SUBJECTS: Dict[str, str] = {
    "valid":          "Exciting opportunity at {{company}}",
    "blank":          "",                                          # MCS-031
    "with_merge_tags":"Hi {{first_name}}, opportunity at {{company}}",
    "long_subject":   "A" * 255,
    "special_chars":  "Re: Follow-up #2 — {{first_name}} & {{company}}",
}

EMAIL_BODIES: Dict[str, str] = {
    "valid_plain": (
        "Hi {{first_name}},\n\n"
        "I came across your profile and thought you'd be a great fit "
        "for a role we have at {{company}}.\n\n"
        "Would you be open to a quick chat?\n\n"
        "Best regards"
    ),
    "blank":       "",
    "with_html":   "<p>Hi <strong>{{first_name}}</strong>,</p>",
    "with_link":   "Check out this link: https://recruiterflow.com",
}

# Merge tags used in subject/body insertion tests  (MCS-032)
MERGE_TAGS: List[str] = [
    "first_name",
    "last_name",
    "company",
    "job_title",
    "sender_name",
    "sender_company",
]

# ── LinkedIn step data  (MCS-048 – MCS-064) ───────────────────────────────────

LINKEDIN_MESSAGES: Dict[str, str] = {
    "valid_connection": (
        "Hi {{first_name}}, I'd love to connect and share an exciting "
        "opportunity that might interest you."
    ),
    "blank":       "",
    "too_long":    "A" * 301,           # LinkedIn connection note limit is 300 chars
    "exactly_300": "A" * 300,
    "valid_inmail_subject": "Exciting opportunity — {{job_title}} role",
    "valid_inmail_body": (
        "Dear {{first_name}},\n\nI noticed your background in {{company}} and "
        "wanted to reach out about a role that might align well.\n\nBest,"
    ),
}

LINKEDIN_CHAR_LIMITS: Dict[str, int] = {
    "connection_note": 300,
    "message":         2000,
    "inmail_subject":  200,
    "inmail_body":     2000,
}

# ── SMS step data  (MCS-065 – MCS-070) ────────────────────────────────────────

SMS_MESSAGES: Dict[str, str] = {
    "valid":       "Hi {{first_name}}, we have a great role for you. Reply to learn more!",
    "blank":       "",
    "exactly_160": "A" * 160,
    "exceeds_160": "A" * 161,
    "with_merge":  "Hello {{first_name}}, {{company}} is hiring!",
}

SMS_CHAR_LIMIT = 160

# ── Task step data  (MCS-096 – MCS-106) ───────────────────────────────────────

TASK_DATA: List[Dict[str, Any]] = [
    {
        "id":          "valid",
        "title":       "Follow up by phone",
        "description": "Call the candidate to discuss the opportunity",
        "due_days":    2,
    },
    {
        "id":          "blank_title",
        "title":       "",
        "description": "No title provided",
        "due_days":    1,
        "expected_error": "Title cannot be blank",
    },
    {
        "id":          "long_title",
        "title":       "A" * 256,
        "description": "Title exceeds limit",
        "due_days":    1,
    },
]

# ── AIRA block data  (MCS-071 – MCS-095) ──────────────────────────────────────

AIRA_TONES: List[str] = [
    "Professional",
    "Friendly",
    "Persuasive",
    "Casual",
    "Formal",
]

AIRA_CONTEXT_SAMPLES: Dict[str, str] = {
    "recruiting":  "Recruiting for a senior software engineer role at a Series B startup",
    "sourcing":    "Reaching out to passive candidates with 5+ years of Python experience",
    "follow_up":   "Following up after an initial outreach message that was not replied to",
    "blank":       "",
}

AIRA_ENTITY_TYPES: List[str] = ["Candidate", "Company", "Job"]

# ── Step types available ───────────────────────────────────────────────────────

STEP_TYPES: List[str] = [
    "email",
    "linkedin_connection",
    "linkedin_message",
    "linkedin_inmail",
    "sms",
    "task",
    "manual_email",
]

# ── Step delays ────────────────────────────────────────────────────────────────

STEP_DELAYS: List[Dict[str, Any]] = [
    {"days": 0,  "unit": "days",  "id": "immediate"},
    {"days": 1,  "unit": "days",  "id": "one_day"},
    {"days": 3,  "unit": "days",  "id": "three_days"},
    {"days": 7,  "unit": "days",  "id": "one_week"},
    {"days": 14, "unit": "days",  "id": "two_weeks"},
]

# ── Branch conditions  (MCS-107 – MCS-115) ────────────────────────────────────

BRANCH_CONDITIONS: List[str] = [
    "Email Opened",
    "Email Clicked",
    "Responded",
    "Is a LinkedIn connection",
    "Meeting Booked",
]

# ──────────────────────────────────────────────────────────────────────────────
# 5. RECIPIENT TEST DATA
# ──────────────────────────────────────────────────────────────────────────────

RECIPIENT_NAMES: List[str] = [
    "John Doe",
    "Jane Smith",
    "Bob Johnson",
]

RECIPIENT_STATUSES: List[str] = [
    "In Progress",
    "Finished",
    "Responded",
    "Paused",
    "Error",
    "Unsubscribed",
]

# ──────────────────────────────────────────────────────────────────────────────
# 6. ERROR TYPES
# ──────────────────────────────────────────────────────────────────────────────

ERROR_TYPES: List[str] = [
    "Email Bounce",
    "Invalid Email",
    "LinkedIn Not Connected",
    "No Phone",
    "Mailbox Full",
    "Unsubscribed",
]

# ──────────────────────────────────────────────────────────────────────────────
# 7. FILTER / SEARCH VALUES
# ──────────────────────────────────────────────────────────────────────────────

SEQUENCE_STATUSES: List[str] = ["Draft", "Active", "Paused", "Completed"]

SEARCH_QUERIES: Dict[str, Any] = {
    "existing":     "QA Automation",
    "nonexistent":  "ZZZ_NONEXISTENT_SEQ_999",
    "partial":      "QA",
    "special_chars":"Outreach #1",
}

# ──────────────────────────────────────────────────────────────────────────────
# 8. EXPECTED UI TEXT CONSTANTS
# ──────────────────────────────────────────────────────────────────────────────

EXPECTED_TEXT: Dict[str, str] = {
    # Validation snackbar messages (shown via .status-message-popup-container)
    # Confirmed against live app DOM — these are the exact strings.
    "name_blank_error":         "Sequence name is required",   # MCS-004 / MCS-008
    "sender_required_error":    "Senders are required",        # MCS-009
    "subject_blank_error":      "Subject line cannot be blank",
    "task_title_blank_error":   "Title cannot be blank",
    "branch_condition_required":"Branch condition required",
    "at_least_one_step":        "At least one step is required",
    "at_least_one_recipient":   "At least one recipient is required",
    "launch_blocked":           "Cannot launch",

    # Empty states
    "no_sequences":     "Create Sequence",
    "no_recipients":    "No recipients added yet",
    "no_errors":        "No errors found",

    # Modal title
    "create_modal_title": "Create Sequence",

    # Table column headers (Sequence Table)
    "col_sequence_name":  "Sequence Name",
    "col_status":         "Status",
    "col_contacted":      "Contacted",
    "col_opened":         "Opened",
    "col_responded":      "Responded",
    "col_meeting_booked": "Meeting Booked",
    "col_sender":         "Sender",
    "col_owner":          "Owner",
    "col_launch_date":    "Launch Date",
    "col_actions":        "Actions",

    # Tab names
    "tab_overview":      "Overview",
    "tab_steps":         "Steps",
    "tab_settings":      "Settings",
    "tab_recipients":    "Recipients",
    "tab_errors":        "Errors",
    "tab_tasks":         "Tasks",
    "tab_manual_emails": "Manual Emails",
}

# ──────────────────────────────────────────────────────────────────────────────
# 9. PARAMETRIZE DATASETS
# ──────────────────────────────────────────────────────────────────────────────
# Ready-to-use lists for @pytest.mark.parametrize

# Name validation: (input_name, should_proceed, expected_error_fragment)
# Validation fires via snackbar (.status-message-popup-container) on Create click.
# error_fragment is checked against the snackbar text (case-insensitive substring).
NAME_VALIDATION_CASES: List[tuple] = [
    ("",      False, "name"),                                       # MCS-004  → "Sequence name is required"
    ("     ", False, "name"),                                       # MCS-008  → "Sequence name is required"
    ("A"*121, False, ""),                                           # MCS-005 (may be truncated by maxlength or rejected)
    ("A"*120, True,  ""),                                           # MCS-006 (valid)
    ("Outreach #1 – Q1 2025 (Tech & SaaS)!", True, ""),            # MCS-007 (valid special chars)
]

# Step type creation: (step_type_key, required_fields_to_fill)
STEP_TYPE_CASES: List[tuple] = [
    ("email",               {"subject": EMAIL_SUBJECTS["valid"], "body": EMAIL_BODIES["valid_plain"]}),
    ("linkedin_connection", {"message": LINKEDIN_MESSAGES["valid_connection"]}),
    ("linkedin_message",    {"message": LINKEDIN_MESSAGES["valid_connection"]}),
    ("sms",                 {"body": SMS_MESSAGES["valid"]}),
    ("task",                {"title": TASK_DATA[0]["title"]}),
]

# AIRA tone parametrize: (tone, should_generate_content)
AIRA_TONE_CASES: List[tuple] = [
    ("Professional", True),
    ("Friendly",     True),
    ("Persuasive",   True),
]

# Filter combinations: (status_value, expected_badge_label)
FILTER_CASES: List[tuple] = [
    ("Active",    "Active"),
    ("Draft",     "Draft"),
    ("Paused",    "Paused"),
    ("Completed", "Completed"),
    ("Archived",  "Archived"),
]

# Error action parametrize: (action, expect_row_removed)
ERROR_ACTION_CASES: List[tuple] = [
    ("retry",         False),
    ("dismiss",       True),
    ("mark_resolved", True),
]

# Bulk action parametrize for sequences list: (action, min_sequences_needed)
BULK_ACTION_CASES: List[tuple] = [
    ("pause",     2),
    ("duplicate", 1),
    ("delete",    1),
]

# ──────────────────────────────────────────────────────────────────────────────
# 10. TABLE COLUMN EXPECTATIONS
# ──────────────────────────────────────────────────────────────────────────────

# Sequences list table columns  (MCS-117)
EXPECTED_COLUMNS: List[str] = [
    "Sequence Name",
    "Status",
    "Contacted",
    "Opened",
    "Responded",
    "Meeting Booked",
    "Sender",
    "Owner",
    "Launch Date",
]

# Recipients tab columns  (MCS-196)
EXPECTED_RECIPIENT_COLUMNS: List[str] = [
    "Recipient",
    "Status",
    "Step",
    "Next Step",
    "Sender",
]

# Errors tab columns  (MCS-228)
EXPECTED_ERROR_COLUMNS: List[str] = [
    "Recipient Name",
    "Error Type",
    "Step",
    "Date",
]

# Alias — some tests import KNOWN_ERROR_TYPES instead of ERROR_TYPES
KNOWN_ERROR_TYPES: List[str] = ERROR_TYPES

# Email subjects / bodies — short aliases used by step-customization tests
EMAIL_SUBJECTS["simple"] = EMAIL_SUBJECTS["valid"]
EMAIL_BODIES["short"]    = EMAIL_BODIES["valid_plain"]

# SMS short alias
SMS_MESSAGES["short"] = SMS_MESSAGES["valid"]
