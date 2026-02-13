@source
Feature: Known failures

  Scenario: This passes
    Given some stuff
    When I do stuff
    Then I get good stuff

  Scenario: This fails with an unknown failure
    Given some stuff
    When I do some other stuff
    Then I get an unknown failure
    And I do not get good stuff    

  Scenario: This fails with an known failure
    Given some stuff
    When I do some other stuff
    Then I get a known failure for issue #12345
    And I do not get good stuff    
