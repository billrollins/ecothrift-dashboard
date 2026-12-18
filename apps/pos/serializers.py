from decimal import Decimal

from django.db.models import DecimalField, OuterRef, Subquery, Sum
from rest_framework import serializers
from .models import (
    Register, Drawer, DrawerHandoff, CashDrop, CashMovement,
    SupplementalDrawer, SupplementalTransaction, BankTransaction,
    Cart, CartLine, Receipt, RevenueGoal, DashboardSalesGoal,
    DashboardDepartmentGoal,
    DeliveryAvailability, DeliveryDay, DeliveryJob, DeliveryJobItem,
)


def thrift_earned_on():
    """ThriftBucks a sale put in the member's bank (sale and re-ring rows; a void's reversal is not subtracted)."""
    from apps.thriftplus.models import LedgerEntry
    rows = (LedgerEntry.objects
            .filter(cart=OuterRef('pk'), kind=LedgerEntry.KIND_BANK, reason__in=('sale', 'rering'), amount__gt=0)
            .order_by().values('cart').annotate(t=Sum('amount')).values('t'))
    return Subquery(rows, output_field=DecimalField(max_digits=10, decimal_places=2))


class RegisterSerializer(serializers.ModelSerializer):
    location_name = serializers.CharField(source='location.name', read_only=True)

    class Meta:
        model = Register
        fields = [
            'id', 'location', 'location_name', 'name', 'code',
            'starting_cash', 'starting_breakdown', 'is_active', 'is_training',
        ]
        # is_training is set only by migration or Django admin (2026-10-14): through the API, a manager could
        # turn a real register into practice (sales not recorded) or the other way round.
        read_only_fields = ['id', 'is_training']
        # One store (#130): a new register belongs to it when no location is sent.
        extra_kwargs = {'location': {'required': False}}

    def create(self, validated_data):
        if not validated_data.get('location'):
            from apps.core.models import WorkLocation
            store = WorkLocation.the_store()
            if store is None:
                raise serializers.ValidationError({'location': 'Add the store first.'})
            validated_data['location'] = store
        return super().create(validated_data)


class DrawerHandoffSerializer(serializers.ModelSerializer):
    outgoing_cashier_name = serializers.CharField(
        source='outgoing_cashier.full_name', read_only=True, default=None,
    )
    incoming_cashier_name = serializers.CharField(
        source='incoming_cashier.full_name', read_only=True, default=None,
    )

    class Meta:
        model = DrawerHandoff
        fields = [
            'id', 'drawer', 'outgoing_cashier', 'outgoing_cashier_name',
            'incoming_cashier', 'incoming_cashier_name',
            'counted_at', 'count', 'counted_total', 'expected_total',
            'variance', 'notes', 'bills_only', 'expected_count',
        ]
        read_only_fields = ['id']


class CashDropSerializer(serializers.ModelSerializer):
    dropped_by_name = serializers.CharField(source='dropped_by.full_name', read_only=True, default=None)

    class Meta:
        model = CashDrop
        fields = [
            'id', 'drawer', 'amount', 'total',
            'dropped_by', 'dropped_by_name', 'dropped_at', 'notes', 'reason',
        ]
        read_only_fields = ['id', 'dropped_at']


class CashMovementSerializer(serializers.ModelSerializer):
    performed_by_name = serializers.CharField(source='performed_by.full_name', read_only=True, default=None)

    class Meta:
        model = CashMovement
        fields = ['id', 'drawer', 'kind', 'amount', 'total', 'reason', 'performed_by', 'performed_by_name', 'created_at']
        read_only_fields = fields


