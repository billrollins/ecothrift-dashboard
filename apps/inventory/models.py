import re
import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.contrib.postgres.indexes import GinIndex, OpClass
from django.db import models
from django.db.models import IntegerField, Max
from django.db.models.functions import Cast, Replace, Substr
from django.utils.text import slugify
from django.utils import timezone
from pgvector.django import HnswIndex, VectorField


class Vendor(models.Model):
    VENDOR_TYPES = [
        ('liquidation', 'Liquidation'),
        ('retail', 'Retail'),
        ('direct', 'Direct'),
        ('other', 'Other'),
    ]

    name = models.CharField(max_length=200)
    code = models.CharField(max_length=20, unique=True)
    vendor_type = models.CharField(max_length=20, choices=VENDOR_TYPES, default='other')
    contact_name = models.CharField(max_length=200, blank=True, default='')
    contact_email = models.EmailField(blank=True, default='')
    contact_phone = models.CharField(max_length=30, blank=True, default='')
    address = models.TextField(blank=True, default='')
    notes = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.code} - {self.name}'


class Category(models.Model):
    name = models.CharField(max_length=200, unique=True)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    spec_template = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)[:180] or 'category'
            slug = base
            suffix = 1
            while Category.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base}-{suffix}'
                suffix += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class PurchaseOrder(models.Model):
    STATUS_CHOICES = [
        ('ordered', 'Ordered'),
        ('paid', 'Paid'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('processing', 'Processing'),
        ('complete', 'Complete'),
        ('cancelled', 'Cancelled'),
    ]

    CONDITION_CHOICES = [
        ('new', 'New'),
        ('like_new', 'Like New'),
        ('good', 'Used - Good'),
        ('fair', 'Used - Fair'),
        ('salvage', 'Salvage'),
        ('mixed', 'Mixed'),
    ]

    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE, related_name='orders')
    order_number = models.CharField(max_length=100, unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ordered')
    ordered_date = models.DateField()
    paid_date = models.DateField(null=True, blank=True)
    shipped_date = models.DateField(null=True, blank=True)
    expected_delivery = models.DateField(null=True, blank=True)
    delivered_date = models.DateField(null=True, blank=True)
    purchase_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    shipping_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    fees = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    total_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    retail_value = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES, blank=True, default='')
    description = models.CharField(max_length=500, blank=True, default='')
    item_count = models.IntegerField(default=0)
    pallet_count = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text='Expected pallet count when ordering (optional).',
    )
    notes = models.TextField(blank=True, default='')
    vendor_name_cache = models.CharField(max_length=200, blank=True, default='')
    vendor_code_cache = models.CharField(max_length=20, blank=True, default='')
    search_text = models.TextField(blank=True, default='', db_index=True)
    ai_cleanup_generation = models.PositiveIntegerField(
        default=0,
        help_text='Incremented on cancel-ai-cleanup so in-flight batches skip writes.',
    )
    manifest = models.ForeignKey(
        'core.S3File',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='purchase_orders',
    )
    manifest_preview = models.JSONField(null=True, blank=True)
    manifest_filename = models.CharField(max_length=255, null=True, blank=True)
    manifest_uploaded_at = models.DateTimeField(null=True, blank=True)
    manifest_row_count = models.IntegerField(
        null=True,
        blank=True,
        help_text='Row count snapshot from last manifest upload.',
    )
    manifest_category_count = models.IntegerField(
        null=True,
        blank=True,
        help_text='Distinct non-empty category column values snapshot from upload.',
    )
    manifest_signature = models.CharField(max_length=255, blank=True, default='')
    manifest_headers = models.JSONField(null=True, blank=True)
    standardization_formulas = models.JSONField(default=dict, blank=True)
    # The AI's formulas, picked as soon as a manifest is uploaded (services/formula_job.py; replaced manifest
    # templates, intake_updates Phase 5): status, mappings, model, finished time, attempts.
    ai_formulas = models.JSONField(null=True, blank=True)
    PREPROCESS_STATUS_CHOICES = [
        ('not_started', 'Not started'),
        ('standardized', 'Standardized'),
        ('cleaned', 'Cleaned'),
        ('reviewing', 'Reviewing'),
        ('finalized', 'Finalized'),
    ]
    RECEIVING_TRACK_STATUS_CHOICES = [
        ('not_started', 'Not started'),
        ('active', 'Active'),
        ('done', 'Done'),
    ]
    PROCESSING_TRACK_STATUS_CHOICES = [
        ('not_started', 'Not started'),
        ('active', 'Active'),
        ('done', 'Done'),
    ]
    CLOSEOUT_STATUS_CHOICES = [
        ('open', 'Open'),
        ('finalized', 'Truck finalized'),
    ]
    DISPUTE_STATUS_CHOICES = [
        ('none', 'None'),
        ('active', 'Active'),
        ('resolved', 'Resolved'),
    ]
    preprocess_status = models.CharField(
        max_length=20,
        choices=PREPROCESS_STATUS_CHOICES,
        default='not_started',
    )
    receiving_status = models.CharField(
        max_length=20,
        choices=RECEIVING_TRACK_STATUS_CHOICES,
        default='not_started',
    )
    receiving_started_at = models.DateTimeField(null=True, blank=True)
    receiving_done_at = models.DateTimeField(null=True, blank=True)
    processing_status = models.CharField(
        max_length=20,
        choices=PROCESSING_TRACK_STATUS_CHOICES,
        default='not_started',
    )
    processing_started_at = models.DateTimeField(null=True, blank=True)
    processing_done_at = models.DateTimeField(null=True, blank=True)
    uses_legacy_processing = models.BooleanField(
        default=False,
        help_text=(
            'When True, legacy deliver/check-in paths may apply. New intake POs use Processing '
            'for ManifestRow/Item materialization.'
        ),
    )
    closeout_status = models.CharField(
        max_length=20,
        choices=CLOSEOUT_STATUS_CHOICES,
        default='open',
    )
    truck_finalized_at = models.DateTimeField(null=True, blank=True)
    truck_finalized_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    truck_finalize_snapshot = models.JSONField(
        default=dict,
        blank=True,
        help_text='Truck finalize totals and expected refund frozen at finalize (services/truck_finalize.py).',
    )
    intake_dispute_status = models.CharField(
        max_length=20,
        choices=DISPUTE_STATUS_CHOICES,
        default='none',
    )
    processing_dispute_status = models.CharField(
        max_length=20,
        choices=DISPUTE_STATUS_CHOICES,
        default='none',
    )
    standardized_at = models.DateTimeField(null=True, blank=True)
    ai_cleaned_at = models.DateTimeField(null=True, blank=True)
    review_saved_at = models.DateTimeField(null=True, blank=True)
    finalized_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    est_shrink = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        default=Decimal('0.1500'),
        validators=[
            MinValueValidator(Decimal('0')),
            MaxValueValidator(Decimal('0.9999')),
        ],
        help_text=(
            'Estimated shrinkage fraction (0-1). Item cost allocates total_cost over expected '
            'recoverable retail: PO.retail_value × (1 - est_shrink). Changing this recomputes '
            'item costs for this PO.'
        ),
    )
    # Target Price total for the truck (Dash Update #81). Empty = 2 x total cost; a superuser can set another
    # total (services/truck_plan.py). Who and when are kept beside it.
    target_price_total = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    target_price_set_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    target_price_set_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-ordered_date']
        indexes = [
            models.Index(fields=['status', '-ordered_date'], name='inv_po_status_ordered_dt'),
            GinIndex(name='po_searchtext_trgm', fields=['search_text'], opclasses=['gin_trgm_ops']),
        ]

    def __str__(self):
        return f'{self.order_number} ({self.vendor.code})'

    def refresh_cached_vendor_fields(self):
        """Snapshot vendor display fields onto the PO for fast list/search (no Vendor join)."""
        if not self.vendor_id:
            self.vendor_name_cache = ''
            self.vendor_code_cache = ''
            return
        try:
            v = Vendor.objects.only('name', 'code').get(pk=self.vendor_id)
        except Vendor.DoesNotExist:
            self.vendor_name_cache = ''
            self.vendor_code_cache = ''
            return
        self.vendor_name_cache = (v.name or '')[:200]
        self.vendor_code_cache = (v.code or '')[:20]

    def rebuild_search_text(self) -> str:
        """Lowercased text for order number, cached vendor fields, and description (word-split search)."""
        parts = [
            self.order_number or '',
            self.vendor_name_cache or '',
            self.vendor_code_cache or '',
            self.description or '',
        ]
        text = ' '.join(parts).lower()
        return re.sub(r'\s+', ' ', text).strip()

    def save(self, *args, **kwargs):
        """Auto-compute total_cost from component fields when any are set."""
        prior = None
        if self.pk:
            prior = (
                type(self)
                .objects.filter(pk=self.pk)
                .values('est_shrink', 'retail_value', 'total_cost')
                .first()
            )
        components = [self.purchase_cost, self.shipping_cost, self.fees]
        if any(c is not None for c in components):
            self.total_cost = sum(
                (c for c in components if c is not None), Decimal('0.00')
            )
        self.refresh_cached_vendor_fields()
        self.search_text = self.rebuild_search_text()
        super().save(*args, **kwargs)
        if prior is not None and (
            prior['est_shrink'] != self.est_shrink
            or prior['retail_value'] != self.retail_value
            or prior['total_cost'] != self.total_cost
        ):
            self.recompute_item_costs()

    def compute_item_cost(self, item_retail_value):
        """Acquisition cost allocated from PO total using listing retail and est_shrink.

        item_cost = (item.retail / (PO.retail_value * (1 - est_shrink))) * PO.total_cost
        PO.retail_value must remain the B-Stock listing total, not a sum of line retails.
        """
        from decimal import ROUND_HALF_UP

        if item_retail_value is None:
            return None
        if self.retail_value is None or self.retail_value <= 0:
            return None
        if self.total_cost is None or self.total_cost <= 0:
            return None
        es = self.est_shrink if self.est_shrink is not None else Decimal('0.15')
        if es < 0 or es >= Decimal('1'):
            return None
        denom = self.retail_value * (Decimal('1') - es)
        if denom <= 0:
            return None
        rv = item_retail_value if isinstance(item_retail_value, Decimal) else Decimal(str(item_retail_value))
        out = (rv / denom) * self.total_cost
        return out.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    def recompute_item_costs(self, using=None):
        """Rewrite Item.cost for all rows on this PO using :meth:`compute_item_cost`."""
        from django.utils import timezone

        alias = using or getattr(self._state, 'db', None) or 'default'
        items = list(Item.objects.using(alias).filter(purchase_order_id=self.pk))
        if not items:
            return 0
        now = timezone.now()
        for item in items:
            item.cost = self.compute_item_cost(item.retail)
            item.updated_at = now
        Item.objects.using(alias).bulk_update(items, ['cost', 'updated_at'])
        return len(items)

    @staticmethod
    def generate_order_number():
        """Generate next order number like PO-00001."""
        last = PurchaseOrder.objects.order_by('-id').first()
        if last:
            try:
                num = int(last.order_number.replace('PO-', '')) + 1
            except (ValueError, AttributeError):
                num = PurchaseOrder.objects.count() + 1
        else:
            num = 1
        return f'PO-{num:05d}'


class ManifestRow(models.Model):
    MATCH_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('matched', 'Matched'),
        ('new', 'New Product'),
    ]
    PRICING_STAGE_CHOICES = [
        ('unpriced', 'Unpriced'),
        ('draft', 'Draft'),
        ('final', 'Final'),
    ]

    CONDITION_CHOICES = [
        ('new', 'New'),
        ('like_new', 'Like New'),
        ('very_good', 'Very Good'),
        ('good', 'Good'),
        ('fair', 'Fair'),
        ('salvage', 'Salvage'),
        ('unknown', 'Unknown'),
    ]
    AI_MATCH_DECISION_CHOICES = [
        ('pending_review', 'Pending Review'),
        ('confirmed', 'Confirmed'),
        ('rejected', 'Rejected'),
        ('uncertain', 'Uncertain'),
        ('new_product', 'New Product'),
    ]

    """Standardized row data extracted from vendor CSV."""
    purchase_order = models.ForeignKey(
        PurchaseOrder, on_delete=models.CASCADE, related_name='manifest_rows',
    )
    row_number = models.IntegerField()
    quantity = models.IntegerField(default=1)
    title = models.CharField(max_length=300, blank=True, default='')
    brand = models.CharField(max_length=200, blank=True, default='')
    model = models.CharField(max_length=200, blank=True, default='')
    condition = models.CharField(
        max_length=20,
        choices=CONDITION_CHOICES,
        blank=True,
        default='',
    )
    unit_retail = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    proposed_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    final_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    pricing_stage = models.CharField(
        max_length=20,
        choices=PRICING_STAGE_CHOICES,
        default='unpriced',
    )
    pricing_notes = models.TextField(blank=True, default='')
    batch_flag = models.BooleanField(default=False)
    identifiers = models.JSONField(default=dict, blank=True)
    taxonomy = models.JSONField(default=dict, blank=True)
    search_tags = models.JSONField(default=list, blank=True)
    specifications = models.JSONField(default=dict, blank=True)
    tracking = models.JSONField(default=dict, blank=True)
    matched_product = models.ForeignKey(
        'Product',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='matched_rows',
        help_text='Deprecated - use ProcessingRow.matched_product / PreprocessingRow.final_matched_product. Do not write.',
    )
    match_status = models.CharField(
        max_length=20,
        choices=MATCH_STATUS_CHOICES,
        default='pending',
        help_text='Deprecated - match decisions live on preprocessing/processing rows. Do not write.',
    )
    match_candidates = models.JSONField(
        default=list,
        blank=True,
        help_text='Deprecated - use PreprocessingRow.match_candidates. Do not write.',
    )
    ai_match_decision = models.CharField(
        max_length=20,
        choices=AI_MATCH_DECISION_CHOICES,
        blank=True,
        default='',
        help_text='Deprecated - use PreprocessingRow match fields. Do not write.',
    )
    ai_reasoning = models.TextField(blank=True, default='')
    notes = models.TextField(blank=True, default='')
    category = models.CharField(
        max_length=200,
        blank=True,
        default='',
        help_text='EcoThrift taxonomy v1 category (from preprocessing final_category).',
    )

    class Meta:
        ordering = ['purchase_order', 'row_number']
        indexes = [
            GinIndex(fields=['identifiers'], name='inv_mr_ident_gin'),
            GinIndex(fields=['taxonomy'], name='inv_mr_taxonomy_gin'),
        ]

    def __str__(self):
        label = self.title or self.notes or f'row {self.row_number}'
        return f'Row {self.row_number}: {label[:50]}'


