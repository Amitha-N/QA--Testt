Feature: Sequences
  As a Recruiter or Admin
  I want to create and manage outreach sequences
  So that I can automate and track candidate engagement across email, LinkedIn, SMS, and tasks

  Background:
    Given the user is logged in as a Recruiter
    And the user navigates to the Sequences module


  # ═══════════════════════════════════════════════════════════════════
  # SEQUENCE LIST / TABLE
  # ═══════════════════════════════════════════════════════════════════

  @smoke @regression @sequences @list
  Scenario: Empty state is shown when no sequences exist
    Given no sequences have been created yet
    Then the user should see an empty state message
    And a "Create Sequence" call-to-action button should be visible

  @regression @sequences @list
  Scenario Outline: Sequences can be filtered by status
    Given sequences with status "<status>" exist
    When the user filters the list by status "<status>"
    Then only sequences with status "<status>" should be displayed

    Examples:
      | status      |
      | Draft       |
      | In progress |
      | Paused      |
      | Completed   |
      | Archived    |
      | Scheduled   |

  @regression @sequences @list
  Scenario: User can search for a sequence by name
    Given a sequence named "Q3 Outreach" exists
    When the user searches for "Q3 Outreach"
    Then the sequence "Q3 Outreach" should appear in the results

  @regression @sequences @list @negative
  Scenario: Search returns no results for a non-existent sequence
    When the user searches for "SequenceThatDoesNotExist_XYZ"
    Then a "No results found" message should be displayed

  @regression @sequences @list
  Scenario: Clearing search restores the full sequences list
    Given the user has searched for "SomeSequence"
    When the user clears the search input
    Then the full sequences list should be displayed

  @regression @sequences @list
  Scenario Outline: Sequences table can be sorted by column
    When the user sorts the table by "<column>" in "<order>" order
    Then the sequences should be displayed in "<order>" order by "<column>"

    Examples:
      | column       | order      |
      | Name         | ascending  |
      | Name         | descending |
      | Created Date | ascending  |
      | Created Date | descending |

  @regression @sequences @list
  Scenario: User can navigate to a sequence detail page by clicking its name
    Given a sequence named "Engineering Pipeline" exists
    When the user clicks on the sequence name "Engineering Pipeline"
    Then the user should be on the sequence detail page for "Engineering Pipeline"

  @regression @sequences @list
  Scenario: User can duplicate a sequence
    Given a sequence named "Template Sequence" exists
    When the user selects the "Duplicate" action from the row menu for "Template Sequence"
    Then a new sequence named "Template Sequence" should appear in the list

  @regression @sequences @list @negative
  Scenario: Only draft sequences can be deleted
    Given an active sequence named "wsadf hgwef bweufeiw" exists
    When the user opens the row action menu for "wsadf hgwef bweufeiw"
    Then the "Delete" option should not be available

  @regression @sequences @list
  Scenario: User can delete a draft sequence
    Given a draft sequence named "Temp Draft" exists
    When the user selects the "Delete" action from the row menu for "Temp Draft"
    And the user confirms the deletion
    Then the sequence "Temp Draft" should no longer appear in the list

  @regression @sequences @list
  Scenario: User can bulk pause active sequences
    Given multiple active sequences are selected
    When the user applies the bulk "Pause" action
    Then all selected sequences should have status "Paused"

  @regression @sequences @list
  Scenario: User can bulk delete draft sequences
    Given multiple draft sequences are selected
    When the user applies the bulk "Delete" action
    And the user confirms the bulk deletion
    Then all selected sequences should be removed from the list

  @regression @sequences @list
  Scenario: Sequences list supports pagination
    Given more than one page of sequences exists
    When the user clicks the "Next" page button
    Then the next page of sequences should be displayed
    When the user clicks the "Previous" page button
    Then the first page of sequences should be displayed


  # ═══════════════════════════════════════════════════════════════════
  # SEQUENCE CREATION
  # ═══════════════════════════════════════════════════════════════════

  @smoke @regression @sequences @creation
  Scenario: Recruiter can open the Create Sequence modal
    When the user clicks the "Create Sequence" button
    Then the Create Sequence modal should be displayed
    And the Name, Sender, and Schedule fields should be visible

  @smoke @regression @sequences @creation
  Scenario: Recruiter creates a sequence with all required fields
    When the user clicks the "Create Sequence" button
    And the user enters the sequence name "Q4 Developer Outreach"
    And the user selects "danish@recruiterflow.com" as the sender
    And the user clicks "Create"
    Then the sequence "Q4 Developer Outreach" should be created successfully
    And the user should be redirected to the sequence detail page

  @regression @sequences @creation @negative
  Scenario: Sequence creation fails when name is blank
    When the user clicks the "Create Sequence" button
    And the user leaves the sequence name blank
    And the user selects a sender
    And the user clicks "Create"
    Then an error message "Name is required" should be displayed
    And the sequence should not be created

  @regression @sequences @creation @negative
  Scenario: Sequence creation fails when name contains only whitespace
    When the user clicks the "Create Sequence" button
    And the user enters the sequence name "     "
    And the user selects a sender
    And the user clicks "Create"
    Then an error message should be displayed indicating an invalid name

  @regression @sequences @creation @negative
  Scenario: Sequence name cannot exceed 120 characters
    When the user clicks the "Create Sequence" button
    And the user enters a sequence name of 121 characters
    Then the name field should enforce a maximum of 120 characters

  @regression @sequences @creation
  Scenario: Sequence name accepts special characters
    When the user clicks the "Create Sequence" button
    And the user enters the sequence name "Q3 Outreach – Senior Devs (2024)!"
    And the user selects a sender
    And the user clicks "Create"
    Then the sequence "Q3 Outreach – Senior Devs (2024)!" should be created successfully

  @regression @sequences @creation @negative
  Scenario: Sequence creation fails when no sender is selected
    When the user clicks the "Create Sequence" button
    And the user enters the sequence name "No Sender Sequence"
    And the user does not select a sender
    And the user clicks "Create"
    Then an error message "Senders are required" should be displayed

  @regression @sequences @creation
  Scenario: User can select multiple senders during sequence creation
    When the user clicks the "Create Sequence" button
    And the user enters the sequence name "Multi-Sender Campaign"
    And the user selects "danish@recruiterflow.com" as a sender
    And the user selects "admin@recruiterflow.com" as a sender
    And the user clicks "Create"
    Then the sequence "Multi-Sender Campaign" should be created with both senders

  @regression @sequences @creation
  Scenario: Default schedule is pre-selected when creating a sequence
    When the user clicks the "Create Sequence" button
    Then the schedule dropdown should show a default schedule

  @regression @sequences @creation
  Scenario: User can select a non-default schedule during sequence creation
    When the user clicks the "Create Sequence" button
    And the user enters the sequence name "Weekend Outreach"
    And the user selects a sender
    And the user selects the schedule "Naresh Test Schedule"
    And the user clicks "Create"
    Then the sequence should be created with the selected schedule

  @regression @sequences @creation
  Scenario: User can attach a job opening to a sequence
    When the user clicks the "Create Sequence" button
    And the user enters the sequence name "Job-Linked Sequence"
    And the user selects a sender
    And the user attaches the job opening "Senior Backend Engineer"
    And the user clicks "Create"
    Then the sequence should be created with the job "Senior Backend Engineer" attached

  @regression @sequences @creation
  Scenario: Dismissing the modal does not create a sequence
    When the user clicks the "Create Sequence" button
    And the user enters the sequence name "Abandoned Sequence"
    And the user closes the modal
    Then the sequence "Abandoned Sequence" should not appear in the list


  # ═══════════════════════════════════════════════════════════════════
  # SEQUENCE DETAIL PAGE & LIFECYCLE
  # ═══════════════════════════════════════════════════════════════════

  @smoke @regression @sequences @detail
  Scenario: Draft sequence detail page shows Steps, Settings, and Recipients tabs
    Given a draft sequence named "Draft Campaign" exists
    When the user opens the sequence "Draft Campaign"
    Then the tabs "Steps", "Settings", and "Recipients" should be visible
    And the "Errors" tab should not be visible

  @smoke @regression @sequences @detail
  Scenario: Active sequence detail page shows all tabs including Errors
    Given an active sequence named "Live Campaign" exists
    When the user opens the sequence "Live Campaign"
    Then the tabs "Overview", "Steps", "Settings", "Recipients", "Errors", and "Tasks" should be visible

  @regression @sequences @detail
  Scenario: User can navigate back to the sequences list via breadcrumb
    Given the user is on the sequence detail page for "Any Sequence"
    When the user clicks the "Sequences" breadcrumb
    Then the user should be redirected to the sequences list page

  @smoke @regression @sequences @detail @lifecycle
  Scenario: Recruiter can launch a sequence with steps and recipients
    Given a draft sequence "Ready to Launch" exists with at least one step and one recipient
    When the user clicks the "Launch" button
    And the user confirms the launch dialog
    Then the sequence status should change to "Active"

  @regression @sequences @detail @lifecycle @negative
  Scenario: Launch is blocked when sequence has no steps
    Given a draft sequence "Empty Steps" exists with no steps
    When the user clicks the "Launch" button
    Then a validation error should be displayed indicating steps are required

  @regression @sequences @detail @lifecycle @negative
  Scenario: Launch is blocked when sequence has no recipients
    Given a draft sequence "No Recipients" exists with steps but no recipients
    When the user clicks the "Launch" button
    Then a validation error should be displayed indicating recipients are required

  @regression @sequences @detail @lifecycle
  Scenario: Active sequence can be paused
    Given an active sequence "Running Campaign" exists
    When the user clicks the "Pause" button
    Then the sequence status should change to "Paused"

  @regression @sequences @detail @lifecycle
  Scenario: Paused sequence can be resumed
    Given a paused sequence "Paused Campaign" exists
    When the user clicks the "Resume" button
    Then the sequence status should change to "Active"

  @regression @sequences @detail @lifecycle
  Scenario: User can archive an active sequence
    Given an active sequence "Old Campaign" exists
    When the user selects "Archive" from the More Actions menu
    Then the sequence status should change to "Archived"

  @regression @sequences @detail
  Scenario: User can rename a sequence from the More Actions menu
    Given a sequence named "Old Name" exists
    When the user selects "Edit Name" from the More Actions menu
    And the user enters the new name "New Sequence Name"
    And the user saves the name
    Then the sequence header should display "New Sequence Name"

  @regression @sequences @detail @negative
  Scenario: Step editor is locked when sequence is active
    Given an active sequence "Active Steps" exists
    When the user opens the "Steps" tab
    Then the step editor should be in read-only mode
    And a message should indicate that editing is disabled while active


  # ═══════════════════════════════════════════════════════════════════
  # STEP CUSTOMIZATION
  # ═══════════════════════════════════════════════════════════════════

  @smoke @regression @sequences @steps @email
  Scenario: Recruiter can add and save an automated email step
    Given the user is on the Steps tab of a draft sequence
    When the user adds an "Automated Email" step
    And the user enters the subject "Exciting opportunity at {{company}}"
    And the user enters the email body "Hi {{first_name}}, I wanted to reach out about..."
    And the user saves the step
    Then the email step should appear on the sequence canvas

  @regression @sequences @steps @email @negative
  Scenario: Automated email step cannot be saved with a blank subject
    Given the user is adding an "Automated Email" step
    When the user leaves the subject field blank
    And the user attempts to save the step
    Then an error "Subject is required" should be displayed

  @regression @sequences @steps @email
  Scenario Outline: Recruiter can insert merge tags into email subject
    Given the user is adding an "Automated Email" step
    When the user inserts the merge tag "<merge_tag>" into the subject
    Then the subject field should contain "<merge_tag>"

    Examples:
      | merge_tag      |
      | {{first_name}} |
      | {{last_name}}  |
      | {{company}}    |
      | {{job_title}}  |

  @regression @sequences @steps @email
  Scenario: Recruiter can apply rich-text formatting to email body
    Given the user is adding an "Automated Email" step
    When the user types text in the email body
    And the user applies "bold" formatting
    And the user applies "italic" formatting
    And the user inserts a hyperlink
    Then the formatted text should appear correctly in the email body preview

  @regression @sequences @steps @manual-email
  Scenario: Recruiter can add a manual email step with a task title
    Given the user is on the Steps tab of a draft sequence
    When the user adds a "Manual Email" step
    And the user enters the task title "Send personalised intro email"
    And the user saves the step
    Then the manual email step should appear on the sequence canvas

  @regression @sequences @steps @manual-email @negative
  Scenario: Manual email step cannot be saved without a task title
    Given the user is adding a "Manual Email" step
    When the user leaves the task title blank
    And the user attempts to save the step
    Then an error indicating the task title is required should be displayed

  @regression @sequences @steps @task
  Scenario: Recruiter can add a task step with due date and assignee
    Given the user is on the Steps tab of a draft sequence
    When the user adds a "Task" step
    And the user enters the task title "Follow up call"
    And the user sets the due date offset to 3 days
    And the user assigns the task to a team member
    And the user saves the step
    Then the task step should appear on the sequence canvas

  @regression @sequences @steps @task @negative
  Scenario: Task step cannot be saved with a blank title
    Given the user is adding a "Task" step
    When the user leaves the task title blank
    And the user attempts to save the step
    Then an error "Task title is required" should be displayed

  @regression @sequences @steps @task
  Scenario: Cancelling task step edit discards changes
    Given the user is editing a "Task" step
    When the user changes the task title to "Modified Title"
    And the user clicks "Cancel"
    Then the original task title should be displayed on the canvas

  @smoke @regression @sequences @steps @sms
  Scenario: Recruiter can add an SMS step with a message body
    Given the user is on the Steps tab of a draft sequence
    When the user adds an "SMS" step
    And the user enters the SMS body "Hi {{first_name}}, quick question about your background!"
    And the user saves the step
    Then the SMS step should appear on the sequence canvas

  @regression @sequences @steps @sms @negative
  Scenario: SMS step cannot be saved with a blank body
    Given the user is adding an "SMS" step
    When the user leaves the SMS body blank
    And the user attempts to save the step
    Then an error indicating the SMS body is required should be displayed

  @regression @sequences @steps @sms
  Scenario: SMS step shows a multi-message warning when body exceeds 160 characters
    Given the user is adding an "SMS" step
    When the user enters an SMS body of 161 characters
    Then a multi-message warning indicator should be displayed

  @regression @sequences @steps @linkedin
  Scenario: LinkedIn connection note cannot exceed 300 characters
    Given the user is adding a "LinkedIn Connection Request" step
    When the user enters a connection note of 301 characters
    Then an error indicating the 300 character limit should be displayed

  @regression @sequences @steps @linkedin @negative
  Scenario: LinkedIn InMail step cannot be saved without a subject
    Given the user is adding a "LinkedIn InMail" step
    When the user leaves the subject blank
    And the user attempts to save the step
    Then an error "Subject is required" should be displayed

  @regression @sequences @steps @aira
  Scenario Outline: AIRA generates email content with different tone options
    Given the user is editing an "Automated Email" step
    And the user opens the AIRA content generation panel
    When the user selects the tone "<tone>"
    And the user clicks "Generate"
    Then non-empty generated content should appear in the AIRA output panel

    Examples:
      | tone        |
      | Professional |
      | Friendly    |
      | Persuasive  |
      | Casual      |

  @regression @sequences @steps @aira
  Scenario: AIRA generated content can be inserted into the email body
    Given the user has generated AIRA content for an email step
    When the user clicks "Insert"
    Then the generated content should appear in the email body editor

  @regression @sequences @steps @aira
  Scenario: AIRA regenerate produces different output
    Given the user has generated AIRA content
    When the user clicks "Regenerate"
    Then the new AIRA output should differ from the previous output

  @regression @sequences @steps @aira @negative
  Scenario: AIRA returns an error when prompt exceeds the character limit
    Given the user is editing an "Automated Email" step
    And the user opens the AIRA content generation panel
    When the user enters a prompt exceeding 2000 characters
    Then an error indicating the character limit should be displayed

  @regression @sequences @steps @aira
  Scenario: AIRA reset clears the generated output
    Given the user has generated AIRA content
    When the user clicks "Reset"
    Then the AIRA output panel should be cleared


  # ═══════════════════════════════════════════════════════════════════
  # RECIPIENTS TAB
  # ═══════════════════════════════════════════════════════════════════

  @smoke @regression @sequences @recipients
  Scenario: Recipients tab shows empty state for a new sequence
    Given the user is on the Recipients tab of a new draft sequence
    Then an empty state message should be displayed
    And the recipient count should be 0

  @smoke @regression @sequences @recipients
  Scenario: Recruiter can add a recipient to a sequence
    Given the user is on the Recipients tab
    When the user clicks "Add Recipients"
    And the user searches for and selects the candidate "Jane Doe"
    Then the recipient count should increase by 1
    And "Jane Doe" should appear in the recipients table

  @regression @sequences @recipients
  Scenario: Recruiter can search for a recipient by name
    Given the Recipients tab contains recipients
    When the user searches for recipient "John Smith"
    Then only "John Smith" should appear in the recipients table

  @regression @sequences @recipients @negative
  Scenario: Recipients search returns no results for an unknown name
    When the user searches for recipient "UnknownCandidate_XYZ"
    Then a "No results" message should be displayed in the recipients table

  @regression @sequences @recipients
  Scenario Outline: Recipients can be filtered by status
    Given the Recipients tab contains recipients with various statuses
    When the user filters recipients by status "<status>"
    Then only recipients with status "<status>" should be displayed

    Examples:
      | status      |
      | Pending     |
      | In Progress |
      | Completed   |
      | Paused      |

  @regression @sequences @recipients
  Scenario: Recruiter can remove a recipient via row action
    Given the Recipients tab contains recipient "Alex Johnson"
    When the user selects "Remove" from the row action menu for "Alex Johnson"
    Then the recipient count should decrease by 1
    And "Alex Johnson" should no longer appear in the recipients table

  @regression @sequences @recipients
  Scenario: Recruiter can pause and resume a recipient
    Given the Recipients tab contains an in-progress recipient "Sam Lee"
    When the user selects "Pause" from the row action menu for "Sam Lee"
    Then "Sam Lee" should have status "Paused"
    When the user selects "Resume" from the row action menu for "Sam Lee"
    Then "Sam Lee" should have status "In Progress"

  @regression @sequences @recipients
  Scenario: Recruiter can bulk pause all recipients
    Given multiple recipients are selected in the Recipients tab
    When the user applies the bulk "Pause" action
    Then all selected recipients should have status "Paused"

  @regression @sequences @recipients
  Scenario: Recruiter can bulk remove recipients
    Given multiple recipients are selected in the Recipients tab
    When the user applies the bulk "Remove" action
    And the user confirms the removal
    Then all selected recipients should be removed from the sequence

  @regression @sequences @recipients
  Scenario: Recruiter can export the recipients list
    Given the Recipients tab contains recipients
    When the user clicks the "Export" button
    Then a file download should be triggered

  @regression @sequences @recipients
  Scenario: Recipients tab supports pagination
    Given the Recipients tab has more than one page of recipients
    When the user navigates to the next page
    Then the next page of recipients should be displayed


  # ═══════════════════════════════════════════════════════════════════
  # SETTINGS TAB
  # ═══════════════════════════════════════════════════════════════════

  @smoke @regression @sequences @settings
  Scenario: Settings tab displays all configuration sections
    Given the user is on the Settings tab of a sequence
    Then the following sections should be visible
      | Section          |
      | Sequence Name    |
      | Senders          |
      | Schedule         |
      | Advanced         |

  @regression @sequences @settings
  Scenario: Recruiter can rename a sequence from the Settings tab
    Given the user is on the Settings tab of sequence "Old Name Sequence"
    When the user updates the sequence name to "Renamed Sequence"
    And the user saves the settings
    Then the sequence header should display "Renamed Sequence"

  @regression @sequences @settings
  Scenario: Recruiter can add a secondary sender in Settings
    Given the user is on the Settings tab of a sequence with one sender
    When the user adds "recruiter2@recruiterflow.com" as an additional sender
    And the user saves the settings
    Then both senders should be listed in the Settings tab

  @regression @sequences @settings @negative
  Scenario: Last remaining sender cannot be removed from Settings
    Given the user is on the Settings tab of a sequence with only one sender
    When the user attempts to remove the only sender
    Then an error "At least one sender is required" should be displayed
    And the sender should remain assigned

  @regression @sequences @settings
  Scenario: Sender priority order can be reordered and persisted
    Given the user is on the Settings tab of a sequence with multiple senders
    When the user moves the second sender to the first position
    And the user saves the settings
    And the user refreshes the page
    Then the sender order should remain as saved

  @regression @sequences @settings
  Scenario: Recruiter can enable the opt-out link toggle
    Given the user is on the Settings tab
    When the user enables the "Opt-out Link" toggle
    And the user saves the settings
    Then the opt-out link setting should persist after a page refresh

  @regression @sequences @settings
  Scenario: Recruiter can enable the unsubscribe link toggle
    Given the user is on the Settings tab
    When the user enables the "Unsubscribe Link" toggle
    And the user saves the settings
    Then the unsubscribe link setting should persist after a page refresh

  @regression @sequences @settings @negative
  Scenario: Settings cannot be saved without at least one sender
    Given the user is on the Settings tab with only one sender
    When the user removes the sender
    And the user clicks "Save"
    Then an error "At least one sender is required" should be displayed
    And the settings should not be saved


  # ═══════════════════════════════════════════════════════════════════
  # ERRORS TAB
  # ═══════════════════════════════════════════════════════════════════

  @regression @sequences @errors
  Scenario: Errors tab shows empty state when no errors exist
    Given an active sequence with no delivery errors exists
    When the user opens the "Errors" tab
    Then an empty state message should be displayed

  @regression @sequences @errors
  Scenario: Errors tab displays required columns
    Given an active sequence with errors exists
    When the user opens the "Errors" tab
    Then the errors table should display the following columns
      | Column     |
      | Recipient  |
      | Error Type |
      | Step       |
      | Date       |

  @regression @sequences @errors
  Scenario Outline: Error rows display the correct error type
    Given an active sequence has a "<error_type>" error
    When the user opens the "Errors" tab
    Then a row with error type "<error_type>" should be visible

    Examples:
      | error_type              |
      | Email Bounce            |
      | Invalid Email           |
      | LinkedIn Not Connected  |
      | Mailbox Full            |
      | No Phone                |

  @regression @sequences @errors
  Scenario: Clicking an error row opens the detail panel
    Given the Errors tab contains at least one error
    When the user clicks on an error row
    Then a detail panel should open showing
      | Field            |
      | Recipient Name   |
      | Error Type       |
      | Step Name        |
      | Timestamp        |
      | Error Description|

  @regression @sequences @errors
  Scenario: Recruiter can retry an individual error
    Given the Errors tab contains an error for "email.bounce@example.com"
    When the user selects "Retry" from the row action menu for that error
    Then the error should be removed from the errors table

  @regression @sequences @errors
  Scenario: Recruiter can dismiss an error with confirmation
    Given the Errors tab contains at least one error
    When the user selects "Dismiss" from the row action menu
    Then a confirmation dialog should appear
    When the user confirms the dismissal
    Then the error row should be removed from the table

  @regression @sequences @errors
  Scenario: Cancelling the dismiss confirmation does not remove the error
    Given the Errors tab contains at least one error
    When the user selects "Dismiss" from the row action menu
    And the user cancels the confirmation dialog
    Then the error row should remain in the table

  @regression @sequences @errors
  Scenario: Recruiter can mark an error as resolved
    Given the Errors tab contains at least one error
    When the user selects "Mark Resolved" from the row action menu
    Then the error should be removed from the errors table

  @regression @sequences @errors
  Scenario Outline: Errors tab can be filtered by error type
    Given the Errors tab contains multiple error types
    When the user filters errors by "<error_type>"
    Then only errors of type "<error_type>" should be displayed

    Examples:
      | error_type             |
      | Email Bounce           |
      | Invalid Email          |
      | LinkedIn Not Connected |
      | Mailbox Full           |

  @regression @sequences @errors
  Scenario: Recruiter can bulk retry all errors
    Given multiple error rows are selected in the Errors tab
    When the user applies the bulk "Retry" action
    Then all selected errors should be removed from the table

  @regression @sequences @errors
  Scenario: Recruiter can bulk dismiss errors with confirmation
    Given multiple error rows are selected in the Errors tab
    When the user applies the bulk "Dismiss" action
    And the user confirms the bulk dismissal
    Then all selected error rows should be removed from the table

  @regression @sequences @errors
  Scenario: Errors tab badge count matches the number of errors in the table
    Given the Errors tab contains errors
    Then the badge count on the "Errors" tab should match the number of rows in the errors table

  @regression @sequences @errors
  Scenario: Errors tab supports pagination with navigation controls
    Given the Errors tab has more than one page of errors
    When the user navigates to the next page
    Then the next page of errors should be displayed
    When the user is on the last page
    Then the "Next" page button should be disabled


  # ═══════════════════════════════════════════════════════════════════
  # BRANCHING
  # ═══════════════════════════════════════════════════════════════════

  @regression @sequences @branching
  Scenario: Recruiter can add a branch node between steps
    Given the user is on the Steps tab with at least one step added
    When the user adds a branch node after the first step
    Then a branch node should appear on the sequence canvas

  @regression @sequences @branching @negative
  Scenario: Sequence cannot be launched if a branch has no condition set
    Given a sequence with a branch node that has no condition configured
    When the user clicks the "Launch" button
    Then a validation error should be displayed indicating branch conditions are incomplete

  @regression @sequences @branching
  Scenario Outline: Recruiter can configure a branch condition
    Given the user has added a branch node to the sequence
    When the user sets the branch condition to "<condition>"
    And the user saves the branch configuration
    Then the branch node on the canvas should display "<condition>"

    Examples:
      | condition       |
      | Email Opened    |
      | Email Replied   |
      | Link Clicked    |
      | Email Bounced   |

  @regression @sequences @branching
  Scenario: Branch node displays YES and NO paths on the canvas
    Given a branch node with a configured condition exists
    Then a "YES" path step should be visible on the canvas
    And a "NO" path step should be visible on the canvas

  @regression @sequences @branching
  Scenario: Deleting a branch node removes both paths from the canvas
    Given a branch node with YES and NO path steps exists
    When the user deletes the branch node
    Then the branch node and both paths should be removed from the canvas