class DrawerSerializer(serializers.ModelSerializer):
    register_name = serializers.CharField(source='register.name', read_only=True)
    register_code = serializers.CharField(source='register.code', read_only=True)
    register_is_training = serializers.BooleanField(source='register.is_training', read_only=True)
    current_cashier_name = serializers.CharField(
        source='current_cashier.full_name', read_only=True, default=None,
    )
    opened_by_name = serializers.CharField(source='opened_by.full_name', read_only=True, default=None)
    closed_by_name = serializers.CharField(source='closed_by.full_name', read_only=True, default=None)
    handoffs = DrawerHandoffSerializer(many=True, read_only=True)
    drops = CashDropSerializer(many=True, read_only=True)
    movements = CashMovementSerializer(many=True, read_only=True)
    # Cover (2026-10-22): who is covering the register now, or null.
    cover = serializers.SerializerMethodField()
    card_sales_total = serializers.SerializerMethodField()
    card_surcharge_total = serializers.SerializerMethodField()

    class Meta:
        model = Drawer
        fields = [
            'id', 'register', 'register_name', 'register_code', 'register_is_training', 'date', 'status',
            'current_cashier', 'current_cashier_name',
            'opened_by', 'opened_by_name', 'opened_at',
            'opening_count', 'opening_total',
            'closed_by', 'closed_by_name', 'closed_at',
            'closing_count', 'closing_total',
            'cash_sales_total', 'expected_cash', 'variance', 'contents',
            'opening_expected', 'closing_expected', 'coin_counter_total', 'close_note', 'close_out',
            'card_sales_total', 'card_surcharge_total',
            'handoffs', 'drops', 'movements', 'cover',
        ]
        # Lock the till (2026-10-21): a drawer is opened, handed off, closed and dropped through its own actions,
        # which check every count. Nothing is written through the drawer record itself.
        read_only_fields = fields

    def to_representation(self, obj):
        data = super().to_representation(obj)
        # Blind while open (Dash Update #36): a cashier is not sent the running cash or what Dash expects. The training
        # register's practice money stays visible.
        request = self.context.get('request')
        if request is not None and obj.status == 'open' and not obj.register.is_training:
            from apps.pos.services.drawer_life import BLIND_DRAWER_FIELDS, BLIND_HANDOFF_FIELDS, sees_running_cash
            if not sees_running_cash(request.user):
                for f in BLIND_DRAWER_FIELDS:
                    data[f] = None
                for h in data.get('handoffs') or []:
                    for f in BLIND_HANDOFF_FIELDS:
                        h[f] = None
        return data

    def get_cover(self, obj):
        from apps.pos.services.cover import peek
        return peek(obj)

    def get_card_sales_total(self, obj):
        from apps.pos.services.card_surcharge import drawer_card_totals
        cached = getattr(obj, '_card_totals', None)
        if cached is None:
            cached = drawer_card_totals(obj)
            obj._card_totals = cached
        return str(cached['card_sales_total'])

    def get_card_surcharge_total(self, obj):
        from apps.pos.services.card_surcharge import drawer_card_totals
        cached = getattr(obj, '_card_totals', None)
        if cached is None:
            cached = drawer_card_totals(obj)
            obj._card_totals = cached
        return str(cached['card_surcharge_total'])


class SupplementalDrawerSerializer(serializers.ModelSerializer):
    location_name = serializers.CharField(source='location.name', read_only=True)
    last_counted_by_name = serializers.CharField(
        source='last_counted_by.full_name', read_only=True, default=None,
    )

    class Meta:
        model = SupplementalDrawer
        fields = [
            'id', 'location', 'location_name', 'current_balance',
            'current_total', 'last_counted_by', 'last_counted_by_name',
            'last_counted_at',
        ]
        read_only_fields = ['id']


class SupplementalTransactionSerializer(serializers.ModelSerializer):
    performed_by_name = serializers.CharField(
        source='performed_by.full_name', read_only=True, default=None,
    )

    class Meta:
        model = SupplementalTransaction
        fields = [
            'id', 'supplemental', 'transaction_type', 'amount', 'total',
            'related_drawer', 'performed_by', 'performed_by_name',
            'performed_at', 'notes',
        ]
        read_only_fields = ['id', 'performed_at']


class BankTransactionSerializer(serializers.ModelSerializer):
    performed_by_name = serializers.CharField(
        source='performed_by.full_name', read_only=True, default=None,
    )

    class Meta:
        model = BankTransaction
        fields = [
            'id', 'location', 'transaction_type', 'amount', 'total',
            'status', 'performed_by', 'performed_by_name',
            'created_at', 'completed_at', 'notes', 'source', 'bags_total', 'difference',
        ]
        read_only_fields = ['id', 'created_at', 'source', 'bags_total', 'difference']


