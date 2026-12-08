"""Light box check-in station, step one: the 100-photo test (Dash Update #264, Bill 2026-12-08).

A person holds a phone over one item on a white background. The page takes the photo itself and reads barcodes; the
AI writes the product vector text, Dash pulls candidates (this truck's lines first, then every product on file) and
the AI answers Match / Need / Updates. The person says Yes or No.

Two tables hold everything the test measures:

- ``LightBoxItem``: one physical item put in front of the camera. Its photos, its codes, the pick the person was
  shown, their verdict and correction, and how long it took.
- ``LightBoxTry``: one question asked about that item. The codes and photos it had, the vector text, the candidates,
  the AI's answer, the models, tokens and cost. A ``blind`` try is the photo-only question asked in the background
  when a barcode already picked the line, so the photo-only match rate is measured on every item.

V2 (Bill 2026-12-08, "run with this"): **Print** checks one unit in on the answer's line and sends its price tag to
a printer a phone picks by name. The printer stays on a desk computer's print server; that computer, with Dash open
and Print for phones on, takes the jobs:

- ``PrintStation``: a desk computer that prints for phones (its name, its label printer, when it last asked).
- ``PrintJob``: the labels a phone sent to one station, held until the station takes them, then printed or failed.

``updates`` is still recorded only; no product changes. Photos stay in private storage (online-sales use was allowed
12-08; nothing public is built).
"""
from django.conf import settings
from django.db import models


