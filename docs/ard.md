# Architecture Requirements Document (ARD)

## Document Metadata

- **Product/Application:** Simple Todo Application
- **Document ID:** ARD-TODO
- **Version:** TBD — ARC-OQ-001
- **Status:** Draft
- **Architecture Owner:** TBD — ARC-OQ-001
- **Contributors:** TBD — ARC-OQ-001
- **Last Updated:** TBD — ARC-OQ-001
- **Reference PRD:** `PRD.md`

---

## 1. Architecture Summary

A React application manages a single personal task list in the pilot browser. A loopback-only FastAPI process serves the production React build but never reads, writes, or receives task data. One versioned `localStorage` record preserves task titles, completion states, and creation order across refreshes and reopening in the same browser profile.

The architecture serves one person, one device, and one active app tab. The pilot tests whether the user can create and find a sample task without help; it does not test demand for a business-wide task manager.

## 2. Architecture Drivers

- PRD-FR-001 — Create an active task from a nonblank title; reject blank or whitespace-only submissions with feedback.
- PRD-FR-002 — Show active and completed tasks in one newest-first list with distinguishable completion status.
- PRD-FR-003 — Edit either kind of task without changing its status or list position.
- PRD-FR-004 — Complete or reopen a task without removing, duplicating, or reordering it.
- PRD-NFR-001 — Preserve task data in the same browser profile without sign-in or task-data transmission.
- CON-001 — Limit the prototype to one person using one browser on one device.
- CON-002 — Do not require an account or use server-side task storage.
- CON-003 — Use sample tasks only during the walkthrough, with no real business or personal information.
- CON-004 — No deadline, budget cap, or technology was fixed in the PRD; React and FastAPI are mandated for this architecture.

## 3. Architecture Principles

1. Keep task data inside the browser; the server delivers files, not task functionality.
2. Report a mutation as saved only after the browser storage write succeeds. Never replace unreadable data with an empty list automatically.
3. Reuse established repository and platform patterns where appropriate.
4. Keep presentation, orchestration, domain, integration, and persistence concerns separated.

## 4. System Context

### 4.1 Actors

- **Pilot user (PERSONA-001)** — Creates, views, edits, completes, and reopens sample tasks in the designated browser profile.
- **Pilot operator** — Starts and rolls back builds, checks local diagnostics, and clears the app's site data after the walkthrough.
- **Pilot observer** — Records whether the participant creates and finds a sample task without hints or intervention. No in-app tracking is needed.

### 4.2 External Systems

| ID | System | Purpose | Interface | Owner |
|---|---|---|---|---|
| EXT-001 | Pilot web browser and designated profile | Runs React and provides origin-scoped persistent storage | Browser Web Storage API; HTTP requests for app files | Browser vendor maintains the runtime; pilot operator manages the profile |

There are no external service integrations at runtime. Dependency scanning and SBOM generation are build-time activities, not app integrations.

## 5. Technology Stack

| Layer | Technology | Version/Constraint | Rationale |
|---|---|---|---|
| Frontend | React | Use the repository-supported React stack | Mandated frontend stack; runs the entire task workflow in the browser. |
| Backend | FastAPI | Use the repository-supported FastAPI stack | Mandated backend stack; serves the React build without a task API. |
| Data | Browser `localStorage` | One versioned task-list record for the fixed pilot origin | Persists the list without an account, database, or network write. |
| Hosting | Pilot device | FastAPI over HTTP on a fixed loopback host and port; exact URL TBD in ARC-OQ-003 | Serves the build on the pilot device and preserves the storage origin when builds change. |

## 6. Logical Architecture

### 6.1 Components

#### COMP-001 — React Task List UI

- **Responsibility:** Render the list, provide create/edit and completion controls, and show validation and storage feedback.
- **Inputs:** User actions and task state from COMP-002.
- **Outputs:** Task operation requests to COMP-002 and visible task or error states to the user.
- **Dependencies:** React and COMP-002.
- **Repository Area:** `TBD` — ARC-OQ-002.

