"""Offline rendering of the menu, library and message-edit surfaces on a disposable profile."""
import base64
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def browser_path():
    for variable, relative in (
        ('PROGRAMFILES', 'Google/Chrome/Application/chrome.exe'),
        ('PROGRAMFILES(X86)', 'Microsoft/Edge/Application/msedge.exe'),
    ):
        base = os.environ.get(variable)
        if base and (Path(base) / relative).is_file():
            return str(Path(base) / relative)
    return shutil.which('chromium') or shutil.which('google-chrome')


class NativeSurfaces(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        browser = browser_path()
        if not browser:
            raise unittest.SkipTest('Rendering checks require Chrome, Edge or Chromium')
        # Inline local modules only. No site, client session, stored theme or real message is used.
        page = Path(__file__).with_name('fixtures').joinpath('native-surfaces.html').read_text('utf-8')
        core = base64.b64encode((ROOT / 'renderer/core.mjs').read_bytes()).decode('ascii')
        page = page.replace('CORE_BASE64', core)
        page = page.replace('/* RUNTIME */', (ROOT / 'renderer/runtime.mjs').read_text('utf-8'))
        for name, path in (
            ('ADAPTER', 'adapters/codex-26.1117.json'),
            ('THEME', 'themes/kurumi-twilight/manifest.json'),
            ('ENGLISH', 'locales/en.json'),
        ):
            page = page.replace('/* ' + name + ' */', (ROOT / path).read_text('utf-8'))
        work = ROOT / 'work' / 'appearance-tests'
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='surface-', dir=work) as folder:
            base = Path(folder).resolve()
            if base.parent != work.resolve():
                raise RuntimeError('Unexpected profile directory')
            fixture = base / 'fixture.html'
            fixture.write_text(page, encoding='utf-8')
            process = subprocess.run([
                browser, '--headless', '--disable-background-networking', '--disable-extensions',
                '--disable-sync', '--disable-component-update', '--no-first-run', '--no-default-browser-check',
                '--user-data-dir=' + str(base / 'profile'), '--window-size=1280,800',
                '--virtual-time-budget=4000', '--dump-dom', fixture.as_uri(),
            ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=45, check=True)
            output = process.stdout.decode('utf-8', errors='replace')
            result = re.search(r'<output id="result">([^<]+)</output>', output)
            if not result:
                raise AssertionError('No rendering result in the browser output')
            cls.observed = json.loads(html.unescape(result.group(1)))
            if 'error' in cls.observed:
                raise AssertionError(cls.observed['error'])

    def test_settings_keeps_the_menu_decoration_without_a_sidebar_trigger(self):
        # The application menu is the same 36px native hit surface in either route.
        for state in ('chat', 'settings', 'back'):
            with self.subTest(state=state):
                bar = self.observed[state]
                self.assertEqual(bar['layers'], 1)
                self.assertTrue(bar['gradient'] and bar['ornament'])
                self.assertEqual(bar['height'], 36)
                self.assertEqual(bar['paintBottom'], 44)
                self.assertTrue(bar['hit'])
                self.assertFalse(bar['nestedToolbarPainted'])

    def test_settings_back_button_is_uncovered_while_the_main_gap_is_filled(self):
        # Menu ends at 36, back button starts at 36, main content starts at 44.
        self.assertEqual(len(self.observed['gaps']), 3)
        for index, sample in enumerate(self.observed['gaps']):
            with self.subTest(layout=('wide', 'narrow', 'mirrored')[index]):
                self.assertEqual(sample['before']['top'], 36)
                self.assertEqual(sample['before']['height'], 30)
                self.assertEqual(sample['after'], sample['before'])
                self.assertTrue(sample['menu'] and sample['returnHit'])
                self.assertEqual(sample['overlap'], [False, False, False])
                self.assertEqual(sample['main'], [True, True, True])
                self.assertFalse(sample['belowMenu'])
        self.assertTrue(self.observed['collapsedPaint'])
        self.assertEqual(self.observed['alignedBottom'], 36)

    def test_library_shows_art_under_empty_and_populated_views(self):
        # The full-height container is layout, while actual cards and previews still paint.
        clear = 'rgba(0, 0, 0, 0)'
        self.assertEqual(self.observed['empty'], clear)
        self.assertEqual(self.observed['emptyHeading'], 'rgb(255, 255, 255)')
        self.assertEqual(self.observed['populated'], clear)
        self.assertEqual(self.observed['card'], 'rgba(25, 8, 15, 0.58)')
        self.assertEqual(self.observed['preview'], 'rgb(24, 24, 24)')
        self.assertEqual(self.observed['inactive'], 'rgb(24, 24, 24)')
        self.assertEqual(self.observed['reactivated'], clear)

    def test_row_highlights_preserve_slider_and_hit_area_transparency(self):
        # Same Kurumi hover paint on the selected sidebar row, regular menu choice and focused site.
        highlight = 'rgba(167, 16, 50, 0.6)'
        clear = 'rgba(0, 0, 0, 0)'
        self.assertEqual(self.observed['activeRows'], [highlight, clear, highlight, clear, clear])
        self.assertEqual(self.observed['focusedRow'], [highlight, clear])

    def test_edit_form_matches_the_skin_without_recoloring_other_forms(self):
        # Kurumi's published input surface, warm text, red primary and white action label.
        self.assertEqual(self.observed['editor'], 'rgba(19, 9, 13, 0.85)')
        self.assertEqual(self.observed['text'], 'rgb(255, 246, 241)')
        self.assertEqual(self.observed['caret'], self.observed['text'])
        self.assertEqual(self.observed['submit'], 'rgb(167, 16, 50)')
        self.assertEqual(self.observed['submitText'], 'rgb(255, 255, 255)')
        self.assertEqual(self.observed['cancel'], 'rgba(0, 0, 0, 0)')
        self.assertEqual(self.observed['disabled'], 'rgb(90, 90, 90)')
        self.assertEqual(self.observed['otherForm'], 'rgb(45, 45, 45)')
        self.assertTrue(self.observed['focused'])

    def test_removing_skin_restores_the_native_surfaces(self):
        self.assertEqual(self.observed['restored'], ['rgb(24, 24, 24)', 'rgb(45, 45, 45)', 0])

    def test_account_row_never_displaces_or_covers_usage(self):
        # Compare every trailing button with its own pre-insertion geometry.
        self.assertEqual(len(self.observed['footers']), 2)
        for index, dock in enumerate(self.observed['footers']):
            with self.subTest(width=(348, 208)[index]):
                self.assertEqual(dock['count'], 1)
                self.assertEqual(dock['size'], [36, 36])
                self.assertTrue(dock['sameLine'] and dock['separate'])
                self.assertEqual(len(dock['nativeBefore']), index + 1)
                self.assertEqual(dock['nativeAfter'], dock['nativeBefore'])
                self.assertEqual(dock['hits'], [True] * (3 + index))
                self.assertTrue(dock['opened'] and dock['closed'])
        self.assertEqual(self.observed['hiddenFooterWidth'], 0)
        self.assertEqual(self.observed['footerRestored'], [2, 36, False])
