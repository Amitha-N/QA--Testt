Feature: User Login
  As a registered RecruiterFlow user
  I want to log in to the application
  So that I can access my recruitment pipeline

  Background:
    Given the user is on the RecruiterFlow home page

  # ──────────────────────────────────────────────
  # Negative / Validation Scenarios
  # ──────────────────────────────────────────────

  @regression @login
  Scenario Outline: Login fails with invalid credentials
    When the user clicks the Sign In button
    And the user enters email "<email>"
    And the user enters password "<password>"
    And the user submits the login form
    Then the user should see a login error message

    Examples:
      | email                       | password         |
      | danish@recruiterflow.com    | WrongPass@999    |
      | notregistered@example.com   | Test@12345       |
      | invalid-email-format        | Test@12345       |

  @regression @login
  Scenario: Login fails when email is blank
    When the user clicks the Sign In button
    And the user enters email ""
    And the user enters password "Test@12345"
    And the user submits the login form
    Then the login form should show a validation error

  @regression @login
  Scenario: Login fails when password is blank
    When the user clicks the Sign In button
    And the user enters email "danish@recruiterflow.com"
    And the user enters password ""
    And the user submits the login form
    Then the login form should show a validation error

  @regression @login
  Scenario: Login fails when both fields are blank
    When the user clicks the Sign In button
    And the user enters email ""
    And the user enters password ""
    And the user submits the login form
    Then the login form should show a validation error

  # ──────────────────────────────────────────────
  # Happy Path
  # ──────────────────────────────────────────────

  @smoke @login
  Scenario: Successful login with valid credentials
    When the user clicks the Sign In button
    And the user enters email "danish@recruiterflow.com"
    And the user enters password "Test@12345"
    And the user submits the login form
    Then the user should be logged in successfully

  @smoke @login
  Scenario: Successful logout after login
    Given the user is logged in as "danish@recruiterflow.com" with password "Test@12345"
    When the user clicks the logout button
    Then the user should be redirected to the home page