class PreprocessingRow(models.Model):
    """Staging row: layered standard / ai / final values over a stable ManifestRow spine."""

    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name='preprocessing_rows',
    )
    manifest_row = models.ForeignKey(
        ManifestRow,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='preprocessing_rows',
        help_text='Stable standardized manifest line this preprocessing overlay belongs to.',
    )
    row_number = models.PositiveIntegerField()
    raw_row = models.JSONField(default=dict, blank=True)

    quantity = models.IntegerField(default=1)
    unit_retail = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    proposed_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    final_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    pricing_stage = models.CharField(
        max_length=20,
        choices=ManifestRow.PRICING_STAGE_CHOICES,
        default='unpriced',
    )
    pricing_notes = models.TextField(blank=True, default='')
    batch_flag = models.BooleanField(default=False)
    ai_reasoning = models.TextField(blank=True, default='')

    ai_status = models.JSONField(
        default=dict,
        blank=True,
        help_text='{"state": clean|soft_flagged|hard_flagged|recovered, "issues": [...]}',
    )

    ai_title = models.CharField(max_length=300, blank=True, default='')
    final_title = models.CharField(max_length=300, blank=True, null=True)

    ai_category = models.CharField(max_length=200, blank=True, default='')
    final_category = models.CharField(max_length=200, blank=True, null=True)

    standard_brand = models.CharField(max_length=200, blank=True, default='')
    ai_brand = models.CharField(max_length=200, blank=True, default='')
    final_brand = models.CharField(max_length=200, blank=True, null=True)

    standard_model = models.CharField(max_length=200, blank=True, default='')
    ai_model = models.CharField(max_length=200, blank=True, default='')
    final_model = models.CharField(max_length=200, blank=True, null=True)

    standard_condition = models.CharField(max_length=20, blank=True, default='')
    ai_condition = models.CharField(max_length=20, blank=True, default='')
    final_condition = models.CharField(max_length=20, blank=True, null=True)

    standard_notes = models.TextField(blank=True, default='')
    ai_notes = models.TextField(blank=True, default='')
    final_notes = models.TextField(blank=True, null=True)

    standard_identifiers = models.JSONField(default=dict, blank=True)
    ai_identifiers = models.JSONField(default=dict, blank=True)
    final_identifiers = models.JSONField(null=True, blank=True)

    standard_taxonomy = models.JSONField(default=dict, blank=True)
    ai_taxonomy = models.JSONField(default=dict, blank=True)
    final_taxonomy = models.JSONField(null=True, blank=True)

    standard_specifications = models.JSONField(default=dict, blank=True)
    ai_specifications = models.JSONField(default=dict, blank=True)
    final_specifications = models.JSONField(null=True, blank=True)

    standard_tracking = models.JSONField(default=dict, blank=True)
    ai_tracking = models.JSONField(default=dict, blank=True)
    final_tracking = models.JSONField(null=True, blank=True)

    standard_search_tags = models.JSONField(default=list, blank=True)
    ai_search_tags = models.JSONField(default=list, blank=True)
    final_search_tags = models.JSONField(null=True, blank=True)

    MATCH_SOURCE_CHOICES = [
        ('', 'Undecided'),
        ('auto', 'Auto (matcher)'),
        ('staff', 'Staff'),
    ]

    match_candidates = models.JSONField(
        default=list,
        blank=True,
        help_text=(
            'Scored product suggestions: [{product_id, score, source: upc|vendor_ref|text, '
            'snapshot: {title, brand, upc, default_price, product_number}}]. Staging-only.'
        ),
    )
    final_matched_product = models.ForeignKey(
        'Product',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
        help_text='Decided product match for this line; null = believed new product.',
    )
    match_source = models.CharField(
        max_length=8,
        blank=True,
        default='',
        choices=MATCH_SOURCE_CHOICES,
        help_text='Who decided final_matched_product; staff decisions are never auto-overridden.',
    )

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['purchase_order', 'row_number']
        constraints = [
            models.UniqueConstraint(
                fields=['purchase_order', 'row_number'],
                name='inventory_preproc_row_unique_po_rn',
            ),
            models.UniqueConstraint(
                fields=['manifest_row'],
                condition=models.Q(manifest_row__isnull=False),
                name='inventory_preproc_unique_manifest_row',
            ),
        ]
        indexes = [
            models.Index(fields=['purchase_order', 'row_number']),
            models.Index(fields=['manifest_row'], name='inv_pr_manifest_row_idx'),
            GinIndex(fields=['standard_identifiers'], name='inv_pr_ident_gin'),
            GinIndex(fields=['standard_taxonomy'], name='inv_pr_taxonomy_gin'),
        ]

    def __str__(self):
        return f'PreprocessingRow {self.row_number} PO={self.purchase_order_id}'


class ProcessingRow(models.Model):
    """Bookmark of finalized preprocessing fields before canonical ManifestRow/Item build.

    Written by fast ``finalize-preprocessing``; ManifestRow/Product/Item creation runs via
    ``build-processing-data`` so heavy work stays separate from session finalization.
    """

    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name='processing_bookmarks',
    )
    preprocessing_row = models.ForeignKey(
        PreprocessingRow,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='processing_bookmarks',
        help_text='Source staging row ID at finalize-time (audit only).',
    )
    row_number = models.PositiveIntegerField()

    ROW_KIND_MANIFEST = 'manifest'
    ROW_KIND_ADDED = 'added'
    ROW_KIND_CHOICES = [
        (ROW_KIND_MANIFEST, 'Manifest line'),
        (ROW_KIND_ADDED, 'Added item (no manifest line)'),
    ]
    row_kind = models.CharField(
        max_length=16,
        choices=ROW_KIND_CHOICES,
        default=ROW_KIND_MANIFEST,
        db_index=True,
        help_text='manifest = normal manifest-backed row; added = PO item with no manifest line.',
    )

    manifest_row = models.ForeignKey(
        'ManifestRow',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
        help_text='Canonical manifest line after build-processing-data (lazy detail source).',
    )
    matched_product = models.ForeignKey(
        'Product',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
        help_text='Denormalized from manifest row after product matching / build.',
    )
    collapse_master = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='collapse_members',
        help_text=(
            'P7 collapse: set on FOLLOWER rows pointing at the first (master) row of the '
            'group. Presentation + check-in distribution only - manifest lines untouched.'
        ),
    )
    split_parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='split_children',
        help_text=(
            'P9 transforms: set on SUB rows created by Break apart / Make set. Sub rows '
            'share the parent\'s manifest_row; the manifest line itself is never split.'
        ),
    )
    split_seq = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text='Display ordinal for sub rows: parent #12 shows children as #12.1, #12.2 …',
    )
    transforms = models.JSONField(
        default=list,
        blank=True,
        help_text=(
            'Audit list of Break apart / Make set operations applied to this ROOT row: '
            '[{op, units, factor|set_size, in_place, sub_row_id, created_product_id, by, at}].'
        ),
    )
    original_snapshot = models.JSONField(
        default=dict,
        blank=True,
        help_text='Root row fields captured before the first transform; Restart row restores from this.',
    )

    queue_status = models.CharField(
        max_length=16,
        blank=True,
        default='pending',
        db_index=True,
        help_text='pending | partial | checked_in | disputed - mirrors Item aggregate for this row.',
    )
    qty_dispositioned = models.PositiveIntegerField(default=0)
    distinct_product_count = models.PositiveIntegerField(
        default=0,
        help_text='Count of distinct Item.product_id among dispositioned items for this row (P4 split).',
    )
    pending_item_count = models.PositiveIntegerField(default=0)
    has_on_shelf_unit = models.BooleanField(default=False)
    list_dispatch = models.CharField(max_length=32, blank=True, default='on_shelf')
    list_sku = models.CharField(max_length=120, blank=True, default='')
    shelf_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text=(
            'Workspace-canonical shelf/tag unit price for Item Processor (queue + detail price field); '
            'seeded from preprocessing/finalize paths; processing mutations align Item.price to match; '
            'refresh_processing_rows_denorm does not overwrite from Item.price when manifest-linked.'
        ),
    )

    item_ids = models.JSONField(default=list, blank=True)

    quantity = models.IntegerField(default=1)
    unit_retail = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    proposed_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    final_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    pricing_stage = models.CharField(
        max_length=20,
        choices=ManifestRow.PRICING_STAGE_CHOICES,
        default='unpriced',
    )
    pricing_notes = models.TextField(blank=True, default='')
    batch_flag = models.BooleanField(default=False)
    ai_reasoning = models.TextField(blank=True, default='')

    title = models.CharField(max_length=300, blank=True, default='')
    brand = models.CharField(max_length=200, blank=True, default='')
    model = models.CharField(max_length=200, blank=True, default='')
    category = models.CharField(max_length=200, blank=True, default='')
    condition = models.CharField(max_length=20, blank=True, default='')
    notes = models.TextField(blank=True, default='')

    identifiers = models.JSONField(default=dict, blank=True)
    taxonomy = models.JSONField(default=dict, blank=True)
    specifications = models.JSONField(default=dict, blank=True)
    tracking = models.JSONField(default=dict, blank=True)
    search_tags = models.JSONField(default=list, blank=True)
    # Preprocessing's pricing inputs (#257): Type (everyday, toys, big, home, tech, seasonal, apparel, unsure,
    # commodity) and Depth (few = 1-9 identical units, deep = 10+). Set by Send; '' when the truck predates it.
    price_type = models.CharField(max_length=12, blank=True, default='')
    price_depth = models.CharField(max_length=8, blank=True, default='')
    search_string = models.TextField(
        blank=True,
        default='',
        help_text='Lowercased denormalized blob for substring workspace search; rebuilt on save.',
    )
    product_links = models.JSONField(
        default=dict,
        blank=True,
        help_text=(
            'Per attached product manifest accounting: '
            '{product_id: {role: set|part|null, check_ins: int, manifest_units: int}}. '
            'X check-ins account for Y manifest row units (display only; each check-in still creates one Item).'
        ),
    )
    # Products a person said this row is NOT (the X on a likely product, Dash Update #223). Only the likely list
    # reads it; search and the attached products never do.
    not_product_ids = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['purchase_order', 'row_number']
        constraints = [
            models.UniqueConstraint(
                fields=['purchase_order', 'row_number'],
                name='inv_proc_bm_po_rn_unique',
            ),
        ]
        indexes = [
            models.Index(fields=['purchase_order', 'row_number']),
            models.Index(fields=['manifest_row']),
            models.Index(fields=['matched_product']),
            models.Index(fields=['purchase_order', 'queue_status']),
            models.Index(fields=['purchase_order', 'row_kind']),
        ]

    def save(self, *args, **kwargs):
        """Recompute ``search_string`` on every ORM save; include it when ``update_fields`` is used."""

        from apps.inventory.services.processing_search_string import build_processing_row_search_string

        self.search_string = build_processing_row_search_string(self)
        u = kwargs.get('update_fields')
        if u is not None:
            kwargs['update_fields'] = list(dict.fromkeys([*u, 'search_string']))
        super().save(*args, **kwargs)

    def __str__(self):
        return f'ProcessingBm {self.row_number} PO={self.purchase_order_id}'


