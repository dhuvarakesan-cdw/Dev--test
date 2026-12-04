Feature: FEAT-000 Foundation

  @FEAT-000 @FAC-001
  Scenario: The pilot serves its bundled entry and assets
    Given the pilot is serving the complete build in "frontend/dist" at "http://127.0.0.1:8000"
    When I request the pilot entry with GET /
    Then the response is 200 with media type "text/html"
    And the entry references at least one local bundled asset
    When I GET every local bundled asset referenced by the served entry at the same origin
    Then every asset response is 200 with the media type appropriate to that asset
    When I GET "/assets/foundation-missing.css", which is absent from the build
    Then the response is 404

  @FEAT-000 @FAC-002
  Scenario: Health is preview-only and the pilot entry is public
    Given the preview app is running at "http://127.0.0.1:8000" and the pilot is stopped
    When I GET /api/health on the preview app
    Then the response is 200 with media type "application/json" and JSON status "ok"
    Given I stop preview and start the pilot with a complete build at the same origin
    When I GET /api/health and /api/tasks on the pilot
    Then both responses are 404
    When I request the pilot entry with GET / without cookies or credentials and without following redirects
    Then the direct response is 200 with media type "text/html" and contains the built entry rather than a sign-in page

  @FEAT-000 @FAC-003 @manual
  Scenario: The pilot serves a retained build after a manual restart at the same origin
    Given the pilot is serving "frontend/dist" at "http://127.0.0.1:8000"
    And a distinct complete build is retained in "frontend/dist.previous"
    When I GET the current pilot entry and every local bundled asset referenced by that response
    Then the entry and assets return 200 and match the files in the current build
    When I manually stop the pilot, move the current build aside, and copy the entire retained build into "frontend/dist" without merging files
    And I restart the pilot with the same command and GET / at "http://127.0.0.1:8000"
    Then the entry response is 200 with media type "text/html" and matches the retained index
    When I GET every local bundled asset referenced by the newly served entry at the original origin
    Then every asset response is 200 with the appropriate media type and matches the corresponding retained file
