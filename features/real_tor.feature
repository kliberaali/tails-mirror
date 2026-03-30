@product @supports_real_tor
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

  @check_tor_leaks
  Scenario: Configuring WebTunnel with QR code
    When I configure some webtunnel bridges from a QR code in the Tor Connection Assistant in hide mode
    Then I wait until Tor is ready
    And available upgrades have been checked

  # It may look that this Scenario is in the wrong place, since it doesn't really use the real Tor network.
  # However, it actually depends on "I set Tails to run with real Tor network", because retrieving the list of
  # WebTunnel bridges needs @real_tor==true.
  Scenario: Typing WebTunnel pluggable transports directly
    When I configure some webtunnel bridges in the Tor Connection Assistant in hide mode without connecting
    # We could actually click to Connect to Tor, which would exercise a slightly different code path, but:
    #  - this would use the real tor network, on which we expect more problems, so let's avoid
    #  - "Configuring WebTunnel with QR code" is already testing webtunnel bridges
    # So let's not
    Then I can click the "Connect to Tor" button

  # Just like the previous Scenario, this doesn't actually rely on the real Tor network being functional,
  # but depends on "I set Tails to run with real Tor network"
  Scenario: Typing Snowflake pluggable transports directly
    When I configure some snowflake bridges in the Tor Connection Assistant in hide mode without connecting
    And I click "Connect to Tor"
    Then some real world bridges are eventually configured in torrc

  Scenario: Configuring Snowflake with QR code
    When I configure some snowflake bridges from a QR code in the Tor Connection Assistant in hide mode
    Then I wait until Tor is ready
    And available upgrades have been checked
    And OnionCircuits only show snowflake bridges
    # Ideally, we'd check that all traffic was routed through snowflake,
    # but that's pretty hard to do, so we currently don't:
    # And all Internet traffic has only flowed through snowflake or connectivity check service

