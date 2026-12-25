"""
Thrift+ Rewards: members, the people on a membership, and their cards (thrift_plus_rewards Phase 1).

- **Account:** one membership. Its kept ThriftBucks and Thrift+ credit are a ledger (``LedgerEntry``, Phase 3).
  Thrift+ is free (C1, 10-12).
- **Person:** one or two adults on an account, a primary and at most one secondary, each with a
  photo (a person checks it at every scan; there is no face matching) and a verified-18+ flag.
  Store only the name, phone, photo and that flag: never ID barcode data (Neb. Rev. Stat.
  60-4,111.01).
- **Card:** a pre-printed blank with a random 12-digit code (Luhn check digit) that is never the
  account id. Blanks are generated in a ``CardBatch`` as ``unissued``, their backs are printed from
  Dash through the print server, and scanning one at the register attaches it to a person.
- **Event:** every change, logged with who, when and a detail.

Nothing here is visible to customers, or to the register, until the ``thrift_plus_enabled``
setting is turned on at launch.
"""
from __future__ import annotations

from django.conf import settings
from django.db import models


class Account(models.Model):
    STATUS_ACTIVE = 'active'
    STATUS_REVOKED = 'revoked'
    # Owner 2026-10-15 (J8): joined online with name and email; "not ready" (J2) until a register checks the phone, the
    # ID and the photo. It collects and uses nothing until then.
    STATUS_PENDING = 'pending'
    # Owner 2026-10-16: Deactivate is the normal way to take a member off (Revoke is for theft or abuse). It can be
    # undone: Reactivate puts it back as it was. Nothing is erased.
    STATUS_INACTIVE = 'inactive'
    STATUS_CHOICES = [(STATUS_ACTIVE, 'Active'), (STATUS_REVOKED, 'Revoked'), (STATUS_PENDING, 'Joined online, finish at a register'),
                      (STATUS_INACTIVE, 'Deactivated')]

    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_ACTIVE, db_index=True)
    # Owner, 2026-10-10: a practice member for training and testing; left out of every report and count.
    is_practice = models.BooleanField(default=False, db_index=True)
    notes = models.TextField(blank=True, default='')
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoked_reason = models.CharField(max_length=200, blank=True, default='')
    revoked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    # A staff member's own membership (J6): links the staff member to their card. Free, like every membership.
    staff_user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='thrift_plus_account',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Thrift+ account {self.pk} ({self.status})'


class Person(models.Model):
    ROLE_PRIMARY = 'primary'
    ROLE_SECONDARY = 'secondary'
    ROLE_CHOICES = [(ROLE_PRIMARY, 'Primary'), (ROLE_SECONDARY, 'Second adult')]

    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='people')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default=ROLE_PRIMARY)
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80, blank=True, default='')
    phone = models.CharField(max_length=20, blank=True, default='', db_index=True, help_text='Digits only (a lookup key).')
    email = models.CharField(max_length=254, blank=True, default='', db_index=True,
                             help_text='Lower-cased. Where receipts and the updates they asked for go (email-first, T73).')
    photo = models.FileField(upload_to='thriftplus/photos/', blank=True, default='')
    id_checked = models.BooleanField(default=False, help_text='A cashier matched the name to a photo ID.')
    verified_18 = models.BooleanField(default=False, help_text='The ID showed 18+. Only this flag is stored, never the ID.')
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    # Owner 2026-10-15 (J8, J11): the email is verified by its link or code; the phone is verified in person at a register
    # (the cashier reads it back), with who and when.
    email_verified_at = models.DateTimeField(null=True, blank=True)
    phone_verified_at = models.DateTimeField(null=True, blank=True)
    phone_verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    # J5 (owner 2026-10-16): the customer's signature under "I agree to the Thrift+ terms and photo release", drawn on
    # the cashier's phone (Finalize Thrift+) or the register; with when and which terms version it covers.
    signature = models.FileField(upload_to='thriftplus/signatures/', blank=True, default='')
    signed_at = models.DateTimeField(null=True, blank=True)
    signed_terms_version = models.CharField(max_length=20, blank=True, default='')
    removed_at = models.DateTimeField(null=True, blank=True, help_text='Taken off the account (second adults only).')
    # Owner 2026-10-16: one customer account. The person's ecothrift.us login (holds, messages, orders) is this user;
    # one emailed link or code signs in to both, and nobody but staff has a password. See services/one_account.py.
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='thrift_plus_person')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['account_id', 'role', 'pk']

    def __str__(self):
        return f'{self.first_name} {self.last_name}'.strip()

    @property
    def is_active(self) -> bool:
        return self.removed_at is None


