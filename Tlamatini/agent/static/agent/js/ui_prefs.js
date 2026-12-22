// Tlamatini Author Banner — Angela López Mendoza · @angelahack1
/*
 * ui_prefs.js - every account keeps its own interface.
 *
 * Loaded first in the <head> of the chat, the Agentic Control Panel and the
 * Prompt Flow Panel, before every script that reads localStorage or
 * sessionStorage. It:
 *   1. puts the account's saved interface (the #tlm-ui-prefs-boot JSON the
 *      server renders) into the browser storage and removes every managed key
 *      the account has not saved, so each page opens exactly as the account
 *      left it, or with the defaults after a reset or a reinstall;
 *   2. watches every later change of a managed key and sends it to the
 *      server in small batches, keeping a journal so a change made just
 *      before the window closed is sent on the next visit;
 *   3. runs "Reset all interface settings" ([data-tlm-ui-reset-all]).
 * Fail-open: on any problem the page keeps working with the browser storage.
 * Server side: agent/ui_prefs.py.
 */
(function () {
    'use strict';

    let boot = null;
    try {
        const node = document.getElementById('tlm-ui-prefs-boot');
        boot = node ? JSON.parse(node.textContent || 'null') : null;
    } catch (_error) {
        boot = null;
    }
    if (!boot || !boot.user || !boot.managed || !window.Storage) return;

    const USER = String(boot.user);
    const INSTALL = String(boot.install || '');
    const TEXT = boot.text || {};
    const MANAGED = boot.managed;
    const LOCAL_KEYS = new Set(MANAGED.local || []);
    const SHARED_KEYS = new Set(MANAGED.local_shared || []);
    const PREFIXES = (MANAGED.local_prefixes || []).slice();
    const SESSION_KEYS = new Set(MANAGED.session || []);
    const OWNER_KEY = 'tlamatini.ui.owner';
    const JOURNAL_KEY = 'tlamatini.ui.unsaved.v1.' + USER;
    const SAVE_DELAY = 800;

    const proto = window.Storage.prototype;
    const nativeGet = proto.getItem;
    const nativeSet = proto.setItem;
    const nativeRemove = proto.removeItem;
    const nativeKey = proto.key;

    let local = null;
    let session = null;
    try { local = window.localStorage; } catch (_error) { local = null; }
    try { session = window.sessionStorage; } catch (_error) { session = null; }
    if (!local) return;

    const values = boot.values && typeof boot.values === 'object' ? boot.values : {};
    const stamps = boot.stamps && typeof boot.stamps === 'object' ? boot.stamps : {};
    const resetAt = Number(boot.reset_at) || 0;

    const pending = new Map();
    const unconfirmed = new Map();
    let timer = null;
    let inflight = null;
    let failures = 0;
    let stopped = false;
    let warned = false;
    let channel = null;

    function storeFor(area) {
        return area === 'session' ? session : local;
    }

    function areaOf(store) {
        if (store === local) return 'local';
        if (session && store === session) return 'session';
        return '';
    }

    function hasPrefix(key) {
        return PREFIXES.some(prefix => key.length > prefix.length && key.indexOf(prefix) === 0);
    }

    function isManaged(area, key) {
        if (typeof key !== 'string' || !key) return false;
        if (area === 'local') return LOCAL_KEYS.has(key) || hasPrefix(key);
        if (area === 'session') return SESSION_KEYS.has(key);
        return false;
    }

    function isShared(area, key) {
        return area === 'session' || SHARED_KEYS.has(key) || hasPrefix(key);
    }

    function read(area, key) {
        const store = storeFor(area);
        if (!store) return null;
        try { return nativeGet.call(store, key); } catch (_error) { return null; }
    }

    function write(area, key, value) {
        const store = storeFor(area);
        if (!store) return;
        try {
            if (value === null) nativeRemove.call(store, key);
            else nativeSet.call(store, key, value);
        } catch (_error) { /* full or blocked storage: the page still works */ }
    }

    function managedEntries() {
        const entries = [];
        ['local', 'session'].forEach(area => {
            const store = storeFor(area);
            if (!store) return;
            try {
                for (let index = 0; index < store.length; index += 1) {
                    const key = nativeKey.call(store, index);
                    if (key !== null && isManaged(area, key)) entries.push([area, key]);
                }
            } catch (_error) { /* nothing to list */ }
        });
        return entries;
    }

    function splitKey(fullKey) {
        const at = typeof fullKey === 'string' ? fullKey.indexOf(':') : -1;
        if (at < 1) return null;
        const area = fullKey.slice(0, at);
        const key = fullKey.slice(at + 1);
        return isManaged(area, key) ? [area, key] : null;
    }

    function writeJournal() {
        const merged = {};
        unconfirmed.forEach((entry, fullKey) => { merged[fullKey] = entry; });
        pending.forEach((entry, fullKey) => { merged[fullKey] = entry; });
        try {
            if (Object.keys(merged).length) nativeSet.call(local, JOURNAL_KEY, JSON.stringify({ install: INSTALL, changes: merged }));
            else nativeRemove.call(local, JOURNAL_KEY);
        } catch (_error) { /* the changes are still sent while the page is open */ }
    }

    function readJournal() {
        try {
            const parsed = JSON.parse(nativeGet.call(local, JOURNAL_KEY) || 'null');
            if (parsed && parsed.install === INSTALL && parsed.changes && typeof parsed.changes === 'object') return parsed.changes;
            nativeRemove.call(local, JOURNAL_KEY);
        } catch (_error) {
            try { nativeRemove.call(local, JOURNAL_KEY); } catch (_ignored) { /* nothing more to do */ }
        }
        return null;
    }

    function csrfToken() {
        const prefix = String(boot.csrf_cookie || 'csrftoken') + '=';
        const found = (document.cookie || '').split(';').map(part => part.trim()).find(part => part.indexOf(prefix) === 0);
        if (found) {
            try { return decodeURIComponent(found.slice(prefix.length)); } catch (_error) { return found.slice(prefix.length); }
        }
        return String(boot.csrf || '');
    }

    function post(url, payload, keepalive) {
        const body = JSON.stringify(payload);
        const headers = { 'Content-Type': 'application/json' };
        headers[String(boot.csrf_header || 'X-CSRFToken')] = csrfToken();
        return fetch(url, {
            method: 'POST',
            credentials: 'same-origin',
            redirect: 'manual',
            headers,
            body,
            keepalive: Boolean(keepalive) && body.length < 60000,
        });
    }

    async function messageOf(response, fallback) {
        if (!response || response.type === 'opaqueredirect') return fallback;
        try {
            const data = await response.json();
            return (data && data.message) || fallback;
        } catch (_error) {
            return fallback;
        }
    }

    function warn(message) {
        if (warned || !message) return;
        warned = true;
        try { console.warn('[UI-PREFS] ' + message); } catch (_error) { /* no console */ }
        if (typeof window.tlmAlert === 'function') {
            try { window.tlmAlert(message, TEXT.title || ''); } catch (_error) { /* the console keeps it */ }
        }
    }

    function settle(changes, requeue) {
        Object.keys(changes).forEach(fullKey => {
            if (unconfirmed.get(fullKey) === changes[fullKey]) unconfirmed.delete(fullKey);
            if (requeue && !pending.has(fullKey)) pending.set(fullKey, changes[fullKey]);
        });
        writeJournal();
    }

    function schedule(delay) {
        if (stopped) return;
        if (timer) clearTimeout(timer);
        timer = setTimeout(() => {
            timer = null;
            send(false);
        }, delay);
    }

    function send(keepalive) {
        if (stopped || inflight || !pending.size) return inflight;
        const changes = {};
        pending.forEach((entry, fullKey) => {
            changes[fullKey] = entry;
            unconfirmed.set(fullKey, entry);
        });
        pending.clear();
        writeJournal();
        const current = (async () => {
            let response;
            try {
                response = await post(boot.save_url, { user: USER, install: INSTALL, changes }, keepalive);
            } catch (_error) {
                response = null;
            }
            if (response && (response.type === 'opaqueredirect' || response.status === 401 || response.status === 403 || response.status === 409)) {
                stopped = true;
                settle(changes, true);
                warn(await messageOf(response, TEXT.other_account));
                return;
            }
            if (response && response.ok) {
                failures = 0;
                settle(changes, false);
                return;
            }
            if (response && (response.status === 400 || response.status === 413)) {
                settle(changes, false);
                warn(await messageOf(response, TEXT.too_much));
                return;
            }
            failures += 1;
            settle(changes, true);
        })();
        inflight = current;
        current.finally(() => {
            if (inflight === current) inflight = null;
            if (!stopped && pending.size) schedule(failures ? Math.min(30000, 500 * Math.pow(2, Math.min(failures, 6))) : SAVE_DELAY);
        });
        return current;
    }

    function record(area, key, value) {
        if (stopped) return;
        pending.set(area + ':' + key, [value, Date.now()]);
        writeJournal();
        schedule(SAVE_DELAY);
    }

    // Every page script keeps using localStorage/sessionStorage as before; the
    // managed keys are also copied to the account on the server.
    proto.setItem = function (key, value) {
        const area = areaOf(this);
        const name = String(key);
        const watched = Boolean(area) && isManaged(area, name);
        const before = watched ? read(area, name) : null;
        nativeSet.call(this, key, value);
        if (watched) {
            const after = String(value);
            if (after !== before) record(area, name, after);
        }
    };

    proto.removeItem = function (key) {
        const area = areaOf(this);
        const name = String(key);
        const watched = Boolean(area) && isManaged(area, name);
        const before = watched ? read(area, name) : null;
        nativeRemove.call(this, key);
        if (watched && before !== null) record(area, name, null);
    };

    function applyServer(saved) {
        managedEntries().forEach(([area, key]) => {
            if (!Object.prototype.hasOwnProperty.call(saved, area + ':' + key)) write(area, key, null);
        });
        Object.keys(saved).forEach(fullKey => {
            const parts = splitKey(fullKey);
            if (parts && typeof saved[fullKey] === 'string') write(parts[0], parts[1], saved[fullKey]);
        });
    }

    function adoptBrowserValues() {
        // First visit after updating to this version: keep what this browser
        // remembers. Shared keys are kept only when this account used them last.
        const owner = read('local', OWNER_KEY);
        const mine = !owner || owner === USER;
        const now = Date.now();
        managedEntries().forEach(([area, key]) => {
            if (!mine && isShared(area, key)) {
                write(area, key, null);
                return;
            }
            const value = read(area, key);
            if (value !== null) pending.set(area + ':' + key, [value, now]);
        });
    }

    function replayJournal() {
        const changes = readJournal();
        if (!changes) return;
        Object.keys(changes).forEach(fullKey => {
            const parts = splitKey(fullKey);
            const entry = changes[fullKey];
            if (!parts || !Array.isArray(entry) || entry.length !== 2) return;
            const value = entry[0];
            const stamp = Number(entry[1]) || 0;
            if (value !== null && typeof value !== 'string') return;
            if (stamp < resetAt || stamp < (Number(stamps[fullKey]) || 0)) return;
            write(parts[0], parts[1], value);
            pending.set(fullKey, [value, stamp]);
        });
    }

    try {
        if (boot.exists) applyServer(values);
        else if (boot.adopt) adoptBrowserValues();
        else applyServer({});
        replayJournal();
        write('local', OWNER_KEY, USER);
        writeJournal();
        if (pending.size) schedule(0);
    } catch (_error) { /* fail-open: the browser storage stays as it was */ }

    function flush() {
        if (timer) {
            clearTimeout(timer);
            timer = null;
        }
        if (!stopped && pending.size && !inflight) send(true);
        writeJournal();
    }

    window.addEventListener('pagehide', flush);
    document.addEventListener('visibilitychange', () => {
        if (document.visibilityState === 'hidden') flush();
    });

    try { channel = new BroadcastChannel('tlm-ui-prefs'); } catch (_error) { channel = null; }
    if (channel) {
        channel.onmessage = event => {
            const data = event && event.data;
            if (!data || data.type !== 'reset' || String(data.user) !== USER) return;
            // Another tab reset this account: do not send this tab's old values back.
            pending.clear();
            unconfirmed.clear();
            if (timer) {
                clearTimeout(timer);
                timer = null;
            }
            writeJournal();
        };
    }

    async function resetAll() {
        if (timer) {
            clearTimeout(timer);
            timer = null;
        }
        if (inflight) {
            try { await inflight; } catch (_error) { /* a failed save does not block the reset */ }
        }
        const kept = new Map(pending);
        const wasStopped = stopped;
        pending.clear();
        // Record and send nothing while the reset runs: what the server resets
        // (it also hides the account's terminals in every open page) must not
        // come back as a new change.
        stopped = true;
        let response;
        try {
            response = await post(boot.reset_url, { user: USER, install: INSTALL, t: Date.now() }, false);
        } catch (_error) {
            response = null;
        }
        if (!response || !response.ok) {
            stopped = wasStopped;
            kept.forEach((entry, fullKey) => {
                if (!pending.has(fullKey)) pending.set(fullKey, entry);
            });
            writeJournal();
            if (pending.size) schedule(SAVE_DELAY);
            throw new Error(await messageOf(response, TEXT.failed || ''));
        }
        pending.clear();
        unconfirmed.clear();
        try { nativeRemove.call(local, JOURNAL_KEY); } catch (_error) { /* nothing to remove */ }
        managedEntries().forEach(([area, key]) => write(area, key, null));
        if (channel) {
            try { channel.postMessage({ type: 'reset', user: USER }); } catch (_error) { /* other tabs keep theirs */ }
        }
    }

    document.addEventListener('click', event => {
        const target = event.target instanceof Element ? event.target.closest('[data-tlm-ui-reset-all]') : null;
        if (!target) return;
        event.preventDefault();
        if (typeof window.tlmConfirm !== 'function') return;
        Promise.resolve(window.tlmConfirm(TEXT.confirm || '', TEXT.detail || '', TEXT.title || '', {
            confirmLabel: TEXT.ok,
            cancelLabel: TEXT.cancel,
            danger: true,
            focusCancel: true,
        })).then(async confirmed => {
            if (!confirmed) return;
            try {
                await resetAll();
            } catch (error) {
                if (typeof window.tlmAlert === 'function') window.tlmAlert((error && error.message) || TEXT.failed || '', TEXT.title || '');
                return;
            }
            try {
                // Hide first: then every message the terminals send says "hidden", in any order.
                const terminals = window.TlamatiniTerminals;
                if (terminals && typeof terminals.setVisible === 'function') terminals.setVisible(false);
                if (terminals && typeof terminals.resetLayout === 'function') terminals.resetLayout();
            } catch (_error) { /* the reload shows the defaults anyway */ }
            setTimeout(() => window.location.reload(), 350);
        });
    });

    window.TlmUiPrefs = Object.freeze({ user: USER, flush, resetAll });
})();