#### COMP-002 — Browser Task Logic

- **Responsibility:** Validate proposed changes, enforce newest-first ordering and stable task identity, and publish changes only after persistence succeeds.
- **Inputs:** Task operations from COMP-001 and loaded data or storage outcomes from COMP-003.
- **Outputs:** Committed list state, validation feedback, and recoverable or blocking error state.
- **Dependencies:** COMP-003; no server dependency for task operations.
- **Repository Area:** `TBD` — ARC-OQ-002.

#### COMP-003 — Browser Storage Adapter

- **Responsibility:** Read, validate, serialize, and write the versioned task-list record. Distinguish an absent record from an unreadable or unsupported record.
- **Inputs:** Startup read request and candidate list snapshots from COMP-002.
- **Outputs:** Validated saved data, an absent-record result, or a storage error.
- **Dependencies:** EXT-001 and DATA-001.
- **Repository Area:** `TBD` — ARC-OQ-002.

#### COMP-004 — FastAPI Static Host

- **Responsibility:** Serve the React entry document and bundled assets on loopback. It contains no task handlers or task persistence code.
- **Inputs:** HTTP requests for the app document and bundled assets.
- **Outputs:** Static file responses or HTTP errors.
- **Dependencies:** Built React artifacts and the local FastAPI runtime.
- **Repository Area:** `TBD` — ARC-OQ-002.

### 6.2 Data Flow

1. The browser requests the React document and assets from COMP-004 over ARD-API-001. These requests carry no task data.
2. On startup, COMP-002 asks COMP-003 to read DATA-001. An absent record starts an empty list; an unreadable or unsupported record blocks changes and triggers recovery guidance without overwriting the record.
3. COMP-001 sends user actions to COMP-002. Creation adds a new active task at the head of the list. Edits change only the title; completion and reopening change only the completion state.
4. COMP-002 submits a candidate snapshot to COMP-003. A successful write updates the visible list without reloading the page. A failed write leaves the last saved list visible and lets the user retry the requested change.
5. Refreshing or reopening the fixed URL in the same profile repeats the read and restores the saved titles, statuses, and order. No task operation calls FastAPI.

## 7. Architecture Decisions

### ARD-DEC-001 — Serve the React Build From Loopback FastAPI

- **Status:** Accepted
- **Related Requirements:** PRD-NFR-001

**Decision**

Serve the React production build through FastAPI on the pilot device at a fixed loopback HTTP origin. Expose no task API.

**Rationale**

The pilot needs local app delivery and a stable browser storage origin, not remotely hosted services or server-side task processing.

**Consequences**

- The operator starts FastAPI to load or reopen the app. Once loaded, task operations use only browser-local components.
- Changing the scheme, host, or port changes the storage origin and can make the saved list appear missing.

**Alternatives Considered**

- Managed HTTPS hosting or separate static and FastAPI deployments; not selected because they add hosting dependencies without helping the one-device walkthrough.

### ARD-DEC-002 — Keep One Versioned Browser Record

- **Status:** Accepted
- **Related Requirements:** PRD-FR-001, PRD-FR-002, PRD-FR-003, PRD-FR-004, PRD-NFR-001

**Decision**

Store the full newest-first list in one versioned `localStorage` record. Support one active app tab and document this limitation. The operator manually clears the app's site data after the observed walkthrough.

**Rationale**

A single record is sufficient for the pilot and keeps persistence and cleanup within the designated browser profile.

**Consequences**

- Each mutation writes the full record. Cross-tab locking and synchronization are not provided.
- Clearing site data removes the list. No backup or sync is provided.

**Alternatives Considered**

- IndexedDB with one record per task; not selected because the pilot does not need indexed queries or separate task records.
- Coordinated writable and read-only tabs; not selected because the pilot uses one active tab.

### ARD-DEC-003 — Preserve the Last Saved State on Storage Failure