class ItemCheckIn(models.Model):
    """Group of items created together in one check-in action (processing row or catalog)."""

    ORIGIN_PROCESSING = 'processing'
    ORIGIN_PRODUCT_AD_HOC = 'product_ad_hoc'
    ORIGIN_MANUAL = 'manual'
    ORIGIN_CHOICES = [
        (ORIGIN_PROCESSING, 'Processing row'),
        (ORIGIN_PRODUCT_AD_HOC, 'Product ad hoc'),
        (ORIGIN_MANUAL, 'Manual'),
    ]

    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name='item_checkins',
    )
    processing_row = models.ForeignKey(
        ProcessingRow,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='item_checkins',
    )
    manifest_row = models.ForeignKey(
        'ManifestRow',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='item_checkins',
    )
    product = models.ForeignKey(
        'Product',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    origin = models.CharField(
        max_length=20,
        choices=ORIGIN_CHOICES,
        default=ORIGIN_PROCESSING,
        db_index=True,
    )
    quantity = models.PositiveIntegerField(default=1)
    pallet = models.ForeignKey(
        'TruckPallet',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='item_checkins',
        help_text='The pallet being processed when these units were checked in.',
    )
    defaults_snapshot = models.JSONField(default=dict, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at', '-id']
        indexes = [
            models.Index(fields=['purchase_order', 'processing_row']),
            models.Index(fields=['processing_row', 'created_at']),
            models.Index(fields=['purchase_order', 'manifest_row']),
        ]

    def __str__(self):
        return f'ItemCheckIn {self.pk} row={self.processing_row_id}'


class CheckInUndo(models.Model):
    """One Undo check-in: who moved or deleted a whole check-in, and when (owner, 2026-10-28).

    Plain ids, not foreign keys: a delete removes the check-in and its items.
    """

    ACTION_MOVE = 'move'
    ACTION_DELETE = 'delete'
    ACTION_CHOICES = [
        (ACTION_MOVE, 'Moved'),
        (ACTION_DELETE, 'Deleted'),
    ]

    action = models.CharField(max_length=10, choices=ACTION_CHOICES)
    item_check_in_id = models.PositiveIntegerField()
    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='check_in_undos',
    )
    processing_row_id = models.PositiveIntegerField(null=True, blank=True)
    product_id = models.PositiveIntegerField(null=True, blank=True)
    product_title = models.CharField(max_length=300, blank=True, default='')
    quantity = models.PositiveIntegerField(default=0)
    skus = models.JSONField(default=list, blank=True)
    from_dispatch = models.CharField(max_length=30, blank=True, default='')
    to_dispatch = models.CharField(max_length=30, blank=True, default='')
    restoration_job_ids = models.JSONField(default=list, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self):
        return f'CheckInUndo {self.action} check-in {self.item_check_in_id}'


class RestorationJob(models.Model):
    """One restoration batch per ItemCheckIn - grade scale/values shared across qty."""

    STAGE_QUEUED = 'queued'
    STAGE_SENT = 'sent'
    STAGE_BENCH = 'bench'
    STAGE_PENDING = 'pending'
    STAGE_DONE = 'done'
    STAGE_RETURNED = 'returned'
    STAGE_CHOICES = [
        (STAGE_QUEUED, 'Queued'),
        (STAGE_SENT, 'Sent'),
        (STAGE_BENCH, 'Bench'),
        (STAGE_PENDING, 'Pending'),
        (STAGE_DONE, 'Done'),
        (STAGE_RETURNED, 'Returned to Processing'),
    ]
    BENCH_DISPOSITION_PROCESSING = 'processing'
    BENCH_DISPOSITION_STORAGE = 'storage'
    BENCH_DISPOSITION_SALVAGE = 'salvage'
    BENCH_DISPOSITION_ONLINE_SALES = 'online_sales'
    BENCH_DISPOSITION_CHOICES = [
        (BENCH_DISPOSITION_PROCESSING, 'Processing'),
        (BENCH_DISPOSITION_STORAGE, 'Storage'),
        (BENCH_DISPOSITION_SALVAGE, 'Salvage'),
        (BENCH_DISPOSITION_ONLINE_SALES, 'Online Sales'),
    ]
    RETURN_DISPOSITION_TARS_COMPLETED = 'tars_completed'
    RETURN_DISPOSITION_UNTOUCHED = 'untouched'
    RETURN_DISPOSITION_CHOICES = [
        (RETURN_DISPOSITION_TARS_COMPLETED, 'TARS completed'),
        (RETURN_DISPOSITION_UNTOUCHED, 'Untouched'),
    ]
    TIMER_MODE_LOOK = 'look'
    TIMER_MODE_WORK = 'work'
    TIMER_MODE_CHOICES = [
        (TIMER_MODE_LOOK, 'Looking at the item'),
        (TIMER_MODE_WORK, 'Working toward a grade'),
    ]
    # Where the item is meant to end up, set in the queue before any work
    # starts. Distinct from bench_disposition, which records where it actually
    # went once the work was done.
    INTENDED_SHELF = 'shelf'
    INTENDED_ONLINE_SALES = 'online_sales'
    INTENDED_STORAGE = 'storage'
    INTENDED_STAFF_PICK = 'staff_pick'
    INTENDED_DESTINATION_CHOICES = [
        (INTENDED_SHELF, 'Shelf'),
        (INTENDED_ONLINE_SALES, 'Online Sales'),
        (INTENDED_STORAGE, 'Storage'),
        (INTENDED_STAFF_PICK, 'Staff Pick'),
    ]

    item_check_in = models.OneToOneField(
        ItemCheckIn,
        on_delete=models.PROTECT,
        related_name='restoration_job',
    )
    product = models.ForeignKey(
        'Product',
        on_delete=models.PROTECT,
        related_name='restoration_jobs',
    )
    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.PROTECT,
        related_name='restoration_jobs',
    )
    quantity = models.PositiveIntegerField(default=1)
    stage = models.CharField(
        max_length=20,
        choices=STAGE_CHOICES,
        default=STAGE_QUEUED,
        db_index=True,
    )
    scale = models.CharField(max_length=64, blank=True, default='')
    grade_values = models.JSONField(default=dict, blank=True)
    # The action the clock is currently attached to. Every second the timer
    # runs is banked against this row.
    current_action = models.ForeignKey(
        'RestorationAction',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    # Queue context any staff member can fill in before the item reaches a
    # bench - no role gate, because whoever is standing at a screen should be
    # able to answer these.
    intended_destination = models.CharField(
        max_length=32,
        choices=INTENDED_DESTINATION_CHOICES,
        blank=True,
        default='',
    )
    queue_note = models.TextField(blank=True, default='')
    # Stacks: groups split from one stack keep the id of the job they came
    # from, so they sort together and can be stacked back. A plain id, not a
    # foreign key, so it survives that job being combined away.
    stack_family = models.PositiveIntegerField(null=True, blank=True, db_index=True)
    # TARS bench payload (JSON until reporting needs indexed columns).
    # Keys: workState (queue|bench|pending|done|returned), selectedGrade, actions,
    # procurementGroups, benchStartedAt, pending { reason, notes, storageLocation, ... }.
    work_session = models.JSONField(default=dict, blank=True)
    return_disposition_type = models.CharField(
        max_length=32,
        choices=RETURN_DISPOSITION_CHOICES,
        blank=True,
        default='',
    )
    return_reason = models.CharField(max_length=64, blank=True, default='')
    return_scale = models.CharField(max_length=64, blank=True, default='')
    return_grade = models.CharField(max_length=64, blank=True, default='')
    return_notes = models.TextField(blank=True, default='')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restoration_jobs_created',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    returned_at = models.DateTimeField(null=True, blank=True)
    returned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restoration_jobs_returned',
    )
    bench_started_at = models.DateTimeField(null=True, blank=True)
    bench_owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restoration_jobs_on_bench',
    )
    timer_started_at = models.DateTimeField(null=True, blank=True)
    active_seconds = models.PositiveIntegerField(default=0)
    timer_is_running = models.BooleanField(default=False)
    timer_started_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restoration_jobs_timer_running',
    )
    # Every second on the bench is either investigation or performance.
    # Investigation belongs to the item - one teardown informs every grade at
    # once - so only work time carries a grade. look_seconds + work_seconds is
    # kept equal to active_seconds; see services/restoration_bench.py.
    timer_mode = models.CharField(
        max_length=8,
        choices=TIMER_MODE_CHOICES,
        default=TIMER_MODE_LOOK,
    )
    timer_grade = models.CharField(max_length=64, blank=True, default='')
    look_seconds = models.PositiveIntegerField(default=0)
    work_seconds = models.PositiveIntegerField(default=0)
    last_meaningful_action_at = models.DateTimeField(null=True, blank=True)
    last_meaningful_active_seconds = models.PositiveIntegerField(default=0)
    last_meaningful_action_label = models.CharField(max_length=128, blank=True, default='')
    pending_reason = models.CharField(max_length=64, blank=True, default='')
    pending_notes = models.TextField(blank=True, default='')
    pending_storage_location = models.CharField(max_length=128, blank=True, default='')
    pending_started_at = models.DateTimeField(null=True, blank=True)
    bench_disposition = models.CharField(
        max_length=32,
        choices=BENCH_DISPOSITION_CHOICES,
        blank=True,
        default='',
    )
    # The grade the item arrived at - the datum every estimate is measured
    # against. Mirrored from work_session.decisionWork.condition.currentGrade.
    starting_grade = models.CharField(max_length=64, blank=True, default='')
    final_grade = models.CharField(max_length=64, blank=True, default='')
    disposition_notes = models.TextField(blank=True, default='')
    spent_hours = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    spent_parts_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    # Stamped at completion so later edits to a grade scale cannot rewrite what
    # a finished job earned. Null means it could not be computed honestly -
    # usually no starting grade - and the job is excluded from rate reporting.
    value_added = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    dispositioned_at = models.DateTimeField(null=True, blank=True)
    dispositioned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restoration_jobs_dispositioned',
    )
    # Set when Processing has retagged/repriced a returned item - clears it from
    # the Restoration Returns list. Null = still needs Processing handling.
    processing_handled_at = models.DateTimeField(null=True, blank=True)
    processing_handled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restoration_jobs_processing_handled',
    )
    # TARS → Processing valuation request (missing grade values).
    valuation_requested_at = models.DateTimeField(null=True, blank=True)
    valuation_requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restoration_jobs_valuation_requested',
    )
    valuation_request_notes = models.TextField(blank=True, default='')
    valuation_requested_grades = models.JSONField(default=list, blank=True)
    valuation_fulfilled_at = models.DateTimeField(null=True, blank=True)
    # Processing's request (owner, 2026-10-28; services/restoration_request.py). Money is per unit.
    requested_needs = models.JSONField(default=list, blank=True)  # test / clean / assemble / repair / check_parts
    done_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    as_is_prices = models.JSONField(default=dict, blank=True)  # ending -> "12.34"
    value_at_stake = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    holdout = models.BooleanField(default=False)  # assembly holdout: sell flat-packed, as is
    found_needs = models.JSONField(default=list, blank=True)  # Restoration's side: what it really needed

    class Meta:
        ordering = ['-updated_at', '-id']
        constraints = [
            models.UniqueConstraint(
                fields=['bench_owner'],
                condition=models.Q(
                    stage='bench',
                    bench_owner__isnull=False,
                ),
                name='restjob_one_bench_per_owner',
            ),
        ]
        indexes = [
            models.Index(fields=['stage', 'updated_at']),
            models.Index(
                fields=['dispositioned_at'],
                name='restjob_disp_unhandled_idx',
                condition=models.Q(processing_handled_at__isnull=True),
            ),
            models.Index(
                fields=['valuation_requested_at'],
                name='restjob_valuation_pending_idx',
                condition=models.Q(
                    valuation_requested_at__isnull=False,
                    valuation_fulfilled_at__isnull=True,
                ),
            ),
        ]

    def __str__(self):
        return f'RestorationJob {self.pk} stage={self.stage} check_in={self.item_check_in_id}'


class RestorationAction(models.Model):
    """One thing someone did to an item, and how long it took.

    Every second on the bench belongs to exactly one action, and every action
    belongs either to a single grade or to the item as a whole. That is what
    makes the log answer *why* the time went where it did rather than only how
    much of it there was.

    Actions are never merged or reused across sittings of different work. A
    pause and resume stays one action - the person did not do anything new - but
    turning to a different grade, or to a different kind of work, opens a new
    one.
    """

    CATEGORY_INSPECT = 'inspect'
    CATEGORY_TEST = 'test'
    CATEGORY_REPAIR = 'repair'
    CATEGORY_ASSEMBLE = 'assemble'
    CATEGORY_SALVAGE = 'salvage'
    CATEGORY_CHOICES = [
        (CATEGORY_INSPECT, 'Inspect'),
        (CATEGORY_TEST, 'Test'),
        (CATEGORY_REPAIR, 'Repair'),
        (CATEGORY_ASSEMBLE, 'Assemble'),
        (CATEGORY_SALVAGE, 'Salvage'),
    ]

    # What a new action is until someone says otherwise. Work almost always
    # opens by finding out where things stand, and defaulting means the clock
    # can start on the first click instead of behind a form.
    DEFAULT_CATEGORY = CATEGORY_INSPECT

    # Every item opens with one of these, so the clock always has somewhere to
    # go and the first action is never the one blocking a description.
    INITIAL_DESCRIPTION = 'Initial item inspection'
    RESUME_DESCRIPTION = 'Resume item from hold'

    job = models.ForeignKey(
        RestorationJob,
        on_delete=models.CASCADE,
        related_name='actions',
    )
    # Empty means the item as a whole. One teardown informs every grade at
    # once, so that work cannot honestly be charged to any single one.
    grade = models.CharField(max_length=64, blank=True, default='')
    category = models.CharField(
        max_length=16,
        choices=CATEGORY_CHOICES,
        default=DEFAULT_CATEGORY,
    )
    description = models.TextField(blank=True, default='')
    seconds = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(default=timezone.now)
    ended_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restoration_actions',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['started_at', 'id']
        indexes = [
            models.Index(fields=['job', 'started_at']),
        ]

    def __str__(self):
        where = self.grade or 'item'
        return f'RestorationAction {self.pk} {self.category} on {where}'

    @property
    def is_described(self) -> bool:
        """Whether this action says what was done.

        An action nobody described is a hole in the log, so one must be filled
        in before its author moves on to something else.
        """

        return bool((self.description or '').strip())