class CartLineSerializer(serializers.ModelSerializer):
    list_total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    sale_savings = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    # The sale's name as the customer sees it ("Labor Day 10%"); blank when the line has no sale.
    sale_display = serializers.SerializerMethodField()
    # Black Friday (#220): the item's retail, struck through before the price; only a retail the tag may print, and
    # only above the price paid. None on any other line.
    retail = serializers.SerializerMethodField()

    class Meta:
        model = CartLine
        fields = [
            'id', 'cart', 'item', 'description',
            'quantity', 'unit_price', 'line_total',
            'resale_source_sku', 'resale_source_item_id',
            'line_kind', 'meta',
            'sale_label', 'sale_percent', 'sale_display', 'list_total', 'sale_savings', 'thrift_savings',
            'sale_off', 'retail', 'tax_exempt', 'created_at',
        ]
        read_only_fields = [
            'id', 'line_total', 'created_at', 'tax_exempt',
            'resale_source_sku', 'resale_source_item_id',
            'line_kind', 'meta',
            'sale_label', 'sale_percent', 'list_total', 'sale_savings', 'thrift_savings', 'sale_off',
        ]

    def get_retail(self, obj) -> str | None:
        if obj.sale_label != CartLine.SALE_LABEL_BLACK_FRIDAY or obj.item_id is None:
            return None
        from apps.inventory.services.tag_retail import tag_retail

        retail = tag_retail(obj.item)
        unit = (obj.line_total or Decimal('0')) / (obj.quantity or 1)
        return f'{retail:.2f}' if retail is not None and retail > unit else None

    def get_sale_display(self, obj) -> str:
        if not obj.sale_label:
            return ''
        from apps.pos.services.sale_mode import sale_display_label

        return sale_display_label(obj)


class ReceiptSerializer(serializers.ModelSerializer):
    class Meta:
        model = Receipt
        fields = ['id', 'cart', 'receipt_number', 'printed', 'emailed', 'created_at']
        read_only_fields = ['id', 'receipt_number', 'created_at']


