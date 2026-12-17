import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi.testclient import TestClient  # noqa: E402

from services import settings_store, workspace  # noqa: E402

PINK = {"name": "Rollo A", "brand": "Rollo", "number": 2, "size": "2.25x1.25", "color": "pink"}
GREEN = {"name": "Nelko B", "brand": "Nelko", "number": 1, "size": "1.5x1", "color": "green"}
RECEIPT = {"name": "POS", "brand": "Munbyn", "number": 3}


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        p = patch.object(settings_store, "SETTINGS_FILE", Path(folder.name) / "settings.json")
        p.start()
        self.addCleanup(p.stop)
        from main import app
        self.client = TestClient(app)

    def test_cards_are_kept_and_the_two_old_settings_follow(self):
        ws = workspace.save({"area": "Retail", "number": 1, "printers": [PINK, RECEIPT, GREEN]})
        self.assertEqual([c["number"] for c in ws["printers"]], [1, 2, 3])
        self.assertEqual(workspace.read(), ws)
        self.assertEqual((settings_store.get("label_printer"), settings_store.get("receipt_printer")), ("Nelko B", "POS"))

    def test_a_desk_with_only_pink_keeps_its_label_printer(self):
        settings_store.update({"label_printer": "Old"})
        workspace.save({"area": "Retail", "number": 1, "printers": [PINK]})
        self.assertEqual(settings_store.get("label_printer"), "Old")

    def test_the_old_settings_call_keeps_the_cards(self):
        workspace.save({"area": "Office", "number": 2, "printers": [GREEN]})
        self.client.put("/settings", json={"label_printer": "X", "receipt_printer": None, "label_size_preset": "1.5x1"})
        self.assertEqual(workspace.read()["printers"][0]["name"], "Nelko B")

    def test_plain_words_for_a_bad_card(self):
        for rows, words in (([PINK, {**GREEN, "number": 2}], "already used"), ([PINK, {**PINK, "number": 5}], "already set up"),
                            ([{**PINK, "color": "red"}], "label loaded"), ([{**PINK, "brand": "HP"}], "brand")):
            r = self.client.put("/workspace", json={"area": "Retail", "printers": rows})
            self.assertEqual(r.status_code, 400)
            self.assertIn(words, r.json()["detail"])

    def test_windows_paper_against_the_label(self):
        self.assertEqual(workspace.paper_state("2.25x1.25", (2.24, 1.26)), "ok")
        self.assertEqual(workspace.paper_state("2.25x1.25", (1.25, 2.25)), "turned")
        self.assertEqual(workspace.paper_state("2.25x1.25", (4.0, 6.0)), "wrong")
        with patch("routers.workspace.label_paper", return_value=((4.0, 6.0), True)):
            r = self.client.put("/workspace", json={"area": "Retail", "number": 1, "printers": [PINK]}).json()
        self.assertEqual(r["printers"][0]["windows"], {"w_in": 4.0, "h_in": 6.0, "state": "wrong", "takes_size": True})

    def test_a_tag_can_carry_its_size(self):
        with patch("routers.labels.resolve_printer", return_value="Rollo A"), patch("routers.labels.send_image") as send:
            for flag, page in ((True, (2.25, 1.25)), (False, None)):
                body = {"tags": [{"kind": "test"}], "w_in": 2.25, "h_in": 1.25, "send_size": flag}
                self.assertTrue(self.client.post("/print/tags", json=body).json()["success"])
                self.assertEqual(send.call_args.kwargs["page_in"], page)


if __name__ == "__main__":
    unittest.main()
