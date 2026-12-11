"""release_check (the release phase's guard) and bin/post_compile (the slim build). Dash row #283, 2026-12-11.

A made-up build in a temp folder: two front ends' dist, a collected static folder. No network, no S3.
"""
from __future__ import annotations

import io
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection, transaction
from django.test import TestCase, SimpleTestCase, override_settings

from apps.core.management.commands.release_check import ReleaseCheckFailed, asset_paths, refuse_writes

ROOT = Path(settings.BASE_DIR)
DASH_HTML = ('<!doctype html><html><head><link rel="icon" href="/favicon.svg">'
             '<script type="module" crossorigin src="/assets/index-AbC12345.js"></script>'
             '<link rel="modulepreload" href="/assets/vendor-XyZ98765.js">'
             '<link rel="stylesheet" href="/assets/index-AbC12345.css"></head><body><div id="root"></div></body></html>')
PUBLIC_HTML = ('<!doctype html><html><head><link rel="canonical" href="https://ecothrift.us/">'
               '<script type="module" src="/static/site/assets/{name}-Qq11Ww22.js"></script>'
               '<link rel="stylesheet" href="/static/site/assets/{name}-Qq11Ww22.css"></head><body></body></html>')


def build(root: Path) -> dict:
    dash = root / 'frontend' / 'dist'
    (dash / 'assets').mkdir(parents=True)
    (dash / 'index.html').write_text(DASH_HTML, encoding='utf-8')
    for name in ('assets/index-AbC12345.js', 'assets/vendor-XyZ98765.js', 'assets/index-AbC12345.css', 'favicon.svg'):
        (dash / name).write_text('x', encoding='utf-8')
    public = root / 'frontend-public' / 'dist'
    public.mkdir(parents=True)
    static = root / 'staticfiles'
    (static / 'site' / 'assets').mkdir(parents=True)
    (static / 'staticfiles.json').write_text('{"paths": {}, "version": "1.1"}', encoding='utf-8')
    for page in ('index', 'phone', 'desktop'):
        (public / f'{page}.html').write_text(PUBLIC_HTML.format(name=page), encoding='utf-8')
        for ext in ('js', 'css'):
            (static / 'site' / 'assets' / f'{page}-Qq11Ww22.{ext}').write_text('x', encoding='utf-8')
    return dict(
        BASE_DIR=root, STATIC_ROOT=root / 'staticfiles', WHITENOISE_ROOT=dash, WHITENOISE_AUTOREFRESH=False,
        WHITENOISE_USE_FINDERS=False, STATICFILES_DIRS=[],
        STORAGES={**settings.STORAGES, 'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}},
        TEMPLATES=[{**settings.TEMPLATES[0], 'DIRS': [dash]}],
        PUBLIC_SITE_INDEX=str(public / 'index.html'), PUBLIC_SITE_PHONE_INDEX=str(public / 'phone.html'),
        PUBLIC_SITE_DESKTOP_INDEX=str(public / 'desktop.html'),
        PUBLIC_SITE_HOSTS=['ecothrift.us', 'www.ecothrift.us'], PUBLIC_SITE_CANONICAL_HOST='ecothrift.us',
        STAFF_DASHBOARD_HOST='dash.ecothrift.us', ALLOWED_HOSTS=['dash.ecothrift.us', 'ecothrift.us', 'www.ecothrift.us'],
        DEBUG=False, ROOT_URLCONF='apps.core.tests.release_check_urls',
    )


class ReleaseCheckTests(TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='release-check-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.values = build(self.root)

    def run_check(self, **extra):
        out, err = io.StringIO(), io.StringIO()
        with override_settings(**{**self.values, **extra}):
            try:
                call_command('release_check', stdout=out, stderr=err)
                return True, out.getvalue() + err.getvalue()
            except CommandError as e:
                return False, out.getvalue() + err.getvalue() + str(e)

    def test_a_good_build_passes_and_checks_every_page_and_file(self):
        ok, text = self.run_check()
        self.assertTrue(ok, text)
        self.assertIn('Dash https://dash.ecothrift.us/ 200', text)
        self.assertIn('Dash: 4 files 200', text)  # script, modulepreload, stylesheet, icon
        self.assertIn('Public site (computer) https://ecothrift.us/ 200', text)
        self.assertIn('Public site (phone) https://ecothrift.us/ 200', text)
        self.assertIn('phone.html: 2 files 200', text)
        self.assertIn('desktop.html: 2 files 200', text)
        self.assertIn('release_check OK', text)

    def test_a_missing_dash_file_fails(self):
        (self.root / 'frontend' / 'dist' / 'assets' / 'index-AbC12345.js').unlink()
        ok, text = self.run_check()
        self.assertFalse(ok)
        self.assertIn('/assets/index-AbC12345.js (404)', text)

    def test_a_missing_dash_index_fails(self):
        (self.root / 'frontend' / 'dist' / 'index.html').unlink()
        ok, text = self.run_check()
        self.assertFalse(ok)
        self.assertIn('frontend/dist/index.html is missing', text)

    def test_a_missing_public_build_fails(self):
        ok, text = self.run_check(PUBLIC_SITE_INDEX=None)
        self.assertFalse(ok)
        self.assertIn('the public site build (frontend-public/dist/index.html) is missing', text)

    def test_a_missing_collected_file_fails(self):
        (self.root / 'staticfiles' / 'site' / 'assets' / 'index-Qq11Ww22.css').unlink()
        ok, text = self.run_check()
        self.assertFalse(ok)
        self.assertIn('/static/site/assets/index-Qq11Ww22.css (404)', text)

    def test_a_missing_phone_page_file_fails_even_with_the_phone_site_off(self):
        (self.root / 'staticfiles' / 'site' / 'assets' / 'phone-Qq11Ww22.js').unlink()
        ok, text = self.run_check()
        self.assertFalse(ok)
        self.assertIn('phone.html: 1 of 2 files missing', text)

    def test_no_collectstatic_manifest_fails(self):
        (self.root / 'staticfiles' / 'staticfiles.json').unlink()
        ok, text = self.run_check()
        self.assertFalse(ok)
        self.assertIn('staticfiles/staticfiles.json is missing', text)

    def test_a_page_that_is_not_the_built_page_fails(self):
        (self.root / 'frontend' / 'dist' / 'index.html').write_text('<html><body>holding</body></html>', encoding='utf-8')
        ok, text = self.run_check()
        self.assertFalse(ok)
        self.assertIn('names no script', text)

    def test_without_public_hosts_only_dash_is_checked(self):
        ok, text = self.run_check(PUBLIC_SITE_HOSTS=[])
        self.assertTrue(ok, text)
        self.assertIn('public site not checked', text)

    def test_it_writes_nothing(self):
        from django.test.utils import CaptureQueriesContext

        from apps.core.management.commands.release_check import _WRITE

        with CaptureQueriesContext(connection) as queries:
            ok, text = self.run_check()
        self.assertTrue(ok, text)
        self.assertEqual([q['sql'][:60] for q in queries.captured_queries if _WRITE.match(q['sql'])], [])


class RefuseWritesTests(TestCase):
    def test_writes_raise_and_reads_go_through(self):
        with connection.execute_wrapper(refuse_writes):
            with connection.cursor() as cursor:
                cursor.execute('SELECT 1')
                self.assertEqual(cursor.fetchone()[0], 1)
                for sql in ('INSERT INTO x VALUES (1)', '  update x set y=1', 'DELETE FROM x', 'CREATE TABLE x (y int)',
                            'ALTER TABLE x ADD y int', 'drop table x', 'TRUNCATE x'):
                    with self.assertRaises(ReleaseCheckFailed, msg=sql):
                        cursor.execute(sql)

    def test_a_page_that_writes_fails_the_check(self):
        from django.contrib.auth.models import Group

        with connection.execute_wrapper(refuse_writes):
            with self.assertRaises(ReleaseCheckFailed), transaction.atomic():
                Group.objects.create(name='release-check-write')
        self.assertFalse(Group.objects.filter(name='release-check-write').exists())


class AssetPathsTests(SimpleTestCase):
    def test_it_reads_scripts_and_asset_links_only(self):
        html = ('<link rel="canonical" href="/shop"><link rel="stylesheet" href="/a.css?v=1">'
                '<link rel="shortcut icon" href="/f.ico"><script src="https://cdn.example/x.js"></script>'
                '<script src="//cdn.example/y.js"></script><script src="/b.js"></script><script>inline()</script>'
                '<link rel="manifest" href="/site.webmanifest"><a href="/not-an-asset">x</a><script src="/b.js"></script>')
        self.assertEqual(asset_paths(html), ['/a.css', '/f.ico', '/b.js', '/site.webmanifest'])


class WiringTests(SimpleTestCase):
    def test_the_release_line_checks_before_migrate(self):
        release = [l for l in (ROOT / 'Procfile').read_text().splitlines() if l.startswith('release:')][0]
        self.assertEqual(release, 'release: python manage.py release_check && python manage.py migrate '
                                  '&& python manage.py createcachetable')

    def test_the_build_hook_keeps_unix_line_endings(self):
        self.assertIn('bin/post_compile text eol=lf', (ROOT / '.gitattributes').read_text())
        self.assertNotIn(b'\r', (ROOT / 'bin' / 'post_compile').read_bytes())

    def test_slugignore_leaves_out_only_design(self):
        lines = [l.strip() for l in (ROOT / '.slugignore').read_text().splitlines()
                 if l.strip() and not l.startswith('#')]
        self.assertEqual(lines, ['/design'])

    def test_nothing_reads_design_at_run_time(self):
        """design/ is left out of the slug: no Python under apps/ or ecothrift/ may name a path in it."""
        hits = []
        for folder in ('apps', 'ecothrift'):
            for path in (ROOT / folder).rglob('*.py'):
                if 'tests' in path.parts:
                    continue
                text = path.read_text(encoding='utf-8', errors='replace')
                if re.search(r"""(BASE_DIR\)?|parents\[\d\]|ROOT)\s*/\s*['"]design\b|['"]design/[\w.-]""", text):
                    hits.append(str(path.relative_to(ROOT)))
        self.assertEqual(hits, [])


def _bash() -> str | None:
    """Git's bash on this PC, a Linux bash on a dyno; None when there is none that runs (e.g. only the WSL stub)."""
    for candidate in (shutil.which('bash'), r'C:\Program Files\Git\bin\bash.exe'):
        if not candidate:
            continue
        try:
            out = subprocess.run([candidate, '-c', 'echo ok'], capture_output=True, text=True, timeout=20)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if out.stdout.strip() == 'ok':
            return candidate
    return None


class PostCompileTests(SimpleTestCase):
    def setUp(self):
        self.bash = _bash()
        if not self.bash:
            self.skipTest('no bash here')
        self.root = Path(tempfile.mkdtemp(prefix='post-compile-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        for d in ('.heroku/python/lib', '.heroku/node/bin', 'frontend/node_modules/vite', 'frontend-public/node_modules/vite',
                  'frontend/dist/assets', 'frontend-public/dist', 'staticfiles', 'node_modules/kept'):
            (self.root / d).mkdir(parents=True)
        for f in ('frontend/dist/index.html', 'frontend-public/dist/index.html', 'staticfiles/staticfiles.json',
                  '.heroku/node/bin/node', 'frontend/node_modules/vite/index.js'):
            (self.root / f).write_text('x', encoding='utf-8')

    def run_hook(self):
        script = (ROOT / 'bin' / 'post_compile').as_posix()
        return subprocess.run([self.bash, script], cwd=self.root, capture_output=True, text=True, timeout=60)

    def test_on_a_build_folder_it_removes_the_build_only_folders_and_keeps_the_output(self):
        out = self.run_hook()
        self.assertEqual(out.returncode, 0, out.stderr)
        for gone in ('frontend/node_modules', 'frontend-public/node_modules', '.heroku/node'):
            self.assertFalse((self.root / gone).exists(), gone)
            self.assertIn(f'removed {gone}', out.stdout)
        for kept in ('frontend/dist/index.html', 'frontend-public/dist/index.html', 'staticfiles/staticfiles.json',
                     '.heroku/python/lib', 'node_modules/kept'):
            self.assertTrue((self.root / kept).exists(), kept)

    def test_with_a_git_folder_it_removes_nothing(self):
        (self.root / '.git').write_text('gitdir: elsewhere', encoding='utf-8')  # a worktree's .git is a file
        out = self.run_hook()
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn('nothing removed', out.stdout)
        self.assertTrue((self.root / 'frontend' / 'node_modules' / 'vite' / 'index.js').exists())

    def test_without_the_python_folder_it_removes_nothing(self):
        shutil.rmtree(self.root / '.heroku' / 'python')
        out = self.run_hook()
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertTrue((self.root / '.heroku' / 'node').exists())

    def test_a_missing_build_output_fails_the_build_and_removes_nothing(self):
        (self.root / 'frontend-public' / 'dist' / 'index.html').unlink()
        out = self.run_hook()
        self.assertNotEqual(out.returncode, 0)
        self.assertIn('frontend-public/dist/index.html is missing', out.stderr)
        self.assertTrue((self.root / 'frontend' / 'node_modules').exists())
