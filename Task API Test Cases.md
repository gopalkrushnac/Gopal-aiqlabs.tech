# Task API Test Cases

## Execution setup
Run against an isolated copy of `data/tasks.json` and restore it between cases; POST requests mutate data. Start the application with `uvicorn app.main:app` from the project directory. Expected results below specify intended requirements, not a claim that tests have been executed. Use a controlled fixture containing these valid records with distinct IDs and valid timestamps:

| ID | Title | Description | Status | Priority |
|---|---|---|---|---|
| 1 | Launch plan | Prepare release | open | high |
| 2 | Login fix | LAUNCH follow-up | done | high |
| 3 | Workshop | Plan sessions | open | medium |
| 4 | Archive | Weekly report | open | low |

For each case verify the status code, response body, and relevant stored data. `T(n)` is a string of exactly n characters. For writes, repeat reads after a service restart to check persistence. IDs and timestamps should be checked by type and value, not hard-coded clock values. Each case starts from the fixture unless stated otherwise. Known failures refer to the inspected code and are not execution results.

## Health and list

| ID | Request / inputs | Expected result | Current gap |
|---|---|---|---|
| H-01 | GET /health | 200; `{"status":"ok"}` | None |
| L-01 | GET /tasks | 200; IDs 1,2,3,4 in stored order | None |
| L-02 | GET /tasks with empty store | 200; `[]` | None |
| L-03 | status=open | 200; IDs 1,3,4 | Known failure: literal status comparison |
| L-04 | status=done | 200; ID 2 | Known failure: literal status comparison |
| L-05 | status=OPEN, unknown, or empty | 422 | None |
| L-06 | q=launch | 200; IDs 1,2; title and description matches, case insensitive | Known failure: q ignored |
| L-07 | q=PLAN | 200; IDs 1,3; substring in either field | Known failure: q ignored |
| L-08 | q=missing | 200; `[]` | Known failure: q ignored |
| L-09 | q= (empty) | 422 | None |
| L-10 | status=open&q=launch | 200; ID 1 | Known failure: both filters |
| L-11 | status=done&q=launch | 200; ID 2 | Known failure: both filters |
| L-12 | status=done&q=plan | 200; `[]` | May pass coincidentally due to broken status filter |
| L-13 | status=invalid&q=launch | 422 | None |
| L-14 | status=open&q= | 422 | None |
| L-15 | q containing a single space | 200; only records containing that literal space in title or description; no trimming is specified | Search unimplemented; whitespace semantics need confirmation |

## Retrieve

| ID | Request | Expected result |
|---|---|---|
| R-01 | GET /tasks/1 | 200; complete record for ID 1 |
| R-02 | GET /tasks/2 | 200; done record with non-null completion timestamp |
| R-03 | GET /tasks/999 | 404; detail `Task not found` |
| R-04 | GET /tasks/0 and /tasks/-1 | 404 for each with this fixture; integers are accepted but absent |
| R-05 | GET /tasks/abc or /tasks/1.5 | 422 for each |

## Create: parameter combinations

For successful cases expect 201, ID 5, open status, UTC creation timestamp, null completion timestamp, values shown and persistence after GET/restart. Tests with T(n) should send actual strings of that length.

| ID | JSON body | Expected result |
|---|---|---|
| C-01 | `{"title":"New"}` | 201; empty description, medium priority |
| C-02 | title T(3), description T(200), priority low | 201; boundaries accepted |
| C-03 | title T(80), description `""`, priority high | 201; boundaries accepted |
| C-04 | title `"  A  "`, description `"Hello"`, priority medium | 201; whitespace preserved |
| C-05 | `{"title":"New","description":"Test","priority":"low"}` | 201; supplied values preserved |
| C-06 | `{}` or title missing with valid other fields | 422; no new record |
| C-07 | title T(2) or T(81), other fields valid | 422 for each; no new record |
| C-08 | title valid, description T(201), priority high | 422; no new record |
| C-09 | title valid, priority `urgent`, `HIGH`, `""`, or null | 422 for each; no new record |
| C-10 | title null or numeric, valid other fields | 422 for each; no new record |
| C-11 | title valid, description null or numeric | 422 for each; no new record |
| C-12 | invalid title T(2), description T(201), priority urgent | 422; no new record |
| C-13 | valid title plus `status`, `id`, or unknown property | 201; extras ignored; generated ID and open status used |
| C-14 | malformed JSON, array body, or no body | 422; no new record |
| C-15 | empty store, create valid task | 201; ID 1, persisted |
| C-16 | existing IDs 1 and 10 only; create valid task | 201; ID 11, persisted |
| C-17 | two sequential valid creates | IDs 5 and 6; both persisted |
| C-18 | title `"   "` | 201 under current length-only validation; clarify whether whitespace-only titles should be allowed |

## Complete

| ID | Request / setup | Intended result | Current gap |
|---|---|---|---|
| D-01 | POST /tasks/1/complete (open) | 200; ID 1 done with non-null UTC completion time; GET and restart retain values | Known failure: no save |
| D-02 | POST /tasks/2/complete (already done) | 200; remains done; verify product decision on timestamp before asserting its exact value | Returns a new timestamp but does not save; repeat behavior unspecified |
| D-03 | POST /tasks/999/complete | 404; `Task not found`; store unchanged | None |
| D-04 | POST /tasks/0/complete and /tasks/-1/complete | 404 for each with fixture; store unchanged | None |
| D-05 | POST /tasks/abc/complete and /tasks/1.5/complete | 422 for each; store unchanged | None |
| D-06 | Complete ID 1, then list status=done | 200 list includes ID 1 and ID 2 | Known failures: no save and status filter |
| D-07 | Complete ID 1, then GET ID 3 | 200; ID 3 unchanged, including timestamps | None expected |

## Storage and robustness

| ID | Setup / operation | Expected / observation |
|---|---|---|
| S-01 | Missing tasks file; list then create with existing writable data directory | List 200 `[]`; create 201 and creates file |
| S-02 | Invalid JSON file; list | Request fails with server error; recovery and error format unspecified. Health can still report ok. |
| S-03 | Unwritable file or missing parent directory; create | Write fails; server error; no dedicated recovery contract. Verify outcome in isolated environment. |
| S-04 | Parallel create requests | Check for duplicate IDs, lost tasks and corrupt JSON; no concurrency guarantee exists, so this is a risk characterization, not a guaranteed pass. |
| S-05 | Stored record violates response schema | Affected response can fail validation and return a server error; no repair behavior is specified. |

Traceability: H→FR-01; L→FR-02–04, FR-09; R→FR-05; C→FR-06–07, FR-09–10; D→FR-08–10; S→FR-10 and design risks.
