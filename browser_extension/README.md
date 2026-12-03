# Send to Job Hunter (Chrome extension)

Sends the job listings on the page you are looking at to the Job Hunter desktop app.
It only does something when you click its button. It reads the page; it never clicks,
navigates, logs in or submits anything.

## Install (once)
1. Chrome -> `chrome://extensions` -> turn on **Developer mode** (top right).
2. **Load unpacked** -> choose this `browser_extension` folder.
3. Pin it from the puzzle-piece menu.
4. In Job Hunter: **Tools -> Browser Extension (Send to app)** -> copy the token.
5. Click the extension -> **Connection settings** -> paste the token -> Save.

## Use
Search on Kariyer.net / Upwork / Bionluk / LinkedIn / any job site in your normal Chrome
(solve any CAPTCHA yourself), then click the extension -> **Send**.
Single job pages work too (uses the page's structured data when available).

## Privacy
- Talks only to `127.0.0.1` (your own computer) while Job Hunter is open.
- Every request carries a secret token; the app rejects anything else.
- `sites.js` is generated from `core/browser/sites.py` by `tools/gen_extension_sites.py`.
