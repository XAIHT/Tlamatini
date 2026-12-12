# Tlamatini Author Banner — Angela López Mendoza · @angelahack1
"""Verify real Canvas file and tab operations in visible Chrome on Windows.

Run python -u scripts/canvas_workspace_visible.py from a foreground console.
Inspect console-waiting.png and browser-waiting.png before acknowledging each
with console.confirmed or browser.confirmed in Temp/canvas-workspace-visible.
For external edits, add --external and use Temp/canvas-external-visible instead.
Each run uses an isolated source installation, login, database and Chrome profile.
"""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import time
import traceback

from playwright.sync_api import expect, sync_playwright

import canvas_editing_visible as dialogs
from canvas_refresh_visible import native_open
from canvas_text_decoding_visible import BrowserWindow
from check_python_quality import ROOT, require_visible_console
import panel_search_title_visible as visible
from pqc_chat_visible import start_owned_server, verify_isolation, wait_for_owned_server

PORTS = (8001, 8766, 50052)
SOURCE = '# Canvas\n\nGuía — 日本語\nSource: \x07ssets/, \x08enchmarks/.\n'
FORMATS = {
    'utf8': ('utf-8', b'', '\n'),
    'utf8-bom': ('utf-8', b'\xef\xbb\xbf', '\r\n'),
    'utf16le': ('utf-16-le', b'\xff\xfe', '\r\n'),
    'utf16be': ('utf-16-be', b'\xfe\xff', '\r\n'),
}


def encoded(text, name):
    codec, bom, eol = FORMATS[name]
    return bom + text.replace('\n', eol).encode(codec)


def exact(path, text, encoding):
    data = path.read_bytes()
    assert data == encoded(text, encoding), f'Unexpected bytes in {path.name} ({encoding})'
    return {'filename': path.name, 'encoding': encoding, 'bytes': len(data),
            'sha256': hashlib.sha256(data).hexdigest()}


def outside_edit(path, text, encoding, *, replace=False, same_metadata=False):
    """Write directly from Python, independently of Chrome and Django."""
    original = path.stat()
    data = encoded(text, encoding)
    assert data != path.read_bytes()
    if replace:
        staged = path.with_suffix('.new')
        staged.write_bytes(data)
        os.replace(staged, path)
    else:
        path.write_bytes(data)
    if same_metadata:
        os.utime(path, ns=(original.st_atime_ns, original.st_mtime_ns))
        final = path.stat()
        assert (final.st_size, final.st_mtime_ns) == (original.st_size, original.st_mtime_ns)
    return exact(path, text, encoding)


def wait_for_console():
    """A user switching tasks during migrations should only pause this run."""
    deadline = time.monotonic() + 300
    next_notice = 0
    while time.monotonic() < deadline:
        try:
            require_visible_console()
            return
        except SystemExit:
            if time.monotonic() >= next_notice:
                print('PAUSED: bring the verified Canvas console back to the foreground.', flush=True)
                next_notice = time.monotonic() + 10
            time.sleep(.5)
    raise TimeoutError('The test console did not regain the foreground.')


def prepare(run):
    """Use the normal migrations and login without touching the source database."""
    if set(visible.listeners()).intersection(PORTS):
        raise RuntimeError('A test port is occupied. No existing server was stopped.')
    visible.RUNTIME = run / 'runtime'
    visible.OUT = run
    login = run / 'login.json'
    login.write_text(json.dumps({'username': 'canvas-check', 'password': secrets.token_urlsafe(32)}),
                     encoding='utf-8')
    try:
        env, credentials = visible.prepare_runtime()
    finally:
        login.unlink(missing_ok=True)
    for filename in ('agents_descriptions.md', 'README.md'):
        shutil.copy2(ROOT / filename, visible.RUNTIME / filename)
    wait_for_console()
    subprocess.run([sys.executable, 'Tlamatini/manage.py', 'collectstatic', '--noinput', '--verbosity', '0'],
                   cwd=visible.RUNTIME, env=env, check=True)
    return credentials


