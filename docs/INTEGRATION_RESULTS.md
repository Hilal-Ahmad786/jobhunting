# Integration validation — 2026-11-16

## Dedicated integration suite

`tests/test_component_integration.py`: **9 passed in 9.03 seconds**.

These tests use an actual local HTTP server, the RemoteOK HTTP client/parser, real SQLite databases, real Qt worker threads/signals, application dialogs, file persistence, and the mobile HTTP server. The provider factory points the real scraper at a controlled local endpoint. Browser opening and informational popups are intercepted; no application is submitted. All workspace data for these tests lives in temporary directories.

| Integration path | Verification |
|---|---|
| HTTP search → parser → worker → SQLite → UI | One real parsed posting is saved with an ID and rendered once |
| Repeat search → database/UI | Repeated posting remains a single record and row |
| Bookmark → reload | Bookmark survives a repeat search and a newly constructed window |
| Posting → draft → tracker Save → JSON → follow-ups | Applied status/date are persisted; follow-up is created |
| Saved applications → newly constructed window → mobile API | Status survives reload; mobile reads saved jobs/status and omits private notes |
| Saved jobs/applications → JSON | Output is parsed and IDs/status verified |
| Saved jobs/applications → CSV | Output is parsed and both record sections verified |
| Saved jobs/applications → XLSX | Workbook is opened and both worksheets/row counts verified |
| Saved jobs/applications → PDF | PDF text is extracted and job/status content verified |
| HTTP 503 → worker/UI/database | Error is reported; no sample jobs are displayed or stored |
| Application deletion or reset to draft → follow-ups | Stale reminders are removed |

Several paths share a test; four export formats and two reminder transitions are parameterized, producing nine test cases.

## Defect found and repaired

The first pass had **7 passed, 1 failed**: deleting an application left an active reminder in the follow-up database. A further test confirmed that reverting to draft had the same defect. Application persistence now reconciles follow-up records against the remaining non-draft applications. Both cases pass.

## Live external checks

- **Greenhouse, Stripe public board:** 788 postings returned. Three were saved and reloaded successfully from a temporary SQLite database. No records were added to the user's database.
- **OpenAI authentication:** blocked by HTTP 401 (`AuthenticationError`). This check called the model-list endpoint, not generation; no CV content was sent. Live AI generation cannot be certified until a working key is configured.

The Greenhouse result is a point-in-time check. It does not certify all job boards. The local HTTP tests are deterministic integration tests, not claims of live RemoteOK availability.

## Run again

```bash
QT_QPA_PLATFORM=offscreen ./job_hunter_env/bin/python -m pytest tests/test_component_integration.py -q
QT_QPA_PLATFORM=offscreen ./job_hunter_env/bin/python -m pytest tests -q
```

## Final regression result

**163 tests passed in 26.37 seconds.** Python compilation and `git diff --check` passed after the follow-up synchronization fix.
