# TES QR Entry Passes

Python script using `Pillow` and `qrcode` to generate QR entry passes and validate ticket IDs for **The Enigma Society (TES)**.

- **Admin Pass Generator (Web):** [https://komals21010-hub.github.io/tes-qr-entry-passes/generator.html](https://komals21010-hub.github.io/tes-qr-entry-passes/generator.html)
- **Live Admin Check-In (Web):** [https://komals21010-hub.github.io/tes-qr-entry-passes/validator.html](https://komals21010-hub.github.io/tes-qr-entry-passes/validator.html)
- **Interactive Walkthrough:** [https://komals21010-hub.github.io/tes-qr-entry-passes/walkthrough.html](https://komals21010-hub.github.io/tes-qr-entry-passes/walkthrough.html)

## Sample Passes

Standard name (`TES26-04AD-1241`):

![Sample One entry pass](output/passes/01_Sample_One.png)

Standard attendee (`TES26-73F6-338B`):

![Aarav Sharma entry pass](output/passes/03_Aarav_Sharma.png)

Long name auto-fit (`TES26-CF6B-B30E`):

![Harshavardhan entry pass](output/passes/06_Harshavardhan_Venkatasubramanian.png)

## What it does
- Reads `registrations.csv` (32 rows), skips 3 blank rows and 4 duplicate emails (ignoring case and extra spaces), and generates 25 unique passes
- Uses `SHA-256("TES26:" + email)` so each person gets a unique Ticket ID (`TES26-XXXX-XXXX`) that stays the exact same every time you rerun the script
- Renders a `900 x 1400` PNG pass per person showing name, event, year, branch, and a QR code linking to the validator (`?id=TES26-XXXX-XXXX`) without printing the Ticket ID text on the card
- Locks both the CLI checker (`validate_ticket.py`) and web checker (`validator.html`) behind an Admin PIN (`TES2026`), includes a built-in live camera QR scanner (`Open Camera to Scan` / `Scan More`), and raises a duplicate-entry warning if a pass is scanned twice

## How to run

### Option 1: Directly in the browser (no install)
1. Open the **[Admin Pass Generator](https://komals21010-hub.github.io/tes-qr-entry-passes/generator.html)**, create your own Admin PIN (default `TES2026`), add students or upload a `.csv`, and download the PNG passes.
2. Open **[Admin Check-In](https://komals21010-hub.github.io/tes-qr-entry-passes/validator.html)** and unlock with that same PIN to scan passes and block duplicate entry.

### Option 2: Locally with Python
```bash
git clone https://github.com/komals21010-hub/tes-qr-entry-passes.git
cd tes-qr-entry-passes
pip install -r requirements.txt
python3 generate_passes.py --pin MYPIN99
```

### Validate a Ticket ID via CLI (Bonus)
```bash
python3 validate_ticket.py TES26-04AD-1241 --pin MYPIN99
python3 validate_ticket.py --reset --pin MYPIN99   # clear local check-in log
```

Or open the live web checker at [https://komals21010-hub.github.io/tes-qr-entry-passes/validator.html](https://komals21010-hub.github.io/tes-qr-entry-passes/validator.html) and unlock once with Admin PIN **`TES2026`**.

> Note: Keep the repository public while your submission is reviewed; for a real event, store the ticket manifest and check-in log on a backend server (like Firebase or Google Apps Script) so non-admins cannot inspect the ticket list.

### Run Tests
```bash
python3 -m unittest -v
```
