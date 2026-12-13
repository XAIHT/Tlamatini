/* Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1 */
// node --test Tests/test_chat_input_origin.cjs in a visible development console.
// Exercise the shipped composer and transports with synthetic transcripts, no microphone or network.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

function script(file, start, end) {
    const source = fs.readFileSync(path.join(__dirname, '../Tlamatini/agent/static/agent/js', file + '.js'), 'utf8');
    if (!start) return source;
    const from = source.indexOf(start);
    const to = end ? source.indexOf(end, from) : source.length;
    assert.ok(from >= 0 && to > from, file + ' must include ' + start);
    return source.slice(from, to);
}

function element() {
    const listeners = {};
    return {
        value: '', textContent: '', dataset: {}, style: { setProperty() {} },
        addEventListener(type, fn) { (listeners[type] ||= []).push(fn); },
        dispatchEvent(event) { for (const fn of listeners[event.type] || []) fn(event); },
        focus() {}, setSelectionRange(start, end) { this.selectionStart = start; this.selectionEnd = end; },
        closest: () => null, querySelector: () => ({}), querySelectorAll: () => [],
        append() {}, appendChild() {}, setAttribute() {},
    };
}

function composer() {
    const nodes = new Map();
    const get = id => {
        if (!nodes.has(id)) nodes.set(id, element());
        return nodes.get(id);
    };
    const frames = [];
    const form = get('chat-form');
    const input = get('chat-message-input');
    const send = get('chat-message-submit');
    const window = { ...element(), location: {}, crypto: { getRandomValues() {} } };
    const state = { connected: true, accept: true, mode: 'send' };
    let mic;
    class Socket {
        static OPEN = 1;
        constructor() { mic = this; this.readyState = 1; }
        send(frame) { this.request = JSON.parse(frame); }
        emit(data) { this.onmessage({ data: JSON.stringify(data) }); }
    }
    window.TLM_MIC = { snapshot: () => ({ mode: state.mode }), isOpen: () => false, applyMetadata() {} };
    const off = () => false;
    const ctx = vm.createContext({
        document: { ...element(), getElementById: get, createElement: element }, window,
        WebSocket: Socket, Event, CustomEvent: class { constructor(type) { this.type = type; } },
        MutationObserver: class { observe() {} }, performance: { now: () => 0 },
        sessionStorage: { setItem() {} }, console: { log() {} }, clearTimeout() {}, setTimeout() {},
        input, send, form, chatInput: input, chatSubmitButton: send, chatSocket: element(),
        isMultiTurnEnabled: off, isExecReportEnabled: off, isAcpxEnabled: off, isAskExecsEnabled: off,
        isStepByStepEnabled: off, multiTurnOn: off, disableControlsDuringOperation() {},
        chatHistory: [], historyIndex: 0, tempInput: '', inLongOperation: false, lapseLoadingContext: false,
        userCancelledRun: false, isChatSocketOpen: () => state.connected,
        sendChatSocketMessage(data) {
            if (!state.accept) return false;
            frames.push(JSON.parse(data));
            return true;
        },
        isLive: () => true, chatOpen: () => state.connected, chatReady: () => true,
        paint() {}, note() {}, stop() {}, startThinking() {}, T: {}, stats: { steers: 0 }, retryTimer: null,
    });
    vm.runInContext(script('agent_page_init', 'let replacingDraft', 'window.onload ='), ctx);
    vm.runInContext(script('agent_page_chat', 'let tempInputFromVoice'), ctx);
    vm.runInContext(script('chat_steering'), ctx);
    vm.runInContext(script('chat_dictation'), ctx);
    vm.runInContext(script('voice_mode', 'function deliver(text)', 'function plainText('), ctx);
    vm.runInContext(script('voice_mode', 'function steer(text)', 'function cancelRequest('), ctx);
    form.requestSubmit = () => form.onsubmit({ preventDefault() {} });
    mic.emit({ event: 'ready' });
    function dictate(text, mode = 'send') {
        state.mode = mode;
        get('chat-microphone').dispatchEvent(new Event('click'));
        mic.emit({ event: 'result', text, run_id: mic.request.run_id });
    }
    function edit(text, start = 0, end = input.value.length) {
        input.setSelectionRange(start, end);
        input.dispatchEvent(new Event('beforeinput'));
        input.value = input.value.slice(0, start) + text + input.value.slice(end);
        input.dispatchEvent(new Event('input'));
    }
    function key(key) { input.dispatchEvent({ type: 'keydown', key, preventDefault() {} }); }
    return { ctx, chat: window.TlamatiniChat, steering: window.TlamatiniSteering,
        frames, input, form, state, dictate, edit, key };
}