class CardBatch(models.Model):
    """A run of blank cards: codes generated together, backs printed together."""

    size = models.PositiveIntegerField()
    note = models.CharField(max_length=200, blank=True, default='')
    printed_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Card batch {self.pk} ({self.size})'


class Card(models.Model):
    STATUS_UNISSUED = 'unissued'
    STATUS_ACTIVE = 'active'
    STATUS_DEAD = 'dead'
    STATUS_CHOICES = [(STATUS_UNISSUED, 'Blank'), (STATUS_ACTIVE, 'Active'), (STATUS_DEAD, 'Dead')]

    code = models.CharField(max_length=12, unique=True, help_text='12 digits with a Luhn check digit. Never the account id.')
    batch = models.ForeignKey(CardBatch, on_delete=models.PROTECT, null=True, blank=True, related_name='cards')
    person = models.ForeignKey(Person, on_delete=models.SET_NULL, null=True, blank=True, related_name='cards')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_UNISSUED, db_index=True)
    issued_at = models.DateTimeField(null=True, blank=True)
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    dead_at = models.DateTimeField(null=True, blank=True)
    dead_reason = models.CharField(max_length=120, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['code']

    def __str__(self):
        return f'Card {self.code} ({self.status})'


class Event(models.Model):
    """One logged change: signup, verification, second adult, card issued or killed, revocation."""

    account = models.ForeignKey(Account, on_delete=models.CASCADE, null=True, blank=True, related_name='events')
    person = models.ForeignKey(Person, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    card = models.ForeignKey(Card, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    action = models.CharField(max_length=40, db_index=True)
    detail = models.JSONField(default=dict, blank=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.action} ({self.created_at:%Y-%m-%d %H:%M})'


# ── The reward engine (thrift_plus_rewards Phase 2) ─────────────────────────────


class OverstockMark(models.Model):
    """
    The owner's action on an overstock lot (rulebook P6, owner 2026-10-19): a product with 10+ floor units and more than
    a year of supply. One mark per product, changed in place and stamped. Staff do the physical work; the mark never
    changes ThriftBucks.
    """

    ACTION_BACK_STOCK = 'back_stock'
    ACTION_BUNDLE = 'bundle'
    ACTION_DOLLAR_BIN = 'dollar_bin'
    ACTION_LIQUIDATE = 'liquidate'
    ACTION_DONATE = 'donate'
    ACTION_KEEP = 'keep'
    ACTION_CHOICES = [
        (ACTION_BACK_STOCK, 'Back stock'),
        (ACTION_BUNDLE, 'Bundle'),
        (ACTION_DOLLAR_BIN, 'Dollar bin'),
        (ACTION_LIQUIDATE, 'Liquidate'),
        (ACTION_DONATE, 'Donate'),
        (ACTION_KEEP, 'Keep'),
    ]

    product = models.OneToOneField('inventory.Product', on_delete=models.CASCADE, primary_key=True, related_name='overstock_mark')
    action = models.CharField(max_length=12, choices=ACTION_CHOICES)
    note = models.CharField(max_length=200, blank=True, default='')
    marked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    marked_at = models.DateTimeField()

    def __str__(self):
        return f'{self.product_id}: {self.action}'


class RewardFamily(models.Model):
    """
    **Retired 2026-10-19** (rulebook P6: the supply rule replaces families; kept for history, unused).

    Products a shopper treats as the same kind of thing at a similar price (the same blender in
    two colours, two sizes of one towel set). Their floor units pace together. A product with no
    family stands alone, and units of one product are always paced together (bulk).

    Pricing families (thrift_plus_families, owner 2026-10-13): a product with 2+ floor units is a **possible** family
    (``identical``; the AI's groups across products are ``similar``). A possible family's ThriftBucks hold until the
    owner decides it: **approved** with a sell target (its units share one ThriftBucks % of the tag, rising slowly
    while it sells slower than the target), **not a family** (each unit on its own), or **exit**.
    """

    STATUS_POSSIBLE = 'possible'
    STATUS_APPROVED = 'approved'
    STATUS_NOT_FAMILY = 'not_family'
    STATUS_EXIT = 'exit'
    STATUS_CHOICES = [
        (STATUS_POSSIBLE, 'Possible family: held until decided'),
        (STATUS_APPROVED, 'Family'),
        (STATUS_NOT_FAMILY, 'Not a family'),
        (STATUS_EXIT, 'Exit'),
    ]
    KIND_IDENTICAL = 'identical'
    KIND_SIMILAR = 'similar'
    KIND_CHOICES = [(KIND_IDENTICAL, 'Same product'), (KIND_SIMILAR, 'Similar products')]

    name = models.CharField(max_length=120, blank=True, default='')
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_POSSIBLE, db_index=True)
    kind = models.CharField(max_length=10, choices=KIND_CHOICES, default=KIND_SIMILAR)
    target_per_90 = models.PositiveIntegerField(null=True, blank=True, help_text='Approved: units to sell per 90 days.')
    pct = models.DecimalField(max_digits=6, decimal_places=4, null=True, blank=True,
                              help_text="Approved: the family's ThriftBucks as a share of each tag.")
    pct_on = models.DateField(null=True, blank=True, help_text='The night pct last moved (a re-run never moves it twice).')
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    decided_at = models.DateTimeField(null=True, blank=True)
    note = models.CharField(max_length=200, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name or f'Family {self.pk}'


class FamilyLink(models.Model):
    """
    **Retired 2026-10-19** (kept for history, unused).

    A product's family check: asked once (vector neighbours on the floor, then the model's
    "same family?"), never again. ``family`` is null when the product stands alone.
    """

    SOURCE_ASKED = 'asked'
    SOURCE_NEIGHBOUR = 'neighbour'
    SOURCE_ALONE = 'alone'
    SOURCE_IDENTICAL = 'identical'
    SOURCE_CHOICES = [
        (SOURCE_ASKED, 'Asked the model'),
        (SOURCE_NEIGHBOUR, "Named in a neighbour's answer"),
        (SOURCE_ALONE, 'No close neighbours on the floor'),
        (SOURCE_IDENTICAL, 'Two or more units of the product on the floor'),
    ]

    product = models.OneToOneField('inventory.Product', on_delete=models.CASCADE, primary_key=True, related_name='reward_family_link')
    family = models.ForeignKey(RewardFamily, on_delete=models.SET_NULL, null=True, blank=True, related_name='links')
    source = models.CharField(max_length=10, choices=SOURCE_CHOICES)
    answer = models.JSONField(default=dict, blank=True, help_text='The neighbours considered and what the model said.')
    model_used = models.CharField(max_length=80, blank=True, default='')
    checked_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.product_id} → {self.family_id or "alone"}'


class RewardRun(models.Model):
    """One nightly recompute: the day it priced, what it counted, and whether it finished."""

    day = models.DateField(db_index=True, help_text='The day the rewards apply to.')
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    counts = models.JSONField(default=dict, blank=True)
    error = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f'Reward run {self.day}'


class ItemReward(models.Model):
    """
    One floor item's reward: what a member takes off the tag price. Written only by the nightly
    recompute (``services/rewards.py``; it goes down only when a new Price starts it over, or to the
    5 to 10% rule, and both are logged), and by ``rewards.reset_now`` (a new Price from Quick reprice
    or Needs attention) and its undo. A guest always pays the tag.
    """

    STATUS_WAITING = 'waiting'
    STATUS_CLIMBING = 'climbing'
    STATUS_PAUSED = 'paused'
    STATUS_CAPPED = 'capped'
    STATUS_NO_ROOM = 'no_room'
    STATUS_EXCLUDED = 'excluded'
    STATUS_CLOSED = 'closed'
    STATUS_CHOICES = [
        (STATUS_WAITING, 'Days 1 to 7'),
        (STATUS_CLIMBING, 'Climbing'),
        (STATUS_PAUSED, 'Held: family selling on pace'),
        (STATUS_CAPPED, 'At the floor'),
        (STATUS_NO_ROOM, 'No tag price'),
        (STATUS_EXCLUDED, 'Excluded'),
        (STATUS_CLOSED, 'Off the floor'),
    ]

    item = models.OneToOneField('inventory.Item', on_delete=models.CASCADE, primary_key=True, related_name='thrift_reward')
    family_key = models.CharField(max_length=24, db_index=True, help_text='f<family id>, or p<product id> for a product alone.')
    floor_date = models.DateField(help_text='The day the item reached the floor (day 1 before the program start setting).')
    starting_price = models.DecimalField(max_digits=10, decimal_places=2)
    floor_price = models.DecimalField(max_digits=10, decimal_places=2, help_text='A member never pays less: the floor share of the tag.')
    grow_days = models.PositiveSmallIntegerField(default=0, help_text='Days the reward has grown (price / 90 each).')
    reward = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_WAITING, db_index=True)
    reason = models.CharField(max_length=40, blank=True, default='')
    day = models.SmallIntegerField(default=0, help_text='The day number at the last recompute.')
    computed_on = models.DateField(db_index=True)
    exit_on = models.DateField(null=True, blank=True, db_index=True, help_text='The day it reached day 90: on the exit list.')
    # Rulebook P3a (owner 2026-11-19): a markdown sends the ThriftBucks to 0 and the 7-day wait starts again that day.
    reset_on = models.DateField(null=True, blank=True, help_text='The day of the last markdown: the reward clock restarted then.')
    peak = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True,
                               help_text='The most ThriftBucks it carried at this Price (what the 12-24 change to 5 to 10% took is here).')
    # Signals (the scanner app and the register fill these from Phase 3 and 4).
    scans = models.PositiveIntegerField(default=0)
    adds = models.PositiveIntegerField(default=0)
    passes = models.PositiveIntegerField(default=0)
    feedback = models.JSONField(default=dict, blank=True, help_text='"Price feel off?" chip counts.')
    closed_at = models.DateTimeField(null=True, blank=True)
    closed_status = models.CharField(max_length=20, blank=True, default='', help_text="The item's status when it left the floor.")
    reward_at_close = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-reward']

    def __str__(self):
        return f'{self.item_id}: {self.reward} ({self.status})'


