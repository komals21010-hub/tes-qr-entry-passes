import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

import qrcode
from PIL import Image, ImageDraw, ImageFont
from qrcode.constants import ERROR_CORRECT_M

EVENT_NAME = "TES Tech Workshop 2026"
SOCIETY_NAME = "The Enigma Society (TES)"
EVENT_CODE = "TES26"
EVENT_DATE = "Dec 10, 2026  |  Main Auditorium"
VALIDATOR_BASE_URL = "https://komals21010-hub.github.io/tes-qr-entry-passes/validator.html"
DEFAULT_ADMIN_PIN = "TES2026"

PASS_W, PASS_H = 900, 1400

BG_OUTER = "#090D16"
CARD_BG = "#0F172A"
CARD_INNER = "#111C33"
BORDER_COLOR = "#1E293B"
ACCENT_CYAN = "#38BDF8"
ACCENT_INDIGO = "#818CF8"
ACCENT_GREEN = "#34D399"
TEXT_PRIMARY = "#F8FAFC"
TEXT_MUTED = "#94A3B8"

FONT_PATHS = {
    "sans_bold": [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Supplemental/Trebuchet MS Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ],
    "sans": [
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Supplemental/Trebuchet MS.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ],
}


def get_font(style, size):
    for path in FONT_PATHS[style]:
        if Path(path).is_file():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default(size=size)


def clean_text(value):
    return " ".join((value or "").split())


def hash_pin(pin):
    return hashlib.sha256((pin or "").strip().encode("utf-8")).hexdigest()


def make_ticket_id(email, event_code=EVENT_CODE):
    # hash normalized email + event code so every rerun gives the exact same ticket ID
    normalized = f"{event_code}:{email.strip().lower()}".encode("utf-8")
    digest = hashlib.sha256(normalized).hexdigest().upper()
    return f"{event_code}-{digest[:4]}-{digest[4:8]}"


def sign_ticket(ticket_id, admin_pin):
    payload = f"{ticket_id.strip().upper()}:{(admin_pin or '').strip()}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:10]


def make_qr_url(ticket_id, admin_pin=DEFAULT_ADMIN_PIN):
    sig = sign_ticket(ticket_id, admin_pin)
    return f"{VALIDATOR_BASE_URL}?id={ticket_id}&s={sig}"


def format_year(raw_year):
    y = clean_text(raw_year)
    labels = {"1": "1st Year", "2": "2nd Year", "3": "3rd Year", "4": "4th Year"}
    return labels.get(y, f"Year {y}" if y else "N/A")


def load_tickets(csv_path, event_name=EVENT_NAME, admin_pin=DEFAULT_ADMIN_PIN):
    seen_emails = set()
    tickets = []
    stats = {"total_rows": 0, "blank_skipped": 0, "duplicate_skipped": 0}

    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            stats["total_rows"] += 1
            name = clean_text(row.get("name"))
            email = clean_text(row.get("email")).lower()
            year = clean_text(row.get("year"))
            branch = clean_text(row.get("branch")) or "N/A"

            if not name or not email:
                stats["blank_skipped"] += 1
                continue

            if email in seen_emails:
                stats["duplicate_skipped"] += 1
                continue

            seen_emails.add(email)
            ticket_id = make_ticket_id(email)
            tickets.append({
                "ticket_id": ticket_id,
                "qr_url": make_qr_url(ticket_id, admin_pin),
                "name": name,
                "email": email,
                "year": year,
                "branch": branch,
                "event": event_name,
                "society": SOCIETY_NAME,
            })

    return tickets, stats


def fit_name_lines(draw, text, max_width):
    for size in range(44, 25, -2):
        font = get_font("sans_bold", size)
        box = draw.textbbox((0, 0), text, font=font)
        if box[2] - box[0] <= max_width:
            return [text], font

    words = text.split()
    if len(words) > 1:
        best = min(
            range(1, len(words)),
            key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))),
        )
        lines = [" ".join(words[:best]), " ".join(words[best:])]
    else:
        lines = [text]

    for size in range(32, 20, -2):
        font = get_font("sans_bold", size)
        max_w = max(
            draw.textbbox((0, 0), line, font=font)[2]
            - draw.textbbox((0, 0), line, font=font)[0]
            for line in lines
        )
        if max_w <= max_width:
            return lines, font

    return lines, get_font("sans_bold", 20)


def make_qr(payload, box_size=456):
    qr = qrcode.QRCode(version=None, error_correction=ERROR_CORRECT_M, box_size=12, border=3)
    qr.add_data(payload)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="#090D16", back_color="#FFFFFF").convert("RGB")
    return qr_img.resize((box_size, box_size), Image.Resampling.NEAREST)