- **Status:** Accepted
- **Related Requirements:** PRD-FR-001, PRD-FR-003, PRD-FR-004, PRD-NFR-001

**Decision**

Block changes and show recovery guidance when saved data cannot be read. On a write failure, show an error, preserve the last saved list, and allow an explicit retry.

**Rationale**

The user must be able to tell the difference between a saved change and a failed attempt. An unreadable record must not be silently replaced.

**Consequences**

- The UI handles read and write failures differently and cannot report a failed mutation as successful.
- Retrying a failed create must result in at most one task for that attempted operation.

**Alternatives Considered**

- Block all changes after either failure until a successful reload; not selected because a write can be retried without discarding the last known saved list.

### ARD-DEC-004 — Isolate the Pilot and Roll Back at the Same Origin

- **Status:** Accepted
- **Related Requirements:** PRD-NFR-001

**Decision**

Use a dedicated pilot browser profile and fixed loopback URL. Track the host and port in the repository, document one start command, and retain the previous build for a manual swap and restart at the same URL. Do not use infrastructure-as-code tooling.

**Rationale**

The profile separates pilot data from development and testing. Retaining the origin keeps browser storage in place across build swaps.

**Consequences**

- The operator performs and verifies rollback manually. Swapping builds does not restore or roll back browser data.
- An older build must not overwrite a record it cannot read; rollback schema compatibility remains open in ARC-OQ-005.

**Alternatives Considered**

- Isolate only by environment URL or use a build-selection launcher; not selected in favor of a dedicated profile and a documented manual swap.

### ARD-DEC-005 — Use Loopback and Local Diagnostics Only

- **Status:** Accepted
- **Related Requirements:** PRD-NFR-001

**Decision**

Use HTTP bound to loopback and native browser storage without app-level encryption. Show storage errors in the UI and keep only FastAPI startup and server errors in the local console. Disable access logging, remote telemetry, and automated alerts.

**Rationale**

The pilot handles sample data on one device and needs enough feedback to diagnose startup and storage failures without collecting task data.

**Consequences**

- Loopback limits network reachability but does not authenticate local users or processes. Browser profile and device access remain outside app control.
- The operator must inspect the UI and local console to diagnose failures.

**Alternatives Considered**

- Local HTTPS, a mandatory full-disk encryption control, or sanitized access logs; not selected for this sample-data pilot.

### ARD-DEC-006 — Verify Every Must Criterion Before Release

- **Status:** Accepted
- **Related Requirements:** PRD-FR-001, PRD-FR-002, PRD-FR-003, PRD-FR-004, PRD-NFR-001

**Decision**

Require a successful React production build, passing frontend and backend lint and tests, and explicit verification of every Must-priority PRD acceptance criterion. Scan frontend and backend dependency trees, block High and Critical findings, and retain an SBOM with the build. Record pilot timings for reference without a latency gate.

**Rationale**

Acceptance checks verify the supported workflow directly, while dependency scanning and the SBOM provide a release security check. Reference timings document pilot performance without imposing an unvalidated latency target.

**Consequences**

- Every Must acceptance criterion needs traceable evidence; there is no numeric code-coverage threshold.
- The observed usability walkthrough remains separate from technical acceptance tests.

**Alternatives Considered**

- Add a line-coverage percentage or fixed latency gate, or block only Critical findings; not selected in favor of criterion-based testing, reference timings, and a High/Critical security gate.

## 8. API and Integration Architecture

### ARD-API-001 — React Build Delivery

- **Type:** File (over HTTP)
- **Operation/Topic:** `GET /` and `GET` for asset paths referenced by the built document.
- **Provider:** COMP-004.
- **Consumers:** EXT-001 loading COMP-001.
- **Authentication:** None; bound to loopback only. Loopback is not an authentication mechanism.
- **Versioning:** Deliver the entry document and assets from the same retained build. Keep the origin stable across build changes. DATA-001 schema versioning is separate.

**Request/Input Contract**

Request the entry document or a bundled asset by path. No task title, identifier, status, or task record is sent in a request body, URL, or header.

