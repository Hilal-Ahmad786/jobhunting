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

## Auto-search (optional, v1.1)
Instead of searching yourself, the extension can open searches by itself from a keyword list you set in the
app (**Tools -> Auto-search plan**), at the times you choose (e.g. 09:00 and 18:00).

1. Reload the extension (`chrome://extensions` -> reload arrow).
2. In the app: Tools -> Auto-search plan -> tick **Turn auto-search on**, review keywords/sites/times, Save.
3. Extension -> **Auto-search options** -> **Allow** each site (Chrome asks once) -> **Run now (1 keyword per site)** to test.

How it behaves
- Opens each planned search page in a background tab, waits, scrolls, reads the job links, sends them, closes the tab.
- Polite spacing (45-120 s) between page loads and a daily cap per site (set in the app).
- If a page shows a CAPTCHA / login wall it stops that site for 24 h and the app pings you on Telegram.
  It never tries to get past a challenge.
- Needs Chrome to be running (a missed time runs when Chrome starts) and you to be logged in to the site.
- LinkedIn and Upwork prohibit automation and are OFF by default; email alerts are the safer route for them.