def exercise(page, window, run, report, errors):
    import win32gui

    dialogs.OUT = run
    editor = page.locator('#editor-container .cm-content')
    tabs = page.locator('#canvas-tabs [role="tab"]')
    status = page.locator('#canvas-edit-status')
    popup = page.locator('#tlm-popup-host')

    def capture(name, native=None):
        def verify():
            if native is None:
                window.verify()
            else:
                dialogs.verify_dialog(native)
        verify()
        visible.photograph(Path(name).stem)
        verify()

    def checkpoint(name, **details):
        window.activate()
        page.wait_for_timeout(250)
        assert not errors, errors
        photo = f'{len(report["checks"]) + 1:02d}-{name}.png'
        capture(photo)
        report['checks'].append({'name': name, 'photo': photo,
                                 'foreground': win32gui.GetWindowText(window.hwnd), **details})
        (run / 'summary.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        print('CANVAS PASS', len(report['checks']), name, flush=True)

    def tab(doc):
        return page.locator(f'#canvas-tabs [role="tab"][data-document-id="{doc}"]')

    def inspect():
        return page.evaluate('TlamatiniTextEditor.inspect()')

    def check_active(doc, expected, dirty):
        expect(tab(doc)).to_have_attribute('aria-selected', 'true')
        expect(status).to_have_attribute('data-state', 'dirty' if dirty else 'saved')
        expect(tab(doc).locator('.canvas-tab-dirty')).to_have_count(int(dirty))
        snapshot = inspect()
        assert snapshot['document_id'] == doc and snapshot['text'] == expected
        assert page.evaluate('TlamatiniCanvasEditing.dirty') == dirty
        return snapshot

    def activate(doc):
        window.activate()
        tab(doc).click()
        page.wait_for_function('(id) => TlamatiniCanvasTabs.activeId() === id', arg=doc)

    def open_file(path, expected):
        window.activate()
        opener = page.locator('#open-button')
        if not opener.is_visible():
            page.locator('#navbar-container .navbar-toggler').click()
        expect(opener).to_be_visible()
        expect(opener).to_be_enabled()
        print('CANVAS OPEN', path.name, flush=True)
        native_open(page, window, path)
        if page.locator('#markdown-source-button').is_visible():
            page.locator('#markdown-source-button').click()
        expect(editor).to_be_visible()
        doc = page.evaluate('TlamatiniCanvasTabs.activeId()')
        assert doc and check_active(doc, expected, False)['filename'] == path.name
        return doc

    def append(suffix):
        window.activate()
        editor.click()
        page.keyboard.press('Control+End')
        page.keyboard.insert_text(suffix)
        expect(status).to_have_attribute('data-state', 'dirty')

    def close_tab(doc):
        window.activate()
        page.locator(f'#canvas-tabs .canvas-document-tab[data-document-id="{doc}"] .canvas-tab-close').click()

    def native_save(target, *, save_as):
        window.activate()
        label = 'save-as' if save_as else 'save'
        print('CANVAS', label, target.name, flush=True)
        suggested = page.locator('#filename').inner_text().strip('<> ')
        with page.expect_response(lambda r: '/agent/canvas/save/' in r.url, timeout=60000) as pending:
            if save_as:
                assert not target.exists()
                page.locator('#canvas-save-as-button').click()
                dialogs.choose_native_save(page, window, target, capture,
                                           f'picker-{target.stem}.png', suggested_name=suggested)
            else:
                page.locator('#canvas-save-button').click()
        response = pending.value
        assert response.ok, (label, response.status)
        result = response.json()
        assert result.get('saved') and Path(result['path']).resolve() == target.resolve()
        window.activate()
        expect(status).to_have_attribute('data-state', 'saved', timeout=15000)

    def save_original(path, *, conflict=False):
        window.activate()
        assert page.evaluate('!!canvasSource?.handle?.createWritable')
        permission = page.evaluate("canvasSource.handle.queryPermission({mode:'readwrite'})")
        assert permission in ('prompt', 'granted'), permission
        print('CANVAS ORIGINAL SAVE', path.name, permission, flush=True)
        page.locator('#canvas-save-button').click()
        if permission == 'prompt':
            dialogs.grant_visible_file_write(page, window, capture, f'permission-{path.stem}.png', path.name)
        if conflict:
            expect(status).to_contain_text(re.compile('changed outside this editor|cambió fuera de este editor'),
                                           timeout=15000)
        else:
            expect(status).to_have_attribute('data-state', 'saved', timeout=15000)
        assert page.evaluate("canvasSource.handle.queryPermission({mode:'readwrite'})") == 'granted'

    def external_changes():
        refresh = page.locator('#reopen-canvas-button')
        save = page.locator('#canvas-save-button')
        operations = []

        def observe(request):
            if request.method == 'POST' and '/agent/canvas/' in request.url:
                operations.append(request.url.split('?')[0].rstrip('/').split('/')[-1])

        page.on('request', observe)

        def refresh_done(state):
            expect(refresh).to_have_attribute('data-state', state, timeout=15000)
            expect(refresh).to_have_attribute('aria-busy', 'false')
            expect(refresh).to_be_enabled()
            assert not page.evaluate('TlamatiniCanvasRefresh.busy')

        def same_draft(before):
            after = check_active(before['document_id'], before['text'], True)
            assert after['revision'] == before['revision'] and after['selection'] == before['selection']
            assert page.evaluate('TlamatiniCanvasTabs.anyUnsaved() && !TlamatiniCanvasEditing.busy')

        def discard_prompt(path, *, cancel):
            window.activate()
            previous = inspect()
            start = len(operations)
            refresh.click()
            expect(popup).to_be_visible()
            expect(popup).to_contain_text(path.name)
            capture(f'discard-{path.stem}-{"cancel" if cancel else "continue"}.png')
            if cancel:
                page.keyboard.press('Escape')
                expect(popup).to_have_count(0)
                same_draft(previous)
                assert len(operations) == start
            else:
                popup.locator('.tlmpop-btn-primary').click()
                expect(popup).to_have_count(0)

        def native_refresh(path, text, encoding, *, discard):
            previous = inspect()
            with page.expect_response(lambda r: '/agent/canvas/read/' in r.url) as pending:
                if discard:
                    discard_prompt(path, cancel=False)
                else:
                    refresh.click()
            response = pending.value
            assert response.status == 200 and response.request.method == 'POST'
            assert 'no-store' in response.headers.get('cache-control', '')
            assert response.body() == encoded(text, encoding)
            disk = exact(path, text, encoding)
            assert response.headers.get('x-canvas-revision') == disk['sha256']
            refresh_done('updated' if discard else 'unchanged')
            assert page.evaluate('canvasSource.native.revision') == disk['sha256']
            current = check_active(previous['document_id'], text, False)
            if discard:
                assert current['revision'] > previous['revision']
            else:
                assert previous['selection']['from'] != previous['selection']['to']
                assert current['revision'] == previous['revision']
                assert current['selection'] == previous['selection']
            return disk

        # Chrome's file handle must detect changed bytes even with unchanged metadata.
        note = run / 'note.txt'
        fmt = 'utf8-bom'
        base = 'Guía · 東京\nVersión A'
        latest, outside = base[:-1] + 'B', base[:-1] + 'C'
        note.write_bytes(encoded(base, fmt))
        aid = open_file(note, base)
        initial = inspect()
        refresh.click()
        refresh_done('unchanged')
        assert check_active(aid, base, False)['revision'] == initial['revision']
        checkpoint('unchanged-refresh', disk=exact(note, base, fmt))
        outside_edit(note, latest, fmt, same_metadata=True)
        refresh.click()
        refresh_done('updated')
        assert check_active(aid, latest, False)['revision'] > initial['revision']
        checkpoint('same-size-same-time-refresh', disk=exact(note, latest, fmt))

        suffix = ' — borrador 🚀'
        draft = latest + suffix
        append(suffix)
        page.keyboard.press('Shift+Home')
        first = check_active(aid, draft, True)
        assert first['selection']['from'] != first['selection']['to']
        outside_edit(note, outside, fmt, same_metadata=True)
        start = len(operations)
        save_original(note, conflict=True)
        same_draft(first)
        assert 'save' not in operations[start:]
        checkpoint('chrome-conflict-keeps-both', disk=exact(note, outside, fmt), notice=status.inner_text())
        discard_prompt(note, cancel=True)
        checkpoint('cancel-refresh-keeps-draft', disk=exact(note, outside, fmt))

        # Even after consent, a failed read must leave the editor recoverable.
        moved = note.with_suffix('.moved')
        note.rename(moved)
        try:
            discard_prompt(note, cancel=False)
            refresh_done('error')
            same_draft(first)
            assert not note.exists()
            checkpoint('missing-file-keeps-draft', disk=exact(moved, outside, fmt))
        finally:
            moved.rename(note)

        # A second tab can refresh a replacement file while the first stays dirty.
        md = run / 'guide.md'
        original = '# Canvas\n\nEdición 1'
        updated = '# Canvas\n\nEdición 2'
        md.write_bytes(encoded(original, 'utf16le'))
        bid = open_file(md, original)
        expect(tabs).to_have_count(2)
        page.locator('#markdown-preview-button').click()
        preview = page.locator('#markdown-canvas-document')
        expect(preview).to_be_visible()
        expect(preview).to_contain_text('Edición 1')
        outside_edit(md, updated, 'utf16le', replace=True)
        refresh.click()
        refresh_done('updated')
        expect(preview).to_be_visible()
        expect(preview).to_contain_text('Edición 2')
        expect(tab(aid).locator('.canvas-tab-dirty')).to_have_count(1)
        checkpoint('atomic-replace-markdown-preview', disk=exact(md, updated, 'utf16le'))
        page.locator('#markdown-source-button').click()
        check_active(bid, updated, False)
        activate(aid)
        same_draft(first)
        activate(bid)
        check_active(bid, updated, False)

        # Save As establishes a real native revision controlled by Django.
        target = run / 'native.md'
        native_save(target, save_as=True)
        assert page.evaluate('TlamatiniCanvasEditing.nativeTarget')
        baseline = exact(target, updated, 'utf16le')
        assert page.evaluate('canvasSource.native.revision') == baseline['sha256']
        append(suffix)
        second = check_active(bid, updated + suffix, True)
        newer = '# Canvas\n\nEdición 3'
        outside_edit(target, newer, 'utf16le', replace=True, same_metadata=True)
        with page.expect_response(lambda r: '/agent/canvas/save/' in r.url) as pending:
            save.click()
        response = pending.value
        assert response.status == 409 and response.request.method == 'POST'
        result = response.json()
        assert result['saved'] is False and result['code'] == 'conflict' and result['error']
        expect(status).to_contain_text(result['error'])
        same_draft(second)
        assert page.evaluate('canvasSource.native.revision') == baseline['sha256']
        checkpoint('native-save-conflict', http=response.status, code=result['code'],
                   disk=exact(target, newer, 'utf16le'), notice=status.inner_text())
        discard_prompt(target, cancel=True)
        expect(tab(aid).locator('.canvas-tab-dirty')).to_have_count(1)
        checkpoint('native-cancel-keeps-two-drafts', disk=exact(target, newer, 'utf16le'))

        # Confirm discard of only this test edit. Other tabs must be untouched.
        disk = native_refresh(target, newer, 'utf16le', discard=True)
        expect(tab(aid).locator('.canvas-tab-dirty')).to_have_count(1)
        expect(page.locator('#canvas-undo-button')).to_be_disabled()
        checkpoint('confirm-refresh-reloads-only-active', disk=disk)
        append(' ✓')
        saved = newer + ' ✓'
        native_save(target, save_as=False)
        check_active(bid, saved, False)
        checkpoint('save-after-refresh', disk=exact(target, saved, 'utf16le'))

        # Identical text, different encoding. Refresh must adopt the new byte
        # baseline without wiping selection, revision or undo history.
        editor.click()
        page.keyboard.press('Control+End')
        page.keyboard.press('Shift+Home')
        new_format = 'utf8-bom'  # Keep the same CRLF line endings.
        outside_edit(target, saved, new_format, replace=True)
        disk = native_refresh(target, saved, new_format, discard=False)
        page.locator('#canvas-undo-button').click()
        check_active(bid, newer, True)
        page.locator('#canvas-redo-button').click()
        check_active(bid, saved, False)
        checkpoint('format-only-refresh-retains-undo', disk=disk)
        append(' 🎨')
        saved += ' 🎨'
        native_save(target, save_as=False)
        check_active(bid, saved, False)
        checkpoint('save-uses-new-encoding', disk=exact(target, saved, new_format))

        activate(aid)
        same_draft(first)
        recovered = run / 'recovered.txt'
        native_save(recovered, save_as=True)
        check_active(aid, draft, False)
        assert not page.evaluate('TlamatiniCanvasTabs.anyUnsaved()')
        checkpoint('save-as-recovers-original-draft', recovered=exact(recovered, draft, fmt),
                   external=exact(note, outside, fmt))
        for doc in (aid, bid):
            close_tab(doc)
            expect(tab(doc)).to_have_count(0)
        for path, expected in ((note, outside), (recovered, draft), (target, saved)):
            doc = open_file(path, expected)
            close_tab(doc)
            expect(tabs).to_have_count(0)
        checkpoint('reopen-both-versions-and-native-save', external=exact(note, outside, fmt),
                   recovered=exact(recovered, draft, fmt), saved=exact(target, saved, new_format),
                   markdown=exact(md, updated, 'utf16le'))

    checkpoint('login-and-ready')
    if report['scenario'] == 'external':
        external_changes()
        return
    for first, second in [('utf8-bom', 'utf16le'), ('utf8', 'utf16be')]:
        a = run / f'alpha-{first}.txt'
        b = run / f'beta-{second}.md'
        target = run / f'copy-{first}.txt'
        original_a, original_b = SOURCE + 'Alpha', SOURCE + 'Beta'
        a.write_bytes(encoded(original_a, first))
        b.write_bytes(encoded(original_b, second))
        aid = open_file(a, original_a)
        expect(tabs).to_have_count(1)
        checkpoint(first + '-opened', original=exact(a, original_a, first))
        alpha = ' — edición A 🚀'
        beta = ' — edición B 🎨'
        edited_a, edited_b = original_a + alpha, original_b + beta
        append(alpha)
        page.keyboard.press('Shift+Home')
        previous = check_active(aid, edited_a, True)
        assert previous['selection']['from'] != previous['selection']['to']
        bid = open_file(b, original_b)
        assert aid != bid
        expect(tabs).to_have_count(2)
        expect(tab(aid).locator('.canvas-tab-dirty')).to_have_count(1)
        append(beta)
        check_active(bid, edited_b, True)
        assert page.evaluate('TlamatiniCanvasTabs.anyUnsaved()')
        checkpoint(first + '-two-unsaved', first=exact(a, original_a, first),
                   second=exact(b, original_b, second))
        activate(aid)
        restored = check_active(aid, edited_a, True)
        for field in ('revision', 'selection'):
            assert restored[field] == previous[field], field
        page.locator('#canvas-undo-button').click()
        check_active(aid, original_a, False)
        expect(tab(bid).locator('.canvas-tab-dirty')).to_have_count(1)
        page.locator('#canvas-redo-button').click()
        check_active(aid, edited_a, True)
        activate(bid)
        check_active(bid, edited_b, True)
        checkpoint(first + '-switch-undo-redo', documents=[aid, bid])
        close_tab(bid)
        expect(popup).to_be_visible()
        capture(f'close-warning-{second}.png')
        page.keyboard.press('Escape')
        expect(popup).to_have_count(0)
        expect(tabs).to_have_count(2)
        check_active(bid, edited_b, True)
        checkpoint(second + '-cancel-close-keeps-edit', original=exact(b, original_b, second))
        activate(aid)
        check_active(aid, edited_a, True)
        native_save(target, save_as=True)
        check_active(aid, edited_a, False)
        expect(tab(bid).locator('.canvas-tab-dirty')).to_have_count(1)
        assert page.evaluate('TlamatiniCanvasTabs.anyUnsaved()')
        checkpoint(first + '-save-as-only-active', saved=exact(target, edited_a, first),
                   original=exact(a, original_a, first), other=exact(b, original_b, second))
        append(' + 2')
        edited_a += ' + 2'
        native_save(target, save_as=False)
        check_active(aid, edited_a, False)
        activate(bid)
        check_active(bid, edited_b, True)
        checkpoint(first + '-save-preserves-other-buffer', saved=exact(target, edited_a, first),
                   other=exact(b, original_b, second))
        save_original(b)
        check_active(bid, edited_b, False)
        assert not page.evaluate('TlamatiniCanvasTabs.anyUnsaved()')
        checkpoint(second + '-save-original', saved=exact(b, edited_b, second),
                   other=exact(target, edited_a, first))
        for doc in (bid, aid):
            close_tab(doc)
            expect(tab(doc)).to_have_count(0)
        expect(tabs).to_have_count(0)
        for path, expected in ((target, edited_a), (b, edited_b)):
            doc = open_file(path, expected)
            assert doc not in (aid, bid)
            close_tab(doc)
            expect(tabs).to_have_count(0)
        checkpoint(first + '-both-reopened-and-compared', first=exact(target, edited_a, first),
                   second=exact(b, edited_b, second), original=exact(a, original_a, first))


def browser_checks(owned, run, credentials, report, hold):
    errors = report['browser_errors']
    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            str(run / 'chrome'), channel='chrome', headless=False, no_viewport=True,
            chromium_sandbox=True, slow_mo=100, downloads_path=str(run / 'downloads'),
            args=['--start-maximized'])
        page = context.pages[0]
        window = None
        try:
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.bring_to_front()
            page.goto(visible.BASE, wait_until='load')
            expect(page.locator('#id_username')).to_be_visible()
            page.wait_for_timeout(1000)
            visible.OUT = run.parent
            visible.visibility_gate('browser', page)
            visible.OUT = run
            window = BrowserWindow(page)
            window.activate()
            window.verify()
            page.locator('#id_username').fill(credentials['username'])
            page.locator('#id_password').fill(credentials['password'])
            page.locator('form button[type="submit"]').click()
            page.goto(visible.BASE + '/agent/agent/', wait_until='load', timeout=120000)
            expect(page.locator('#chat-log .message.bot-message').filter(
                has_text=re.compile('You can start chatting|Ya puedes empezar a platicar', re.I)
            ).last).to_be_visible(timeout=120000)
            expect(page.locator('#chat-message-input')).to_be_editable(timeout=120000)
            page.wait_for_function('window.TlamatiniCanvasEditing && window.TlamatiniCanvasTabs')
            window.activate()
            divider = page.locator('#drag-divider').bounding_box()
            if divider:
                y = divider['y'] + divider['height'] / 2
                page.mouse.move(divider['x'] + divider['width'] / 2, y)
                page.mouse.down()
                page.mouse.move(page.evaluate('innerWidth') * .40, y, steps=12)
                page.mouse.up()
            owned.remember_children()
            exercise(page, window, run, report, errors)
            page.wait_for_timeout(hold * 1000)
            window.verify()
            assert not errors, errors
        except Exception:
            if window:
                visible.OUT = run
                visible.photograph('failure')
                dialogs.dismiss_owned_dialogs(page, window)
            raise
        finally:
            context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--external', action='store_true', help='Exercise external changes and save conflicts')
    parser.add_argument('--hold', type=int, default=6, choices=range(0, 61), metavar='SECONDS')
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit('Canvas assertions must be enabled.')
    require_visible_console()
    ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    out = ROOT / 'Temp' / ('canvas-external-visible' if args.external else 'canvas-workspace-visible')
    run = out / f'run-{time.time_ns()}'
    scratch = run / 'scratch'
    scratch.mkdir(parents=True)
    for name in ('TEMP', 'TMP', 'TLAMATINI_TEMP'):
        os.environ[name] = str(scratch)
    os.environ.update(PYTHONNOUSERSITE='1', TLAMATINI_SKIP_GPU_PERF='1',
                      PYTHON_HOME=str(Path(sys.executable).parent))
    visible.OUT = out
    visible.visibility_gate('console')
    wait_for_console()
    report = {'edition': ROOT.name, 'run_directory': str(run), 'checks': [], 'browser_errors': [],
              'scenario': 'external' if args.external else 'workspace',
              'success': False, 'browser': 'Google Chrome', 'source': 'isolated Django runserver'}
    owned = None
    original = visible.read_discovery()
    try:
        credentials = prepare(run)
        try:
            wait_for_console()
            owned = start_owned_server(visible.RUNTIME, scratch)
            wait_for_owned_server(owned)
            visible.restore_discovery(original)
            assert verify_isolation(visible.RUNTIME) == owned.handle.pid
            browser_checks(owned, run, credentials, report, args.hold)
        finally:
            try:
                if owned:
                    owned.stop()
            finally:
                visible.restore_discovery(original)
        report['remaining_test_ports'] = sorted(set(visible.listeners()).intersection(PORTS))
        assert not report['remaining_test_ports'], report['remaining_test_ports']
        report['success'] = True
    except Exception as error:
        report['error'] = type(error).__name__ + ': ' + str(error)
        traceback.print_exc()
    finally:
        data = json.dumps(report, ensure_ascii=False, indent=2)
        (run / 'summary.json').write_text(data, encoding='utf-8')
        (out / 'latest-run.json').write_text(data, encoding='utf-8')
        print('CANVAS EVIDENCE', run / 'summary.json', flush=True)
    return 0 if report['success'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