test('Mic auto-send uses the original text, leaves playback off and consumes origin once', () => {
    const { ctx, frames, dictate, edit, form } = composer();
    edit('Prefijo');
    dictate('¿Qué hora es?');
    edit('Prefijo\n¿Qué hora es?');
    form.requestSubmit();
    assert.deepEqual(frames.map(f => [f.message, f.voice_input, f.voice_mode]), [
        ['Prefijo\n¿Qué hora es?', true, false], ['Prefijo\n¿Qué hora es?', false, false],
    ]);
    assert.deepEqual(ctx.chatHistory, frames.map(f => f.message));
});

test('Mic draft survives an edit and a failed send, clearing or replacing it starts text', () => {
    const { frames, input, dictate, edit, form, state } = composer();
    dictate('hello', 'draft');
    edit('!', 5, 5);
    state.accept = false;
    form.requestSubmit();
    assert.equal(input.value, 'hello!');
    state.accept = true;
    form.requestSubmit();
    dictate('first', 'draft');
    edit('');
    edit('second');
    form.requestSubmit();
    dictate('old', 'draft');
    edit('new');
    form.requestSubmit();
    assert.deepEqual(frames.map(f => [f.message, f.voice_input]), [
        ['hello!', true], ['second', false], ['new', false],
    ]);
});

test('Talk preserves the pending draft, tracks failed delivery, and keeps playback independent', () => {
    const { ctx, frames, form, input, edit, state, dictate } = composer();
    edit('typed');
    ctx.deliver('hola');
    assert.equal(input.value, 'typed');
    form.dataset.voiceMode = 'true';
    form.requestSubmit();
    delete form.dataset.voiceMode;
    dictate('revisar', 'draft');
    ctx.deliver('otra pregunta');
    form.requestSubmit();
    state.accept = false;
    ctx.deliver('later');
    state.accept = true;
    form.requestSubmit();
    state.connected = false;
    ctx.deliver('offline');
    state.connected = true;
    form.requestSubmit();
    assert.deepEqual(frames.map(f => [f.message, f.voice_input, f.voice_mode]), [
        ['hola', true, true], ['typed', false, true], ['otra pregunta', true, true],
        ['revisar', true, false], ['later', true, false], ['offline', true, false],
    ]);
});

test('History recall and a canvas explanation do not inherit or consume a spoken draft', () => {
    const { frames, chat, form, input, edit, key, dictate, ctx } = composer();
    edit('previous');
    form.requestSubmit();
    dictate('pending', 'draft');
    input.setSelectionRange(0, 0);
    key('ArrowUp');
    assert.equal(input.value, 'previous');
    assert.equal(chat.voiceInput, false);
    key('ArrowDown');
    assert.equal(input.value, 'pending');
    chat.explainCanvas({ text: 'selection' });
    assert.equal(frames[1].type, 'canvas-explain');
    assert.equal(frames[1].voice_input, undefined);
    ctx.inLongOperation = false;
    form.requestSubmit();
    assert.equal(frames[2].voice_input, true);
});

test('Spoken steering preserves the typed draft, and returned speech can be retried', () => {
    const { ctx, steering, edit, frames, input } = composer();
    ctx.inLongOperation = true;
    ctx.send.textContent = 'Cancel';
    steering.openComposer();
    edit('draft');
    ctx.steer('follow up');
    assert.equal(input.value, 'draft');
    steering.sendFromInput();
    steering.onUpdate({ state: 'returned', steers: [{ text: 'follow up', voice_input: true }] });
    steering.sendFromInput();
    assert.deepEqual(frames.map(f => [f.type, f.message, f.voice_input]), [
        ['steer', 'follow up', true], ['steer', 'draft', false], ['steer', 'follow up', true],
    ]);
});
