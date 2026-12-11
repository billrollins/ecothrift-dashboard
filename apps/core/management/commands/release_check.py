"""Can this release serve? Run first in the Procfile release phase, before migrate (Dash row #283, 2026-12-11).

The slug's build-only folders are deleted at the end of the build (bin/post_compile). If that, or anything else, ever
leaves a slug that cannot serve pages, this fails the release phase: Heroku then keeps the old release serving and
never runs migrate on the new one.

In this process, through Django's test client (no network, nothing listening):
- the app loads (``manage.py`` set it up);
- the built front ends are there: frontend/dist/index.html, the public site's index (and its phone and desktop
  pages when the build has them), collectstatic's manifest;
- the Dash page (STAFF_DASHBOARD_HOST ``/``) and the public home page (PUBLIC_SITE_CANONICAL_HOST ``/``, a computer
  and a phone) answer 200 with HTML;
- every script, style sheet, icon and manifest those pages point to answers 200 (WhiteNoise, as on the dyno).
Nothing is written: SQL that would write raises (``refuse_writes``). Reads are let through (the public pages read
AppSetting switches). One line per check, then ``release_check OK``; any failure exits non-zero with what is missing.
"""
from __future__ import annotations

import re
import time
from html.parser import HTMLParser
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connections

PHONE_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1'
DESKTOP_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'
_ASSET_RELS = {'stylesheet', 'modulepreload', 'preload', 'icon', 'shortcut', 'apple-touch-icon', 'manifest', 'mask-icon'}
_WRITE = re.compile(r'^\s*(insert|update|delete|merge|upsert|create|alter|drop|truncate|grant|revoke|comment|copy|'
                    r'lock|vacuum|reindex|cluster|refresh|nextval)\b', re.I)


class ReleaseCheckFailed(Exception):
    pass


def refuse_writes(execute, sql, params, many, context):
    """A connection.execute_wrapper: any statement that would write raises; reads go through."""
    if _WRITE.match(sql or ''):
        raise ReleaseCheckFailed(f'tried to write to the database: {(sql or "")[:80]}')
    return execute(sql, params, many, context)


class _Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'script' and a.get('src'):
            self._add(a['src'])
        elif tag == 'link' and a.get('href'):
            rels = set((a.get('rel') or '').lower().split())
            if rels & _ASSET_RELS:
                self._add(a['href'])

    def _add(self, url: str):
        url = url.split('#', 1)[0].split('?', 1)[0]
        if url.startswith('/') and not url.startswith('//') and url not in self.paths:
            self.paths.append(url)


def asset_paths(html: str) -> list[str]:
    """The same-site files a page loads (script src; link href with an asset rel)."""
    parser = _Assets()
    parser.feed(html)
    return parser.paths


class Command(BaseCommand):
    help = 'Release phase: fail unless the built front ends are there and the Dash and public pages answer.'

    def handle(self, *args, **options):
        started = time.monotonic()
        problems: list[str] = []
        with _no_writes():
            for line, problem in self._checks():
                if problem:
                    problems.append(problem)
                    self.stderr.write(f'release_check: FAIL {problem}')
                else:
                    self.stdout.write(f'release_check: {line}')
        if problems:
            raise CommandError(f'release_check failed ({len(problems)}): ' + '; '.join(problems))
        self.stdout.write(f'release_check OK ({time.monotonic() - started:.1f} s)')

    def _checks(self):
        from django.test import Client

        files = [Path(settings.BASE_DIR) / 'frontend' / 'dist' / 'index.html', Path(settings.STATIC_ROOT) / 'staticfiles.json']
        for path in files:
            yield (f'{_rel(path)} there', None) if path.is_file() else ('', f'{_rel(path)} is missing')

        public_host = self._public_host()
        pages = [('Dash', settings.STAFF_DASHBOARD_HOST.split(':')[0], '/', DESKTOP_UA)]
        if public_host:
            if not settings.PUBLIC_SITE_INDEX or not Path(settings.PUBLIC_SITE_INDEX).is_file():
                yield '', 'the public site build (frontend-public/dist/index.html) is missing'
            pages += [('Public site (computer)', public_host, '/', DESKTOP_UA),
                      ('Public site (phone)', public_host, '/', PHONE_UA)]
        else:
            yield 'no public host set (PUBLIC_SITE_HOSTS): public site not checked', None

        client = Client(raise_request_exception=False)
        for name, host, path, ua in pages:
            yield from self._page(client, name, host, path, ua)

        # The phone and desktop pages are served only when their switches are on: check their files whatever today's
        # switches say, so turning one on never meets a missing file.
        if public_host:
            for setting in ('PUBLIC_SITE_PHONE_INDEX', 'PUBLIC_SITE_DESKTOP_INDEX'):
                index = getattr(settings, setting, None)
                if index and Path(index).is_file():
                    html = Path(index).read_text(encoding='utf-8', errors='replace')
                    yield from self._assets(client, f'{Path(index).name}', public_host, html)

    def _public_host(self) -> str:
        hosts = [h.strip().lower().split(':')[0] for h in getattr(settings, 'PUBLIC_SITE_HOSTS', []) or [] if h.strip()]
        canonical = (getattr(settings, 'PUBLIC_SITE_CANONICAL_HOST', '') or '').strip().lower()
        if not hosts:
            return ''
        return canonical if canonical in hosts else hosts[0]

    def _page(self, client, name, host, path, ua):
        response = client.get(path, secure=True, HTTP_HOST=host, HTTP_USER_AGENT=ua)
        kind = response.get('Content-Type', '')
        if response.status_code != 200 or 'text/html' not in kind:
            yield '', f'{name} https://{host}{path} answered {response.status_code} {kind}'.strip()
            return
        html = b''.join(response).decode(response.charset or 'utf-8', errors='replace') \
            if getattr(response, 'streaming', False) else response.content.decode(response.charset or 'utf-8', 'replace')
        found = asset_paths(html)
        if not any(p.endswith('.js') for p in found):
            yield '', f'{name} https://{host}{path} names no script: not the built page'
            return
        yield f'{name} https://{host}{path} 200', None
        yield from self._assets(client, name, host, html)

    def _assets(self, client, name, host, html):
        paths = asset_paths(html)
        missing = []
        for path in paths:
            response = client.get(path, secure=True, HTTP_HOST=host)
            if response.status_code != 200:
                missing.append(f'{path} ({response.status_code})')
            response.close()
        if missing:
            yield '', f'{name}: {len(missing)} of {len(paths)} files missing: ' + ', '.join(missing[:5])
        else:
            yield f'{name}: {len(paths)} files 200', None


class _no_writes:
    def __enter__(self):
        self._wrappers = []
        for conn in connections.all():
            w = conn.execute_wrapper(refuse_writes)
            w.__enter__()
            self._wrappers.append(w)

    def __exit__(self, *exc):
        for w in reversed(self._wrappers):
            w.__exit__(*exc)
        return False


def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(settings.BASE_DIR)).replace('\\', '/')
    except ValueError:
        return str(path)
