"""URL conf for test_release_check: production's, with the SPA fallback that ecothrift/urls.py adds only when DEBUG is
off at import (local .env may turn it on)."""
from django.urls import re_path
from django.views.generic import TemplateView

from ecothrift.urls import urlpatterns as _production

urlpatterns = list(_production)
if not any(getattr(p, 'name', None) == 'spa-fallback' for p in urlpatterns):
    urlpatterns.append(re_path(r'^(?!api/|db-admin/|static/|assets/).*$', TemplateView.as_view(template_name='index.html'),
                               name='spa-fallback'))