class RestorationOutput(models.Model):
    """What Restoration is sending on: the main item, plus any salvaged parts.

    Seq 0 is the main item (keeps its SKU). Seq 1+ are part lines. Processing
    mints those SKUs later; until then ``item`` is null.
    """

    job = models.ForeignKey(
        RestorationJob,
        on_delete=models.CASCADE,
        related_name='outputs',
    )
    seq = models.PositiveIntegerField()
    label = models.CharField(max_length=200)
    notes = models.TextField(blank=True, default='')
    destination = models.CharField(max_length=32, blank=True, default='')
    suggested_product = models.ForeignKey(
        'Product',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    item = models.ForeignKey(
        'Item',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restoration_outputs',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restoration_outputs_created',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['seq', 'id']
        constraints = [
            models.UniqueConstraint(fields=['job', 'seq'], name='restout_job_seq_uniq'),
        ]

    def __str__(self):
        return f'RestorationOutput job={self.job_id} seq={self.seq} {self.label}'


class RestorationTimelineEvent(models.Model):
    """Append-only, attributed history for a restoration job.

    Corrections create a new event that supersedes the previous event. Removal
    voids an event in place while retaining its payload for audit.
    """

    STATUS_ACTIVE = 'active'
    STATUS_REVISED = 'revised'
    STATUS_VOIDED = 'voided'
    STATUS_CHOICES = [
        (STATUS_ACTIVE, 'Active'),
        (STATUS_REVISED, 'Revised'),
        (STATUS_VOIDED, 'Voided'),
    ]

    job = models.ForeignKey(
        RestorationJob,
        on_delete=models.CASCADE,
        related_name='timeline_events',
    )
    event_type = models.CharField(max_length=64)
    entity_id = models.CharField(max_length=128, blank=True, default='')
    occurred_at = models.DateTimeField(default=timezone.now)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restoration_timeline_events',
    )
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    supersedes = models.ForeignKey(
        'self',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='revisions',
    )
    voided_at = models.DateTimeField(null=True, blank=True)
    voided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restoration_timeline_events_voided',
    )
    void_reason = models.TextField(blank=True, default='')
    correlation_id = models.UUIDField(default=uuid.uuid4)
    schema_version = models.PositiveSmallIntegerField(default=1)
    payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['occurred_at', 'id']
        indexes = [
            models.Index(fields=['job', 'occurred_at', 'id'], name='rest_event_job_time_idx'),
            models.Index(fields=['job', 'event_type', 'status'], name='rest_event_type_idx'),
            models.Index(fields=['correlation_id'], name='rest_event_corr_idx'),
        ]

    def __str__(self):
        return f'{self.event_type} job={self.job_id} event={self.pk}'


class RestorationPart(models.Model):
    """One line on a restoration job's parts list."""

    CATEGORY_PARTS = 'parts'
    CATEGORY_SUPPLIES = 'supplies'
    CATEGORY_FFE = 'ffe'
    CATEGORY_CHOICES = [
        (CATEGORY_PARTS, 'Parts'),
        (CATEGORY_SUPPLIES, 'Supplies'),
        (CATEGORY_FFE, 'FFE'),
    ]

    job = models.ForeignKey(
        RestorationJob,
        on_delete=models.CASCADE,
        related_name='parts',
    )
    part_number = models.CharField(max_length=64, blank=True, default='')
    description = models.CharField(max_length=300, blank=True, default='')
    url = models.URLField(blank=True, default='')
    qty = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    category = models.CharField(
        max_length=16,
        choices=CATEGORY_CHOICES,
        default=CATEGORY_PARTS,
        db_index=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restoration_parts_created',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.description or self.part_number or f'Part {self.pk}'

    @property
    def line_total(self) -> Decimal:
        return (self.unit_price or Decimal('0')) * (self.qty or 0)


class RestorationPartsOrder(models.Model):
    """A named basket of parts that targets one grade."""

    STATUS_DRAFT = 'draft'
    STATUS_REQUESTED = 'requested'
    STATUS_APPROVED = 'approved'
    STATUS_DENIED = 'denied'
    STATUS_PURCHASED = 'purchased'
    STATUS_RECEIVED = 'received'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_DRAFT, 'Draft'),
        (STATUS_REQUESTED, 'Requested'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_DENIED, 'Denied'),
        (STATUS_PURCHASED, 'Purchased'),
        (STATUS_RECEIVED, 'Received'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    REVIEW_OK = 'ok'
    REVIEW_NEEDS = 'needs_review'
    REVIEW_REVIEWED = 'reviewed'
    REVIEW_CHOICES = [
        (REVIEW_OK, 'OK'),
        (REVIEW_NEEDS, 'Needs review'),
        (REVIEW_REVIEWED, 'Reviewed'),
    ]

    job = models.ForeignKey(
        RestorationJob,
        on_delete=models.CASCADE,
        related_name='parts_orders',
    )
    name = models.CharField(max_length=128)
    target_grade = models.CharField(max_length=64, blank=True, default='')
    shipping = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    fees = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_DRAFT,
        db_index=True,
    )
    denied_reason = models.TextField(blank=True, default='')
    est_shipping_days = models.PositiveIntegerField(null=True, blank=True)
    requested_at = models.DateTimeField(null=True, blank=True)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restoration_parts_orders_requested',
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restoration_parts_orders_approved',
    )
    purchased_at = models.DateTimeField(null=True, blank=True)
    purchased_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restoration_parts_orders_purchased',
    )
    received_at = models.DateTimeField(null=True, blank=True)
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restoration_parts_orders_received',
    )
    review_state = models.CharField(
        max_length=20,
        choices=REVIEW_CHOICES,
        default=REVIEW_OK,
        db_index=True,
    )
    review_note = models.TextField(blank=True, default='')
    cancel_requested_at = models.DateTimeField(null=True, blank=True)
    cancel_requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restoration_parts_orders_cancel_asked',
    )
    cancel_reason = models.TextField(blank=True, default='')
    queued_behind = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='queued_replacements',
    )
    refunded = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at', '-id']
        indexes = [
            models.Index(fields=['status', 'updated_at'], name='inventory_r_status_8f4c1a_idx'),
            models.Index(fields=['job', 'status'], name='inventory_r_job_id_2c8e4b_idx'),
            models.Index(fields=['review_state', 'updated_at'], name='inventory_r_review__9a1d2e_idx'),
        ]

    def __str__(self):
        return self.name or f'Order {self.pk}'


class RestorationPartsOrderLine(models.Model):
    """One part on a named order, with an order-only qty and paid cost."""

    order = models.ForeignKey(
        RestorationPartsOrder,
        on_delete=models.CASCADE,
        related_name='lines',
    )
    part = models.ForeignKey(
        RestorationPart,
        on_delete=models.PROTECT,
        related_name='order_lines',
    )
    qty = models.PositiveIntegerField(default=1)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    inspect_verdict = models.CharField(max_length=16, blank=True, default='')
    inspect_note = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['id']
        constraints = [
            models.UniqueConstraint(fields=['order', 'part'], name='uniq_restoration_parts_order_part'),
        ]

    def __str__(self):
        return f'Order {self.order_id} part {self.part_id}'


class RestorationGradeScale(models.Model):
    """Named grade scale with ordered grade labels for restoration valuation."""

    name = models.CharField(max_length=64, unique=True)
    grades = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    sort_order = models.PositiveIntegerField(default=0)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restoration_grade_scales_created',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['sort_order', 'name']

    def __str__(self):
        return self.name


class Product(models.Model):
    """Reusable product catalog entry."""
    product_number = models.CharField(
        max_length=20,
        unique=True,
        null=True,
        blank=True,
    )
    title = models.CharField(max_length=300)
    brand = models.CharField(max_length=200, default='Generic')
    model = models.CharField(max_length=200, blank=True, default='')
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='products',
    )
    specifications = models.JSONField(default=dict, blank=True)
    identifiers = models.JSONField(default=dict, blank=True)
    tags = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    # One lowercased line for inventory search: the product's own fields plus its standard (profile).
    # Written by apps.inventory.services.inventory_search.rebuild_search_text, never by hand.
    search_text = models.TextField(blank=True, default='')
    # A photo of the product (Add item, 2026-10-22): kept at 2048 px with a 480 px thumbnail; shown in Add item's
    # search so staff can tell it is the thing in their hand.
    photo = models.FileField(upload_to='inventory/products/', blank=True, default='')
    photo_thumb = models.FileField(upload_to='inventory/products/', blank=True, default='')
    # Pricing standards (Dash Update #180, owner 2026-11-16; services/pricing_standards.py). A commodity is the same
    # new, sealed item bought again and again (batteries, diapers, laundry...): one steady price, a share of retail
    # for a name brand or a store brand, never marked down. '' = not decided (keyword rules may suggest one),
    # 'no' = a person said it is not one. Set only by a person; a suggestion is never stored.
    PRICE_STANDARD_NAME_BRAND = 'name_brand'
    PRICE_STANDARD_STORE_BRAND = 'store_brand'
    PRICE_STANDARD_NO = 'no'
    PRICE_STANDARD_CHOICES = [
        ('', 'Not decided'),
        (PRICE_STANDARD_NAME_BRAND, 'Commodity, name brand'),
        (PRICE_STANDARD_STORE_BRAND, 'Commodity, store brand'),
        (PRICE_STANDARD_NO, 'Not a commodity'),
    ]
    price_standard = models.CharField(
        max_length=12, choices=PRICE_STANDARD_CHOICES, blank=True, default='', db_default='',
    )
    # Pack standard (Dash Update #224, the shared contract in processing-night-1124.md): count per unit x units in the
    # pack, stored as numbers, never parsed back from the title. Written "3 boxes × 100" (a single unit: "100 ct").
    # Total pieces = unit_count x pack_units. A pack points at its base product (the single unit). Blank = not known.
    unit_count = models.PositiveIntegerField(null=True, blank=True)
    unit_name = models.CharField(max_length=40, blank=True, default='', db_default='')
    pack_units = models.PositiveIntegerField(null=True, blank=True)
    base_product = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True, related_name='packs',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['title']
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(title=''),
                name='inventory_product_title_nonempty',
            ),
            models.CheckConstraint(
                condition=~models.Q(brand=''),
                name='inventory_product_brand_nonempty',
            ),
        ]
        indexes = [
            GinIndex(fields=['identifiers'], name='inv_product_ident_gin'),
            GinIndex(fields=['tags'], name='inv_product_tags_gin'),
            # Near-duplicate search (product_intelligence Phase 4; R-022: 0.55 s per lookup without it).
            GinIndex(fields=['title'], name='inv_product_title_trgm', opclasses=['gin_trgm_ops']),
            GinIndex(fields=['search_text'], name='inv_product_search_trgm', opclasses=['gin_trgm_ops']),
            # Spaces ignored ("barstool" finds "bar stool", 2026-10-26): inventory_search.SPACELESS_TEXT.
            GinIndex(
                OpClass(Replace('search_text', models.Value(' '), models.Value('')), name='gin_trgm_ops'),
                name='inv_product_search_nosp_trgm',
            ),
        ]

    def __str__(self):
        if self.product_number:
            return f'{self.product_number} - {self.title}'
        return self.title

    def identifier_value(self, key: str) -> str:
        identifiers = self.identifiers if isinstance(self.identifiers, dict) else {}
        value = identifiers.get(key)
        return str(value or '').strip()

    @property
    def primary_upc(self) -> str:
        return self.identifier_value('upc')

    def catalog_display_parts(self) -> dict[str, str]:
        """Structured identity for search result rendering (API + staff UIs)."""
        number = (self.product_number or '').strip() or str(self.pk)
        brand = (self.brand or '').strip()
        title = (self.title or '').strip()
        return {
            'product_number': number,
            'brand': brand,
            'title': title,
            'primary_identifier': self.primary_upc,
        }

    @property
    def catalog_display_label(self) -> str:
        parts = self.catalog_display_parts()
        number = parts['product_number']
        title = parts['title']
        brand = parts['brand']
        if brand and brand.lower() != 'generic':
            return f'{number} · {brand} {title}'
        return f'{number} · {title}'

    @staticmethod
    def generate_product_number(using=None):
        """Generate next product number like PRD-00001.

        Only rows matching ^PRD-\\d+$ participate (Postgres __regex); legacy rows do not
        affect the next value.

        Pass ``using`` when saving to a non-default DB (e.g. management commands with
        ``save(using='production')``) so the sequence matches that database.
        """
        qs = Product.objects.filter(product_number__regex=r'^PRD-\d+$')
        if using:
            qs = qs.using(using)
        agg = qs.annotate(
            _n=Cast(Substr('product_number', 5), output_field=IntegerField()),
        ).aggregate(m=Max('_n'))
        num = (agg['m'] or 0) + 1
        return f'PRD-{num:05d}'

    def save(self, *args, **kwargs):
        using = kwargs.get('using')
        if not self.product_number:
            self.product_number = Product.generate_product_number(using=using)
        if not self.category_id:
            from apps.inventory.canonical_categories import canonical_category_name

            self.category, _ = Category.objects.using(using or 'default').get_or_create(
                name=canonical_category_name(''),
            )
        super().save(*args, **kwargs)


class VendorProductRef(models.Model):
    vendor = models.ForeignKey(
        Vendor,
        on_delete=models.CASCADE,
        related_name='product_refs',
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='vendor_refs',
    )
    vendor_item_number = models.CharField(max_length=100)
    vendor_description = models.CharField(max_length=500, blank=True, default='')
    last_unit_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    times_seen = models.IntegerField(default=1)
    last_seen_date = models.DateField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['vendor', 'vendor_item_number']
        unique_together = ['vendor', 'vendor_item_number']

    def __str__(self):
        return f'{self.vendor.code}:{self.vendor_item_number} -> {self.product_id}'


class BatchGroup(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('complete', 'Complete'),
    ]
    CONDITION_CHOICES = [
        ('new', 'New'),
        ('like_new', 'Like New'),
        ('very_good', 'Very Good'),
        ('good', 'Good'),
        ('fair', 'Fair'),
        ('salvage', 'Salvage'),
        ('unknown', 'Unknown'),
    ]

    batch_number = models.CharField(max_length=20, unique=True)
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='batch_groups',
    )
    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='batch_groups',
    )
    manifest_row = models.ForeignKey(
        ManifestRow,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='batch_groups',
    )
    total_qty = models.IntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    # Misnamed: stores manifest/vendor retail per unit, not acquisition cost. Rename to unit_retail in a future cleanup.
    unit_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='Manifest/vendor retail per unit (legacy name unit_cost; not acquisition cost).',
    )
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES, default='unknown')
    location = models.CharField(max_length=100, blank=True, default='')
    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='processed_batch_groups',
    )
    processed_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.batch_number

    @staticmethod
    def generate_batch_number():
        """Generate next batch number like BTH-00001."""
        last = BatchGroup.objects.order_by('-id').first()
        if last:
            try:
                num = int(last.batch_number.replace('BTH-', '')) + 1
            except (ValueError, AttributeError):
                num = BatchGroup.objects.count() + 1
        else:
            num = 1
        return f'BTH-{num:05d}'

    def save(self, *args, **kwargs):
        if not self.batch_number:
            self.batch_number = BatchGroup.generate_batch_number()
        super().save(*args, **kwargs)

    def apply_to_items(self):
        """Old batch queue updater retained only until BatchGroup routes are removed."""
        from django.utils import timezone

        count = 0
        self.status = 'complete'
        self.processed_at = timezone.now()
        self.save(update_fields=['status', 'processed_at', 'total_qty', 'updated_at'])
        return count