**Response/Output Contract**

Return the built HTML document or asset with the appropriate media type. No response contains saved task data. There is no task endpoint.

**Error Handling**

A missing asset returns an HTTP not-found response; a server failure is diagnosed through the local console. File reads are idempotent and may be retried by reloading after recovery. Browser storage failures are handled by COMP-002 and COMP-003, not by HTTP retries.

## 9. Data Architecture

### DATA-001 — Versioned Personal Task List

- **Purpose:** Persist titles, completion states, and creation order between sessions.
- **System of Record:** One `localStorage` record for the app origin in the dedicated pilot browser profile.
- **Classification:** Internal (assumption); sample-only, with no real business or personal information.
- **Retention:** Keep during the pilot across refresh and reopen. The operator manually clears app site data after the observed walkthrough.
- **Key Relationships:** The record contains a schema version and an ordered collection of tasks. Each task has a stable local identifier, a title, and a completion flag. Collection order represents creation order, newest first; editing, completing, and reopening preserve it. There are no external references.

### Data Migration

- **Required:** No for the initial pilot (assumption; no existing list has been identified for import).
- **Approach:** Start empty when the record is absent. Do not automatically reset, downgrade, or overwrite an unreadable or unsupported record. Any future schema change needs a compatibility decision before release; see ARC-OQ-005.

## 10. Security Architecture

### ARD-SEC-001 — Keep Task Data Inside the Pilot Browser

- **Related Requirements:** PRD-NFR-001

The implementation must:

- Bind FastAPI to loopback only and keep task operations and persistence inside the designated browser profile.
- Render titles as text, not markup, and keep task content out of errors, logs, URLs, and requests.
- Preserve unreadable records rather than overwrite them. The pilot procedure must use sample task titles only.

The implementation must not:

- Provide task endpoints, use server-side task storage, or transmit task data to any server, including the local FastAPI process.
- Require sign-in or collect access logs, remote telemetry, or app-level task audit events.

### ARD-SEC-002 — Gate Releases on Dependency Security

- **Related Requirements:** PRD-NFR-001 (supports protection of the browser-local task boundary)

The implementation must:

- Scan both frontend and backend dependency trees, including transitive dependencies, and retain an SBOM with the pilot build.

The implementation must not:

- Accept a pilot build with High or Critical dependency findings.

### Security Controls

- **Authentication:** No app sign-in or service credentials.
- **Authorization:** No app roles or task permissions. Browser origin isolation and the dedicated profile separate data; the local device and profile remain the access boundary.
- **Secrets Management:** No application runtime secrets are needed. Database credentials and external service tokens are not part of the design.
- **Encryption:** HTTP on loopback only. At rest, use native browser storage with no app-level encryption. Do not assume `localStorage` itself encrypts records.
- **Audit Logging:** No task audit trail or HTTP access logs. Keep FastAPI startup and server errors in the local console without task content.
- **Dependency/CVE Scanning:** Scan frontend and backend dependencies; High and Critical findings block release.
- **SBOM:** Required; retain it with the corresponding build.

## 11. Reliability, Performance, and Scalability

### ARD-OPS-001 — Restore the Last Saved List

- **Target:** After both refresh and close/reopen at the same origin and profile, titles, completion states, and order exactly match the last successful save.
- **Validation Method:** Create ordered sample tasks, edit a title, complete one, then compare the full list after each recovery check.

### ARD-OPS-002 — Fail Without Losing or Misrepresenting Data

- **Target:** An unreadable record blocks mutations and remains untouched. A failed write leaves the last saved list unchanged, shows an error, and allows a retry that commits the requested change once if storage recovers.
- **Validation Method:** Inject read failure, invalid or unsupported stored data, and write failure. Inspect the visible state and stored record before failure, after failure, and after retry.

### ARD-OPS-003 — Render and Update in the Current Page