class LightBoxItem(models.Model):
    KIND_LINE = 'line'            # a line of the truck's manifest
    KIND_PRODUCT = 'product'      # a product on file that is not on this truck
    KIND_NONE = 'none'            # not on the manifest and not on file
    KIND_CHOICES = [(KIND_LINE, 'Manifest line'), (KIND_PRODUCT, 'Product on file'), (KIND_NONE, 'Not on file')]

    FROM_CODE = 'code'
    FROM_AI = 'ai'

    VERDICT_YES = 'yes'
    VERDICT_NO = 'no'
    VERDICT_DROPPED = 'dropped'   # started over without an answer; left out of the results

    OUTCOME_FIRST = 'first_try'
    OUTCOME_EXTRA = 'after_extra'
    OUTCOME_WRONG = 'wrong'

    purchase_order = models.ForeignKey('inventory.PurchaseOrder', on_delete=models.CASCADE, related_name='+')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='+')
    # [{key, thumb, standard, role: front|angle|code, width, height, bytes, at}]: storage names, never public URLs.
    photos = models.JSONField(default=list, blank=True)
    codes = models.JSONField(default=list, blank=True)      # every code scanned or read for this item, as text

    # What the person was shown: from a code that is on file, or the AI's pick.
    pick_kind = models.CharField(max_length=10, blank=True, default='')
    pick_row = models.ForeignKey('inventory.ProcessingRow', on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='+')
    pick_product = models.ForeignKey('inventory.Product', on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='+')
    pick_title = models.CharField(max_length=300, blank=True, default='')
    pick_from = models.CharField(max_length=6, blank=True, default='')
    first_pick = models.JSONField(default=dict, blank=True)  # the first pick shown: {kind, row_id, product_id, from}
    need = models.CharField(max_length=120, blank=True, default='')
    rounds = models.PositiveSmallIntegerField(default=0)     # questions asked on the path the person saw

    verdict = models.CharField(max_length=8, blank=True, default='', db_index=True)
    # The right answer: the pick when the verdict is Yes, the person's own choice when it is No.
    answer_kind = models.CharField(max_length=10, blank=True, default='')
    answer_row = models.ForeignKey('inventory.ProcessingRow', on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='+')
    answer_product = models.ForeignKey('inventory.Product', on_delete=models.SET_NULL, null=True, blank=True,
                                       related_name='+')
    answer_title = models.CharField(max_length=300, blank=True, default='')
    outcome = models.CharField(max_length=12, blank=True, default='')
    in_candidates = models.BooleanField(null=True, blank=True)   # was the right answer among the last candidates
    blind_right = models.BooleanField(null=True, blank=True)     # did the photo-only try pick the right answer
    # V2: the unit Print checked in on the answer's line (its SKU is on the tag).
    # V2: the unit Print checked in. The mark to list light box items by: Item.objects.filter(lightbox_items__isnull=False)
    # (who and when are the Item's checked_in_by and checked_in_at; the tries are this row's).
    inventory_item = models.ForeignKey('inventory.Item', on_delete=models.SET_NULL, null=True, blank=True,
                                       related_name='lightbox_items')

    started_at = models.DateTimeField()
    shown_at = models.DateTimeField(null=True, blank=True)       # when the first pick reached the screen
    finished_at = models.DateTimeField(null=True, blank=True)
    seconds = models.DecimalField(max_digits=8, decimal_places=1, null=True, blank=True)
    cost_usd = models.DecimalField(max_digits=10, decimal_places=6, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-id']
        indexes = [models.Index(fields=['purchase_order', 'verdict'], name='lightbox_item_po_verdict')]

    def __str__(self):
        return f'light box item {self.pk} (order {self.purchase_order_id})'


class LightBoxTry(models.Model):
    KIND_CODE = 'code'      # a code on file answered; no AI
    KIND_AI = 'ai'          # the question the person waited on
    KIND_BLIND = 'blind'    # the same question with the codes hidden, asked in the background

    STATUS_RUNNING = 'running'
    STATUS_DONE = 'done'
    STATUS_FAILED = 'failed'

    item = models.ForeignKey(LightBoxItem, on_delete=models.CASCADE, related_name='tries')
    seq = models.PositiveSmallIntegerField(default=1)
    kind = models.CharField(max_length=6, default=KIND_AI)
    status = models.CharField(max_length=8, default=STATUS_RUNNING)
    photo_count = models.PositiveSmallIntegerField(default=0)
    codes = models.JSONField(default=list, blank=True)         # the codes this try was given
    codes_read = models.JSONField(default=list, blank=True)    # codes the AI read off the photos
    vector_text = models.TextField(blank=True, default='')
    read = models.JSONField(default=dict, blank=True)          # the AI's read of the photos
    lookups = models.JSONField(default=list, blank=True)       # where each code was found: [{code, where, title}]
    candidates = models.JSONField(default=list, blank=True)    # the numbered list the AI chose from
    answer = models.JSONField(default=dict, blank=True)        # {match, confidence, need, updates, reason}
    pick_kind = models.CharField(max_length=10, blank=True, default='')
    pick_row = models.ForeignKey('inventory.ProcessingRow', on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='+')
    pick_product = models.ForeignKey('inventory.Product', on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='+')
    pick_title = models.CharField(max_length=300, blank=True, default='')
    confidence = models.CharField(max_length=8, blank=True, default='')
    need = models.CharField(max_length=120, blank=True, default='')
    escalated = models.BooleanField(default=False)
    calls = models.JSONField(default=list, blank=True)         # [{step, model, input_tokens, output_tokens, cost, ms}]
    model = models.CharField(max_length=160, blank=True, default='')
    prompt_version = models.CharField(max_length=20, blank=True, default='')
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    cost_usd = models.DecimalField(max_digits=10, decimal_places=6, default=0)
    ai_ms = models.PositiveIntegerField(default=0)
    error = models.CharField(max_length=500, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['item_id', 'seq', 'id']

    def __str__(self):
        return f'light box try {self.pk} (item {self.item_id}, {self.kind})'


class PrintStation(models.Model):
    """A desk computer that prints for phones. Its key lives in that computer's browser; it asks for jobs every few
    seconds while Dash is open there with Print for phones on."""

    key = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=60)
    printer = models.CharField(max_length=200, blank=True, default='')   # the label printer its print server uses
    ready = models.BooleanField(default=False)                            # its print server answered
    last_seen = models.DateTimeField(null=True, blank=True)
    opened_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name', 'id']

    def __str__(self):
        return f'print station {self.name}'


class PrintJob(models.Model):
    STATUS_QUEUED = 'queued'      # waiting for the station to ask
    STATUS_SENT = 'sent'          # the station took it and is printing
    STATUS_PRINTED = 'printed'
    STATUS_FAILED = 'failed'

    station = models.ForeignKey(PrintStation, on_delete=models.CASCADE, related_name='jobs')
    lightbox_item = models.ForeignKey(LightBoxItem, on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name='print_jobs')
    # One per tap on the phone: a double tap or a retry after a lost connection sends the same key and gets this job.
    request_key = models.CharField(max_length=40, unique=True, null=True, blank=True)
    item_ids = models.JSONField(default=list, blank=True)      # inventory items whose tags these are
    labels = models.JSONField(default=list, blank=True)        # the tag data, as the desk's print path takes it
    status = models.CharField(max_length=8, default=STATUS_QUEUED, db_index=True)
    error = models.CharField(max_length=300, blank=True, default='')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return f'print job {self.pk} ({self.status})'