class RewardEvent(models.Model):
    """A change of an item's reward state, with the reason. Growth inside one state is not repeated
    here: the reward on any day follows from ``grow_days``."""

    item_reward = models.ForeignKey(ItemReward, on_delete=models.CASCADE, related_name='events')
    run = models.ForeignKey(RewardRun, on_delete=models.SET_NULL, null=True, blank=True, related_name='events')
    on = models.DateField()
    day = models.SmallIntegerField()
    reward = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=10)
    reason = models.CharField(max_length=40)
    detail = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-on', '-pk']
        indexes = [models.Index(fields=['item_reward', 'on'])]

    def __str__(self):
        return f'{self.item_reward_id} {self.on} {self.reason}'


# ── The register (thrift_plus_rewards Phase 3) ──────────────────────────────────


class CartMember(models.Model):
    """The member on a register sale: who showed the card, and the trip's choice: keep the ThriftBucks (the Default)
    or redeem them instantly (B1). The data names stay "bank" and "reward" (V8)."""

    CHOICE_INSTANT = 'instant'
    CHOICE_BANK = 'bank'
    CHOICE_CHOICES = [(CHOICE_BANK, 'Kept (Default)'), (CHOICE_INSTANT, 'Redeemed instantly')]

    cart = models.OneToOneField('pos.Cart', on_delete=models.CASCADE, primary_key=True, related_name='thrift_member')
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name='carts')
    person = models.ForeignKey(Person, on_delete=models.PROTECT, related_name='+')
    card = models.ForeignKey(Card, on_delete=models.PROTECT, related_name='+')
    reward_choice = models.CharField(max_length=10, choices=CHOICE_CHOICES, default=CHOICE_BANK)
    use_bucks = models.BooleanField(
        default=True,
        help_text="Use the member's kept ThriftBucks on this trip automatically; off when the cashier taps "
                  "\"don't use them today\".",
    )
    credit_used = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                      help_text='Thrift+ credit spent on this sale (a payment after tax), at completion.')
    bank_used = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                    help_text='Kept ThriftBucks used on this sale (a discount line before tax), at completion.')
    rering = models.BooleanField(default=False, help_text='Attached after the sale was completed (re-ring as a member).')
    # Black Friday (owner 2026-11-24, #220): the member pays our tag and keeps the trip's ThriftBucks instead of the
    # Black Friday price (the default).
    builds = models.BooleanField(default=False, help_text='Black Friday: pays the tag and keeps the ThriftBucks.')
    attached_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    attached_at = models.DateTimeField(auto_now_add=True)
    # Guardrail (critic review THR-05, owner 2026-10-21): kept ThriftBucks are spent only for a member who is here.
    # Their QR scanned proves it at once; a member found by name or phone needs the cashier's "Member is here" tap.
    here_at = models.DateTimeField(null=True, blank=True,
                                   help_text='When the member was confirmed at the register: the QR scan or the tap.')
    here_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')

    def __str__(self):
        return f'cart {self.cart_id}: account {self.account_id}'