- **Target:** On the designated device, opening the app renders the saved list, and each successful create, edit, complete, and reopen operation updates the visible list without a page reload. Record timings for reference; no latency threshold applies.
- **Validation Method:** Run the workflow in the pilot browser. Verify no navigation occurs for mutations and record navigation-to-list and submission-to-visible-update timings.

### ARD-OPS-004 — Restore the Previous Build at the Same Origin

- **Target:** Once a previous build exists, the operator can swap to it and reopen the same origin; a compatible prior build restores saved titles, statuses, and order unchanged.
- **Validation Method:** Rehearse a manual swap and restart using a saved sample list in the dedicated profile. Confirm the URL and list match. Separately verify that unsupported data blocks changes rather than being overwritten.

Scale testing beyond one person, one device, and one active tab is out of scope.

## 12. Observability

- **Logging:** FastAPI startup and server errors only, in the local console. Disable access logs. Show browser storage failures in the app.
- **Metrics:** No runtime metrics collection. Record reference timings and the walkthrough outcome separately from the app.
- **Tracing:** None.
- **Alerting:** None; the operator inspects the app and local console during the pilot.
- **Sensitive Data Restrictions:** Do not include task content or serialized records in diagnostics, network requests, or telemetry.

## 13. Deployment Architecture

- **Environments:** Development and testing use non-pilot browser contexts (implementation assumption). The release target is the local pilot at its fixed URL in a dedicated browser profile. No separate staging or hosted production environment is planned (assumption).
- **Deployment Model:** Build React assets and serve them with a local FastAPI process over HTTP on loopback. The pilot runbook documents one start command, one active app tab, storage recovery guidance, and post-walkthrough site-data cleanup.
- **Configuration Management:** Track the fixed loopback host, port, and start command in the repository. Exact values and artifact location are TBD in ARC-OQ-003.
- **Rollback:** Retain the previous build if one exists. Stop the process, swap the build manually, and restart with the same command and URL. Keep the same browser profile and do not clear site data during rollback. Verify the list before resuming.
- **Infrastructure as Code:** None; repository configuration and the runbook are sufficient for local deployment.

## 14. Testing Architecture

Required test levels:

- **Unit tests:** Cover blank and whitespace-only creation, list ordering, stable task identity, editing active and completed titles, reversible completion, and storage record validation.
- **Integration tests:** Exercise UI, task logic, and storage together. Verify absent-record behavior, unreadable-data protection, failed-write handling, and explicit retry.
- **Contract tests:** Verify ARD-API-001 serves the built entry document and assets and exposes no task API. Check that COMP-003 accepts supported records and rejects unreadable or unsupported ones without overwriting them.
- **End-to-end tests:** Trace every acceptance criterion for PRD-FR-001 through PRD-FR-004 and PRD-NFR-001 to verification evidence. Use the served build in a browser to exercise creating, viewing, editing, completing, reopening, refreshing, and closing/reopening the app.
- **Security tests:** Verify the loopback bind and inspect browser requests during task operations to confirm no task data leaves the browser and no sign-in is needed. Check that access logs are disabled and diagnostics omit task content. Run dependency scans and retain the SBOM.
- **Performance tests:** Run ARD-OPS-003 on the designated pilot device and retain timings for reference. No latency gate applies.

Minimum quality expectations:

- **Coverage Threshold:** Every Must-priority PRD acceptance criterion has explicit verification evidence. No numeric line-coverage threshold.
- **Blocking Security Severity:** High and Critical dependency findings in frontend or backend dependencies.
- **Required Build/Lint Checks:** Successful React production build and passing frontend and backend lint and tests.

**Pilot usability validation:** Separately from technical acceptance, have the observer record whether the user creates and finds a sample task without hints or intervention, as specified by KPI-001.

## 15. Architecture Constraints

