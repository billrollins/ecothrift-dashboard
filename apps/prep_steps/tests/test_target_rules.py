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

    def test_a_garland_sprinkler_is_not_christmas(self):
        from apps.prep_steps.models import PrepLine
        x = PrepLine(title='MINNIDIP Garland Arch Play Sprinkler - Linen Stripe', src_title='', src_subcategory='SPRINKLERS')
        self.assertFalse(R.is_christmas(x))
        x = PrepLine(title='Flocked Pine Garland 9ft', src_title='', src_subcategory='')
        self.assertTrue(R.is_christmas(x))


class NextTrucksRuleTests(TestCase):
    """The 12-14 dry run on the next trucks: Costco 465's real lines (a MIXED_... Category beside a plain Seller
    Category) and Target OA6-6QCP's."""

    @classmethod
    def setUpTestData(cls):
        data = json.loads((Path(__file__).parent / 'fixtures' / 'trucks_1214.json').read_text(encoding='utf-8'))
        AppSetting.objects.update_or_create(key=R.TYPE_DEPTH_SETTING, defaults={'value': True})
        cls.lines = {}
        for key, vname in (('costco_465', 'Costco'), ('target_oa6', 'Target')):
            vendor = Vendor.objects.create(name=vname, code=f'T{key[:6].upper()}')
            po = PurchaseOrder.objects.create(vendor=vendor, order_number=f'DRY-{key}', ordered_date=timezone.localdate(),
                                              manifest_headers=data[key]['headers'])
            for r in data[key]['rows']:
                PreprocessingRow.objects.create(purchase_order=po, row_number=r['row'], raw_row=r['raw'])
            cls.lines[key] = {x.row_number: x for x in T.start_final(po).lines.all()}

    def kind(self, key, row):
        x = self.lines[key][row]
        return x.category, x.price_class.split('-')[0]

    def test_costco_seller_category_beats_a_mixed_pallet_code(self):
        self.assertEqual(self.kind('costco_465', 6), ('Appliances', 'TECH'))  # Garment Care: steamer
        self.assertEqual(self.kind('costco_465', 79), ('Sports & outdoors', 'SEAS'))  # Sporting Goods: weighted vest
        self.assertEqual(self.kind('costco_465', 96), ('Apparel & accessories', 'APRL'))  # Apparel: HEAD shorts
        self.assertEqual(self.kind('costco_465', 105), ('Apparel & accessories', 'APRL'))
        self.assertEqual(self.kind('costco_465', 20), ('Health, beauty & personal care', 'EVRY'))  # water flosser

    def test_reading_glasses_filed_as_media(self):
        self.assertEqual(self.kind('costco_465', 31), ('Health, beauty & personal care', 'EVRY'))  # "+2.00"

    def test_flocked_hangers_are_not_christmas(self):
        self.assertNotEqual(self.kind('costco_465', 40)[1], 'XMS')

    def test_target_mattress_protector_cut_title_is_bedding_not_a_plush_toy(self):
        self.assertEqual(self.kind('target_oa6', 69), ('Bedding & bath', 'HOME'))

    def test_target_blow_mold_and_mixed_codes(self):
        self.assertEqual(self.kind('target_oa6', 305), ('Party, seasonal & novelty', 'XMS'))
        self.assertEqual(self.kind('target_oa6', 784)[0], 'Electronics')  # NO-CONTRACT MOBILE-ACCESSORIES
        self.assertEqual(self.kind('target_oa6', 798)[0], 'Health, beauty & personal care')  # COSMETICS-NAIL CARE
        self.assertEqual(self.kind('target_oa6', 1), ('Bedding & bath', 'HOME'))