class LedgerEntry(models.Model):
    """
    Money on a membership, as rows that are never edited: kept ThriftBucks (``bank``; each positive row is a lot with
    a use-by date) and Thrift+ credit (refund money). A balance is a sum. A sale writes rows per line, so a return or
    a void finds that line's rows. ``cover`` rows are history from before the 10-12 policy and count in no balance.
    """

    KIND_COVER = 'cover'
    KIND_BANK = 'bank'
    KIND_CREDIT = 'credit'
    KIND_CHOICES = [(KIND_COVER, 'Monthly cover (retired 10-12)'), (KIND_BANK, 'ThriftBucks'), (KIND_CREDIT, 'Thrift+ credit')]

    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name='ledger')
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    amount = models.DecimalField(max_digits=10, decimal_places=2, help_text='Signed: + adds to the balance, - takes away.')
    month = models.CharField(max_length=7, blank=True, default='', help_text='YYYY-MM: only on rows from before the 10-12 policy.')
    reason = models.CharField(max_length=20, help_text='sale, void, return, rering, spend, adjust, expire.')
    cart = models.ForeignKey('pos.Cart', on_delete=models.SET_NULL, null=True, blank=True, related_name='thrift_ledger')
    cart_line_id = models.BigIntegerField(null=True, blank=True)
    item = models.ForeignKey('inventory.Item', on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    reverses = models.OneToOneField('self', on_delete=models.PROTECT, null=True, blank=True, related_name='reversed_by')
    note = models.CharField(max_length=200, blank=True, default='')
    use_by = models.DateField(null=True, blank=True,
                              help_text='ThriftBucks given by the owner with their own use-by date (else collected + 30 days).')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at', '-pk']
        indexes = [models.Index(fields=['account', 'kind', 'month'])]

    def __str__(self):
        return f'{self.account_id} {self.kind} {self.amount} ({self.reason})'


class RestrictedProduct(models.Model):
    """An 18+ product: the one 18+ list. Every register flags its line and asks for an ID check, member or not
    (owner 2026-12-18, #327; rulebook J7); THE BINS stop before its label; it is in no public feed."""

    product = models.OneToOneField('inventory.Product', on_delete=models.CASCADE, primary_key=True, related_name='thrift_restriction')
    reason = models.CharField(max_length=120, blank=True, default='')
    marked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    marked_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'18+ product {self.product_id}'


class RestrictedLine(models.Model):
    """An 18+ manifest line marked in Preprocessing before it has a product (owner 2026-12-18, #327). Kept by order and
    row number, so it lasts through a new Preprocessing run and Send; check-in moves it onto the product
    (``RestrictedProduct``), which is what the register, the website and THE BINS read."""

    purchase_order = models.ForeignKey('inventory.PurchaseOrder', on_delete=models.CASCADE, related_name='restricted_lines')
    row_number = models.PositiveIntegerField()
    marked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    marked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['purchase_order', 'row_number'], name='restricted_line_once')]

    def __str__(self):
        return f'18+ line {self.purchase_order_id}:{self.row_number}'