- ARC-CON-001 — The implementation must follow the mandated technology stack in Section 5: React for the frontend and FastAPI for the backend.
- ARC-CON-002 — The pilot supports one person, one device, one dedicated browser profile, and one active app tab. The runbook must state the tab limit.
- ARC-CON-003 — The walkthrough uses sample tasks only. There are no accounts, task-data transmissions, server-side task storage, or cross-device or cross-profile sync.
- ARC-CON-004 — Use HTTP on loopback at a fixed origin and native browser storage without app-level encryption. The operator clears pilot site data after the walkthrough.
- ARC-CON-005 — Do not expand task scope to deletion, notes, due dates, or shared lists.
- ARC-CON-006 — Use a documented local start command and manual build swap; no infrastructure-as-code tooling.

## 16. Risks and Trade-offs

| ID | Risk/Trade-off | Impact | Mitigation |
|---|---|---|---|
| ARC-RISK-001 | Site data is cleared, storage is unavailable, or the profile or origin changes | The list may be unavailable or look empty | Use the fixed URL and dedicated profile; distinguish missing from unreadable data; clear site data only after the walkthrough unless the operator intentionally chooses a reset. |
| ARC-RISK-002 | The app is opened in more than one tab | One tab can overwrite changes made in another | Document and follow the one-active-tab runbook rule; no cross-tab coordination is provided. |
| ARC-RISK-003 | An older build cannot read a newer schema | Rolling back the build may not restore a usable list | Keep the origin stable, rehearse compatible rollback, and fail without overwriting unsupported records; resolve ARC-OQ-005 before a schema-changing release. |
| ARC-RISK-004 | Loopback HTTP and unencrypted browser storage do not protect against local access | Someone with access to the device or profile may read sample tasks | Use the dedicated profile, sample data only, and post-walkthrough cleanup. Do not treat these controls as suitable for sensitive production data. |
| ARC-RISK-005 | A successful walkthrough is read as evidence of business demand | The business could expand scope before confirming a problem | Report the walkthrough as evidence of create-and-view usability only. |

## 17. Open Architecture Questions

Owner entries designate the role responsible for closure; named assignments remain TBD.

| ID | Question | Owner | Status | Decision/Due Date |
|---|---|---|---|---|
| ARC-OQ-001 | Assign document version, named architecture owner, contributors, last-updated date, and approver names and dates. | Solution Architect | Open | TBD |
| ARC-OQ-002 | What repository paths implement each component, and which repository-supported versions and lint, test, scan, and SBOM commands will be used? | Engineering Lead | Open | TBD |
| ARC-OQ-003 | What exact loopback URL, start command, and retained build location will be recorded in the repository and runbook? | Engineering Lead | Open | TBD |
| ARC-OQ-004 | Resolve the PRD's blank-edit and empty-list presentation questions (OQ-001 and OQ-003). Exact storage recovery copy also remains TBD; read blocking and write retry behavior are settled by ARD-DEC-003. | Product Owner with Engineering Lead | Open | TBD |
| ARC-OQ-005 | What record key, schema version identifier, and compatibility policy will be used for rollback across schema changes? Until settled, unsupported records are preserved and changes are blocked. | Engineering Lead | Open | TBD |
| ARC-OQ-006 | Confirm the Internal classification assumption for the sample-only record. | Security Reviewer | Open | TBD |

## 18. Feature Mapping

| Feature | Relevant Components | Decision IDs | Interface IDs | Security IDs |
|---|---|---|---|---|
| FEAT-001 — Personal Task List | COMP-001, COMP-002, COMP-003, COMP-004 | ARD-DEC-001, ARD-DEC-002, ARD-DEC-003, ARD-DEC-004, ARD-DEC-005, ARD-DEC-006 | ARD-API-001 | ARD-SEC-001, ARD-SEC-002 |

## 19. Approval

| Role | Name | Decision | Date |
|---|---|---|---|
| Solution Architect | TBD — ARC-OQ-001 | Pending | TBD — ARC-OQ-001 |
| Security Reviewer | TBD — ARC-OQ-001 | Pending | TBD — ARC-OQ-001 |
| Engineering Lead | TBD — ARC-OQ-001 | Pending | TBD — ARC-OQ-001 |