class CartSerializer(serializers.ModelSerializer):
    cashier_name = serializers.CharField(source='cashier.full_name', read_only=True, default=None)
    payroll_employee_name = serializers.CharField(source='payroll_employee.full_name', read_only=True, default=None)
    voided_by_name = serializers.CharField(source='voided_by.full_name', read_only=True, default=None)
    tax_exempt_by_name = serializers.CharField(source='tax_exempt_by.full_name', read_only=True, default=None)
    # Cover (2026-10-22): sold while covering this cashier's drawer.
    covering_for_name = serializers.CharField(source='cover.cashier.full_name', read_only=True, default=None)
    tax_exempt_photo_url = serializers.SerializerMethodField()
    card_type_fixed_by_name = serializers.SerializerMethodField()
    card_type_fix_deadline = serializers.SerializerMethodField()
    lines = CartLineSerializer(many=True, read_only=True)
    receipt = ReceiptSerializer(read_only=True)
    savings = serializers.SerializerMethodField()
    thrift_plus = serializers.SerializerMethodField()
    thrift_row = serializers.SerializerMethodField()
    # 18+ (#327): the sale's 18+ lines, whether payment waits for the ID check, and who checked.
    id_check = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = [
            'id', 'drawer', 'cashier', 'cashier_name', 'customer',
            'status', 'subtotal', 'tax_rate', 'tax_amount', 'total',
            'payment_method', 'cash_tendered', 'change_given', 'card_amount',
            'cash_received', 'change_breakdown', 'cash_received_typed',
            'card_type', 'card_surcharge_rate', 'card_surcharge_amount',
            'card_charged_total',
            'card_type_fixed_at', 'card_type_fixed_by', 'card_type_fixed_by_name',
            'card_type_fix_deadline', 'payroll_employee', 'payroll_employee_name',
            'completed_at', 'suspended_at', 'created_at',
            'voided_at', 'voided_by', 'voided_by_name', 'void_reason',
            'tax_exempt_org', 'tax_exempt_number', 'tax_exempt_photo_url', 'tax_exempt_by', 'tax_exempt_by_name',
            'tax_exempt_at', 'cover', 'covering_for_name',
            'lines', 'receipt', 'savings', 'thrift_credit', 'thrift_plus', 'thrift_row', 'id_check',
        ]
        # Lock the till (2026-10-21): status and money change only through the register's actions (complete, void,
        # suspend), never by writing the sale record. The only field a create or edit takes is the drawer.
        read_only_fields = [
            'id', 'cashier', 'subtotal', 'tax_amount', 'total', 'tax_rate', 'created_at', 'suspended_at',
            'voided_at', 'voided_by', 'void_reason',
            'tax_exempt_org', 'tax_exempt_number', 'tax_exempt_by', 'tax_exempt_at',
            'status', 'payment_method', 'cash_tendered', 'change_given', 'card_amount', 'completed_at',
            'cash_received', 'change_breakdown', 'cash_received_typed',
            'card_type', 'card_surcharge_rate', 'card_surcharge_amount',
            'card_charged_total',
            'card_type_fixed_at', 'card_type_fixed_by', 'card_type_fixed_by_name',
            'card_type_fix_deadline', 'payroll_employee', 'payroll_employee_name',
            'savings', 'thrift_credit', 'thrift_plus', 'cover',
            'customer',  # retired (T62): the customer on a sale is the Thrift+ member (CartMember)
        ]

    def get_tax_exempt_photo_url(self, obj):
        photo = getattr(obj, 'tax_exempt_photo', None)
        try:
            return photo.url if photo else None
        except ValueError:  # pragma: no cover - a name with no storage
            return None

    def validate_drawer(self, value):
        if self.instance is not None and value != self.instance.drawer:
            raise serializers.ValidationError('A sale stays on the drawer it was rung on.')
        return value

    def get_thrift_plus(self, obj):
        """The Thrift+ member, rebates and totals (None while Thrift+ is dark at this register).
        Left out of list pages, which would otherwise pay for it once per sale."""
        view = self.context.get('view')
        if view is not None and getattr(view, 'action', None) == 'list':
            return None
        from apps.thriftplus.services.register import cart_block
        return cart_block(obj)

    def get_id_check(self, obj):
        """Open sales only in a list (the register finds its sale again that way); a finished sale in a list has none."""
        view = self.context.get('view')
        if view is not None and getattr(view, 'action', None) == 'list' and obj.status != 'open':
            return None
        from apps.pos.services.id_check import block
        return block(obj)

    def get_thrift_row(self, obj):
        """The Thrift+ columns on the Transactions list: who, ThriftBucks kept, used, and taken off instantly.
        None for a guest sale. Cheap: the list annotates ``tp_earned`` and prefetches the lines."""
        from django.core.exceptions import ObjectDoesNotExist
        try:
            member = obj.thrift_member
        except ObjectDoesNotExist:
            return None
        earned = getattr(obj, 'tp_earned', None)
        if earned is None:
            earned = obj.__class__.objects.filter(pk=obj.pk).annotate(tp_earned=thrift_earned_on()).values_list(
                'tp_earned', flat=True).first()
        person = member.person
        return {
            'member': f'{person.first_name} {person.last_name}'.strip(),
            'person_id': person.pk,  # the name opens the member's window (Bill 11-09)
            'earned': str(earned or Decimal('0.00')),
            'used': str(member.bank_used or Decimal('0.00')),
            'credit_used': str(obj.thrift_credit or Decimal('0.00')),
            'instant': str(sum((l.thrift_savings or Decimal('0') for l in obj.lines.all()), Decimal('0.00'))),
        }

    def get_savings(self, obj):
        from apps.pos.services.sale_mode import cart_savings
        return cart_savings(obj)

    def get_card_type_fixed_by_name(self, obj):
        user = getattr(obj, 'card_type_fixed_by', None)
        return user.full_name if user else None

    def get_card_type_fix_deadline(self, obj):
        from apps.pos.services.card_surcharge import card_type_fix_deadline
        deadline = card_type_fix_deadline(obj)
        return deadline.isoformat() if deadline else None