class SalePhoto(models.Model):
    """The serial number and condition of a $100+ item, photographed when a member buys it."""

    cart_line = models.ForeignKey('pos.CartLine', on_delete=models.CASCADE, related_name='thrift_photos')
    photo = models.FileField(upload_to='thriftplus/sale_photos/')
    taken_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    taken_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'photo for line {self.cart_line_id}'


class ReturnRecord(models.Model):
    """A Thrift+ 3-day return (W1-W14): a qualifying item, any reason, within 3 days, refunded as Thrift+ credit."""

    STATUS_OPEN = 'open'
    STATUS_DONE = 'done'
    STATUS_CHOICES = [(STATUS_OPEN, 'Waiting for staff'), (STATUS_DONE, 'Handled')]
    # Why each item came back (Bill 2026-11-10, #90: "gives all the reasons for each return"). A record for Processing
    # and the return receipt; it never decides whether the item may come back (W1: any reason).
    REASON_OTHER = 'other'
    REASON_CHOICES = [
        ('not_working', 'Does not work'),
        ('damaged', 'Broken or damaged'),
        ('missing_parts', 'Missing parts'),
        ('not_as_described', 'Not as described'),
        ('changed_mind', 'Changed mind'),
        (REASON_OTHER, 'Other'),
    ]

    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name='returns')
    person = models.ForeignKey(Person, on_delete=models.PROTECT, related_name='+')
    cart_line = models.OneToOneField('pos.CartLine', on_delete=models.PROTECT, related_name='thrift_return')
    item = models.ForeignKey('inventory.Item', on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    paid = models.DecimalField(max_digits=10, decimal_places=2,
                               help_text='The refund: 80% of the money paid for the item, tax included, before any shortfall.')
    credit = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                 help_text='The Thrift+ credit given: the refund less the shortfall, never below zero.')
    taxable_back = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                       help_text='The pre-tax part of the refund (the sales tax report).')
    tax_back = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                   help_text='The tax part of the refund, which the store takes back on its return (T4).')
    bucks_back = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                     help_text='ThriftBucks given back: 80% of those used on the item, a fresh 30 days.')
    bucks_taken = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                      help_text='ThriftBucks taken back: 80% of those the item collected, soonest first.')
    shortfall = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                    help_text='ThriftBucks that could not be taken back (already spent): off the credit.')
    late_ok_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='+', help_text='The owner who allowed this return after the 3 days (O1).')
    note = models.TextField(blank=True, default='', help_text='Optional note.')
    # db_default: code from before these columns (the old dynos during a deploy, another worktree on the shared local
    # database) still writes a return.
    reason = models.CharField(max_length=20, blank=True, default='', db_default='', choices=REASON_CHOICES,
                              help_text='Why this item came back. Blank on returns taken before reasons were asked.')
    reason_note = models.CharField(max_length=200, blank=True, default='', db_default='',
                                   help_text="The cashier's words about this item.")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_OPEN, help_text='Staff decide what happens to the item.')
    returned_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'return of line {self.cart_line_id} ({self.paid})'

    @property
    def why(self) -> str:
        """Why it came back, in words: the reason and the cashier's note ("Does not work: buzzes when on"). A return
        taken before reasons were asked answers its free note, as Processing > Returns always showed."""
        label = self.get_reason_display() if self.reason else ''
        if label:
            return f'{label}: {self.reason_note}' if self.reason_note else label
        return self.reason_note or self.note