def render_pass(ticket):
    img = Image.new("RGB", (PASS_W, PASS_H), BG_OUTER)
    draw = ImageDraw.Draw(img)

    margin = 48
    draw.rounded_rectangle([margin, margin, PASS_W - margin, PASS_H - margin], radius=32, fill=CARD_BG, outline=BORDER_COLOR, width=3)
    draw.rounded_rectangle([margin + 32, margin + 12, PASS_W - margin - 32, margin + 20], radius=4, fill=ACCENT_CYAN)

    # header pill
    pill_x0, pill_y0, pill_x1, pill_y1 = 96, 108, 496, 152
    draw.rounded_rectangle([pill_x0, pill_y0, pill_x1, pill_y1], radius=22, fill=CARD_INNER, outline=BORDER_COLOR, width=2)
    draw.ellipse([pill_x0 + 18, pill_y0 + 16, pill_x0 + 30, pill_y0 + 28], fill=ACCENT_GREEN)
    draw.text((pill_x0 + 42, pill_y0 + 22), "THE ENIGMA SOCIETY · ENTRY PASS", font=get_font("sans_bold", 16), fill=TEXT_PRIMARY, anchor="lm")

    # event title
    event_font = get_font("sans_bold", 44)
    draw.text((96, 198), "TES Tech", font=event_font, fill=TEXT_PRIMARY, anchor="la")
    draw.text((96, 250), "Workshop 2026", font=event_font, fill=ACCENT_CYAN, anchor="la")
    draw.text((96, 316), EVENT_DATE, font=get_font("sans", 22), fill=TEXT_MUTED, anchor="la")

    # attendee box
    draw.rounded_rectangle([96, 378, PASS_W - 96, 650], radius=20, fill=CARD_INNER, outline=BORDER_COLOR, width=2)
    label_font = get_font("sans_bold", 16)
    val_font = get_font("sans_bold", 26)

    draw.text((132, 412), "ATTENDEE NAME", font=label_font, fill=TEXT_MUTED, anchor="la")
    lines, name_font = fit_name_lines(draw, ticket["name"], 636)
    if len(lines) == 1:
        draw.text((132, 444), lines[0], font=name_font, fill=TEXT_PRIMARY, anchor="la")
    else:
        draw.text((132, 438), lines[0], font=name_font, fill=TEXT_PRIMARY, anchor="la")
        draw.text((132, 476), lines[1], font=name_font, fill=TEXT_PRIMARY, anchor="la")

    draw.line([(132, 540), (PASS_W - 132, 540)], fill=BORDER_COLOR, width=2)

    draw.text((132, 566), "YEAR", font=label_font, fill=TEXT_MUTED, anchor="la")
    draw.text((132, 594), format_year(ticket["year"]), font=val_font, fill=TEXT_PRIMARY, anchor="la")

    draw.text((460, 566), "BRANCH", font=label_font, fill=TEXT_MUTED, anchor="la")
    draw.text((460, 594), ticket["branch"], font=val_font, fill=ACCENT_INDIGO, anchor="la")

    # ticket perforation divider
    perf_y = 708
    for x in range(104, PASS_W - 104, 24):
        draw.line([(x, perf_y), (x + 12, perf_y)], fill="#334155", width=3)
    r = 24
    draw.ellipse([margin - r, perf_y - r, margin + r, perf_y + r], fill=BG_OUTER)
    draw.ellipse([PASS_W - margin - r, perf_y - r, PASS_W - margin + r, perf_y + r], fill=BG_OUTER)

    # QR code holds signed validator URL (ID is hidden from the printed card)
    qr_box, pad = 456, 24
    panel_w = qr_box + pad * 2
    px0 = (PASS_W - panel_w) // 2
    py0 = 758
    draw.rounded_rectangle([px0, py0, px0 + panel_w, py0 + panel_w], radius=24, fill="#FFFFFF")
    img.paste(make_qr(ticket["qr_url"], box_size=qr_box), (px0 + pad, py0 + pad))

    draw.text((PASS_W // 2, py0 + panel_w + 48), "ADMIN SCAN ONLY · PRESENT AT ENTRY DESK", font=label_font, fill=TEXT_MUTED, anchor="mm")

    return img


def export_manifest(tickets, manifest_path, js_path, admin_pin=DEFAULT_ADMIN_PIN):
    pin_hash = hash_pin(admin_pin)
    records = {t["ticket_id"]: t for t in tickets}
    manifest_data = {"admin_pin_hash": pin_hash, "tickets": records}
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest_data, indent=2), encoding="utf-8")
    js_path.write_text(
        "// Auto-generated by generate_passes.py\n"
        f"window.TES_ADMIN_PIN_HASH = {json.dumps(pin_hash)};\n"
        f"window.TES_TICKETS = {json.dumps(records, indent=2)};\n",
        encoding="utf-8",
    )


def main():
    base_dir = Path(__file__).parent
    parser = argparse.ArgumentParser(description="Generate TES QR entry passes with an Admin PIN.")
    parser.add_argument("--csv", type=Path, default=base_dir / "registrations.csv")
    parser.add_argument("--pin", type=str, default=DEFAULT_ADMIN_PIN, help="Admin PIN used to lock and verify QR passes")
    args = parser.parse_args()

    out_dir = base_dir / "output" / "passes"
    manifest_path = base_dir / "output" / "tickets_manifest.json"
    js_path = base_dir / "output" / "validator_data.js"

    tickets, stats = load_tickets(args.csv, admin_pin=args.pin)
    out_dir.mkdir(parents=True, exist_ok=True)
    for old_png in out_dir.glob("*.png"):
        old_png.unlink()

    print(f"Loaded {stats['total_rows']} rows (skipped {stats['blank_skipped']} blank, {stats['duplicate_skipped']} duplicate emails).")
    for idx, t in enumerate(tickets, start=1):
        safe_name = re.sub(r"[^A-Za-z0-9]+", "_", t["name"]).strip("_") or "attendee"
        out_path = out_dir / f"{idx:02d}_{safe_name}.png"
        render_pass(t).save(out_path, format="PNG")
        print(f"[{idx:02d}/{len(tickets):02d}] {t['ticket_id']} | {t['name']} -> {out_path.name}")

    export_manifest(tickets, manifest_path, js_path, admin_pin=args.pin)
    print(f"\nSaved {len(tickets)} passes and manifest at {manifest_path} (Admin PIN bound).")


if __name__ == "__main__":
    main()
