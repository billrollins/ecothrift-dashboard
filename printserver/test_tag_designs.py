"""1.9.12 (owner 2026-10-29): the Classic and Thrift+ Perks price tags are drawn by the print server, never sent as a
picture from Dash. Every design renders at the common label sizes with nothing clipped.

Run from printserver/: ``python -m pytest -p no:django -o addopts="" test_tag_designs.py``.
"""
from __future__ import annotations

import asyncio
import importlib.util
import unittest
from unittest import mock

from services import tag_designs as td

SIZES = [(1.5, 1.0), (2.0, 1.0), (2.25, 1.25), (3.0, 2.0)]
DATA = {
    "text": "$24.99",
    "qr_data": "ITM0226342",
    "product_title": "KitchenAid Artisan 5 qt Stand Mixer, Empire Red, with the wide bowl and the extra attachments",
    "product_brand": "KitchenAid",
    "include_text": True,
    "retail_text": "Retail $449.99",
}
VARIANTS = {
    "full": DATA,
    "as_is": {**DATA, "as_is": True},
    "no_retail": {**DATA, "retail_text": ""},
    "whole_dollars": {**DATA, "text": "$8.00"},
    "sub_dollar": {**DATA, "text": "$0.75"},
    "big_price": {**DATA, "text": "$1,249.99"},
    "na": {**DATA, "include_text": False},
    "long_word": {**DATA, "product_title": "Supercalifragilisticexpialidocious Blender"},
    "bare": {"text": "$5.00", "qr_data": "ITM1"},
}
LAYOUTS = {
    "price": lambda data, w, h, dpi: td.layout_price_tag(data, w, h),
    "perks": td.layout_perks_tag,
}
DRAWS = {"price": td.draw_price_tag, "perks": td.draw_perks_tag}