class PriceFix(models.Model):
    """A wrong price on a sale, made right on the day it is fixed (owner only, Bill 2026-11-09): the difference and its
    tax go back, at 100%, the way a 3-day return settles (W11: a new record today, the receipt never changes). A member
    gets it as Thrift+ credit (ThriftBucks used on the line come back in the same share); anyone else gets it back the
    way the owner chooses (cash or a card refund), recorded here. One per line."""

    BACK_CREDIT = 'credit'
    BACK_CASH = 'cash'
    BACK_CARD = 'card'
    BACK_CHOICES = [(BACK_CREDIT, 'Thrift+ credit'), (BACK_CASH, 'Cash'), (BACK_CARD, 'Card refund')]

    cart_line = models.OneToOneField('pos.CartLine', on_delete=models.PROTECT, related_name='thrift_price_fix')
    account = models.ForeignKey(Account, on_delete=models.PROTECT, null=True, blank=True, related_name='price_fixes')
    item = models.ForeignKey('inventory.Item', on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    old_unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    new_unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    taxable_back = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text='Pre-tax money back.')
    tax_back = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    bucks_back = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                     help_text='ThriftBucks used on the line, back in the same share (fresh 30 days).')
    back_as = models.CharField(max_length=10, choices=BACK_CHOICES, default=BACK_CREDIT)
    note = models.CharField(max_length=300, blank=True, default='')
    fixed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    @property
    def money_back(self):
        return self.taxable_back + self.tax_back

    def __str__(self):
        return f'price fix on line {self.cart_line_id}: {self.old_unit_price} -> {self.new_unit_price}'


