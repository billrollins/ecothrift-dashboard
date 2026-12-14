"""
Grok intake (Dash #321): the API Grok Bot sends its B-Stock files to, and the page's reads.

Grok's calls carry ``X-Grok-Token`` (= settings.GROK_INTAKE_TOKEN, checked like the coder
token) and then run as Grok's own staff login, never the owner's. The token opens only the
three Grok endpoints here: what Dash holds, send orders, send one order's manifest. The clicks
that make or change a PO take a sign-in and the same gate as Load B-Stock orders (#269).
"""
from __future__ import annotations

import hmac

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import RequestDataTooBig
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import NotAuthenticated, Throttled
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from apps.accounts.authentication import IdleStampJWTAuthentication
from apps.accounts.models import User
from apps.accounts.permissions import IsStaff, IsSuperAdmin
from apps.accounts.services.access import is_staff_login
from apps.buying.models import IntakeUpload
from apps.buying.services import intake, intake_feeds

TOKEN_AUTH = 'grok-token'
BAD_TOKEN_LIMIT = 20  # wrong tokens from one address in an hour, then a pause


def grok_user() -> User | None:
    """Grok Bot's own staff login (settings.GROK_INTAKE_USER). Never the owner."""
    name = (getattr(settings, 'GROK_INTAKE_USER', '') or '').strip().lower()
    if not name:
        return None
    user = User.objects.filter(username=name, is_active=True).first()
    if user is None or user.is_superuser or not is_staff_login(user):
        return None
    return user


def _address(request) -> str:
    forwarded = (request.META.get('HTTP_X_FORWARDED_FOR') or '').split(',')[-1].strip()
    return forwarded or request.META.get('REMOTE_ADDR') or 'unknown'


class GrokTokenAuthentication(BaseAuthentication):
    """``X-Grok-Token`` matching the server's token runs the request as Grok's staff login."""

    def authenticate_header(self, request):
        return 'X-Grok-Token'

    def authenticate(self, request):
        given = request.META.get('HTTP_X_GROK_TOKEN') or ''
        if not given:
            return None
        key = f'grok_intake_bad:{_address(request)}'
        if (cache.get(key) or 0) >= BAD_TOKEN_LIMIT:
            raise Throttled(detail='Too many tries. Try again in an hour.')
        expected = getattr(settings, 'GROK_INTAKE_TOKEN', '') or ''
        if not expected or not hmac.compare_digest(given.encode(), expected.encode()):
            cache.set(key, (cache.get(key) or 0) + 1, 3600)
            # The same plain 401 as no token at all: the answer says nothing about the token.
            raise NotAuthenticated()
        user = grok_user()
        if user is None:
            raise NotAuthenticated()
        return user, TOKEN_AUTH


class IsGrokOrOwner(BasePermission):
    """Grok's token, or the owner's sign-in (to send a file again by hand). Grok has no screen sign-in."""

    def has_permission(self, request, view):
        if request.auth == TOKEN_AUTH:
            return True
        user = request.user
        return bool(user and user.is_authenticated and user.is_superuser)


class NotByToken(BasePermission):
    """The page's reads are for people signed in: Grok's token is refused, though it runs as a staff login."""

    def has_permission(self, request, view):
        return request.auth != TOKEN_AUTH


class _IntakeThrottle(SimpleRateThrottle):
    def get_cache_key(self, request, view):
        if request.user and request.user.is_authenticated:
            ident = request.user.pk
        else:
            ident = self.get_ident(request)
        return self.cache_format % {'scope': self.scope, 'ident': ident}


class IntakeWriteThrottle(_IntakeThrottle):
    scope = 'grok_intake_write'


class IntakeReadThrottle(_IntakeThrottle):
    scope = 'grok_intake_read'


GROK_AUTH = [GrokTokenAuthentication, IdleStampJWTAuthentication]


def _via(request) -> str:
    return IntakeUpload.VIA_TOKEN if request.auth == TOKEN_AUTH else IntakeUpload.VIA_SIGN_IN


def _sent_file(request, limit: int) -> tuple[bytes, str]:
    """
    The file of this request: a multipart ``file``, else the request body as sent. At most one
    byte past the limit is read, so an oversized file is logged and refused without being held.
    """
    content_type = (request.META.get('CONTENT_TYPE') or '').lower()
    if content_type.startswith('multipart/'):
        f = request.FILES.get('file')
        if f is None:
            return b'', ''
        return f.read(limit + 1), f.name or ''
    try:
        declared = int(request.META.get('CONTENT_LENGTH') or 0)
    except ValueError:
        declared = 0
    if declared > limit:
        return b'\0' * (limit + 1), ''
    try:
        return request.body[: limit + 1], ''
    except RequestDataTooBig:
        return b'\0' * (limit + 1), ''


def _refused(exc: intake.IntakeError) -> Response:
    return Response({'detail': str(exc), 'code': exc.code}, status=exc.status)


class IntakeHaveView(APIView):
    """GET (Grok): what Dash holds, so Grok sends only what is missing or stale."""

    authentication_classes = GROK_AUTH
    permission_classes = [IsGrokOrOwner]
    throttle_classes = [IntakeReadThrottle]

    def get(self, request):
        return Response(intake.have())