class Item(models.Model):
    """Individual inventory item - the core entity that flows through the system."""
    SOURCE_CHOICES = [
        ('purchased', 'Purchased'),
        ('consignment', 'Consignment'),
        ('misc', 'Miscellaneous'),
        # No real purchase: added from Find item > Add item, kept on the year's Misfit order (services/misfit.py).
        ('misfit', 'Misfit'),
    ]
    STATUS_CHOICES = [
        ('intake', 'Intake'),
        ('processing', 'Processing'),
        ('on_shelf', 'On Shelf'),
        ('sold', 'Sold'),
        ('returned', 'Returned'),
        ('scrapped', 'Scrapped'),
        ('lost', 'Lost'),
    ]
    CONDITION_CHOICES = [
        ('new', 'New'),
        ('like_new', 'Like New'),
        ('very_good', 'Very Good'),
        ('good', 'Good'),
        ('fair', 'Fair'),
        ('salvage', 'Salvage'),
        ('unknown', 'Unknown'),
    ]
    PROCESSING_TIER_CHOICES = [
        ('individual', 'Individual'),
        ('batch', 'Batch'),
    ]

    sku = models.CharField(max_length=20, unique=True)
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT,
        related_name='items',
    )
    purchase_order = models.ForeignKey(
        PurchaseOrder, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='items',
    )
    manifest_row = models.ForeignKey(
        ManifestRow,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='items',
    )
    check_in = models.ForeignKey(
        'ItemCheckIn',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='items',
    )
    parent_item = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='child_items',
        help_text='The item this SKU was salvaged from. Truck lineage stays on purchase_order / manifest_row.',
    )
    pallet = models.ForeignKey(
        'TruckPallet',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='items',
        help_text='The truck pallet this item was processed from (set at check-in).',
    )
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    retail = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    # The retail check at check-in (services/tag_retail.py): '' never checked, passed, confirmed, fixed,
    # no_retail, missing. The tag prints retail only when it passed, was confirmed or fixed (owner call F1).
    retail_check = models.CharField(max_length=12, blank=True, default='')
    # Assembly holdout (owner, 2026-10-28): picked at random to sell flat-packed, to compare price and days to sell.
    restoration_holdout = models.BooleanField(default=False)
    # Where the retail came from: '' unknown, manifest, typed (by a person), estimate (neither).
    retail_source = models.CharField(max_length=10, blank=True, default='')
    # Preprocessing's pricing inputs, from the Processing row at check-in (#257): Type and Depth (few / deep). The
    # ThriftBucks engine and reports read them; '' for items from before or from rows with no Preprocessing.
    price_type = models.CharField(max_length=12, blank=True, default='')
    price_depth = models.CharField(max_length=8, blank=True, default='')
    cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='purchased')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='intake')
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES, default='unknown')
    specifications = models.JSONField(default=dict, blank=True)
    location = models.CharField(max_length=100, blank=True, default='')
    listed_at = models.DateTimeField(null=True, blank=True)
    checked_in_at = models.DateTimeField(null=True, blank=True)
    checked_in_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='checked_in_items',
    )
    label_printed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Set when a shelf label successfully prints; null = never printed.',
    )
    sold_at = models.DateTimeField(null=True, blank=True)
    sold_for = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    # Sale facts (inventory review, 2026-10-22; services/sale_facts.py). sold_net is what the store keeps per unit:
    # sold_for less the kept ThriftBucks the line earned. thriftbucks_at_sale is the ThriftBucks the unit collected.
    # ThriftBucks spent are a tender and never come off here. Both clear with sold_for.
    sold_net = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    thriftbucks_at_sale = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    SALE_CHANNEL_STORE = 'store'
    SALE_CHANNEL_ONLINE_PICKUP = 'online_pickup'
    SALE_CHANNEL_FACEBOOK = 'facebook'
    SALE_CHANNEL_ONLINE_OTHER = 'online_other'
    SALE_CHANNEL_CHOICES = [
        ('', 'Unknown'),
        (SALE_CHANNEL_STORE, 'In store'),
        (SALE_CHANNEL_ONLINE_PICKUP, 'Online hold, paid at the register'),
        (SALE_CHANNEL_FACEBOOK, 'Facebook, paid outside the register'),
        (SALE_CHANNEL_ONLINE_OTHER, 'Online, paid outside the register'),
    ]
    ONLINE_SALE_CHANNELS = (SALE_CHANNEL_ONLINE_PICKUP, SALE_CHANNEL_FACEBOOK, SALE_CHANNEL_ONLINE_OTHER)
    sale_channel = models.CharField(
        max_length=16,
        choices=SALE_CHANNEL_CHOICES,
        blank=True,
        default='',
        help_text='Where the last sale happened (set at the register or by Online Sales "Sold online"). Blank before 2026-10-21.',
    )
    notes = models.TextField(blank=True, default='')
    DISPUTE_TYPE_BROKEN = 'broken'
    DISPUTE_TYPE_UNDELIVERED = 'undelivered'
    DISPUTE_TYPE_MISSING_PIECES = 'missing_pieces'
    DISPUTE_TYPE_COSMETIC_DAMAGE = 'cosmetic_damage'
    DISPUTE_TYPE_MISSING_CRITICAL_PIECE = 'missing_critical_piece'
    DISPUTE_TYPE_BAD_CONDITION = 'bad_condition'
    DISPUTE_TYPE_OTHER = 'other'
    DISPUTE_TYPE_CHOICES = [
        ('', 'None'),
        (DISPUTE_TYPE_BROKEN, 'Broken'),
        (DISPUTE_TYPE_UNDELIVERED, 'Undelivered'),
        (DISPUTE_TYPE_MISSING_PIECES, 'Missing pieces'),
        (DISPUTE_TYPE_COSMETIC_DAMAGE, 'Cosmetic damage'),
        (DISPUTE_TYPE_MISSING_CRITICAL_PIECE, 'Missing critical piece'),
        (DISPUTE_TYPE_BAD_CONDITION, 'Bad condition'),
        (DISPUTE_TYPE_OTHER, 'Other'),
    ]

    dispute_type = models.CharField(
        max_length=32,
        blank=True,
        default='',
        choices=DISPUTE_TYPE_CHOICES,
        help_text='Processor dispute reason; may apply while item remains on shelf.',
    )
    dispute_pct_loss = models.PositiveSmallIntegerField(null=True, blank=True)
    dispute_description = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    search_text = models.TextField(blank=True, default='', db_index=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'sold_at']),
            models.Index(fields=['purchase_order', 'status']),
            models.Index(fields=['-checked_in_at', '-created_at'], name='item_checkedin_created_idx'),
            GinIndex(name='item_searchtext_trgm', fields=['search_text'], opclasses=['gin_trgm_ops']),
            # Inventory search asks "is anything of this product on the shelf" for every match: this keeps it small.
            models.Index(fields=['product'], name='item_onshelf_product_idx', condition=models.Q(status='on_shelf')),
            # Find item's Misfit filter.
            models.Index(fields=['product'], name='item_misfit_product_idx', condition=models.Q(source='misfit')),
        ]

    def __str__(self):
        title = self.product.title if self.product_id else 'Generic Product'
        return f'{self.sku} - {title}'

    def rebuild_search_text(self) -> str:
        """Lowercased concatenation of item + product fields for fast icontains search."""
        cat_parts = ''
        if self.manifest_row_id:
            try:
                mr = self.manifest_row
                flat_cat = str(getattr(mr, 'category', None) or '').strip()
                tx = mr.taxonomy or {}
                cat_parts = flat_cat or str(tx.get('category') or '')
            except ManifestRow.DoesNotExist:
                cat_parts = ''
        parts = [
            self.sku or '',
            cat_parts,
            self.notes or '',
            self.location or '',
            self.status or '',
            self.condition or '',
            self.source or '',
        ]
        if self.product_id:
            try:
                p = self.product
            except Product.DoesNotExist:
                p = None
            if p is not None:
                parts.extend([
                    p.title or '',
                    p.product_number or '',
                    p.model or '',
                    p.primary_upc or '',
                    p.brand or '',
                    p.category.name if p.category_id else '',
                ])
        text = ' '.join(parts).lower()
        return re.sub(r'\s+', ' ', text).strip()

    def save(self, *args, **kwargs):
        defer_po = kwargs.pop('defer_po_cost_recompute', False)
        using = kwargs.get('using')
        prior = None
        if self.pk:
            prior = (
                type(self)
                .objects.filter(pk=self.pk)
                .values('retail', 'purchase_order_id')
                .first()
            )
        if not self.sku:
            self.sku = Item.generate_sku(using=using)
        self.search_text = self.rebuild_search_text()
        super().save(*args, **kwargs)
        if not defer_po:
            self._recompute_po_item_costs_after_save(prior, using)

    def _recompute_po_item_costs_after_save(self, prior, using) -> None:
        """When line retail or PO assignment changes, reallocate Item.cost on affected PO(s)."""
        alias = using or getattr(self._state, 'db', None) or 'default'
        po_ids: set[int] = set()
        if prior is None:
            if self.purchase_order_id:
                po_ids.add(self.purchase_order_id)
        else:
            old_r = prior['retail']
            old_po = prior['purchase_order_id']
            new_r = self.retail
            new_po = self.purchase_order_id
            if old_r != new_r or old_po != new_po:
                if old_po:
                    po_ids.add(old_po)
                if new_po:
                    po_ids.add(new_po)
        for po_id in po_ids:
            po = PurchaseOrder.objects.using(alias).filter(pk=po_id).first()
            if po:
                po.recompute_item_costs(using=alias)

    @staticmethod
    def next_sku_number(using=None):
        """Next free numeric SKU suffix (callers allocating a block add their offset).

        Only rows matching ^ITM\\d+$ participate (Postgres __regex); legacy/backfill
        SKUs do not affect the next value.
        """
        qs = Item.objects.filter(sku__regex=r'^ITM\d+$')
        if using:
            qs = qs.using(using)
        agg = qs.annotate(
            _n=Cast(Substr('sku', 4), output_field=IntegerField()),
        ).aggregate(m=Max('_n'))
        return (agg['m'] or 0) + 1

    @staticmethod
    def generate_sku(using=None):
        """Generate next SKU like ITM0001234.

        Pass ``using`` when saving to a non-default DB (e.g. ``save(using='production')``)
        so the sequence matches that database.
        """
        return f'ITM{Item.next_sku_number(using=using):07d}'


class ProcessingDataBuild(models.Model):
    """Chunked progress for ``POST …/build-processing-data/`` on large POs."""

    STATUS_PENDING = 'pending'
    STATUS_RUNNING = 'running'
    STATUS_COMPLETE = 'complete'
    STATUS_FAILED = 'failed'
    STATUS_BLOCKED = 'blocked'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_RUNNING, 'Running'),
        (STATUS_COMPLETE, 'Complete'),
        (STATUS_FAILED, 'Failed'),
        (STATUS_BLOCKED, 'Blocked'),
    ]

    purchase_order = models.OneToOneField(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name='processing_data_build',
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
        db_index=True,
    )
    generation = models.PositiveIntegerField(default=0)
    chunk_size = models.PositiveIntegerField(default=100)
    max_items_per_chunk = models.PositiveIntegerField(default=500)

    total_rows = models.PositiveIntegerField(default=0)
    processed_rows = models.PositiveIntegerField(default=0)
    total_items = models.PositiveIntegerField(default=0)
    created_items = models.PositiveIntegerField(default=0)
    current_row_number = models.PositiveIntegerField(default=0)

    error_count = models.PositiveIntegerField(default=0)
    warnings = models.JSONField(default=list, blank=True)
    last_error = models.TextField(blank=True, default='')

    started_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )

    class Meta:
        verbose_name = 'Processing data build'
        verbose_name_plural = 'Processing data builds'

    def __str__(self):
        return f'ProcessingDataBuild PO={self.purchase_order_id} {self.status}'


