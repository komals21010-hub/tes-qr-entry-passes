import tempfile
import unittest
from pathlib import Path

from generate_passes import export_manifest, load_tickets, make_qr_url, make_ticket_id
from validate_ticket import check_in_ticket


class TestPasses(unittest.TestCase):
    def test_ticket_id_is_deterministic_and_unique(self):
        id1 = make_ticket_id("one@example.test")
        id2 = make_ticket_id("  ONE@example.test  ")
        id3 = make_ticket_id("two@example.test")
        self.assertEqual(id1, id2)
        self.assertNotEqual(id1, id3)
        self.assertTrue(id1.startswith("TES26-"))
        self.assertIn(f"?id={id1}&s=", make_qr_url(id1, "CUSTOM99"))

    def test_custom_admin_pin_and_duplicate_blocking(self):
        csv_path = Path(__file__).parent / "registrations.csv"
        custom_pin = "MYCLUB99"
        tickets, stats = load_tickets(csv_path, admin_pin=custom_pin)
        self.assertEqual(stats["blank_skipped"], 3)
        self.assertEqual(stats["duplicate_skipped"], 4)
        self.assertEqual(len(tickets), 25)
        self.assertEqual(len({t["ticket_id"] for t in tickets}), 25)

        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "manifest.json"
            js_file = Path(tmp) / "data.js"
            checkin_log = Path(tmp) / "checked_in.json"
            export_manifest(tickets, manifest, js_file, admin_pin=custom_pin)

            sample = tickets[0]
            # Wrong admin PIN is rejected
            bad_pin_status, _, _, _ = check_in_ticket(sample["qr_url"], "WRONG", manifest, checkin_log)
            self.assertEqual(bad_pin_status, "bad_pin")

            # Correct custom PIN checks in on first scan
            status1, tid1, rec1, _ = check_in_ticket(sample["qr_url"], custom_pin, manifest, checkin_log)
            self.assertEqual(status1, "valid")
            self.assertEqual(tid1, sample["ticket_id"])
            self.assertEqual(rec1["name"], sample["name"])

            # Repeat scan is blocked as duplicate
            status2, _, _, _ = check_in_ticket(sample["ticket_id"], custom_pin, manifest, checkin_log)
            self.assertEqual(status2, "duplicate")

            # Fake ID is rejected
            status3, _, _, _ = check_in_ticket("TES26-0000-FAKE", custom_pin, manifest, checkin_log)
            self.assertEqual(status3, "invalid")


if __name__ == "__main__":
    unittest.main()
