"""Buying test guards: no real B-Stock traffic from a test that stores a login."""

from unittest.mock import patch

import pytest


@pytest.fixture(autouse=True)
def _no_signed_in_search():
    """
    Costco is a signed-in-only seller (``Marketplace.requires_login``): with a stored login, a
    pull's first run would search it on B-Stock for real. Tests see no login for that search
    unless they patch ``scraper.login_for_signed_in_sellers`` themselves.
    """
    with patch('apps.buying.services.scraper.login_for_signed_in_sellers', return_value=''):
        yield


@pytest.fixture(autouse=True)
def _no_proxy_probe(settings):
    """A developer's .env can ask for a look at the proxy's own address beside each call: a real request, past every mock."""
    settings.BUYING_SOCKS5_DEV_AUDIT = False


@pytest.fixture(autouse=True)
def _no_real_ai():
    """A developer's .env holds AI keys, so a test that forgets to stub a call would pay for a real one: it fails instead."""
    stop = AssertionError('This test reached a real AI call. Stub it.')
    modules = ('ai_manifest_template', 'ai_key_mapping', 'ai_title_category_estimate', 'category_ai')
    patches = [patch(f'apps.buying.services.{m}.llm_complete', side_effect=stop) for m in modules]
    for p in patches:
        p.start()
    yield
    for p in patches:
        p.stop()


@pytest.fixture(autouse=True)
def _no_call_gap():
    """No random 4-12 s gap between B-Stock calls in tests (``bstock_calls.slot``)."""
    with patch("apps.buying.services.bstock_calls.GAP_SECONDS", (0.0, 0.0)):
        yield
