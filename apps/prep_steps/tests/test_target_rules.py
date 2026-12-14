"""Category and Type rules on Target truck 463's real manifest lines (Dash #242, 12-14): the misses seen on the first
truck priced by Type and Few/Deep."""
import json
from pathlib import Path

from django.test import TestCase
from django.utils import timezone

from apps.core.models import AppSetting
from apps.inventory.models import PreprocessingRow, PurchaseOrder, Vendor
from apps.prep_steps.services import rules as R
from apps.prep_steps.services import send as SD
from apps.prep_steps.services import truck as T

FIXTURE = Path(__file__).parent / 'fixtures' / 'target_463.json'


class TargetTruckRuleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        data = json.loads(FIXTURE.read_text(encoding='utf-8'))
        vendor = Vendor.objects.create(name='Target', code='TGT463')
        cls.po = PurchaseOrder.objects.create(vendor=vendor, order_number='TRGET-T463', ordered_date=timezone.localdate(),
                                              manifest_headers=data['headers'])
        for r in data['rows']:
            PreprocessingRow.objects.create(purchase_order=cls.po, row_number=r['row'], raw_row=r['raw'])
        AppSetting.objects.update_or_create(key=R.TYPE_DEPTH_SETTING, defaults={'value': True})
        cls.prep = T.start_final(cls.po)
        cls.lines = {x.row_number: x for x in cls.prep.lines.all()}

    def line(self, row):
        return self.lines[row]

    def test_office_goods_on_a_seasonal_pallet_are_office_goods(self):
        # Category SEASONAL, Seller Category SCHOOL-OFFICE SUPPLIES
        for row in (1, 59, 72, 289):  # Cricut Maker, paper trimmer, shredder, wall calendar
            x = self.line(row)
            self.assertEqual(x.category, 'Office & school supplies', (row, x.title))
            self.assertEqual(x.price_class.split('-')[0], 'EVRY', (row, x.title))
        x = self.line(61)  # fire chest: Department GARAGE & HARDWARE
        self.assertEqual(x.category, 'Tools & hardware')

    def test_balloon_garland_and_halloween_wreath_are_not_christmas(self):
        for row in (13, 121):
            x = self.line(row)
            self.assertNotEqual(x.price_class.split('-')[0], 'XMS', (row, x.title))
        self.assertEqual(self.line(13).subcategory, 'Balloons & banners')

    def test_christmas_without_the_word_in_the_cleaned_title_is_christmas(self):
        # pre-lit flocked porch pot trees, a pop-up penguin and snowman ("Christmas" only past 60 letters)
        for row in (2, 11, 41, 62):
            x = self.line(row)
            self.assertEqual(x.price_class.split('-')[0], 'XMS', (row, x.title))
            self.assertEqual(x.category, 'Party, seasonal & novelty', (row, x.title))

    def test_trim_a_tree_alone_is_not_christmas(self):
        x = self.line(33)  # faux olive tree, filed TRIM A TREE
        self.assertNotEqual(x.price_class.split('-')[0], 'XMS', x.title)
        x = self.line(261)  # Crayola "stocking stuffers"
        self.assertNotEqual(x.price_class.split('-')[0], 'XMS', x.title)

    def test_outdoor_games_are_not_mixed_lots(self):
        for row in (14, 30):  # H2OGO water park, Eastpoint gaga ball pit: Department SPORTING GOODS
            x = self.line(row)
            self.assertEqual(x.category, 'Sports & outdoors', (row, x.title))
            self.assertNotEqual(x.price_class.split('-')[0], 'UNSR', (row, x.title))

    def test_a_line_with_no_retail_is_listed_by_row_on_send(self):
        x = self.line(321)
        self.assertFalse(x.retail)
        self.assertFalse(x.price)
        rows = SD.open_counts(self.prep, list(self.prep.lines.all()))['no_retail_rows']
        self.assertEqual([r['row'] for r in rows], [321])
        self.assertTrue(rows[0]['title'])
