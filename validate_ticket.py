import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlparse


def hash_pin(pin):
    return hashlib.sha256((pin or "").strip().encode("utf-8")).hexdigest()


def parse_qr_input(raw_value):
    text = (raw_value or "").strip()
    if "://" in text or "id=" in text:
        qs = parse_qs(urlparse(text).query)
        tid = qs.get("id", [""])[0].strip().upper()
        sig = qs.get("s", [""])[0].strip().lower()
        return tid, sig
    return text.upper(), ""


def load_manifest(manifest_path):
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Manifest not found at {manifest_path}. Run generate_passes.py first.")
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if "tickets" in data:
        return data.get("admin_pin_hash", ""), data["tickets"]
    return "", data


def check_in_ticket(raw_value, admin_pin, manifest_path, checkin_log_path):
    expected_hash, records = load_manifest(manifest_path)
    if expected_hash and hash_pin(admin_pin) != expected_hash:
        return "bad_pin", "", None, None

    ticket_id, sig = parse_qr_input(raw_value)
    if sig:
        expected_sig = hashlib.sha256(f"{ticket_id}:{(admin_pin or '').strip()}".encode("utf-8")).hexdigest()[:10]
        if sig != expected_sig:
            return "bad_sig", ticket_id, None, None

    record = records.get(ticket_id)
    if not record:
        return "invalid", ticket_id, None, None

    checked_in = {}
    if checkin_log_path.is_file():
        checked_in = json.loads(checkin_log_path.read_text(encoding="utf-8"))

    if ticket_id in checked_in:
        return "duplicate", ticket_id, record, checked_in[ticket_id]

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    checked_in[ticket_id] = {"name": record["name"], "checked_in_at": timestamp}
    checkin_log_path.parent.mkdir(parents=True, exist_ok=True)
    checkin_log_path.write_text(json.dumps(checked_in, indent=2), encoding="utf-8")
    return "valid", ticket_id, record, checked_in[ticket_id]


def main():
    base_dir = Path(__file__).parent
    manifest_path = base_dir / "output" / "tickets_manifest.json"
    checkin_log_path = base_dir / "output" / "checked_in.json"

    args = sys.argv[1:]
    pin = None
    positional = []
    i = 0
    while i < len(args):
        if args[i] == "--pin" and i + 1 < len(args):
            pin = args[i + 1]
            i += 2
        else:
            positional.append(args[i])
            i += 1

    if pin is None:
        pin = input("Enter Admin PIN: ").strip()

    expected_hash, _ = load_manifest(manifest_path)
    if expected_hash and hash_pin(pin) != expected_hash:
        print("ACCESS DENIED: Invalid Admin PIN.")
        sys.exit(3)

    if positional and positional[0] == "--reset":
        if checkin_log_path.exists():
            checkin_log_path.unlink()
        print("Check-in log cleared.")
        sys.exit(0)

    raw_id = positional[0] if positional else input("Enter or scan Ticket ID / URL: ").strip()
    status, ticket_id, record, entry = check_in_ticket(raw_id, pin, manifest_path, checkin_log_path)

    if status == "valid":
        print(f"VALID ENTRY PASS (CHECKED IN): {ticket_id}")
        print(f"  Name    : {record['name']}")
        print(f"  Event   : {record['event']}")
        print(f"  Society : {record.get('society', 'The Enigma Society (TES)')}")
        print(f"  Year    : {record['year']}")
        print(f"  Branch  : {record['branch']}")
        print(f"  Time    : {entry['checked_in_at']}")
        sys.exit(0)
    elif status == "duplicate":
        print(f"DUPLICATE ENTRY BLOCKED: {ticket_id} ({record['name']}) already checked in at {entry['checked_in_at']}")
        sys.exit(2)
    elif status == "bad_sig":
        print(f"INVALID SIGNATURE FOR ADMIN PIN: {ticket_id}")
        sys.exit(3)
    else:
        print(f"INVALID TICKET ID: '{raw_id}'")
        sys.exit(1)


if __name__ == "__main__":
    main()