class PriceTagDesignTests(unittest.TestCase):
    def test_renders_at_the_label_size_in_black_and_white(self):
        for name, draw in DRAWS.items():
            for w_in, h_in in SIZES:
                for dpi in (203, 300):
                    with self.subTest(design=name, size=f"{w_in}x{h_in}@{dpi}"):
                        img = draw(DATA, w_in, h_in, dpi)
                        self.assertEqual(img.size, (round(w_in * dpi), round(h_in * dpi)))
                        self.assertEqual(set(img.tobytes()) - {0, 255}, set())
                        self.assertGreater(len(set(img.tobytes())), 1)

    def test_every_variant_renders_and_no_text_is_clipped(self):
        for name, layout in LAYOUTS.items():
            for w_in, h_in in SIZES:
                w, h = round(w_in * 203), round(h_in * 203)
                for label, data in VARIANTS.items():
                    with self.subTest(design=name, size=f"{w_in}x{h_in}", variant=label):
                        ops = layout(data, w, h, 203)
                        td._paint_ops(ops, w, h)
                        texts = [op for op in ops if op["kind"] == "text" and op["text"]]
                        self.assertTrue(texts)
                        for op in texts:
                            left, top, right, bottom = td.text_bounds(op)
                            self.assertGreaterEqual(left, 0, op["text"])
                            self.assertGreaterEqual(top, 0, op["text"])
                            self.assertLessEqual(right, w, op["text"])
                            self.assertLessEqual(bottom, h, op["text"])
                        for op in ops:
                            if op["kind"] == "qr":
                                self.assertGreaterEqual(op["x"], 0)
                                self.assertGreaterEqual(op["y"], 0)
                                self.assertLessEqual(op["x"] + op["size"], w)
                                self.assertLessEqual(op["y"] + op["size"], h)
                            if op["kind"] == "logo":
                                self.assertLessEqual(op["x"] + op["w"], w)
                                self.assertLessEqual(op["y"] + op["h"], h)

    def test_perks_qr_is_the_link_with_whole_three_dot_modules_and_the_strip_matches_as_is(self):
        for as_is, strip in ((False, td.STRIP_RETURNS), (True, td.STRIP_AS_IS)):
            ops = td.layout_perks_tag({**DATA, "as_is": as_is}, 457, 254, 203)
            qr = next(op for op in ops if op["kind"] == "qr")
            self.assertEqual(qr["data"], "HTTPS://ECOTHRIFT.US/I/ITM0226342")
            self.assertGreaterEqual(qr["size"] // (td.qr_modules(qr["data"], qr.get("ecc", "H")) + 2), 3)
            self.assertIn(strip, [op["text"] for op in ops if op["kind"] == "text"])
            self.assertIn("OUR PRICE", [op["text"] for op in ops if op["kind"] == "text"])

    def test_classic_qr_is_the_plain_sku_and_retail_is_optional(self):
        ops = td.layout_price_tag(DATA, 305, 203)
        self.assertEqual(next(op for op in ops if op["kind"] == "qr")["data"], "ITM0226342")
        self.assertIn("Retail $449.99", [op["text"] for op in ops if op["kind"] == "text"])
        bare = td.layout_price_tag(VARIANTS["no_retail"], 305, 203)
        self.assertFalse(any(op["text"].startswith("Retail") for op in bare if op["kind"] == "text"))

    def test_price_parsing_matches_dash(self):
        self.assertEqual(td.parse_price("$1,234.5"), ("1,234", ".50"))
        self.assertEqual(td.parse_price("N/A"), None)
        self.assertEqual(td.parse_price("$.75"), ("0", ".75"))
        self.assertEqual(td.perks_price("$12.00"), "$12")
        self.assertEqual(td.perks_price("$12.50"), "$12.50")


PALLET = {"order_number": "TRGET-ODH-78G9", "pallet": "PTBN94337", "qr": "PTBN94337", "vendor": "Target", "count": ""}


class PalletTagTests(unittest.TestCase):
    """1.11.0 (Dash Update #282): the pallet tag, made for 3 x 2 and still whole at the other sizes."""

    def test_renders_black_and_white_at_every_size(self):
        variants = {
            "manifest": PALLET,
            "numbered": {**PALLET, "pallet": "PALLET 3", "qr": "#3", "count": "3 of 6"},
            "long": {**PALLET, "order_number": "WAYFR-OC0-F475-EXTRA-LONG", "pallet": "LIQ:3PL:PALLET:LNRM:PAL-82404"},
            "bare": {"pallet": "PALLET 1"},
        }
        for label, data in variants.items():
            for w_in, h_in in SIZES:
                with self.subTest(variant=label, size=f"{w_in}x{h_in}"):
                    img = td.draw_pallet_tag(data, w_in, h_in, 203)
                    self.assertEqual(img.size, (round(w_in * 203), round(h_in * 203)))
                    self.assertEqual(set(img.tobytes()) - {0, 255}, set())

    def test_qr_has_whole_dots(self):
        mods = td.qr_modules("PTBN94337", "M") + 2
        box = min(406 - round(406 * 0.22) - 2 * max(4, round(406 * 0.04)), round(609 * 0.42))
        self.assertGreaterEqual(box // mods, 6)  # at least 6 dots a module on a 3 x 2 label

    def test_qr_reads_back(self):
        try:
            import zxingcpp
        except ImportError:
            self.skipTest("zxingcpp is not installed; frontend reader check: workspace/p281/qr_read.mjs")
        for data in (PALLET, {**PALLET, "pallet": "EXTRA 2", "qr": "EXTRA-2"}):
            img = td.draw_pallet_tag(data, 3.0, 2.0, 203)
            self.assertIn(data["qr"], [r.text for r in zxingcpp.read_barcodes(img)])


@unittest.skipUnless(importlib.util.find_spec("pydantic") and importlib.util.find_spec("fastapi"),
                     "needs the print server's pydantic and fastapi")
class TagsRouteTests(unittest.TestCase):
    def test_price_and_perks_jobs_are_drawn_and_printed_in_order(self):
        from models import TagsPrintRequest
        from routers import labels

        req = TagsPrintRequest(
            tags=[
                {"kind": "price", "data": DATA, "doc_name": "a"},
                {"kind": "perks", "data": {**DATA, "as_is": True}, "doc_name": "b"},
                {"kind": "restoration", "data": {"sku": "ITM1", "title": "Lamp", "needs": ["clean"]}},
                {"kind": "test"},
                {"kind": "pallet", "data": PALLET},
            ],
            w_in=2.25, h_in=1.25, dpi=203,
        )
        with mock.patch.object(labels, "resolve_printer", return_value="P"), \
                mock.patch.object(labels, "send_image") as send:
            res = asyncio.run(labels.print_tags(req))
        self.assertTrue(res.success, res.error)
        self.assertEqual(send.call_count, 5)
        for call in send.call_args_list:
            self.assertEqual(call.args[1].size, (457, 254))
            self.assertEqual(call.args[2], 203)
        self.assertEqual([c.kwargs["doc_name"] for c in send.call_args_list][:2], ["a", "b"])

    def test_unknown_kind_is_refused(self):
        from models import TagsPrintRequest
        from routers import labels

        req = TagsPrintRequest(tags=[{"kind": "nope"}])
        with mock.patch.object(labels, "resolve_printer", return_value="P"), mock.patch.object(labels, "send_image"):
            res = asyncio.run(labels.print_tags(req))
        self.assertFalse(res.success)


if __name__ == "__main__":
    unittest.main()


class WhiteElephantTagTests(unittest.TestCase):
    """1.12.0 (Dash Update #285): the White Elephant tag (BC2), whole at every size, black and white only."""

    def test_draws_at_every_size(self):
        cases = {
            "kids": {"band": "WHITE ELEPHANT", "type": "KIDS", "price": "10.00", "qr": "HTTPS://ECOTHRIFT.US/I/WE-K10"},
            "x": {"band": "X-WHITE ELEPHANT", "type": "ADULTS 18+", "price": "5.00",
                  "qr": "HTTPS://ECOTHRIFT.US/I/WE-X5", "cheeky": True},
            "convert": {"band": "WHITE ELEPHANT", "type": "FOR ANYONE", "price": "20.00",
                        "qr": "HTTPS://ECOTHRIFT.US/I/WE-ITM0226342"},
        }
        for name, data in cases.items():
            for w_in, h_in in SIZES:
                with self.subTest(name=name, size=(w_in, h_in)):
                    img = td.draw_white_elephant_tag(data, w_in, h_in, 203)
                    self.assertEqual(img.size, (round(w_in * 203), round(h_in * 203)))
                    self.assertLessEqual(set(img.getdata()), {0, 255})

    def test_bin_tag_sizes(self):
        data = {"title": "Mainstays 12-Piece Stoneware Dinnerware Set", "retail": "$28", "band": "WEEKLY",
                "days": [["Fri", "$14", "$13"], ["Sat", "$13", "$11"], ["Sun", "$11", "$10"], ["Mon", "$6", "$4"],
                         ["Tue", "$4", "$3"], ["Wed", "$3", "$1"], ["Thu", "$1", "FREE"]],
                "qr": "HTTPS://ECOTHRIFT.US/I/BN-ITM0012345"}
        for w_in, h_in in ((1.5, 1.0), (2.25, 1.25), (3.0, 2.0), (2.0, 1.0)):
            img = td.draw_bin_tag(data, w_in, h_in, 203)
            self.assertEqual(img.size, (round(w_in * 203), round(h_in * 203)))
            self.assertLessEqual(set(img.getdata()), {0, 255})
        self.assertEqual(td.draw_bin_tag({}, 1.5, 1.0, 203).size, (304, 203))

    def test_bin_title_is_one_line_cut_at_a_whole_word(self):
        d = td._MEASURE_DRAW
        self.assertEqual(td.bin_title(d, "Wall Mirror", 437, 21), "Wall Mirror")
        cut = td.bin_title(d, "Kleenex Professional Facial Tissue, Case of 48 Boxes, 100 Sheets Each, White", 437, 21)
        self.assertEqual(cut, "Kleenex Professional Facial Tissue")
        self.assertTrue(0 < len(td.bin_title(d, "X" * 90, 437, 21)) < 90)

    def test_price_words(self):
        self.assertEqual([td.we_dollars(p) for p in ("10.00", "$5", "7.50", "")], ["10", "5", "7.50", ""])
