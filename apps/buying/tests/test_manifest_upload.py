"""Tests for manifest template helpers and CSV upload (Phase 4.1A)."""

from __future__ import annotations

from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from apps.buying.models import Auction, CategoryMapping, ManifestRow, ManifestTemplate, Marketplace
from apps.buying.services.ai_key_mapping import map_one_fast_cat_batch
from apps.buying.services.manifest_template import compute_header_signature, standardize_row
from apps.buying.services.manifest_upload import process_manifest_upload
from apps.core.services.llm_router import LLMAPIError


class ManifestTemplateHelpersTests(TestCase):
    def test_compute_header_signature_sorts_and_normalizes(self) -> None:
        sig = compute_header_signature(['Unit Retail', 'brand', 'Qty'])
        self.assertEqual(sig, 'brand,qty,unit-retail')


class StandardizeRowRetailValueTests(SimpleTestCase):
    """`standardize_row` must store retail_value as per-unit MSRP."""

    def _template(self, column_map: dict) -> ManifestTemplate:
        return ManifestTemplate(
            marketplace_id=0,
            header_signature='sig',
            display_name='t',
            column_map=column_map,
            category_fields=[],
            category_field_transforms={},
            is_reviewed=True,
        )

    def test_extended_only_divides_by_quantity(self) -> None:
        tmpl = self._template({
            'quantity': ['Qty'],
            'extended_retail': ['Ext Retail'],
        })
        out = standardize_row(tmpl, {'Qty': '3', 'Ext Retail': '90.00'})
        self.assertEqual(out['quantity'], 3)
        self.assertEqual(out['retail_value'], Decimal('30.00'))

    def test_unit_retail_preferred_over_extended(self) -> None:
        tmpl = self._template({
            'quantity': ['Qty'],
            'retail_value': ['Unit Retail'],
            'extended_retail': ['Ext Retail'],
        })
        out = standardize_row(tmpl, {'Qty': '3', 'Unit Retail': '25.00', 'Ext Retail': '90.00'})
        self.assertEqual(out['retail_value'], Decimal('25.00'))

    def test_extended_only_no_qty_stores_as_is(self) -> None:
        tmpl = self._template({
            'extended_retail': ['Ext Retail'],
        })
        out = standardize_row(tmpl, {'Ext Retail': '50.00'})
        self.assertEqual(out['retail_value'], Decimal('50.00'))

    def test_unit_retail_only_unchanged(self) -> None:
        tmpl = self._template({
            'quantity': ['Qty'],
            'retail_value': ['Unit Retail'],
        })
        out = standardize_row(tmpl, {'Qty': '5', 'Unit Retail': '12.00'})
        self.assertEqual(out['retail_value'], Decimal('12.00'))


class ManifestUploadProcessTests(TestCase):
    def setUp(self) -> None:
        self.marketplace = Marketplace.objects.create(name='Test M', slug='test-m')
        self.auction = Auction.objects.create(marketplace=self.marketplace, external_id='listing-u1')
        cols = ['Brand', 'Category', 'Item Description', 'Qty', 'Unit Retail']
        sig = compute_header_signature(cols)
        self.template = ManifestTemplate.objects.create(
            marketplace=self.marketplace,
            header_signature=sig,
            display_name='Unit test template',
            column_map={
                'title': ['Item Description'],
                'brand': ['Brand'],
                'quantity': ['Qty'],
                'retail_value': ['Unit Retail'],
                'notes': [],
            },
            category_fields=['Category'],
            category_field_transforms={},
            is_reviewed=True,
        )
        CategoryMapping.objects.create(
            source_key='test-toys',
            canonical_category='Toys & games',
            rule_origin=CategoryMapping.RULE_SEEDED,
        )

    def test_process_upload_success(self) -> None:
        csv_text = (
            'Brand,Category,Item Description,Qty,Unit Retail\n'
            'Acme,TOYS,Robot,1,12.00\n'
        )
        body, code = process_manifest_upload(self.auction, csv_text.encode('utf-8'), 'm.csv')
        self.assertEqual(code, 200)
        self.assertEqual(body['rows_saved'], 1)
        self.assertEqual(body['rows_with_fast_cat'], 1)
        self.assertEqual(body['template_source'], 'existing')
        self.assertEqual(body['ai_mappings_created'], 0)
        self.assertEqual(body['unmapped_key_count'], 0)
        self.assertEqual(body['total_batches'], 0)
        row = self.auction.manifest_rows.get(row_number=1)
        self.assertEqual(row.fast_cat_key, 'test-toys')
        self.assertEqual(row.fast_cat_value, 'Toys & games')
        self.assertEqual(row.manifest_template_id, self.template.pk)
        self.assertIsNone(row.canonical_category)

    @override_settings(ANTHROPIC_API_KEY='', AI_MODEL='claude-sonnet-4-6')
    def test_unknown_header_creates_stub_400(self) -> None:
        csv_text = 'A,B\n1,2\n'
        body, code = process_manifest_upload(self.auction, csv_text.encode('utf-8'), 'x.csv')
        self.assertEqual(code, 400)
        self.assertEqual(body.get('template_status'), 'unknown')
        self.assertIn('manifest_template_id', body)
        self.assertEqual(self.auction.manifest_rows.count(), 0)

    def test_unreviewed_template_400(self) -> None:
        cols = ['X', 'Y']
        sig = compute_header_signature(cols)
        ManifestTemplate.objects.create(
            marketplace=self.marketplace,
            header_signature=sig,
            display_name='Unreviewed',
            column_map={'title': 'X'},  # a person began it: the AI never overwrites that
            category_fields=[],
            is_reviewed=False,
        )
        csv_text = 'X,Y\na,b\n'
        body, code = process_manifest_upload(self.auction, csv_text.encode('utf-8'), 'u.csv')
        self.assertEqual(code, 400)
        self.assertEqual(body.get('template_status'), 'not_reviewed')
        self.assertEqual(self.auction.manifest_rows.count(), 0)