class ProcessingBatch(models.Model):
    """Tracks a create-items processing run for a PO."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('complete', 'Complete'),
    ]

    purchase_order = models.ForeignKey(
        PurchaseOrder, on_delete=models.CASCADE, related_name='processing_batches',
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    total_rows = models.IntegerField(default=0)
    processed_count = models.IntegerField(default=0)
    items_created = models.IntegerField(default=0)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
    )
    notes = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['-started_at']
        verbose_name_plural = 'Processing batches'

    def __str__(self):
        return f'Batch for {self.purchase_order.order_number}'


class ItemHistory(models.Model):
    EVENT_TYPES = [
        ('created', 'Created'),
        ('status_change', 'Status Change'),
        ('condition_change', 'Condition Change'),
        ('price_change', 'Price Change'),
        ('location_change', 'Location Change'),
        ('batch_processed', 'Batch Processed'),
        ('detached_from_batch', 'Detached From Batch'),
        ('sold', 'Sold'),
        ('returned', 'Returned'),
        ('lost', 'Lost'),
        ('found', 'Found'),
        ('note', 'Note'),
    ]

    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='history_events')
    event_type = models.CharField(max_length=30, choices=EVENT_TYPES)
    old_value = models.CharField(max_length=300, blank=True, default='')
    new_value = models.CharField(max_length=300, blank=True, default='')
    note = models.TextField(blank=True, default='')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['event_type', 'new_value', 'created_at'],
                name='itemhist_dash_on_shelf_idx',
            ),
        ]

    def __str__(self):
        return f'{self.item.sku} - {self.event_type}'


class FloorIssue(models.Model):
    """Something wrong with an item, reported from the retail floor (Dash Update #84, 2026-11-10).

    One report: scan the tag, pick what is wrong, optional note and photo. The item keeps its status
    (D20) and shows on Processing > Floor issues, where one action finishes it. A tag problem (wrong
    price, wrong item, ...) is also a ``stocktake.BadTag``, which keeps its trace to who checked the item in;
    ``bad_tag`` ties the two. Rules: ``services/floor_issues.py``.
    """
    REASON_BROKEN = 'broken'
    REASON_MISSING_PARTS = 'missing_parts'
    REASON_NOT_WORKING = 'not_working'
    REASON_DIRTY = 'dirty'
    REASON_OTHER = 'other'
    # The item itself. The tag problems use the BadTag reason keys (retail_high, wrong_item, price_high, ...).
    ITEM_REASON_CHOICES = [
        (REASON_BROKEN, 'Broken or damaged'),
        (REASON_MISSING_PARTS, 'Missing parts'),
        (REASON_NOT_WORKING, 'Does not work'),
        (REASON_DIRTY, 'Dirty'),
        (REASON_OTHER, 'Other'),
    ]

    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='floor_issues')
    reason = models.CharField(max_length=16, db_index=True)
    note = models.CharField(max_length=300, blank=True, default='')
    photo = models.ForeignKey('core.S3File', on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    found_where = models.CharField(max_length=16, default='floor', help_text='Where it was reported (BadTag.WHERE_*).')
    status_before = models.CharField(max_length=20, blank=True, default='', help_text="The item's status when reported.")
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    reported_at = models.DateTimeField(auto_now_add=True, db_index=True)
    bad_tag = models.OneToOneField(
        'stocktake.BadTag', on_delete=models.SET_NULL, null=True, blank=True, related_name='floor_issue',
    )
    # Its row on the shared list of items back in Processing (Returns and Floor issues), where the actions are.
    reentry = models.ForeignKey(
        'ProcessingReentry', on_delete=models.SET_NULL, null=True, blank=True, related_name='floor_issues',
    )
    # What Processing did about it (copied from the row when it closes); empty while it waits.
    closed_at = models.DateTimeField(null=True, blank=True, db_index=True)
    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    outcome = models.CharField(max_length=40, blank=True, default='')

    class Meta:
        ordering = ['-reported_at']

    def __str__(self):
        return f'Floor issue {self.item.sku} ({self.reason})'


class ItemNote(models.Model):
    """Append-only note about one item. Survives check-in, job and split churn.

    Corrections append a successor and retire the old row. Removal voids in
    place and keeps the body. Job is a soft integer because split/combine
    delete RestorationJob rows.
    """

    SURFACE_CHECK_IN = 'check_in'
    SURFACE_HANDOFF = 'handoff'
    SURFACE_QUEUE = 'queue'
    SURFACE_ACTION = 'action'
    SURFACE_HOLD = 'hold'
    SURFACE_SEND_BACK = 'send_back'
    SURFACE_REJECT = 'reject'
    SURFACE_FINISH = 'finish'
    SURFACE_OUTPUT = 'output'
    SURFACE_PROCESSING_RETURN = 'processing_return'
    SURFACE_MANUAL = 'manual'
    SURFACE_CHOICES = [
        (SURFACE_CHECK_IN, 'Check-in'),
        (SURFACE_HANDOFF, 'Handoff'),
        (SURFACE_QUEUE, 'Queue'),
        (SURFACE_ACTION, 'Action'),
        (SURFACE_HOLD, 'Hold'),
        (SURFACE_SEND_BACK, 'Send back'),
        (SURFACE_REJECT, 'Reject'),
        (SURFACE_FINISH, 'Finish'),
        (SURFACE_OUTPUT, 'Output'),
        (SURFACE_PROCESSING_RETURN, 'Processing return'),
        (SURFACE_MANUAL, 'Manual'),
    ]

    STATUS_ACTIVE = 'active'
    STATUS_REVISED = 'revised'
    STATUS_VOIDED = 'voided'
    STATUS_CHOICES = [
        (STATUS_ACTIVE, 'Active'),
        (STATUS_REVISED, 'Revised'),
        (STATUS_VOIDED, 'Voided'),
    ]

    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='note_trail')
    body = models.TextField()
    surface = models.CharField(max_length=32, choices=SURFACE_CHOICES)
    source_key = models.CharField(
        max_length=128,
        blank=True,
        default='',
        help_text='Groups a supersede chain: queue, action:12, output:0.',
    )
    restoration_job_id = models.PositiveIntegerField(null=True, blank=True)
    check_in = models.ForeignKey(
        'ItemCheckIn',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='item_notes_authored',
    )
    occurred_at = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    supersedes = models.ForeignKey(
        'self',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='revisions',
    )
    voided_at = models.DateTimeField(null=True, blank=True)
    voided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='item_notes_voided',
    )
    void_reason = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['occurred_at', 'id']
        indexes = [
            models.Index(fields=['item', 'occurred_at', 'id'], name='itemnote_item_time_idx'),
            models.Index(fields=['item', 'surface', 'status'], name='itemnote_item_surf_idx'),
            models.Index(
                fields=['item', 'surface', 'source_key', 'status'],
                name='itemnote_src_status_idx',
            ),
        ]

    def __str__(self):
        return f'ItemNote item={self.item_id} {self.surface} #{self.pk}'


class ItemScanHistory(models.Model):
    """Tracks public item lookups and POS scans."""
    SOURCE_CHOICES = [
        ('public_lookup', 'Public Lookup'),
        ('pos_terminal', 'POS Terminal'),
        ('audit_scan', 'Audit Scan'),
    ]

    OUTCOME_CHOICES = [
        ('added_to_cart', 'Added to cart'),
        ('pos_blocked_sold', 'POS blocked (already sold)'),
        ('pos_sold_tag_moved', 'POS: sold tag in hand, old sale moved to a new item'),
        ('public_lookup', 'Public lookup'),
        ('audit_scan', 'Audit scan'),
    ]

    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='scans')
    scanned_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='public_lookup')
    outcome = models.CharField(
        max_length=30,
        choices=OUTCOME_CHOICES,
        default='added_to_cart',
    )
    cart = models.ForeignKey(
        'pos.Cart',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='item_scan_events',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='item_scans',
    )

    class Meta:
        ordering = ['-scanned_at']
        verbose_name_plural = 'Item scan histories'

    def __str__(self):
        return f'{self.item.sku} scanned at {self.scanned_at}'


class ProcessingReentry(models.Model):
    """
    One item back in Processing that needs one decision (Processing Enhancements D14-D16, 2026-11-10). A customer
    return and a floor issue are the same thing to a processor, so they share this list; ``source`` says which page
    shows the row (Returns, Floor issues). The row is open until someone picks an outcome, then it leaves the list.
    Rules and the four actions: ``services/reentry.py``.
    """

    SOURCE_RETURN = 'return'
    SOURCE_FLOOR = 'floor'
    SOURCE_CHOICES = [(SOURCE_RETURN, 'Customer return'), (SOURCE_FLOOR, 'Floor issue')]

    OUTCOME_REPRICED = 'repriced'
    OUTCOME_SHELF = 'shelf'
    OUTCOME_RESTORATION = 'restoration'
    OUTCOME_SCRAPPED = 'scrapped'
    OUTCOME_HANDLED = 'handled'
    OUTCOME_CHOICES = [
        (OUTCOME_REPRICED, 'Priced again'),
        (OUTCOME_SHELF, 'Back to shelf as is'),
        (OUTCOME_RESTORATION, 'Sent to Restoration'),
        (OUTCOME_SCRAPPED, 'Scrapped'),
        # Closed without one of the four actions: it sold again first, or it was marked handled somewhere else.
        (OUTCOME_HANDLED, 'Handled another way'),
    ]

    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='reentries')
    source = models.CharField(max_length=10, choices=SOURCE_CHOICES, db_index=True)
    # The row this came from, when there is one: a ``thriftplus.ReturnRecord`` id for a return, the floor report's id
    # for a floor issue. A plain number so this app does not depend on theirs.
    source_ref = models.PositiveIntegerField(null=True, blank=True)
    reason = models.CharField(max_length=300, blank=True, default='', help_text='Why it came back, in a few words.')
    reported_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='+')
    reported_at = models.DateTimeField(default=timezone.now)

    outcome = models.CharField(max_length=12, choices=OUTCOME_CHOICES, blank=True, default='')
    outcome_note = models.CharField(max_length=300, blank=True, default='',
                                    help_text='The scrap reason, or how it was handled another way.')
    old_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    new_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    restoration_job = models.ForeignKey('RestorationJob', on_delete=models.SET_NULL, null=True, blank=True,
                                        related_name='+')
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='+')
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['reported_at', 'pk']
        indexes = [models.Index(fields=['source', 'decided_at'], name='reentry_source_decided_idx')]
        constraints = [
            # An item waits on the list once, whatever brought it back.
            models.UniqueConstraint(fields=['item'], condition=models.Q(decided_at__isnull=True),
                                    name='reentry_one_open_per_item'),
            models.UniqueConstraint(fields=['source', 'source_ref'], condition=models.Q(source_ref__isnull=False),
                                    name='reentry_one_per_source_row'),
        ]

    @property
    def is_open(self) -> bool:
        return self.decided_at is None

    def __str__(self):
        return f'{self.get_source_display()}: item {self.item_id} ({self.outcome or "waiting"})'


class Receiving(models.Model):
    """Inbound receiving session for one PO. Draft while completed_at is null."""

    CONDITION_CHOICES = [
        ('good', 'Good'),
        ('mixed', 'Mixed'),
        ('damaged', 'Damaged'),
    ]

    purchase_order = models.OneToOneField(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name='receiving_record',
    )
    received_date = models.DateField(null=True, blank=True)
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)
    condition = models.CharField(
        max_length=20,
        choices=CONDITION_CHOICES,
        blank=True,
        default='',
    )
    issues = models.TextField(blank=True, default='')
    received_pallet_count = models.PositiveSmallIntegerField(default=0)
    completed_at = models.DateTimeField(null=True, blank=True)
    draft_version = models.PositiveIntegerField(default=1)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='receiving_records_created',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f'Receiving for {self.purchase_order_id}'


class ReceivingPallet(models.Model):
    """Per-pallet damage flag keyed by 1-indexed pallet number."""

    receiving = models.ForeignKey(
        Receiving,
        on_delete=models.CASCADE,
        related_name='pallets',
    )
    pallet_number = models.PositiveSmallIntegerField()
    damaged = models.BooleanField(default=False)

    class Meta:
        ordering = ['pallet_number']
        constraints = [
            models.UniqueConstraint(
                fields=('receiving', 'pallet_number'),
                name='uniq_receiving_pallet_number',
            ),
        ]

    def __str__(self):
        return f'Pallet {self.pallet_number} (Receiving {self.receiving_id})'


class TruckPallet(models.Model):
    """One physical pallet of a truck (PO): its number on the label, arrival and processing stamps.

    ``number`` is the 1-based slot (same as ``ReceivingPallet.pallet_number``); ``code`` is the pallet id the
    manifest uses (``ManifestRow.tracking['pallet_id']``) or the number typed from the label at arrival.
    Seeded from the manifest by ``services/truck_pallets.ensure_truck_pallets``.
    """

    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name='truck_pallets',
    )
    number = models.PositiveSmallIntegerField()
    code = models.CharField(max_length=120, blank=True, default='')
    from_manifest = models.BooleanField(
        default=False,
        help_text='True when the code came from the manifest pallet ids (not typed at arrival).',
    )
    arrived_at = models.DateTimeField(null=True, blank=True)
    arrived_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    started_at = models.DateTimeField(null=True, blank=True)
    started_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    done_at = models.DateTimeField(null=True, blank=True)
    done_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    notes = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['purchase_order', 'number']
        constraints = [
            models.UniqueConstraint(
                fields=('purchase_order', 'number'),
                name='uniq_truck_pallet_number',
            ),
        ]

    def __str__(self):
        return f'Pallet {self.number} {self.code} (PO {self.purchase_order_id})'


class TruckPlan(models.Model):
    """The plan for one truck (PO), filled in before processing starts (Dash Update #81, ``services/truck_plan.py``).

    One per order; no row means "No truck plan yet". It never blocks processing. The truck's Target Price total is
    on the order itself (``PurchaseOrder.target_price_total``), because a superuser can set it with or without a plan.
    """

    purchase_order = models.OneToOneField(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name='truck_plan',
    )
    pricing_start_pct = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0')), MaxValueValidator(Decimal('200'))],
        help_text='Where tag prices start on this truck, as a percent of retail (55 = 55%).',
    )
    watch_for = models.TextField(blank=True, default='')
    known_issues = models.TextField(blank=True, default='')
    crew = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='+')
    dispute_due_date = models.DateField(
        null=True,
        blank=True,
        help_text='Empty = 4 business days after delivery.',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'Truck plan (PO {self.purchase_order_id})'


class ManifestAdjustment(models.Model):
    """A manifest line B-Stock or the seller says will not ship (unfulfilled), entered by hand at truck finalize.

    Unfulfilled units are taken off what the truck should have held, so they are not counted missing.
    """

    TIMING_BEFORE_ARRIVAL = 'before_arrival'
    TIMING_AFTER_ARRIVAL = 'after_arrival'
    TIMING_CHOICES = [
        (TIMING_BEFORE_ARRIVAL, 'Before arrival'),
        (TIMING_AFTER_ARRIVAL, 'After arrival'),
    ]

    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name='manifest_adjustments',
    )
    manifest_row = models.ForeignKey(
        ManifestRow,
        on_delete=models.CASCADE,
        related_name='adjustments',
    )
    units = models.PositiveIntegerField()
    timing = models.CharField(max_length=20, choices=TIMING_CHOICES, default=TIMING_BEFORE_ARRIVAL)
    refund_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='What B-Stock adjusted or refunded for these units, when known.',
    )
    note = models.TextField(blank=True, default='')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['purchase_order', 'manifest_row__row_number', 'id']

    def __str__(self):
        return f'Unfulfilled {self.units} on row {self.manifest_row_id} (PO {self.purchase_order_id})'


class BStockDispute(models.Model):
    """A truck's dispute with B-Stock: the lines we claim, a read-only page to send them, and their decision.

    B-Stock asks the buyer to mark the issues on its on-screen manifest and attach pallet photos, a truck photo and
    the BOL. Dash builds the same thing: a page at ``/dispute/<token>/`` (no sign-in, unguessable link) with the
    affected lines, the photos and downloads (Excel, photos zip). Lines are live while the dispute is a draft and
    frozen in ``snapshot`` once it is filed. ``services/bstock_disputes.py``.
    """

    STATUS_DRAFT = 'draft'
    STATUS_FILED = 'filed'
    STATUS_REFUNDED = 'refunded'
    STATUS_PARTIAL = 'partial'
    STATUS_DENIED = 'denied'
    STATUS_UNRESOLVED = 'unresolved'
    STATUS_CHOICES = [
        (STATUS_DRAFT, 'Draft'),
        (STATUS_FILED, 'Filed'),
        (STATUS_REFUNDED, 'Refunded'),
        (STATUS_PARTIAL, 'Partly refunded'),
        (STATUS_DENIED, 'Denied'),
        (STATUS_UNRESOLVED, 'Closed unresolved'),
    ]
    CLOSED_STATUSES = (STATUS_REFUNDED, STATUS_PARTIAL, STATUS_DENIED, STATUS_UNRESOLVED)

    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name='bstock_disputes',
    )
    token = models.CharField(max_length=64, unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_DRAFT)
    bstock_dispute_id = models.CharField(max_length=60, blank=True, default='')
    note = models.TextField(
        blank=True,
        default='',
        help_text="What we tell B-Stock (their 'Additional information').",
    )
    snapshot = models.JSONField(default=dict, blank=True, help_text='Lines and totals frozen when filed.')
    # Dash Update #238: the lines taken off this dispute. Processing is not touched; putting one back drops its entry.
    removed_lines = models.JSONField(
        default=list, blank=True,
        help_text='Lines taken off this dispute: [{"manifest_row_id": 1, "issue": "missing"}].',
    )
    refund_expected = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    refund_received = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    # Close the truck (Dash Update #88): what we asked B-Stock for, and the day the money came back.
    amount_asked = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    refund_received_on = models.DateField(null=True, blank=True)
    filed_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'B-Stock dispute {self.bstock_dispute_id or self.pk} (PO {self.purchase_order_id})'


class ManifestRowDispute(models.Model):
    """Units of one manifest row disputed straight from the Processing queue, with no product, item or check-in
    (Dash Update #100, Bill 2026-11-11: "Dispute is unit/manifest ROW based. NOT Product or Item").

    The units count as handled on the queue row (they leave what is left to process) and feed the truck numbers in
    ``truck_pallets.manifest_line_accounting`` by the map in ``row_disputes.REASONS`` (what really happened -> what B-Stock
    sees). So the header, Close the truck and the B-Stock dispute list read them with
    no second dispute system. Undo keeps the record (``undone_at``) and gives the units back. ``services/row_disputes.py``.
    """

    REASON_DID_NOT_COME = 'did_not_come'
    REASON_BROKEN = 'broken'
    REASON_WRONG_ITEM = 'wrong_item'
    REASON_MISSING_PARTS = 'missing_parts'
    REASON_OTHER = 'other'
    REASON_NOT_AS_DESCRIBED = 'not_as_described'
    REASON_MINOR = 'minor_difference'
    REASON_BAD_UNSELLABLE = 'bad_unsellable'
    REASON_BAD_SELLABLE = 'bad_sellable'
    REASON_CHOICES = [
        (REASON_DID_NOT_COME, 'Did not come'),
        (REASON_NOT_AS_DESCRIBED, 'Not as described, significant'),
        (REASON_MINOR, 'Not as described, minor'),
        (REASON_BROKEN, 'Broken'),
        (REASON_BAD_UNSELLABLE, 'Bad condition, cannot sell near normal price'),
        (REASON_BAD_SELLABLE, 'Bad condition, sells as is'),
        (REASON_WRONG_ITEM, 'Wrong item came'),
        (REASON_MISSING_PARTS, 'Missing parts'),
        (REASON_OTHER, 'Other problem'),
    ]

    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name='row_disputes')
    manifest_row = models.ForeignKey('ManifestRow', on_delete=models.CASCADE, related_name='row_disputes')
    processing_row = models.ForeignKey(
        ProcessingRow, on_delete=models.SET_NULL, null=True, blank=True, related_name='row_disputes',
        help_text='The queue row it was entered on (its units are in that row\'s quantity).',
    )
    item = models.ForeignKey(
        'Item', on_delete=models.SET_NULL, null=True, blank=True, related_name='row_disputes',
        help_text='Set when the dispute is about a checked-in item (Dash Update #102). The item is already counted as '
                  'received and handled, so the dispute adds only to the damaged / lost numbers.',
    )
    reason = models.CharField(max_length=20, choices=REASON_CHOICES)
    units = models.PositiveIntegerField()
    pct_lost = models.PositiveSmallIntegerField(default=100, help_text='Share of each unit\'s value lost, 1-100.')
    note = models.TextField(blank=True, default='')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    undone_at = models.DateTimeField(null=True, blank=True)
    undone_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )

    class Meta:
        ordering = ['-created_at', '-id']
        indexes = [models.Index(fields=['purchase_order', 'undone_at'])]

    def __str__(self):
        return f'Row dispute {self.pk}: {self.units} x {self.reason} (manifest row {self.manifest_row_id})'


class ManifestRowDisputePhoto(models.Model):
    """A photo of a row dispute's problem (Dash Update #101, Bill: "when disputing an item we need to take photos if
    it is anything other than missing"). Needed for every reason but "did not come"; shown on the B-Stock dispute
    page beside its line and put in the photos zip. High-res (2048px) and a thumbnail, as receiving photos."""

    dispute = models.ForeignKey(ManifestRowDispute, on_delete=models.CASCADE, related_name='photos')
    s3_file = models.ForeignKey('core.S3File', on_delete=models.PROTECT, related_name='+')
    thumbnail_file = models.ForeignKey('core.S3File', on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    position = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['dispute_id', 'position', 'id']

    def __str__(self):
        return f'Row dispute {self.dispute_id} photo {self.position + 1}'


class BStockDisputeEvent(models.Model):
    """Who looked at a dispute page and what they opened (so we learn what B-Stock uses)."""

    KIND_VIEW = 'view'
    KIND_PHOTO = 'photo'
    KIND_XLSX = 'xlsx'
    KIND_CSV = 'csv'
    KIND_ZIP = 'zip'
    KIND_CHOICES = [
        (KIND_VIEW, 'Opened the page'),
        (KIND_PHOTO, 'Opened a photo'),
        (KIND_XLSX, 'Downloaded Excel'),
        (KIND_CSV, 'Downloaded CSV'),
        (KIND_ZIP, 'Downloaded photos'),
    ]

    dispute = models.ForeignKey(BStockDispute, on_delete=models.CASCADE, related_name='events')
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    detail = models.CharField(max_length=120, blank=True, default='')
    signed_in = models.BooleanField(default=False, help_text='A Dash user (our own staff), not B-Stock.')
    visitor = models.CharField(max_length=16, blank=True, default='', help_text='Short hash of IP + browser.')
    user_agent = models.CharField(max_length=200, blank=True, default='')
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-at']
        indexes = [models.Index(fields=['dispute', 'at'])]

    def __str__(self):
        return f'{self.kind} on dispute {self.dispute_id} at {self.at}'


class ReceivingAttachment(models.Model):
    """Receiving photo:BOL/truck/or one side of a pallet.Links core.S3File."""

    ATTACH_KIND = [
        ('bol', 'BOL'),
        ('truck', 'Truck'),
        ('pallet_side', 'Pallet Side'),
    ]
    SIDE_CHOICES = [
        ('front', 'Front'),
        ('right', 'Right'),
        ('back', 'Back'),
        ('left', 'Left'),
    ]

    receiving = models.ForeignKey(
        Receiving,
        on_delete=models.CASCADE,
        related_name='attachments',
    )
    s3_file = models.ForeignKey(
        'core.S3File',
        on_delete=models.CASCADE,
        related_name='receiving_attachments',
    )
    thumbnail_file = models.ForeignKey(
        'core.S3File',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='receiving_attachment_thumbnails',
        help_text='480px JPEG thumbnail for grid UI; s3_file remains the 2048px high-res.',
    )
    kind = models.CharField(max_length=20, choices=ATTACH_KIND)
    pallet_number = models.PositiveSmallIntegerField(null=True, blank=True)
    side = models.CharField(max_length=10, choices=SIDE_CHOICES, blank=True, default='')
    client_photo_id = models.UUIDField(null=True, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['receiving', 'kind']),
            models.Index(fields=['receiving', 'client_photo_id']),
        ]

    def __str__(self):
        return f'{self.kind} {self.receiving_id}'


class ReceivingPhotoOverride(models.Model):
    """Audited per-slot reason when completing Receiving without a required photo."""

    SLOT_BOL = 'bol'
    SLOT_TRUCK = 'truck'
    SLOT_PALLET_SIDE = 'pallet_side'
    SLOT_KIND_CHOICES = [
        (SLOT_BOL, 'BOL'),
        (SLOT_TRUCK, 'Truck'),
        (SLOT_PALLET_SIDE, 'Pallet Side'),
    ]
    SIDE_CHOICES = ReceivingAttachment.SIDE_CHOICES

    receiving = models.ForeignKey(
        Receiving,
        on_delete=models.CASCADE,
        related_name='photo_overrides',
    )
    kind = models.CharField(max_length=20, choices=SLOT_KIND_CHOICES)
    pallet_number = models.PositiveSmallIntegerField(null=True, blank=True)
    side = models.CharField(max_length=10, choices=SIDE_CHOICES, blank=True, default='')
    reason = models.TextField()
    overridden_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='receiving_photo_overrides',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['receiving', 'kind']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=('receiving', 'kind'),
                condition=models.Q(kind__in=('bol', 'truck')),
                name='uniq_receiving_photo_override_bol_truck',
            ),
            models.UniqueConstraint(
                fields=('receiving', 'kind', 'pallet_number', 'side'),
                condition=models.Q(kind='pallet_side'),
                name='uniq_receiving_photo_override_pallet_side',
            ),
        ]

    def __str__(self):
        if self.kind == self.SLOT_PALLET_SIDE:
            return f'Override pallet {self.pallet_number} {self.side} ({self.receiving_id})'
        return f'Override {self.kind} ({self.receiving_id})'


class Dispute(models.Model):
    """First-class intake or processing dispute tied to a purchase order."""

    KIND_INTAKE = 'intake'
    KIND_PROCESSING = 'processing'
    KIND_CHOICES = [
        (KIND_INTAKE, 'Intake'),
        (KIND_PROCESSING, 'Processing'),
    ]
    STATUS_OPEN = 'open'
    STATUS_RESOLVED = 'resolved'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_OPEN, 'Open'),
        (STATUS_RESOLVED, 'Resolved'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name='disputes',
    )
    kind = models.CharField(max_length=20, choices=KIND_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_OPEN)
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True, default='')
    opened_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='disputes_opened',
    )
    opened_at = models.DateTimeField(auto_now_add=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='disputes_resolved',
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    subject_receiving = models.ForeignKey(
        Receiving,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='disputes',
    )
    subject_pallet = models.ForeignKey(
        ReceivingPallet,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='disputes',
    )
    subject_manifest_row = models.ForeignKey(
        'ManifestRow',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='disputes',
    )
    subject_processing_row = models.ForeignKey(
        'ProcessingRow',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='disputes',
    )
    subject_item = models.ForeignKey(
        Item,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='disputes',
    )
    payload = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-opened_at']
        indexes = [
            models.Index(fields=['purchase_order', 'kind', 'status']),
            models.Index(fields=['kind', 'status']),
        ]

    def __str__(self):
        return f'Dispute {self.id} ({self.kind})'


class ProductMergeAudit(models.Model):
    """Audit trail when manifest rows are merged to one Product (Item Processor)."""

    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name='product_merge_audits',
    )
    merged_at = models.DateTimeField(auto_now_add=True)
    merged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='product_merge_audits',
    )
    source_manifest_row_ids = models.JSONField(default=list)
    target_product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='merge_audits_as_target',
    )
    snapshot = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-merged_at']


class ItemSwapAudit(models.Model):
    """Audit trail for Item Processor row swaps."""

    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name='item_swap_audits',
    )
    swapped_at = models.DateTimeField(auto_now_add=True)
    swapped_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='item_swap_audits',
    )
    source_row = models.ForeignKey(
        ManifestRow,
        on_delete=models.CASCADE,
        related_name='swap_audits_as_source',
    )
    target_row = models.ForeignKey(
        ManifestRow,
        on_delete=models.CASCADE,
        related_name='swap_audits_as_target',
    )
    mode = models.CharField(max_length=20)
    snapshot = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-swapped_at']


# ── Product intelligence (initiative product_intelligence, Phase 2) ─────────────────────────


PROFILE_SOURCES = ('copy', 'rule', 'vector', 'ai', 'human')
PROFILE_CONFIDENCE = ('high', 'medium', 'low')


class ProductProfile(models.Model):
    """
    One clean profile per Product: what every surface reads (price tag, listing, reports, buying).

    ``field_meta`` records, per field, where the value came from and how sure we are:
    ``{field: {"source": "ai:muse-spark-1.3-contributor", "confidence": "high", "set_at": iso}}``.
    Only ``apps.inventory.services.product_profile`` writes here; a ``human`` value is never
    overwritten by a machine. Category names are the taxonomy names
    (``.ai/extended/product-taxonomy.md``), not ``inventory.Category`` rows.
    """

    PRICE_BANDS = ('under_5', '5_20', '20_50', '50_plus')

    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='profile')
    short_name = models.CharField(max_length=40, blank=True, default='')
    display_title = models.CharField(max_length=120, blank=True, default='')
    brand = models.CharField(max_length=200, blank=True, default='')
    model_number = models.CharField(max_length=200, blank=True, default='')
    category = models.CharField(max_length=100, blank=True, default='', db_index=True)
    subcategory = models.CharField(max_length=100, blank=True, default='')
    key_specs = models.JSONField(default=dict, blank=True)
    flags = models.JSONField(default=list, blank=True)
    retail_estimate = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    price_band = models.CharField(max_length=10, blank=True, default='')
    description = models.TextField(blank=True, default='')
    search_keywords = models.JSONField(default=list, blank=True)
    dup_group = models.CharField(max_length=64, blank=True, default='', db_index=True)
    merged_into = models.ForeignKey(
        Product, on_delete=models.SET_NULL, null=True, blank=True, related_name='merged_profiles'
    )
    # The text that gets embedded (brand, type, key specs, use, audience, synonyms; no filler words).
    vector_text = models.TextField(blank=True, default='')
    # Other names for this same product, gathered when products merge or a seller spells it differently:
    # {"upcs": [...], "models": [...], "titles": [...], "brands": [...]}.
    aliases = models.JSONField(default=dict, blank=True)
    field_meta = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'profile {self.product_id}: {self.short_name or self.category}'


class BrandAlias(models.Model):
    """A brand spelling (normalized) → the canonical brand, or marked junk (seller codes, 'Generic')."""

    alias = models.CharField(max_length=200, unique=True, help_text='normalize_brand() of the spelling.')
    brand = models.CharField(max_length=200, blank=True, default='', help_text='Canonical name; blank when junk.')
    is_junk = models.BooleanField(default=False)
    source = models.CharField(max_length=40, blank=True, default='', help_text='e.g. R-023 cluster, human.')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['alias']

    def __str__(self):
        return f'{self.alias} → {"(junk)" if self.is_junk else self.brand}'


class ProductProposal(models.Model):
    """
    A suggested value for one profile field, waiting to be applied or reviewed.
    Backfills and intake write proposals; nothing reaches the profile without one. The review
    queue is ``status=pending`` sorted by ``dollars``.
    """

    STATUS_PENDING = 'pending'
    STATUS_AUTO = 'auto'
    STATUS_ACCEPTED = 'accepted'
    STATUS_REJECTED = 'rejected'
    STATUS_APPLIED = 'applied'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Needs review'),
        (STATUS_AUTO, 'Auto-accepted, not yet applied'),
        (STATUS_ACCEPTED, 'Accepted by a person, not yet applied'),
        (STATUS_REJECTED, 'Rejected'),
        (STATUS_APPLIED, 'Applied to the profile'),
    ]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='proposals')
    field = models.CharField(max_length=40)
    value = models.JSONField()
    source = models.CharField(max_length=80, help_text='copy | rule | vector | ai:<model> | human')
    confidence = models.CharField(max_length=10, blank=True, default='')
    second_opinion = models.JSONField(default=dict, blank=True)
    dollars = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text='Sold dollars behind this product.')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True)
    batch = models.CharField(max_length=80, blank=True, default='', db_index=True)
    rules_version = models.CharField(max_length=80, blank=True, default='')
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='product_proposals'
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-dollars', 'id']
        indexes = [
            models.Index(fields=['status', '-dollars'], name='inv_proposal_status_dollars'),
            models.Index(fields=['product', 'field'], name='inv_proposal_product_field'),
        ]

    def __str__(self):
        return f'{self.product_id}.{self.field} = {self.value!r} ({self.status})'


class ProductVector(models.Model):
    """
    One embedding per product and model, stored with pgvector (product_intelligence Phase 2,
    step 6). Written by ``apps.inventory.services.product_vectors``. ``text_hash`` is the hash
    of the text that was embedded, so unchanged products are skipped on re-runs. Vectors from
    different models are never compared.
    """

    DIMENSIONS = 384

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='vectors')
    model_name = models.CharField(max_length=100)
    embedding = VectorField(dimensions=DIMENSIONS)
    text_hash = models.CharField(max_length=40)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['product', 'model_name'], name='inv_productvector_product_model_uniq'),
        ]
        indexes = [
            HnswIndex(
                name='inv_productvector_hnsw',
                fields=['embedding'],
                m=16,
                ef_construction=64,
                opclasses=['vector_cosine_ops'],
            ),
        ]

    def __str__(self):
        return f'vector {self.product_id} ({self.model_name})'


class DedupeDecision(models.Model):
    """
    Spark's (or a person's) answer to "are these two products the same product?", under one rules version.

    The dedupe loop never asks the same pair again under the same ``rules_version``, so products are not merged
    and split in circles; a new version of the spec rules (``apps/inventory/spec_rules.py``) may ask again.
    ``product_a`` is always the lower id.
    """

    SAME = 'same'
    DIFFERENT = 'different'
    DECISIONS = [(SAME, 'Same product'), (DIFFERENT, 'Different products')]

    product_a = models.ForeignKey('Product', on_delete=models.CASCADE, related_name='+')
    product_b = models.ForeignKey('Product', on_delete=models.CASCADE, related_name='+')
    decision = models.CharField(max_length=10, choices=DECISIONS)
    similarity = models.FloatField(null=True, blank=True)
    reason = models.CharField(max_length=300, blank=True, default='')
    source = models.CharField(max_length=80, help_text='ai:<model> | human')
    rules_version = models.CharField(max_length=80)
    merge = models.ForeignKey('CatalogMerge', on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['product_a', 'product_b', 'rules_version'], name='dedupe_pair_per_version'),
        ]

    def __str__(self):
        return f'{self.product_a_id}~{self.product_b_id}: {self.decision} ({self.rules_version})'


class BulkPriceChange(models.Model):
    """
    One bulk price change from Inventory search (``apps.inventory.services.bulk_price``): who, the rule, and each
    item's price before and after, so it can be undone and its tags reprinted.
    """

    rule = models.JSONField(default=dict)
    description = models.CharField(max_length=120)
    item_count = models.PositiveIntegerField(default=0)
    total_before = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_after = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    # [{id, sku, old, new, title, brand, product_number}]
    changes = models.JSONField(default=list)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)
    undone_at = models.DateTimeField(null=True, blank=True)
    undone_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    undo_result = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'bulk price change {self.pk}: {self.description} ({self.item_count} items)'


class CatalogMerge(models.Model):
    """
    One product folded into another (product_intelligence Phase 2, step 5; dedupe in Phase 4).
    Nothing is deleted: rows that pointed at ``merged`` are moved to ``survivor`` and their ids are
    recorded in ``moved`` ({"app_label.Model.field": [ids]}), so ``undo`` moves exactly those back.
    The merged product is set inactive and its profile gets ``merged_into``.
    """

    METHOD_UPC = 'upc'
    METHOD_TITLE_BRAND = 'title_brand'
    METHOD_HUMAN = 'human'

    survivor = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='merges_as_survivor')
    merged = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='merges_as_merged')
    method = models.CharField(max_length=20)
    reason = models.CharField(max_length=300, blank=True, default='')
    moved = models.JSONField(default=dict)
    merged_was_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='catalog_merges'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    undone_at = models.DateTimeField(null=True, blank=True)
    undone_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='catalog_merges_undone'
    )

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['merged', 'undone_at'], name='inv_catalogmerge_merged_live')]

    def __str__(self):
        return f'{self.merged_id} → {self.survivor_id} ({self.method})'


class InventoryWeek(models.Model):
    """
    The nightly inventory rollup (inventory review, 2026-10-22): one row per week (starting Monday), dimension and key.
    Rebuilt from items by ``services/inventory_week.py`` (``rebuild_inventory_weeks``); nothing else writes here.
    Money is in dollars. ``on_hand`` and its parts are as of the week's end (now, for the open week).
    """

    DIM_CATEGORY = 'category'
    DIM_SUBCATEGORY = 'subcategory'
    DIM_VENDOR = 'vendor'
    DIM_PRICE_POINT = 'price_point'
    DIM_ALL = 'all'
    DIMENSION_CHOICES = [
        (DIM_CATEGORY, 'Category'),
        (DIM_SUBCATEGORY, 'Subcategory'),
        (DIM_VENDOR, 'Vendor'),
        (DIM_PRICE_POINT, 'Price point'),
        (DIM_ALL, 'Whole store'),
    ]

    week_start = models.DateField()
    dimension = models.CharField(max_length=16, choices=DIMENSION_CHOICES)
    # The category a subcategory row sits under; '' for the other dimensions.
    parent = models.CharField(max_length=100, blank=True, default='')
    key = models.CharField(max_length=120)
    label = models.CharField(max_length=200, blank=True, default='')

    units_in = models.IntegerField(default=0)
    legacy_sold = models.IntegerField(default=0, help_text='Old-system imports sold this week: no real in date, never on hand.')
    units_sold = models.IntegerField(default=0)
    units_scrapped = models.IntegerField(default=0)
    units_lost = models.IntegerField(default=0)
    units_out_other = models.IntegerField(default=0, help_text='Left with the old "returned" status.')
    units_returned = models.IntegerField(default=0, help_text='Thrift+ returns taken in this week (the item stays sold).')

    on_hand = models.IntegerField(default=0)
    stale_on_hand = models.IntegerField(default=0)
    bulk_on_hand = models.IntegerField(default=0)
    on_hand_retail = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    on_hand_no_retail = models.IntegerField(default=0)
    on_hand_no_checkin = models.IntegerField(default=0, help_text='On hand with no check-in date (created date used).')

    sales = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    net = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    sold_retail = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    sold_with_retail = models.IntegerField(default=0)
    sold_net_with_retail = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    sold_cost = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    sold_with_cost = models.IntegerField(default=0)
    sold_net_with_cost = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    sold_no_checkin = models.IntegerField(default=0)
    median_days_to_sell = models.FloatField(null=True, blank=True)

    computed_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['week_start', 'dimension', 'parent', 'key'], name='inv_week_unique'),
        ]
        indexes = [models.Index(fields=['dimension', 'week_start'], name='inv_week_dim_week')]

    def __str__(self):
        return f'{self.week_start} {self.dimension} {self.parent + " / " if self.parent else ""}{self.key}'


class PhotoSheet(models.Model):
    """A letter-size sheet of photos with the full title, taped to a closed box on the floor (Dash Update #95).

    A customer six feet away should know in three seconds what is in the box, what it looks like, how big it is,
    what comes with it and what shape it is in (D21). Saved with its item, or its product, or neither (a thing not
    sold in the store, D26), so Print again is one tap and the next one of the same product starts with its photos.
    Rules: ``services/photo_sheets.py``.
    """
    ORIENTATION_CHOICES = [('portrait', 'Upright'), ('landscape', 'Sideways')]

    item = models.ForeignKey(Item, on_delete=models.SET_NULL, null=True, blank=True, related_name='photo_sheets')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True, related_name='photo_sheets')
    title = models.CharField(max_length=300)
    # A short plain name for a long title ("L-shaped sleeper sofa"): it prints big, the full title smaller under it.
    name = models.CharField(max_length=80, blank=True, default='')
    brand = models.CharField(max_length=200, blank=True, default='')
    # The four short facts under the photos (D23): size, in_box, condition, good_to_know. An empty one never prints.
    facts = models.JSONField(default=dict, blank=True)
    # Which template (D24): one, two, big2, big3, grid4; and which way the paper turns.
    layout = models.CharField(max_length=12, default='one')
    orientation = models.CharField(max_length=10, choices=ORIENTATION_CHOICES, default='portrait')
    # In sheet order: [{"file": <core.S3File id>, "width": px, "height": px, "fit": "fit"|"fill", "turn": 0|90|180|270,
    # "zoom": 1.0, "x": 0.0, "y": 0.0}]. zoom/x/y are the crop inside the photo's frame (#108): the frame never moves;
    # x and y are the shift of the picture's centre, as a share of the frame's width and height.
    photos = models.JSONField(default=list, blank=True)
    # Photo contrast for a weak office printer (#108): 0 as taken, 1 to 3 stronger. Photos only; the words are black.
    contrast = models.PositiveSmallIntegerField(default=0)
    # A fact's label when someone (or the AI) changed it, by fact key: {"size": "Size, put together"} (#108).
    # A key left out prints the standard label.
    labels = models.JSONField(default=dict, blank=True)
    # The boxes a person typed (#108), so Clean up with AI leaves them alone: "title", "name", "brand", a fact key,
    # "label.<fact key>", "caption", "not_assembled". Null on sheets saved before #108: every word there counts as typed.
    typed = models.JSONField(null=True, blank=True)
    # Off unless wanted (D25): the item's price; its item number with a barcode (only for one tagged item).
    show_price = models.BooleanField(default=False)
    show_item_number = models.BooleanField(default=False)
    # What the pictures are (Bill, 11-11: most are copied from the web): 'product' a product picture, 'item' this very item.
    caption = models.CharField(max_length=10, default='product')
    # Sold in its box, not put together: printed where it cannot be missed, beside the condition.
    not_assembled = models.BooleanField(default=False)
    print_count = models.PositiveIntegerField(default=0)
    printed_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        ordering = ['-updated_at', '-id']

    def __str__(self):
        return f'Photo sheet {self.pk}: {self.title[:60]}'