class OwnerPin(models.Model):
    """
    **Retired 2026-10-21** (Bill: "managers use their own PINs"): late returns take a manager's own register PIN
    (``accounts/services/register_pin.py``). Nothing reads or writes this table any more; it stays until a later
    clean-up drops it. It was the owner's shared PIN (owner 2026-10-20), set in Dash Settings and given out.
    """

    pin_hash = models.CharField(max_length=128, blank=True, default='')
    set_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    set_at = models.DateTimeField(null=True, blank=True)
    failures = models.PositiveSmallIntegerField(default=0, help_text='Wrong tries in a row since the last right one.')
    locked_until = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return 'Owner PIN (set)' if self.pin_hash else 'Owner PIN (not set)'


class LateReturnMark(models.Model):
    """
    A mark against Retail (owner 2026-10-20): a return taken after the 3 days. It sits on the original sale's cashier
    with the reason and who entered the PIN, and is listed under Late returns (the Register's Return window).
    """

    REASON_TOLD_WRONG = 'told_wrong'
    REASON_CLOSED = 'closed'
    REASON_OWNER = 'owner'
    REASON_CHOICES = [
        (REASON_TOLD_WRONG, "Cashier told them wrong"), (REASON_CLOSED, 'Store was closed'), (REASON_OWNER, "Owner's choice"),
    ]

    return_record = models.OneToOneField(ReturnRecord, on_delete=models.CASCADE, related_name='late_mark')
    department = models.CharField(max_length=20, default='retail', db_index=True)
    cashier = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
                                help_text='The cashier who rang the original sale.')
    cashier_name = models.CharField(max_length=200, blank=True, default='')
    reason = models.CharField(max_length=20, choices=REASON_CHOICES)
    note = models.TextField(blank=True, default='')
    entered_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
                                   help_text='Who was signed in when the PIN was typed (or the owner who allowed it).')
    # Since 2026-10-21 (Bill): the manager whose own register PIN allowed it, or the owner signed in. Before that the
    # shared owner PIN was used and nobody was named (empty on those marks).
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='+', help_text='The manager (or the owner) who allowed the late return.')
    by_pin = models.BooleanField(default=True, help_text='False when the owner was signed in (no PIN typed).')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'late return {self.return_record_id} ({self.reason})'


# ── The customer side: sign-in, the scanner app's cart and signals (Phase 4) ─────


class MemberLogin(models.Model):
    """Retired 2026-10-16 (owner: no passwords but staff's): a person's old email and password for the scanner app.
    Nothing signs in with it; the one-account request deletes the rows. Kept only until the table is dropped."""

    person = models.OneToOneField(Person, on_delete=models.CASCADE, related_name='login')
    email = models.CharField(max_length=254, unique=True, help_text='Lower-cased.')
    username = models.CharField(max_length=30, unique=True, null=True, blank=True, help_text='Lower-cased; optional.')
    password = models.CharField(max_length=128)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.email


class MemberSession(models.Model):
    """A signed-in phone. Only a keyed hash of the token is kept; the phone holds the token in an
    httpOnly cookie scoped to the public Thrift+ API."""

    KIND_PASSWORD = 'password'
    KIND_CARD = 'card'  # gone 10-14 (no card); old sessions only
    KIND_EMAIL = 'email'  # owner 2026-10-15 (J11): an emailed link or code (and, Join v2, Continue with Google)
    KIND_PHONE = 'phone'  # Join v2 (owner 2026-10-19): a texted code
    KIND_CHOICES = [(KIND_PASSWORD, 'Email or username and password'), (KIND_CARD, 'Card and phone digits'),
                    (KIND_EMAIL, 'Emailed link or code, or Google'), (KIND_PHONE, 'Texted code')]

    token_hash = models.CharField(max_length=64, unique=True)
    person = models.ForeignKey(Person, on_delete=models.CASCADE, related_name='sessions')
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    last_seen_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    user_agent = models.CharField(max_length=200, blank=True, default='')

    def __str__(self):
        return f'session {self.pk} for person {self.person_id}'


