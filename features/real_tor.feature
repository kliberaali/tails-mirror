@product
Feature: Using Pluggable Transports to connect to Tor (real Tor testing)
  As a Tails user
  I want to circumvent censorship of Tor by using Pluggable Transports
  And avoid connecting directly to the Tor Network

  Background:
    Given a computer
    And I set Tails to run with real Tor network
    And I start the computer
    And the computer boots Tails
    # Let's be sure WebTunnel bridges work with a clock East of UTC
    And I bump the system time with "+8 hours +15 minutes"
    And I log in to a new session
    And all notifications have disappeared
    When the network is plugged
    Then the Tor Connection Assistant autostarts

  @supports_real_tor @check_tor_leaks
  Scenario: Configuring WebTunnel with QR code
    When I configure some webtunnel bridges from a QR code in the Tor Connection Assistant in hide mode
    Then I wait until Tor is ready
    And available upgrades have been checked

  Scenario: Typing WebTunnel pluggable transports directly
    When I configure some webtunnel bridges in the Tor Connection Assistant in hide mode without connecting
    # We could actually click to Connect to Tor, which would exercise a slightly different code path, but:
    #  - this would use the real tor network, on which we expect more problems, so let's avoid
    #  - "Configuring WebTunnel with QR code" is already testing webtunnel bridges
    # So let's not
    Then I can click the "Connect to Tor" button

  @supports_real_tor
  Scenario: Snowflake
    # TODO: Once we can actually choose to use Snowflake in the UI,
    # replace the first 2 non-comment lines of this scenario with:
    #
    # When I choose to use Snowflake in the Tor Connection Assistant in easy mode
    Given Snowflake is the only default bridge
    When I configure the default bridges in the Tor Connection Assistant
    Then I wait until Tor is ready
    And tca.conf includes the configured bridges
    And available upgrades have been checked
    And OnionCircuits only show snowflake bridges
    # Ideally, we'd check that all traffic was routed through snowflake,
    # but that's pretty hard to do, so we currently don't:
    # And all Internet traffic has only flowed through snowflake or connectivity check service

