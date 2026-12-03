# Functionality audit — 2026-11-16

## Delivered desktop repairs

- Repaired Qt startup and removed stale copied-plugin configuration; actual application entry point starts and exits with code 0.
- Fixed CV optimizer indentation and editor adapter. Missing credentials, malformed responses and API failures produce errors rather than demo output.
- Real TXT/PDF/DOCX import and export; CSV/JSON/XLSX/PDF data exports produce the requested format.
- Saved profiles, preferences and API configuration; connection validation performs an actual authentication request.
- Registered-provider search, model persistence, duplicate handling within providers, filters, cancellation between requests and visible provider failure summaries.
- Sample generator fallbacks disabled outside explicit demo mode; synthetic results filtered at provider, manager, desktop and mobile boundaries.
- Fixed Wellfound syntax error and replaced its sample-only compatibility module with the actual provider implementation.
- Live application board and activity, real skill counts, repeatable analytics refresh, application persistence and follow-up synchronization.
- Opening a posting records a draft; it does not falsely record an application sent.
- Pipeline, interview generation, evaluation and ATS scan run off the UI thread. Pending/failed pipeline entries remain visible.
- Real database backup/validated restore/cleanup operations; worker-aware window closure.

## Additional roadmap capabilities delivered

- Responsive, read-only local mobile companion with an unguessable access token, on-demand start/stop and no credential/notes exposure.
- Career Workspace: billable time records, invoices with duplicate-billing prevention, user-managed contacts and company matching.
- Market snapshots and observed skill changes; a transparent linear projection becomes available after three daily snapshots. This is not a validated AI forecast.
- Public RSS/Atom import with deduplication and source links; company/source-page research snapshots.
- AI proposal and negotiation drafts, multilingual CV output selection, official work-permit resource links.

## Verification

- Final full suite: **163 passed in 26.37 seconds**. Compilation of core/gui/main and `git diff --check` also pass.
- Actual app entry point: exit code 0 after successful window/database initialization.
- Mobile browser: Chrome at 390 × 844; refresh/filter worked, no JavaScript errors or horizontal overflow.
- Mobile HTTP tests: unauthorized requests rejected; authorized responses exclude private notes.
- Live Greenhouse Stripe board: 785 postings returned with HTTPS posting URLs.
- Live RemoteOK Python query: zero matching results; no fabricated replacement jobs returned.
- OpenAI authentication: HTTP 401. No CV or personal content was sent in this check.

## External dependencies and scope limits

A working OpenAI API key is required to validate live AI results. Replace the rejected key through Settings. Protected social-account APIs/private LinkedIn graph access require separate authorized integrations and are not implemented. Public feed import and local contact matching are implemented. The mobile companion is web-based, not a native iOS/Android app. Immigration eligibility is not automated; official sources open in the browser. The original wishlist's claim of universal 40+ platform access is not certified: each external source may block requests or need credentials. No application is submitted or message sent automatically.

The desktop repair and additional local tools are implemented; these explicit external/scope limits must not be described as fully completed account integrations.

## Test-driven hardening follow-up

Added 14 behavior-first tests; observed 12 failures before fixing filters, cancellation, deduplication, tracker edit isolation and export validation. See [TDD results](docs/TDD_RESULTS.md) for the red-to-green evidence and reproduction commands.

## Integration follow-up

Nine dedicated component integration cases passed. Fixed stale reminders after application deletion/reset to draft. Fresh Greenhouse check returned 788 postings; three persisted and reloaded in a temporary database. OpenAI remains blocked by HTTP 401. See [integration results](docs/INTEGRATION_RESULTS.md).