class MapFastCatBatchTests(TestCase):
    def setUp(self) -> None:
        self.marketplace = Marketplace.objects.create(name='Test M2', slug='test-m2')
        self.auction = Auction.objects.create(marketplace=self.marketplace, external_id='listing-u2')
        cols = ['Brand', 'Category', 'Item Description', 'Qty', 'Unit Retail']
        from apps.buying.services.manifest_template import compute_header_signature

        sig = compute_header_signature(cols)
        self.template = ManifestTemplate.objects.create(
            marketplace=self.marketplace,
            header_signature=sig,
            display_name='Unit test template 2',
            column_map={
                'title': ['Item Description'],
                'brand': ['Brand'],
                'quantity': ['Qty'],
                'retail_value': ['Unit Retail'],
                'notes': [],
            },
            category_fields=['Category'],
            category_field_transforms={},
            is_reviewed=True,
        )

    @override_settings(ANTHROPIC_API_KEY='', AI_MODEL='claude-sonnet-4-6')
    def test_map_one_batch_no_api_key(self) -> None:
        from apps.core.models import AiAction

        # No model picked in Settings > AI: the env fallback (an Anthropic model with no key) applies.
        AiAction.objects.filter(purpose='KEY_MAPPING').update(model=None, tier='standard')  # Standard: no model here
        ManifestRow.objects.create(
            auction=self.auction,
            row_number=1,
            manifest_template=self.template,
            raw_data={},
            fast_cat_key='orphan-key-no-mapping',
            fast_cat_value=None,
        )
        mapping = dict(CategoryMapping.objects.values_list('source_key', 'canonical_category'))
        body = map_one_fast_cat_batch(self.auction, mapping=mapping)
        self.assertEqual(body.get('error'), 'ai_not_configured')
        self.assertEqual(body.get('has_more'), False)

    @override_settings(ANTHROPIC_API_KEY='test-key', AI_MODEL='claude-sonnet-4-6')
    def test_map_one_batch_timeout_follows_settings_effort(self) -> None:
        """The background manifest pull needs every mapping call bounded: at most two
        attempts, with a longer per-attempt timeout only when Settings > AI asks for effort."""
        ManifestRow.objects.create(
            auction=self.auction,
            row_number=1,
            manifest_template=self.template,
            raw_data={},
            fast_cat_key='needs-a-model',
            fast_cat_value=None,
        )
        for effort, timeout in (('off', 60), ('medium', 90), ('high', 110), ('max', 110)):
            with self.subTest(effort=effort), mock.patch(
                'apps.buying.services.ai_key_mapping.ai_effort', return_value=effort
            ), mock.patch(
                'apps.buying.services.ai_key_mapping.llm_complete',
                side_effect=LLMAPIError('down', kind='connection'),
            ) as call:
                map_one_fast_cat_batch(self.auction, mapping={})
                kwargs = call.call_args.kwargs
                self.assertEqual(kwargs['effort'], effort)
                self.assertEqual(kwargs['timeout'], timeout)
                self.assertEqual(kwargs['max_retries'], 1)

    def test_map_one_batch_no_unmapped_rows(self) -> None:
        mapping = dict(CategoryMapping.objects.values_list('source_key', 'canonical_category'))
        body = map_one_fast_cat_batch(self.auction, mapping=mapping)
        self.assertEqual(body['keys_mapped'], 0)
        self.assertEqual(body['keys_remaining'], 0)
        self.assertEqual(body['has_more'], False)