class RevenueGoalSerializer(serializers.ModelSerializer):
    class Meta:
        model = RevenueGoal
        fields = '__all__'
        read_only_fields = ['id']


class DashboardSalesGoalSerializer(serializers.ModelSerializer):
    class Meta:
        model = DashboardSalesGoal
        fields = [
            'id',
            'amount',
            'description',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class DashboardDepartmentGoalSerializer(serializers.ModelSerializer):
    def validate_value(self, value):
        return (value or '').strip()

    def validate_schedule(self, value):
        if value in (None, ''):
            return {}
        if not isinstance(value, dict):
            raise serializers.ValidationError('Schedule must be an object.')

        raw_days = value.get('weekdays', [])
        if not isinstance(raw_days, list):
            raise serializers.ValidationError('weekdays must be a list.')
        weekdays = []
        for raw_day in raw_days:
            if isinstance(raw_day, bool):
                raise serializers.ValidationError('Weekdays must be numbers from 0 (Monday) to 6 (Sunday).')
            try:
                day = int(raw_day)
            except (TypeError, ValueError):
                raise serializers.ValidationError('Weekdays must be numbers from 0 (Monday) to 6 (Sunday).')
            if day < 0 or day > 6:
                raise serializers.ValidationError('Weekdays must be numbers from 0 (Monday) to 6 (Sunday).')
            if day not in weekdays:
                weekdays.append(day)

        return {'weekdays': sorted(weekdays)}

    def validate(self, attrs):
        department = attrs.get('department') or getattr(self.instance, 'department', None)
        if department == DashboardDepartmentGoal.RETAIL:
            from apps.pos.services.dashboard_metrics import RETAIL_GOAL_LETTERS, normalize_letter

            letter = normalize_letter(attrs.get('value'))
            if letter not in RETAIL_GOAL_LETTERS:
                raise serializers.ValidationError({
                    'value': 'Retail goal must be A+, A, A-, B+, B, or B-.',
                })
            attrs['value'] = letter
        return attrs

    class Meta:
        model = DashboardDepartmentGoal
        fields = [
            'id',
            'department',
            'value',
            'description',
            'schedule',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class DeliveryAvailabilitySerializer(serializers.ModelSerializer):
    delivery_count = serializers.IntegerField(read_only=True, default=0)
    items_booked = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = DeliveryDay
        fields = [
            'id', 'date', 'time_start', 'time_end', 'crew_size', 'assigned_to',
            'notes', 'is_active', 'delivery_count', 'items_booked',
            'planning_disposition', 'location', 'primary_driver',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'delivery_count', 'items_booked', 'created_at', 'updated_at']

    def validate(self, attrs):
        time_start = attrs.get('time_start', getattr(self.instance, 'time_start', None))
        time_end = attrs.get('time_end', getattr(self.instance, 'time_end', None))
        if time_start and time_end and time_end <= time_start:
            raise serializers.ValidationError({'time_end': 'End time must be after start time.'})
        return attrs


class DeliveryJobItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliveryJobItem
        fields = [
            'id', 'job', 'sku', 'description', 'quantity', 'position',
            'is_scannable', 'is_active', 'source_cart_line',
            'removed_at', 'remove_reason', 'created_at', 'updated_at',
        ]
        read_only_fields = fields


class DeliveryJobSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(
        source='created_by.full_name', read_only=True, default=None,
    )
    availability_time_start = serializers.TimeField(
        source='availability.time_start', read_only=True, allow_null=True, default=None,
    )
    availability_time_end = serializers.TimeField(
        source='availability.time_end', read_only=True, allow_null=True, default=None,
    )
    availability_assigned_to = serializers.CharField(
        source='availability.assigned_to', read_only=True, allow_null=True, default=None,
    )
    availability_crew_size = serializers.IntegerField(
        source='availability.crew_size', read_only=True, allow_null=True, default=None,
    )
    day = serializers.IntegerField(source='availability_id', read_only=True, allow_null=True)
    needs_scheduling = serializers.SerializerMethodField()
    receipt_number = serializers.SerializerMethodField()
    original_address = serializers.SerializerMethodField()
    delivery_address = serializers.SerializerMethodField()
    address_corrected = serializers.SerializerMethodField()
    item_count = serializers.SerializerMethodField()
    items = serializers.SerializerMethodField()
    is_test = serializers.SerializerMethodField()
    is_archived = serializers.SerializerMethodField()

    class Meta:
        model = DeliveryJob
        fields = [
            'id', 'availability', 'day', 'scheduled_date', 'cart', 'cart_line',
            'receipt_number',
            'customer_name', 'phone', 'address', 'is_apt', 'unit',
            'original_address', 'delivery_address', 'address_corrected',
            'items_delivered', 'item_count', 'items', 'tier', 'fee',
            'distance_miles', 'distance_mode', 'status', 'notes',
            'needs_scheduling', 'is_test', 'is_archived',
            'created_by', 'created_by_name',
            'availability_time_start', 'availability_time_end',
            'availability_assigned_to', 'availability_crew_size',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'day', 'scheduled_date', 'cart', 'cart_line', 'receipt_number',
            'original_address', 'delivery_address', 'address_corrected',
            'customer_name', 'phone',
            'address', 'is_apt', 'unit', 'items_delivered', 'item_count', 'items', 'tier',
            'fee', 'distance_miles', 'distance_mode', 'needs_scheduling',
            'is_test', 'is_archived',
            'created_by', 'created_by_name',
            'availability_time_start', 'availability_time_end',
            'availability_assigned_to', 'availability_crew_size',
            'created_at', 'updated_at',
        ]

    def get_needs_scheduling(self, obj):
        return obj.status == DeliveryJob.STATUS_NEEDS_SCHEDULING or obj.scheduled_date is None

    def get_receipt_number(self, obj):
        cart = getattr(obj, 'cart', None)
        if cart is None:
            return None
        receipt = getattr(cart, 'receipt', None)
        if receipt is None:
            return None
        return receipt.receipt_number or None

    def _format_job_sale_address(self, obj):
        base = (obj.address or '').strip()
        if obj.is_apt and obj.unit:
            return f'{base}, Unit {obj.unit}'
        return base

    def get_original_address(self, obj):
        return self._format_job_sale_address(obj)

    def get_delivery_address(self, obj):
        from apps.pos.services.delivery_run import format_stop_address
        return format_stop_address(obj)

    def get_address_corrected(self, obj):
        revs = getattr(obj, '_prefetched_objects_cache', {}).get('address_revisions')
        if revs is not None:
            return any(r.is_active for r in revs)
        return obj.address_revisions.filter(is_active=True).exists()

    def get_item_count(self, obj):
        from apps.pos.services.delivery_run import resolved_delivery_item_count
        return resolved_delivery_item_count(obj)

    def get_items(self, obj):
        cached = getattr(obj, '_prefetched_objects_cache', {}).get('items')
        if cached is not None:
            rows = [it for it in cached if it.is_active]
        else:
            rows = list(obj.items.filter(is_active=True).order_by('position', 'id'))
        return DeliveryJobItemSerializer(rows, many=True).data

    def get_is_test(self, obj):
        return obj.test_dataset_id is not None

    def get_is_archived(self, obj):
        return obj.archived_at is not None


class DeliveryDayWriteSerializer(serializers.Serializer):
    date = serializers.DateField()
    time_start = serializers.TimeField()
    time_end = serializers.TimeField()
    crew_size = serializers.IntegerField(required=False, default=2)
    assigned_to = serializers.CharField(required=False, allow_blank=True, default='')
    notes = serializers.CharField(required=False, allow_blank=True, default='')
    primary_driver = serializers.IntegerField(required=False, allow_null=True)
    location = serializers.IntegerField(required=False, allow_null=True)
    is_active = serializers.BooleanField(required=False)
    planning_disposition = serializers.ChoiceField(
        choices=['planned', 'cancelled', 'not_run'],
        required=False,
    )
    reason = serializers.CharField(required=False, allow_blank=True, default='')
