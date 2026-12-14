# Task Tracker: High-Level Design

## Purpose and scope
A synchronous FastAPI service provides basic task creation, retrieval, listing and completion. Its persistent store is one local JSON file. The API exposes `/health`, `/tasks`, `/tasks/{task_id}`, and `/tasks/{task_id}/complete`.

## Architecture

```mermaid
flowchart LR
    Client[API client] --> API[FastAPI routes: app/main.py]
    API --> Schema[Pydantic validation: app/schemas.py]
    API --> Service[Business logic: app/service.py]
    Service --> Store[JSON storage: app/store.py]
    Store --> File[data/tasks.json]
```

The API layer validates requests and serializes responses. The service layer coordinates task operations; the storage layer loads or rewrites the entire JSON array. The health route does not access storage. FastAPI publishes interactive API documentation at `/docs`.

## Data model

| Field | Type | Rules |
|---|---|---|
| id | integer | max existing ID + 1 on create |
| title | string | create requires 3–80 characters |
| description | string | max 200 characters on create; defaults to empty |
| status | enum | `open` or `done`; new tasks are `open` |
| priority | enum | `low`, `medium`, `high`; default `medium` |
| created_at | datetime | generated in UTC at creation |
| completed_at | datetime or null | initially null; intended to be set on completion |

Create accepts only title, description and priority as model fields; extra JSON fields are ignored by the default Pydantic configuration. Response validation uses the Task model. IDs are integer path parameters with no positivity constraint.

## Interfaces and flows

| Endpoint | Input | Success | Errors |
|---|---|---|---|
| GET /health | none | 200, status ok | No storage check |
| GET /tasks | optional status and q | 200, array of tasks | 422 for invalid status or empty q |
| GET /tasks/{task_id} | integer ID | 200, task | 404 absent, 422 malformed ID |
| POST /tasks | JSON TaskCreate | 201, created task | 422 invalid body |
| POST /tasks/{task_id}/complete | integer ID | 200, completed task | 404 absent, 422 malformed ID |

List loads the file then loops over records. Intended filters are status equality and case-insensitive title/description substring search combined with AND. Create loads, calculates the next ID, appends and rewrites the file. Retrieve scans for an ID. Complete scans for an ID and currently returns a modified copy without saving it. Missing files are read as an empty collection; saving requires the parent directory to exist.

## Current gaps and design risks

1. Status filtering compares against the literal `status`; real status-filtered lists are normally empty.
2. The q parameter is validated but ignored by the service. Intended search behavior comes from the README.
3. Completion is not persisted; the successful response can disagree with subsequent reads.
4. Whole-file read/modify/write has no locking, transaction, atomic replacement, or concurrency protection. Parallel writes may lose updates or duplicate IDs; interrupted writes may corrupt data.
5. Malformed JSON, invalid stored records and filesystem errors have no application-specific recovery; requests can fail with server errors. The health endpoint cannot detect these failures.
6. The service has no implemented authentication, authorization, audit trail, pagination or deletion. Repeated completion semantics are unspecified. These are observations, not assumed requirements.

## Traceability
Requirements and use cases are in `Functional Requirements and Use Cases.md`; executable-style manual scenarios and defect expectations are in `Task API Test Cases.md`. This document describes the inspected implementation and intended behavior where explicitly identified; it does not propose that the documented defects have been fixed.
