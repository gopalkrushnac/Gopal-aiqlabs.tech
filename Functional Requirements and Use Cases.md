# Task Tracker: Functional Requirements and Use Cases

## Scope and interpretation
Based on `app/main.py`, `schemas.py`, `service.py`, `store.py`, and the lab README. Requirements describe intended behavior; discrepancies in the current implementation are called out explicitly. The actor is an API client. No authentication, update, delete, pagination, or priority filter is implemented.

## Functional requirements

| ID | Requirement | Current implementation |
|---|---|---|
| FR-01 | Return service health at `GET /health` as HTTP 200 with `{"status":"ok"}`. | Implemented; does not test storage health. |
| FR-02 | List tasks at `GET /tasks` in stored order; return an empty array when there are no tasks. | Implemented. |
| FR-03 | Filter the list by optional `status=open` or `status=done`. | Defect: compares each status with literal `status`, so normally returns no records. |
| FR-04 | Filter by optional nonempty `q`, matching a case-insensitive substring in title or description. Apply status and search together using AND. | Not implemented: valid `q` is ignored. Empty `q` fails validation. |
| FR-05 | Retrieve a task by integer ID. Return 404 with `Task not found` when absent; invalid integer input returns 422. | Implemented. |
| FR-06 | Create a task with a title of 3–80 characters, description of at most 200 characters (default empty), and priority `low`, `medium`, or `high` (default `medium`). | Implemented through request validation. Length is measured on the supplied string; whitespace is not trimmed. |
| FR-07 | Assign the next ID as the largest stored ID plus one, status `open`, UTC creation time and null completion time. Persist the record and return 201. | Implemented for successful sequential writes. |
| FR-08 | Complete an existing task, return it as `done` with a UTC completion timestamp, and persist those changes for subsequent reads. Return 404 if absent. | Defect: updated copy is returned, but the list is not updated or saved. |
| FR-09 | Reject invalid request fields and query/path values with HTTP 422; reject an absent resource with 404. | Implemented by FastAPI/Pydantic and route handlers. Extra body fields are ignored by default. |
| FR-10 | Preserve task data across application restarts through the local JSON file. | Creation persists; completion does not. A missing file reads as an empty list. |

No explicit rule defines whether completing an already completed task preserves or changes its timestamp; current code generates a new timestamp in its response each time. Treat this as an open product decision.

## Use cases

### UC-01: View or search tasks (FR-02–04)
Actor sends `GET /tasks` with optional status and/or q. The system validates parameters, loads records, applies each supplied filter, and returns matching tasks. No matches produce 200 and `[]`; invalid status or empty q produces 422. Current filter defects prevent full compliance.

### UC-02: View one task (FR-05)
Actor sends `GET /tasks/{task_id}`. The system loads the task and returns 200 with its fields. An unknown integer ID returns 404; a noninteger ID returns 422.

### UC-03: Create task (FR-06–07, FR-10)
Actor supplies JSON with a valid title and optional description and priority. The system validates input, assigns an ID and initial values, saves the expanded collection, and returns the new task with 201. Invalid input returns 422 and must not create a record. Storage failures are not translated into a dedicated API error.

### UC-04: Complete task (FR-08, FR-10)
Actor sends `POST /tasks/{task_id}/complete`. For an existing ID, the intended result is a persisted `done` state and completion timestamp returned with 200. Unknown IDs return 404 and invalid IDs 422. Current code returns an updated copy without persisting it.

### UC-05: Check service (FR-01)
Actor sends `GET /health` and receives 200 with status `ok`. This is process-level readiness only, not a check of the JSON file.
