# Job Hunter Bot

Python/PyQt6 desktop workspace for finding jobs, tracking applications, tailoring CVs and managing freelance work. Data stays in the local `data/` directory. AI requests send the text you choose to optimize to OpenAI.

## Run

```bash
cd /Users/hilalahamd/MyRestProjects/JobHunting
./run_project.sh
```

For a fresh installation:

```bash
python3 -m venv job_hunter_env
./job_hunter_env/bin/python -m pip install -r requirements.txt
./run_project.sh
```

Use the interpreter directly; an old virtual environment activation script may still reference the former Desktop location.

## Main workflows

- **Job Search:** choose sources, keywords and filters. Cancel Search stops processing after the current provider request finishes. Provider issues appear in the final status tooltip. Empty results remain empty; demo listings are disabled by default.
- **ATS scan:** select Greenhouse, Lever or Ashby and enter the company's public board identifier. The scan saves real postings and runs in the background.
- **Applications:** opening a job adds a draft, not an application sent confirmation. Use the tracker to edit status and Save Changes. Applications persist across restarts and submitted statuses populate follow-ups.
- **CV optimizer:** configure and test your OpenAI API key in Settings. Import TXT, text-based PDF or DOCX; choose output language; export actual PDF, DOCX or TXT. Scanned PDFs need OCR first. No fabricated score or sample CV is substituted on failure.
- **Pipeline / interview / evaluation:** work runs in the background. The pipeline displays pending, completed and failed URLs. A fetch failure is recorded as a failure.
- **Settings:** save profiles, credentials and preferences; create SQLite database backups, restore validated backups and clean up old jobs. Database backups cover the main SQLite database, not every file in `data/`; copy the whole data directory for a full workspace backup.
- **Career Workspace:** saved-job market snapshots, contact matching against saved companies, time records, invoices, public RSS/Atom feed import, source-page research, proposal/negotiation drafts and official work-permit links. Market projections require three separate days of snapshots and describe this workspace's collection activity, not a reliable forecast of the wider market.
- **Mobile companion:** Tools → Start / Stop Mobile Companion. Open the private link on a phone connected to the same network. If the displayed address is loopback, replace it with the computer's LAN IP. The service only runs while enabled in the app and exposes jobs/application status, not credentials or notes. Stop it using the same menu. This is a responsive web companion, not a native mobile app.

## Credentials and provider limits

The configured OpenAI credential failed authentication during validation (HTTP 401). Replace it in Settings and use Check/Validate before relying on AI features. An API key is required; application code cannot repair an invalid key.

External boards can block requests, require accounts or change their pages. Public ATS feeds are the most directly verified path. Registered providers are not a guarantee that every platform is accessible. Protected Facebook/X/LinkedIn account integrations and unattended application submission are not implemented; the public feed importer and user-reviewed application workflow are available instead.

Work-permit links open current official sources; the app does not decide legal eligibility. Contact matching uses contacts entered by you, not private LinkedIn connection data.

## Validation

```bash
./job_hunter_env/bin/python -m pip install pytest
QT_QPA_PLATFORM=offscreen ./job_hunter_env/bin/python -m pytest tests -q
./job_hunter_env/bin/python -m compileall -q core gui main.py
```

The tests use controlled provider responses; live provider checks are documented separately in `AUDIT_STATUS.md`. No private credentials are included in test output. Local application JSON/preferences and databases are ignored by Git.
