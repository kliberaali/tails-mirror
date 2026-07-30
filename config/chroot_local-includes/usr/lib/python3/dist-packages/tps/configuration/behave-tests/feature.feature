@tags: @requires_mountpoint @requires_mock_service
Feature: Persistent Storage Features
  Test the activation of Persistent Storage features.

  Background:
    Given an unlocked Persistent Storage with an empty config file

    Scenario: Activating a feature with bind mounts
      Given a feature with bind mounts
      When the feature is activated
      Then the feature is active
      And the bind mounts are active

    Scenario: Activating a feature with inconsistent state
      Given a feature with bind mounts
      And the feature is not active
      And the bind mounts are not active
      But the feature is enabled in the config file
      When the feature is activated
      Then the feature is active
      And the bind mounts are active

    Scenario: Deactivating a feature with inconsistent state
      Given a feature with bind mounts
      And the feature is active
      And the bind mounts are active
      But the feature is not enabled in the config file
      When the feature is deactivated
      Then the feature is not active
      And the bind mounts are not active

    Scenario: Deleting a feature
      Given a feature with a bind mount
      And the feature is not active
      And the source directory exists
      And the source directory contains a file owned by amnesia
      When the feature is deleted
      Then the source directory does not exist

    Scenario: Dconf feature HasData is false when the conf file is absent
      Given a dconf feature
      When the feature state is refreshed
      Then the feature has no data

    Scenario: Dconf feature HasData is true when the conf file is non-empty
      Given a dconf feature
      And the dconf conf file exists and is non-empty
      When the feature state is refreshed
      Then the feature has data

    Scenario: Dconf feature HasData is false when the conf file exists but is empty
      Given a dconf feature
      And the dconf conf file exists but is empty
      When the feature state is refreshed
      Then the feature has no data

    Scenario: Dconf feature IsActive mirrors IsEnabled when the feature is disabled
      Given a dconf feature
      And the dconf feature is disabled
      When the dconf feature active state is refreshed
      Then the feature is not active

    Scenario: Dconf feature IsActive mirrors IsEnabled when the feature is enabled
      Given a dconf feature
      And the dconf feature is enabled
      When the dconf feature active state is refreshed
      Then the feature is active

    Scenario: Deleting a dconf feature removes the conf file
      Given a dconf feature
      And the dconf conf file exists and is non-empty
      When the feature state is refreshed
      Then the feature has data
      When the feature is deleted
      Then the feature has no data
      And no dconf conf file exists

    Scenario: A leftover from an interrupted dump counts as data
      Given a dconf feature
      And an interrupted dump left a temporary file behind
      When the feature state is refreshed
      Then the feature has data

    Scenario: Deleting a dconf feature removes the leftover of an interrupted dump
      Given a dconf feature
      And the dconf conf file exists and is non-empty
      And an interrupted dump left a temporary file behind
      When the feature is deleted
      Then the feature has no data
      And no dconf conf file exists
      And no leftover of an interrupted dump exists

    Scenario: Dconf feature with several conf files has data when any is non-empty
      Given a dconf feature with several conf files
      And the second dconf conf file exists and is non-empty
      When the feature state is refreshed
      Then the feature has data

    Scenario: Deleting a dconf feature removes all of its conf files
      Given a dconf feature with several conf files
      And the dconf conf file exists and is non-empty
      And the second dconf conf file exists and is non-empty
      When the feature is deleted
      Then the feature has no data
      And no dconf conf file exists

    Scenario: Deleting an active dconf feature fails
      Given a dconf feature
      And the dconf feature is enabled
      Then deleting the feature fails with a FailedPreconditionError

    Scenario: Deleting an active dconf feature fails even with stale cached state
      Given a dconf feature
      And the dconf feature is enabled
      And the cached feature state is stale
      Then deleting the feature fails with a FailedPreconditionError

    Scenario: Deactivating a dconf feature stops the handler before resetting dconf
      Given a dconf feature
      And the dconf feature is enabled
      When the dconf feature is deactivated, recording when the hooks ran
      Then the enabled marker was already gone when the hooks ran

    Scenario: A dconf feature is not recorded in the config file
      Given a dconf feature
      When the dconf feature is activated and deactivated
      Then the config file was left alone

    Scenario: Activating a dconf feature starts the handler only once its hooks have run
      Given a dconf feature
      When the dconf feature is activated, recording when the hooks ran
      Then the enabled marker was not there yet when the hooks ran
      And the dconf feature is enabled

    Scenario: A dconf feature whose activation hooks fail is not left enabled
      Given a dconf feature
      When activating the dconf feature fails in its hooks
      Then the dconf feature is not enabled
