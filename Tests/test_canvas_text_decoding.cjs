/* Tlamatini Author Banner — Angela López Mendoza */
// Run with node --test Tests/test_canvas_text_decoding.cjs from a visible console.
// Exercise the shipped adapter, including its Save path, without a browser DOM.
const assert = require('node:assert/strict');
const { File } = require('node:buffer');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

function adapter() {
    let text = '';
    let filename = '';
    let documentId = 0;
    let revision = 0;
    let onChange;
    const editor = {
        getText: () => text,
        historyState: () => ({}),
        inspect: () => ({ document_id: 'doc-' + documentId, revision, active: !!onChange, filename, text }),
        mount(_host, value, name, changed) {
            documentId++;
            revision = 0;
            text = value;
            filename = name;
            onChange = changed;
        },
        setWrap() {},
        setFilename(name) { filename = name; },
    };
    const element = () => ({ disabled: false, dataset: {}, textContent: '',
        classList: { add() {}, remove() {} }, setAttribute() {}, addEventListener() {} });
    const nodes = new Map();
    const sandbox = {
        TextDecoder, Uint8Array, DataView, Blob, File,
        document: { getElementById(id) {
            if (!nodes.has(id)) nodes.set(id, element());
            return nodes.get(id);
        }, addEventListener() {}, querySelectorAll: () => [] },
        window: { addEventListener() {}, removeEventListener() {},
            TlamatiniTextEditor: editor },
        textEditorCode: element(), filenameSpan: element(), saveAsButton: element(),
        canvasSource: null, canvasSettedAsContext: false, getCanvasGeneration: () => 1,
        rememberCanvasSource(source) { sandbox.canvasSource = source; },
    };
    vm.runInNewContext(fs.readFileSync(path.join(__dirname,
        '../Tlamatini/agent/static/agent/js/agent_page_editing.js'), 'utf8'), sandbox);
    return { api: sandbox.window.TlamatiniCanvasEditing, sandbox, editor,
        edit(value) {
            text = value;
            revision++;
            onChange(text);
        } };
}

// A later save must compare against the bytes committed by the previous close.
function memoryHandle(file) {
    let commits = 0;
    return {
        name: file.name,
        get commits() { return commits; },
        requestPermission: async () => 'granted',
        getFile: async () => file,
        async createWritable() {
            let pending;
            return {
                async write(blob) { pending = new File([blob], file.name); },
                async close() {
                    file = pending;
                    commits++;
                },
            };
        },
    };
}

test('Opening a tab passes the previous document and its unsaved revision to the tab manager', () => {
    const { api, sandbox, editor, edit } = adapter();
    const snapshots = [];
    sandbox.window.TlamatiniCanvasTabs = {
        adoptEditor(previous) { snapshots.push(previous); },
        updated() {},
        anyUnsaved: () => api.dirty,
    };
    api.open('first.md', 'first');
    assert.equal(snapshots[0].active, false);
    edit('unsaved edit');
    const before = editor.inspect();
    api.open('second.md', 'second');
    assert.deepEqual(snapshots[1], before);
    assert.equal(snapshots[1].filename, 'first.md');
    assert.equal(snapshots[1].text, 'unsaved edit');
    assert.equal(snapshots[1].revision, 1);
    assert.notEqual(editor.inspect().document_id, before.document_id);
    assert.equal(api.text, 'second');
});

const source = '# README\n\nSource: \u0007ssets/, \u0008enchmarks/.\n\n' +
    'Readable Markdown with a few accidental PowerShell escape characters.\n';

function encoded(value, encoding) {
    if (encoding === 'utf8') return Buffer.from(value);
    if (encoding === 'utf8-bom') return Buffer.concat([Buffer.from([239, 187, 191]), Buffer.from(value)]);
    const body = Buffer.from(value, 'utf16le');
    return encoding === 'utf16le'
        ? Buffer.concat([Buffer.from([255, 254]), body])
        : Buffer.concat([Buffer.from([254, 255]), body.swap16()]);
}

for (const encoding of ['utf8', 'utf8-bom', 'utf16le', 'utf16be']) {
    test(`README with sparse control characters opens and saves losslessly (${encoding})`, async () => {
        const { api, sandbox, edit } = adapter();
        const original = encoded(source.replaceAll('\n', '\r\n'), encoding);
        const file = new File([original], 'README.md');
        const decoded = await api.decodeFile(file);
        assert.equal(decoded.text, source.replaceAll('\n', '\r\n'));
        const handle = memoryHandle(file);
        const savedBytes = async () => Buffer.from(await (await handle.getFile()).arrayBuffer());
        sandbox.canvasSource = { name: file.name, handle };
        api.open(file.name, decoded.text, file, decoded.format);
        assert.equal(api.dirty, false);
        assert.equal(await api.save(), true, api.notice);
        assert.equal(handle.commits, 1, 'Unedited Save must actually write and close the file.');
        assert.deepEqual(await savedBytes(), original, 'Unedited Save must retain every original byte.');
        for (const suffix of ['\nEdited in the canvas.\n', '\nSegunda edición — 日本語 🚀\n']) {
            edit(source + suffix);
            assert.equal(api.dirty, true);
            assert.equal(await api.save(), true, api.notice);
            assert.equal(api.dirty, false);
            assert.deepEqual(await savedBytes(), encoded((source + suffix).replaceAll('\n', '\r\n'), encoding));
        }
    });
}

test('Saving refuses an external change and keeps the unsaved edit', async () => {
    const { api, sandbox, edit } = adapter();
    const file = new File([source], 'README.md');
    const decoded = await api.decodeFile(file);
    const handle = memoryHandle(file);
    sandbox.canvasSource = { name: file.name, handle };
    api.open(file.name, decoded.text, file, decoded.format);
    edit('local edit');
    const external = await handle.createWritable();
    await external.write(new Blob(['external edit']));
    await external.close();
    assert.equal(await api.save(), false);
    assert.equal(handle.commits, 1, 'Only the external write should have been committed.');
    assert.equal(await (await handle.getFile()).text(), 'external edit');
    assert.equal(api.text, 'local edit');
    assert.equal(api.dirty, true);
});

for (const [name, bytes, message] of [
    ['NUL in Markdown', Buffer.from('# Heading\n\nText\0text'), /binary file/],
    ['control-dominated payload', Buffer.from([1, 2, 3, 4, 5, 6, 7, 8]), /binary file/],
    ['single binary byte', Buffer.from([1]), /binary file/],
    ['UTF-16 NUL', encoded('# Heading\n\0', 'utf16le'), /binary file/],
    ['UTF-16 controls', encoded('\u0001\u0002\u0003', 'utf16be'), /binary file/],
    ['malformed UTF-8', Buffer.from([0xc3, 0x28]), /not valid UTF-8/],
    ['truncated UTF-16', Buffer.from([0xff, 0xfe, 65]), /not valid UTF-8/],
    ['UTF-32', Buffer.from([0xff, 0xfe, 0, 0, 65, 0, 0, 0]), /UTF-32/],
]) {
    test(`Still refuses ${name}, regardless of .md extension`, async () => {
        await assert.rejects(adapter().api.decodeFile(new File([bytes], 'README.md')), message);
    });
}

test('Ordinary Unicode Markdown, empty files, and text whitespace remain accepted', async () => {
    for (const text of ['', '# Guía — 日本語 🚀\n', '\t\n\r\f\v']) {
        assert.equal((await adapter().api.decodeFile(new File([text], 'README.MD'))).text, text);
    }
});