class MemberResetToken(models.Model):
    """Retired 2026-10-16 with MemberLogin: an old password reset link."""

    login = models.ForeignKey(MemberLogin, on_delete=models.CASCADE, related_name='resets')
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class MemberEmailToken(models.Model):
    """An emailed sign-in (owner 2026-10-15, J11): a link and a 6-digit code, either one signs in, once, for 15 minutes.
    Only keyed hashes are kept. ``purpose`` join = the first one, which also verifies the email."""

    PURPOSE_JOIN = 'join'
    PURPOSE_SIGN_IN = 'sign_in'
    PURPOSE_STAFF_QR = 'staff_qr'  # the sign-in QR on the Thrift+ Staff app (owner 2026-10-20): no email involved
    PURPOSE_STAFF_TEXT = 'staff_text'  # the "Text sign-in link" on the Staff app (Phase 4): texted, 15 minutes
    PURPOSE_CHOICES = [
        (PURPOSE_JOIN, 'Confirm the email and join'), (PURPOSE_SIGN_IN, 'Sign in'), (PURPOSE_STAFF_QR, 'Sign-in QR from staff'),
        (PURPOSE_STAFF_TEXT, 'Sign-in link texted by staff'),
    ]

    person = models.ForeignKey(Person, on_delete=models.CASCADE, related_name='email_tokens')
    purpose = models.CharField(max_length=10, choices=PURPOSE_CHOICES)
    email = models.CharField(max_length=254, help_text='Lower-cased: the address it was sent to.')
    token_hash = models.CharField(max_length=64, unique=True)
    code_hash = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    wrong_codes = models.PositiveSmallIntegerField(default=0)
    ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['email', 'created_at'])]

    def __str__(self):
        return f'{self.purpose} token {self.pk} for person {self.person_id}'


class PhoneCode(models.Model):
    """A sign-in code texted from our own number (Phase 4, owner 2026-10-20; ``thrift_plus.own_number_codes`` on). Only
    keyed hashes are kept (the number and the code), never the digits; 10 minutes; 5 wrong tries kill it; used once."""

    phone_hash = models.CharField(max_length=64, db_index=True)
    code_hash = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    wrong_codes = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'texted code {self.pk}'


class AppCart(models.Model):
    """A member's cart in the scanner app: an estimate (the register is the source of truth). One per account."""

    account = models.OneToOneField(Account, on_delete=models.CASCADE, related_name='app_cart')
    reward_choice = models.CharField(max_length=10, blank=True, default='',
                                     help_text='Unused since 10-14: the scanner asks no choice (B1: tell the cashier).')
    choice_at = models.DateTimeField(null=True, blank=True)
    # Owner 2026-10-10: "Clear my scans" hides the scans before this from the member's list; the scan rows are kept.
    history_cleared_at = models.DateTimeField(null=True, blank=True)
    # The last ScanSignal id that clear hid. By id, not time: a scan in the same clock tick as the clear must still show.
    history_cleared_through = models.BigIntegerField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)


class AppCartLine(models.Model):
    cart = models.ForeignKey(AppCart, on_delete=models.CASCADE, related_name='lines')
    item = models.ForeignKey('inventory.Item', on_delete=models.CASCADE, related_name='+')
    qty = models.PositiveSmallIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['added_at', 'pk']
        constraints = [models.UniqueConstraint(fields=['cart', 'item'], name='thriftplus_appcartline_cart_item_uniq')]


class ScanSignal(models.Model):
    """What shoppers did with a tag in the scanner app: scan, add, pass or a price feel. Kept per event;
    ``ItemReward`` holds the running counts the reward engine reads. ``choice`` rows are history (retired 10-14)."""

    KIND_CHOICES = [('scan', 'Scan'), ('add', 'Add'), ('pass', 'Pass'), ('feel', 'Price feel'), ('choice', 'Trip choice (retired)')]

    kind = models.CharField(max_length=10, choices=KIND_CHOICES, db_index=True)
    item = models.ForeignKey('inventory.Item', on_delete=models.CASCADE, null=True, blank=True, related_name='+')
    account = models.ForeignKey(Account, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    detail = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']