class IntakeOrdersView(APIView):
    """
    POST (Grok): an orders file, JSON ``{"orders": [...]}``. Stored and logged, then B-Stock's
    side of each order is kept; no PO is made or changed.
    GET (any staff signed in; never the token): the page's orders: new, older, changes for existing POs.
    """

    authentication_classes = GROK_AUTH

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsGrokOrOwner()]
        # GROK_AUTH is needed for the POST, so the token authenticates here too: refuse it by name.
        return [IsAuthenticated(), IsStaff(), NotByToken()]

    def get_throttles(self):
        return [IntakeWriteThrottle()] if self.request.method == 'POST' else []

    def get(self, request):
        payload = intake.orders_payload()
        payload['can_write'] = IsSuperAdmin().has_permission(request, self)
        return Response(payload)

    def post(self, request):
        raw, name = _sent_file(request, intake.MAX_JSON_BYTES)
        try:
            return Response(intake.load_orders(raw=raw, user=request.user, via=_via(request), filename=name))
        except intake.IntakeError as exc:
            return _refused(exc)


class IntakeOrderManifestView(APIView):
    """POST (Grok): one order's manifest, B-Stock's Download CSV unchanged. Held for the order."""

    authentication_classes = GROK_AUTH
    permission_classes = [IsGrokOrOwner]
    throttle_classes = [IntakeWriteThrottle]

    def post(self, request, order_number: str):
        raw, name = _sent_file(request, intake.MAX_MANIFEST_BYTES)
        try:
            return Response(intake.load_order_manifest(
                order_number=order_number, raw=raw, user=request.user, via=_via(request), filename=name,
            ))
        except intake.IntakeError as exc:
            return _refused(exc)


class _FeedView(APIView):
    """POST (Grok): one JSON file of a feed. GET (any staff signed in; never the token): its page view."""

    authentication_classes = GROK_AUTH
    load = None
    payload = None

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsGrokOrOwner()]
        return [IsAuthenticated(), IsStaff(), NotByToken()]

    def get_throttles(self):
        return [IntakeWriteThrottle()] if self.request.method == 'POST' else []

    def get(self, request):
        return Response(type(self).payload())

    def post(self, request):
        raw, name = _sent_file(request, intake.MAX_JSON_BYTES)
        try:
            return Response(type(self).load(raw=raw, user=request.user, via=_via(request), filename=name))
        except intake.IntakeError as exc:
            return _refused(exc)


class IntakeLotsView(_FeedView):
    """Live lots of the sellers only a signed-in buyer sees (Costco): market facts onto Dash's lots."""

    load = staticmethod(intake_feeds.load_lots)
    payload = staticmethod(intake_feeds.lots_payload)


class IntakeBidsView(_FeedView):
    """B-Stock's side of each bid: stored and shown, nothing in Dash's own results changes."""

    load = staticmethod(intake_feeds.load_bids)
    payload = staticmethod(intake_feeds.bids_payload)


class IntakeLotManifestView(APIView):
    """POST (Grok): one lot's manifest, B-Stock's Download CSV unchanged. Never replaces one a lot has."""

    authentication_classes = GROK_AUTH
    permission_classes = [IsGrokOrOwner]
    throttle_classes = [IntakeWriteThrottle]

    def post(self, request, listing_id: str):
        raw, name = _sent_file(request, intake.MAX_MANIFEST_BYTES)
        try:
            return Response(intake_feeds.load_lot_manifest(
                listing_id=listing_id, raw=raw, user=request.user, via=_via(request), filename=name,
            ))
        except intake.IntakeError as exc:
            return _refused(exc)


class IntakeUploadsView(APIView):
    """GET (any staff): every file Grok sent: when, who, kind, what loaded, what failed and why."""

    permission_classes = [IsAuthenticated, IsStaff]

    def get(self, request):
        return Response({'uploads': intake.uploads_payload()})


class IntakeUploadLearnLayoutView(APIView):
    """
    POST (the owner's click on a held manifest): the existing loader runs on the kept file and
    works out its layout, as a staff upload on the lot's page does. Sign-in only: the token is
    not read here, so a file can never start that step.
    """

    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def post(self, request, upload_id: int):
        try:
            return Response(intake_feeds.learn_layout(upload_id))
        except intake.IntakeError as exc:
            return _refused(exc)


class IntakeOrderCreatePoView(APIView):
    """POST (the owner's click, same gate as Load B-Stock orders): the order becomes a PO."""

    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def post(self, request, order_number: str):
        try:
            return Response(intake.create_po(order_number, user=request.user))
        except intake.IntakeError as exc:
            return _refused(exc)


class IntakeOrderApplyView(APIView):
    """POST (the owner's click): the listed date, status and manifest changes go onto the PO."""

    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def post(self, request, order_number: str):
        try:
            return Response(intake.apply_to_po(order_number, user=request.user))
        except intake.IntakeError as exc:
            return _refused(exc)