class DeleteManifestMappingsTests(TestCase):
    """DELETE manifest removes the AI mappings its upload brought in, and only those."""

    def setUp(self) -> None:
        self.marketplace, _ = Marketplace.objects.get_or_create(slug='costco', defaults={'name': 'Costco'})
        cols = ['Brand', 'Category', 'Item Description', 'Qty', 'Unit Retail']
        ManifestTemplate.objects.create(
            marketplace=self.marketplace,
            header_signature=compute_header_signature(cols),
            display_name='Wrong market template',
            column_map={
                'title': ['Item Description'],
                'brand': ['Brand'],
                'quantity': ['Qty'],
                'retail_value': ['Unit Retail'],
            },
            category_fields=['Category'],
            category_field_transforms={},
            is_reviewed=True,
        )
        self.auction = Auction.objects.create(marketplace=self.marketplace, external_id='del-1')
        self.other = Auction.objects.create(marketplace=self.marketplace, external_id='del-2')
        admin, _ = Group.objects.get_or_create(name='Admin')
        user = get_user_model().objects.create_user(
            'del@x.test', 'De', 'L', password='x', is_superuser=True
        )
        user.groups.add(admin)
        self.client = APIClient()
        self.client.force_authenticate(user)

    def _upload(self, auction: Auction, csv_text: str) -> None:
        body, code = process_manifest_upload(auction, csv_text.encode('utf-8'), 'm.csv')
        self.assertEqual(code, 200, body)

    def _delete(self, auction: Auction) -> None:
        resp = self.client.delete(f'/api/buying/auctions/{auction.pk}/manifest/')
        self.assertEqual(resp.status_code, 204)

    def _ai_map(self, key: str, origin: str = CategoryMapping.RULE_AI) -> None:
        # Made after the upload, the way the AI mapping batches do it.
        CategoryMapping.objects.create(
            source_key=key, canonical_category='Toys & games', rule_origin=origin
        )

    def test_wrong_marketplace_csv_leaves_no_mapping(self) -> None:
        self._upload(
            self.auction,
            'Brand,Category,Item Description,Qty,Unit Retail\nAcme,SHOES,Boot,1,12.00\n',
        )
        key = self.auction.manifest_rows.get(row_number=1).fast_cat_key
        self.assertTrue(key)
        self._ai_map(key)
        self._delete(self.auction)
        self.assertFalse(CategoryMapping.objects.filter(source_key=key).exists())
        self.assertEqual(self.auction.manifest_rows.count(), 0)

    def test_mapping_used_by_another_manifest_stays(self) -> None:
        csv_text = 'Brand,Category,Item Description,Qty,Unit Retail\nAcme,SHOES,Boot,1,12.00\n'
        self._upload(self.auction, csv_text)
        self._upload(self.other, csv_text)
        key = self.auction.manifest_rows.get(row_number=1).fast_cat_key
        self._ai_map(key)
        self._delete(self.auction)
        self.assertTrue(CategoryMapping.objects.filter(source_key=key).exists())

    def test_seeded_and_manual_mappings_stay(self) -> None:
        self._upload(
            self.auction,
            'Brand,Category,Item Description,Qty,Unit Retail\nAcme,SHOES,Boot,1,12.00\n'
            'Acme,HATS,Cap,1,5.00\n',
        )
        k1 = self.auction.manifest_rows.get(row_number=1).fast_cat_key
        k2 = self.auction.manifest_rows.get(row_number=2).fast_cat_key
        self._ai_map(k1, CategoryMapping.RULE_SEEDED)
        self._ai_map(k2, CategoryMapping.RULE_MANUAL)
        self._delete(self.auction)
        self.assertEqual(CategoryMapping.objects.filter(source_key__in=[k1, k2]).count(), 2)

    def test_mapping_that_predates_the_manifest_stays(self) -> None:
        CategoryMapping.objects.create(
            source_key='cos-shoes',
            canonical_category='Toys & games',
            rule_origin=CategoryMapping.RULE_AI,
        )
        self._upload(
            self.auction,
            'Brand,Category,Item Description,Qty,Unit Retail\nAcme,SHOES,Boot,1,12.00\n',
        )
        self.assertEqual(self.auction.manifest_rows.get(row_number=1).fast_cat_key, 'cos-shoes')
        self._delete(self.auction)
        self.assertTrue(CategoryMapping.objects.filter(source_key='cos-shoes').exists())

    def test_unrelated_ai_mapping_stays(self) -> None:
        self._upload(
            self.auction,
            'Brand,Category,Item Description,Qty,Unit Retail\nAcme,SHOES,Boot,1,12.00\n',
        )
        self._ai_map('target-unrelated')
        self._delete(self.auction)
        self.assertTrue(CategoryMapping.objects.filter(source_key='target-unrelated').exists())
