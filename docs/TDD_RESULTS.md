# Test-driven hardening — 2026-11-16

## Red → green evidence

Added `tests/test_tdd_workflows.py` before modifying production code.

- Initial run: **12 failed, 2 passed** (7.04 seconds).
- After fixes: **14 passed** (4.95 seconds).
- Full regression suite: **154 passed** (35.97 seconds).
- Python compilation and `git diff --check`: passed.

## Behaviors verified and repaired

| Workflow | Failure exposed | Result |
|---|---|---|
| Location filters | Hybrid selection admitted onsite jobs; onsite admitted hybrid | Separate remote/hybrid/onsite checks |
| Salary filters | One-sided salary offers were rejected despite satisfying the selected bound | Known floor/cap used when the other endpoint is absent |
| Salary units | EUR and project amounts compared against annual USD filters | Currency and period must match; no implicit exchange-rate or annualization assumptions |
| Recent postings | Last-day filter admitted postings older than 24 hours | Exact timedelta comparison, including boundary check |
| Search cancellation | Results arriving after cancellation were emitted | Late results discarded; remaining providers not started |
| Search results | Same URL emitted by multiple providers | Deduplication across the search session |
| Tracker editing | Closing without saving mutated the caller's records, including nested documents | Dialog edits a deep copy |
| Tracker save | Later edits changed previously emitted saved data | Save emits a detached snapshot |
| Export dates | Reversed date ranges silently produced empty exports | Invalid range raises a user-visible validation error |
| Background failures | Error delivery contract | One error signal, no success signal |
| Background responsiveness | Event loop while a service is waiting | Qt timer continues and releases the worker without blocking the UI |

The two background tests passed on the initial run. The remaining 12 cases demonstrated failures before the fixes. The focused tests use temporary data/settings, controlled provider results and a deterministic clock. They do not send applications or messages or invoke paid AI services.

## Reproduce

From the project directory:

```bash
QT_QPA_PLATFORM=offscreen ./job_hunter_env/bin/python -m pytest tests/test_tdd_workflows.py -q
QT_QPA_PLATFORM=offscreen ./job_hunter_env/bin/python -m pytest tests -q
./job_hunter_env/bin/python -m compileall -q core gui main.py tests/test_tdd_workflows.py
git diff --check
```

## Limits

These tests validate application behavior, not continuing availability of external job boards or AI credentials. The previously reported OpenAI authentication failure remains an external configuration issue. Cancellation is cooperative: an in-flight provider request can finish, but its late results are discarded and subsequent providers are skipped.
