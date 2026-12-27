/* Tlamatini-Controller: the hands of the agent inside the chat page.
 *
 * The agent (or a chat request) asks the server for ONE action at a time; the server
 * passes it to this page over /ws/tlamatini-controller/ and this file does it with the
 * page's real controls: it ticks the real box, opens the real menu entry, fills the real
 * field and presses the real button. Every action reads the page again before it says
 * that it worked. See docs/tlamatini-controller.md.
 *
 * Rules that must stay:
 *   - one action at a time, in order;
 *   - a permission prompt (Ask Execs) is answered only by the person at the keyboard;
 *   - passwords, keys and tokens are never read aloud nor written;
 *   - what would end the answer being written waits until that answer is finished.
 */
(function () {
    'use strict';

    if (window.TlamatiniController) return;

    const SOCKET_PATH = '/ws/tlamatini-controller/';
    const PING_MS = 25000;
    const STATE_MS = 3000;
    const MAX_TEXT = 6000;
    const MAX_SELF_SENDS = 5;
    const DEFER_LIMIT_MS = 30 * 60 * 1000;

    // Every sentence this file says. The Spanish edition translates only this block.
    const SAY = {
        on: 'on',
        off: 'off',
        timeout: 'The page did not finish this step in time.',
        unknownAction: (action) => `This page does not know the action "${action}".`,
        ambiguous: (kind, name, labels) => `"${name}" matches more than one ${kind}: ${labels}. Say which one.`,
        notFound: (kind, name, labels) => `There is no ${kind} named "${name}" here. I can see: ${labels}.`,
        checkbox: 'checkbox',
        entry: 'menu entry',
        button: 'button',
        field: 'field',
        option: 'option',
        modelField: 'model setting',
        permission: 'A permission prompt is open. Only the person at the keyboard may answer it.',
        windowOpen: (title) => `The window "${title}" is open and may hold unsaved work. Save or close it first.`,
        sealed: (title) => `The window "${title}" cannot be closed right now.`,
        noDialog: 'No window is open.',
        closed: (title) => `I closed "${title}".`,
        already: (label, state) => `${label} was already ${state}.`,
        changed: (label, state) => `${label} is now ${state}.`,
        nextMessage: ' It counts from the next message.',
        isState: (label, state) => `${label} is ${state}.`,
        boxDisabled: (label) => `${label} cannot be changed right now.`,
        withMulti: ' I ticked Multi-Turn too, because that box only works with it.',
        deeds: {
            send_message: 'send the message', set_context: 'load the context', read_usage: 'read Usage',
            read_dialog: 'read the window', close_dialog: 'close the window', list_controls: 'read the controls',
            get_state: 'read the state of the page', wait_idle: 'wait',
        },
        buttonDisabled: (label) => `The button ${label} is greyed out: the page does not allow it right now.`,
        boxLocked: (label) => `${label} is locked for the model in use, so it did not change.`,
        boxStuck: (label) => `I clicked ${label}, but it did not change.`,
        boxHidden: (label) => `The checkbox "${label}" is in a window that is not open. Open that window first.`,
        entryDisabled: (label) => `"${label}" is switched off right now.`,
        menuOpened: (label) => `I opened the ${label} menu.`,
        opened: (label, title) => `I opened ${label}: "${title}".`,
        clicked: (label) => `I clicked ${label}.`,
        didNotOpen: (label) => `I clicked ${label}, but its window did not open.`,
        opensPage: (label) => `${label} was opened in a new browser tab. This chat page stays as it was, so there is nothing to close here.`,
        outsidePage: 'That link leaves Tlamatini, so a person has to open it.',
        needsPerson: (label) => `${label} opens a file picker, and the browser lets only a person open one. Click it yourself.`,
        windowsDialog: (label) => `${label} opened a Windows dialog on this computer. Choose there.`,
        leaving: 'I am logging out now.',
        pressed: (label) => `I pressed "${label}".`,
        useSend: 'An answer is being written. Use send_message instead of the Send button.',
        secret: (label) => `"${label}" is a private value. Only a person may type it.`,
        fieldSet: (label, value) => `${label} is now "${value}".`,
        fieldRefused: (label, value) => `${label} did not take that value; it shows "${value}".`,
        modelMissing: (value, names) => `${value} is not among the models that Ollama lists. Closest names: ${names}.`,
        modelAlready: (label, value) => `${label} already uses ${value}.`,
        modelSaved: (label, value) => `${label} now uses ${value}, saved in Config > Models. It starts after the next Reconnect.`,
        modelNotSaved: (label) => `The new value of ${label} was not saved.`,
        modelIs: (label, value) => `${label} uses ${value || '(nothing)'}.`,
        noSave: 'I could not find the Save button of this window.',
        usageHttp: (status) => `The Usage window could not load its data (HTTP ${status}).`,
        usageMissing: (reason) => `Ollama did not report the credits${reason ? `: ${reason}` : ''}.`,
        usage: (amount) => `Usage credits available: ${amount}.`,
        busyAnswer: 'My own answer is still being written; the steps after it wait by themselves.',
        idle: 'Nothing is running.',
        contextLoading: 'The context is still loading; it goes on by itself.',
        contextSet: (value) => `The context is ${value || 'loaded'}.`,
        contextRefused: 'The page did not start loading that context.',
        disconnected: 'The chat is not connected to the server.',
        contextName: 'Say directory, file or clear.',
        sent: 'I sent the message.',
        notSent: 'The message was not sent.',
        tooManySends: 'I already sent several messages in a row without a person writing. Please write the next one.',
        scheduled: (what) => `${what}: it runs as soon as this answer is finished.`,
        deferredFailed: (what, why) => `I could not do this after my answer: ${what}. ${why}`,
        gaveUp: 'I did not do the steps that were waiting: the answer never finished.',
        fields: 'Fields',
        buttons: 'Buttons',
        goOn: 'Continue',
        boxes: 'Checkboxes',
        menus: 'Menu entries',
        models: 'Model settings',
        hidden: '(private)',
        busy: 'An answer is being written.',
        openWindow: (title) => `Open window: "${title}".`,
        context: (text) => `Context: ${text}.`,
    };

    // Toolbar boxes: [name used in conditions, other names people say]. Any other box is
    // found by its own label, so a new one needs no change here.
    const BOXES = {
        'multi-turn-enabled': ['multi_turn', 'multiturn', 'multiturno'],
        'exec-report-enabled': ['exec_report', 'execreport', 'executionreport', 'reportedeejecucion'],
        'acpx-enabled': ['acpx', 'acpx'],
        'ask-execs-enabled': ['ask_execs', 'askexecs', 'askexec', 'askexecutions'],
        'step-by-step-enabled': ['step_by_step', 'stepbystep', 'pasoapaso'],
        'compact-mode-enabled': ['compact_mode', 'compactmode', 'compact', 'modocompacto'],
        'self-modify-enabled': ['self_modify', 'selfmodify', 'automodificacion'],
        'internetEnabled': ['internet', 'internet', 'internetcontext', 'addinternetcontext',
            'contextodeinternet', 'agregarcontextodeinternet'],
        'interactor-access': ['live_editor', 'liveeditor', 'editorenvivo', 'interactor'],
    };

    // Entries that open a window of the page: no window means that the click failed.
    // Their answer is a notice of the page, not a dialog.
    const ANSWERS_WITH_NOTICE = new Set(['reload-skill-registry']);
    const BAD_NOTICE = /\b(fail|error|could not|cannot|unable|fall[oó]|no se pud)/i;
    const OPENS_WINDOW = new Set([
        'set-omissions', 'browse-skills', 'configure-skills', 'skills-diagnostics', 'external-mcps',
        'enable-mcps', 'enable-agents', 'config-models', 'config-urls', 'config-contacts',
        'access-keys-wizard', 'config-interaction', 'config-voice', 'config-mic', 'config-voice-mode',
        'backup-database', 'set-database', 'about-button', 'usage-button', 'check-updates-button',
    ]);
    // Entries that would cut or disturb the answer being written.
    const NEEDS_MULTI_TURN = new Set(['exec-report-enabled', 'ask-execs-enabled']);
    const AFTER_ANSWER = new Set([
        're-connect-button', 'logout-button', 'set-dir-context', 'set-file-context', 'clear-context',
        'view-context-dir-in-canvas', 'views-reset-all',
    ]);
    const NEEDS_PERSON = new Set(['open-button', 'set-file-context']);
    const WINDOWS_DIALOG = new Set(['save-as-button', 'set-dir-context']);
    // The server refuses to change these two while it writes an answer.
    const SERVER_BOXES = new Set(['compact-mode-enabled', 'self-modify-enabled']);
    const CUTS_ANSWER = /clean|reconnect|logout|drop-btn|reset-all/i;
    const READS = new Set(['get_checkbox', 'get_model', 'read_usage', 'read_dialog', 'get_state', 'list_controls']);
    const SECRET = /pass(word|code|phrase)|contrase|secret|credential|credencial|api.?key|access.?key|clave|token(?!s)/i;

    class Stop extends Error {
        constructor(code, message) {
            super(message);
            this.code = code;
        }
    }

    // ── Small helpers ───────────────────────────────────────────────────
    const plain = (text) => String(text ?? '').normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
    const squash = (text) => plain(text).replace(/[^a-z0-9]+/g, '');
    const slug = (text) => plain(text).replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '');
    const cut = (text, size) => (text.length > size ? `${text.slice(0, size - 1)}…` : text);
    const list = (labels) => cut([...new Set(labels.filter(Boolean))].join(', ') || '-', 900);

    function visible(element) {
        if (!element || !element.isConnected || element.getClientRects().length === 0) return false;
        return getComputedStyle(element).visibility !== 'hidden';
    }

    function words(element) {
        if (!element) return '';
        const copy = element.cloneNode(true);
        copy.querySelectorAll('.tlm-cost, script, style, kbd, input, select, textarea').forEach((node) => node.remove());
        return copy.textContent.replace(/\s+/g, ' ').trim();
    }

    function labelOf(control) {
        const own = control.getAttribute('aria-label');
        if (own) return own.trim();
        const label = control.labels?.[0] || control.closest('label');
        const text = words(label) || words(control.closest('li, tr'));
        return cut(text || control.title || control.placeholder || control.name || control.id || '', 120);
    }

    /** The name as given, and without words such as "checkbox" or "button". */
    function variants(name) {
        const short = plain(name).replace(
            /\b(check ?box|box|casilla|toggle|switch|button|boton|menu|entry|entrada|option|opcion|dialog|window|ventana|model|modelo|the|el|la|your|tu)\b/g, ' ');
        return [...new Set([squash(name), squash(short)])].filter((word) => word.length > 1);
    }

    const isNamed = (keys, name) => keys.some((key) => key && variants(name).includes(squash(key)));

    /** One item for a name: the exact label first, then a beginning, then a part.
     *  With `whole`, a shorter label never answers a longer name ("Clear" is not "Clear history"). */
    function pick(items, name, keysOf, kind, whole = false) {
        const rows = items.map((item) => {
            const labels = keysOf(item).filter(Boolean);
            return { item, label: labels[0], keys: labels.map(squash).filter(Boolean) };
        });
        const tests = [
            (key, word) => key === word,
            (key, word) => key.startsWith(word) || (!whole && key.length > 3 && word.startsWith(key)),
            (key, word) => key.includes(word),
        ];
        let several = null;
        for (const test of tests) {
            for (const word of variants(name)) {
                const hits = rows.filter((row) => row.keys.some((key) => test(key, word)));
                if (hits.length === 1) return hits[0].item;
                if (hits.length > 1) several = several || hits;
            }
        }
        if (several) throw new Stop('refused', SAY.ambiguous(kind, name, list(several.map((row) => row.label))));
        throw new Stop('not_found', SAY.notFound(kind, name, list(rows.map((row) => row.label))));
    }

    // Timers of a hidden tab may fire once a minute; a worker's do not.
    let clock = null;
    let clockTried = false;
    let clockId = 0;
    const clockWaits = new Map();

    function startClock() {
        clockTried = true;
        try {
            const source = 'onmessage=(event)=>setTimeout(()=>postMessage(event.data.id),event.data.ms)';
            clock = new Worker(URL.createObjectURL(new Blob([source], { type: 'text/javascript' })));
            clock.onmessage = (event) => {
                const done = clockWaits.get(event.data);
                clockWaits.delete(event.data);
                if (done) done();
            };
            clock.onerror = () => {
                clock = null;
                clockWaits.forEach((done) => done());
                clockWaits.clear();
            };
        } catch {
            clock = null;
        }
    }

    function sleep(ms) {
        if (!clockTried) startClock();
        return new Promise((resolve) => {
            if (!clock) {
                setTimeout(resolve, ms);
                return;
            }
            clockId += 1;
            clockWaits.set(clockId, resolve);
            clock.postMessage({ id: clockId, ms });
        });
    }

    /** Wait until check() gives a value: null after limitMs, an error at the deadline. */
    async function until(check, ctx, limitMs = Infinity, stepMs = 80) {
        const end = performance.now() + limitMs;
        for (;;) {
            const value = await check();
            if (value) return value;
            const now = performance.now();
            if (now >= ctx.deadline) throw new Stop('timeout', SAY.timeout);
            if (now >= end) return null;
            await sleep(stepMs);
        }
    }

    function busy() {
        try {
            return inLongOperation === true || lapseLoadingContext === true;
        } catch {
            return false;
        }
    }

    async function idle(ctx) {
        for (;;) {
            await until(() => !busy(), ctx);
            await sleep(400);
            if (!busy()) return;
        }
    }

    // ── Windows (dialogs) ───────────────────────────────────────────────
    const mine = new WeakSet();
    const topDialog = () => window.TlamatiniDialogPolicy?.topmostOpenDialog?.() || null;

    function titleOf(dialog) {
        const heading = dialog.querySelector('.ui-dialog-title, .modal-title, h1, h2, h3');
        return cut(words(heading) || dialog.getAttribute('aria-label') || dialog.id || '-', 120);
    }

    const isPermission = (dialog) => Boolean(
        dialog.querySelector('#exec-perm-toolname, [class*="exec-perm-"]') || /exec-perm/.test(dialog.className));

    function guardPermission(dialog) {
        if (dialog && isPermission(dialog)) throw new Stop('operator_required', SAY.permission);
    }

    function hasEdits(dialog) {
        return [...dialog.querySelectorAll('input, textarea')].some((field) =>
            visible(field) && !['checkbox', 'radio', 'button', 'submit', 'hidden', 'search'].includes(field.type)
            && field.value !== field.defaultValue);
    }

    async function dismiss(dialog) {
        window.TlamatiniDialogPolicy.dismissTopDialog();
        await sleep(200);
        if (topDialog() === dialog) throw new Stop('refused', SAY.sealed(titleOf(dialog)));
    }

    /** Close what this file opened; never a person's window with something written in it. */
    async function clearWay() {
        for (let turn = 0; turn < 6; turn += 1) {
            const dialog = topDialog();
            if (!dialog) return;
            guardPermission(dialog);
            if (!mine.has(dialog) && hasEdits(dialog)) {
                throw new Stop('operator_required', SAY.windowOpen(titleOf(dialog)));
            }
            await dismiss(dialog);
        }
    }

    const isSecret = (field) => field.type === 'password'
        || SECRET.test(`${field.id} ${field.name || ''} ${field.getAttribute('data-config-key') || ''} ${labelOf(field)}`);

    function shown(field) {
        if (isSecret(field)) return SAY.hidden;
        if (field.type === 'checkbox' || field.type === 'radio') return field.checked ? SAY.on : SAY.off;
        if (field.tagName === 'SELECT') return field.selectedOptions[0]?.textContent.trim() || '';
        return cut(field.value, 200);
    }

    const BUTTONS = 'button, [role="button"], [role="tab"], a[href], summary, input[type="submit"], input[type="button"]';
    const buttonsOf = (scope) => [...scope.querySelectorAll(BUTTONS)].filter((button) => visible(button) && !button.disabled);
    // Buttons of the page itself, greyed ones too; not the menus and not the cards of the chat.
    const pageButtons = () => [...document.querySelectorAll(BUTTONS)]
        .filter((button) => visible(button) && !button.closest('nav, #chat-log'));
    const buttonKeys = (button) => [
        words(button) || button.value, button.getAttribute('aria-label'), button.title, button.id];

    function describeDialog(dialog) {
        const fields = [...dialog.querySelectorAll('input, textarea, select')]
            .filter((field) => !['hidden', 'button', 'submit'].includes(field.type))
            .map((field) => `${labelOf(field)}: ${shown(field)}`);
        const parts = [cut((dialog.innerText || '').replace(/\n{2,}/g, '\n').trim(), MAX_TEXT / 2)];
        if (fields.length) parts.push(`${SAY.fields}:\n${cut(fields.join('\n'), MAX_TEXT / 3)}`);
        parts.push(`${SAY.buttons}: ${list(buttonsOf(dialog).map((button) => buttonKeys(button).find(Boolean)))}`);
        return cut(parts.join('\n\n'), MAX_TEXT);
    }

    // ── Showing the person what is being touched ────────────────────────
    function flash(element) {
        if (!element) return;
        if (!document.getElementById('tlm-controller-style')) {
            const style = document.createElement('style');
            style.id = 'tlm-controller-style';
            style.textContent = '.tlm-controller-touch{outline:3px solid #d4af37 !important;outline-offset:2px;'
                + 'box-shadow:0 0 16px #ffd54a !important}';
            document.head.append(style);
        }
        element.classList.add('tlm-controller-touch');
        sleep(900).then(() => element.classList.remove('tlm-controller-touch'));
    }

    // ── Checkboxes ──────────────────────────────────────────────────────
    const stateOf = (box) => (box.matches('input') ? box.checked : box.getAttribute('aria-checked') === 'true');
    const wordOf = (state) => (state ? 'on' : 'off');
    const boxKeys = (box) => [labelOf(box) || words(box), ...(BOXES[box.id] || []), box.id.replace(/-?enabled$/i, '')];

    function boxesHere() {
        const dialog = topDialog();
        const all = [...document.querySelectorAll('input[type="checkbox"], [role="menuitemcheckbox"], [role="switch"]')];
        const usable = all.filter((box) => dialog?.contains(box) || BOXES[box.id] || visible(box)
            || box.getAttribute('role') === 'menuitemcheckbox');
        return { all, usable, inside: usable.filter((box) => dialog?.contains(box)) };
    }

    function findBox(name) {
        const { all, usable, inside } = boxesHere();
        if (inside.length) {
            try {
                return pick(inside, name, boxKeys, SAY.checkbox);
            } catch (error) {
                if (error.code !== 'not_found') throw error;
            }
        }
        try {
            return pick(usable, name, boxKeys, SAY.checkbox);
        } catch (error) {
            if (error.code !== 'not_found') throw error;
            const closed = all.filter((box) => !usable.includes(box))
                .find((box) => boxKeys(box).some((key) => key && variants(name).includes(squash(key))));
            if (closed) throw new Stop('not_found', SAY.boxHidden(labelOf(closed)));
            throw error;
        }
    }

    function boxReceipt(box, asked, message) {
        const state = wordOf(stateOf(box));
        const variables = { [`checkbox.${BOXES[box.id]?.[0] || slug(labelOf(box))}`]: state };
        if (slug(asked)) variables[`checkbox.${slug(asked)}`] = state;
        return { ok: true, name: labelOf(box) || words(box), value: state, variables, message };
    }

    /** Exec report and Ask Execs are greyed while Multi-Turn is off. To change one, tick Multi-Turn first,
     *  and untick it again when the box only had to be switched off. Returns null when that is not the reason. */
    async function throughMultiTurn(box, want, command, ctx) {
        const multi = document.getElementById('multi-turn-enabled');
        if (!NEEDS_MULTI_TURN.has(box.id) || !multi || multi.checked || multi.disabled) return null;
        const flip = async () => {
            flash(multi.closest('label') || multi);
            await sleep(250);
            multi.click();
            await sleep(300);
        };
        await flip();
        if (box.disabled) {
            await flip();
            return null;
        }
        try {
            const receipt = await setCheckbox(command, ctx);
            if (want) receipt.message += SAY.withMulti;
            return receipt;
        } finally {
            if (!want && multi.checked) await flip();
        }
    }

    async function setCheckbox(command, ctx) {
        let box = findBox(command.name);
        const label = labelOf(box) || words(box);
        const asked = plain(command.value);
        const want = asked === 'toggle' ? !stateOf(box) : asked === 'on';
        const state = want ? SAY.on : SAY.off;
        if (stateOf(box) === want) return boxReceipt(box, command.name, SAY.already(label, state));
        guardPermission(topDialog());
        if (box.disabled || box.getAttribute('aria-disabled') === 'true') {
            const receipt = await throughMultiTurn(box, want, { ...command, value: want ? 'on' : 'off' }, ctx);
            if (receipt) return receipt;
            const locked = box.closest('.compact-locked');
            throw new Stop('refused', locked ? SAY.boxLocked(label) : SAY.boxDisabled(label));
        }
        const before = topDialog();
        flash(box.closest('label') || box);
        await sleep(250);
        box.click();
        const start = performance.now();
        let since = 0;
        const end = await until(() => {
            if (!box.isConnected) box = findBox(command.name);
            const now = performance.now();
            if (stateOf(box) === want) {
                since = since || now;
                return now - since >= 450 ? 'done' : null;
            }
            since = 0;
            const dialog = topDialog();
            return dialog && dialog !== before && now - start > 900 ? 'window' : null;
        }, ctx, 8000);
        if (end === 'done') {
            const later = BOXES[box.id] && busy() ? SAY.nextMessage : '';
            return boxReceipt(box, command.name, SAY.changed(label, state) + later);
        }
        if (end === 'window') {
            guardPermission(topDialog());
            await dismiss(topDialog());
            throw new Stop('refused', SAY.boxLocked(label));
        }
        throw new Stop('failed', SAY.boxStuck(label));
    }

    async function getCheckbox(command) {
        const box = findBox(command.name);
        return boxReceipt(box, command.name, SAY.isState(labelOf(box) || words(box), stateOf(box) ? SAY.on : SAY.off));
    }

    // ── Menus ───────────────────────────────────────────────────────────
    const TOGGLE = '[data-bs-toggle="dropdown"], [data-long-op-bs-toggle], .dropdown-toggle';

    function entries() {
        return [...document.querySelectorAll('nav a, nav button')]
            .filter((element) => !element.matches('.navbar-brand, .navbar-toggler'))
            .map((element) => {
                const isMenu = element.matches(TOGGLE);
                const toggle = isMenu ? element : element.closest('.dropdown')?.querySelector(TOGGLE) || null;
                return { element, toggle, isMenu, label: words(element) || labelOf(element), id: element.id };
            })
            .filter((entry) => entry.label || entry.id);
    }

    const entryKeys = (entry) => [entry.label, entry.id, entry.id.replace(/-(menu-)?button$/, '')];

    function findEntry(name) {
        const all = entries();
        const leaves = all.filter((entry) => !entry.isMenu);
        const menus = all.filter((entry) => entry.isMenu);
        const inside = (menuName, leafName) => {
            const menu = pick(menus, menuName, entryKeys, SAY.entry);
            return pick(leaves.filter((entry) => entry.toggle === menu.element), leafName, entryKeys, SAY.entry);
        };
        const parts = String(name).split(/\s*(?:>|▸|→|»|\/)\s*/).filter(Boolean);
        if (parts.length > 1) return inside(parts[parts.length - 2], parts[parts.length - 1]);
        let missing;
        for (const group of [leaves, menus]) {
            try {
                return pick(group, name, entryKeys, SAY.entry);
            } catch (error) {
                if (error.code !== 'not_found') throw error;
                missing = missing || error;
            }
        }
        const phrase = /^(.+?)\s+(?:of|in|from|de|del|en)\s+(?:the |your |el |la |tu )?(.+)$/i.exec(String(name).trim());
        if (phrase) return inside(phrase[2], phrase[1]);
        throw missing;
    }

    function menuBox(entry, open) {
        if (!entry.toggle || !window.bootstrap?.Dropdown) return;
        try {
            const box = window.bootstrap.Dropdown.getOrCreateInstance(entry.toggle);
            if (open) box.show();
            else box.hide();
        } catch { /* The menu picture is only for the person watching. */ }
    }

    const switchedOff = (element) => element.disabled === true || element.getAttribute('aria-disabled') === 'true'
        || element.classList.contains('disabled');

    async function clickEntry(entry, ctx) {
        const { element, label } = entry;
        // Some entries open only when their data has arrived, as Usage does right after the page loads.
        if (switchedOff(element) && !busy()) await until(() => busy() || !switchedOff(element), ctx, 15000);
        if (switchedOff(element) && !busy()) throw new Stop('refused', SAY.entryDisabled(label));
        const before = topDialog();
        menuBox(entry, true);
        flash(element);
        await sleep(350);
        const wasDisabled = element.disabled === true;
        if (wasDisabled) element.disabled = false;
        try {
            element.click();
        } finally {
            if (wasDisabled && busy()) element.disabled = true;
            menuBox(entry, false);
        }
        const wait = OPENS_WINDOW.has(entry.id) || ANSWERS_WITH_NOTICE.has(entry.id) ? 15000 : 1200;
        const dialog = await until(() => {
            if (ctx.alerts.length) return 'alert';
            const top = topDialog();
            return top && top !== before ? top : null;
        }, ctx, wait);
        if (dialog === 'alert') {
            const notice = ctx.alerts.join(' ');
            if (!ANSWERS_WITH_NOTICE.has(entry.id) || BAD_NOTICE.test(notice)) throw new Stop('failed', notice);
            ctx.notice = notice;
            return null;
        }
        if (dialog) mine.add(dialog);
        else if (OPENS_WINDOW.has(entry.id)) throw new Stop('failed', SAY.didNotOpen(label));
        return dialog;
    }

    function pageOf(link) {
        const target = new URL(link.href, location.href);
        if (target.origin !== location.origin) throw new Stop('operator_required', SAY.outsidePage);
        return target.pathname + target.search;
    }

    async function openMenu(command, ctx) {
        const entry = command.entry || findEntry(command.name);
        const { element, id, label } = entry;
        if (entry.isMenu) {
            await clearWay();
            menuBox(entry, true);
            flash(element);
            const inside = entries().filter((other) => !other.isMenu && other.toggle === element);
            return { ok: true, name: label, message: SAY.menuOpened(label), detail: list(inside.map((other) => other.label)) };
        }
        if (element.matches('a[target="_blank"]')) {
            menuBox(entry, true);
            flash(element);
            await sleep(500);
            menuBox(entry, false);
            return { ok: true, name: label, message: SAY.opensPage(label), open_url: pageOf(element) };
        }
        if (AFTER_ANSWER.has(id)) await idle(ctx);
        await clearWay();
        if (NEEDS_PERSON.has(id) && !navigator.userActivation?.isActive) {
            flash(element);
            throw new Stop('operator_required', SAY.needsPerson(label));
        }
        if (id === 'logout-button') {
            sleep(800).then(() => element.click());
            return { ok: true, name: label, scheduled: true, message: SAY.leaving };
        }
        const dialog = await clickEntry(entry, ctx);
        if (dialog) {
            await sleep(300);
            return { ok: true, name: label, value: titleOf(dialog), message: SAY.opened(label, titleOf(dialog)), detail: describeDialog(dialog) };
        }
        const role = element.getAttribute('role') === 'menuitemcheckbox';
        const message = ctx.notice ? ctx.notice : WINDOWS_DIALOG.has(id) ? SAY.windowsDialog(label)
            : role ? SAY.changed(label, stateOf(element) ? SAY.on : SAY.off) : SAY.clicked(label);
        return { ok: true, name: label, value: role ? wordOf(stateOf(element)) : '', message };
    }

    // ── Buttons and fields ──────────────────────────────────────────────
    function findButton(name) {
        const dialog = topDialog();
        guardPermission(dialog);
        if (dialog) return pick(buttonsOf(dialog), name, buttonKeys, SAY.button);
        const all = pageButtons();
        // "Canvas" is the entry of the Views menu, not one of the buttons whose tips mention the canvas.
        if (!all.some((button) => isNamed(buttonKeys(button), name))
            && entries().some((entry) => !entry.isMenu && isNamed(entryKeys(entry), name))) {
            throw new Stop('not_found', SAY.notFound(SAY.button, name, list(all.map((button) => buttonKeys(button).find(Boolean)))));
        }
        const cards = buttonsOf(document).filter((button) => button.closest('#chat-log'));
        return pick([...all, ...cards], name, buttonKeys, SAY.button, true);
    }

    async function press(command, ctx) {
        let button;
        try {
            button = findButton(command.name);
        } catch (error) {
            if (error.code !== 'not_found') throw error;
            const dialog = topDialog();
            if (!dialog) return openMenu(command, ctx);
            const radios = [...dialog.querySelectorAll('input[type="radio"]')].filter((item) => !item.disabled);
            if (!optionNamed(radios, command.name, 'on')) throw error;
            return setField({ ...command, value: 'on' });
        }
        const label = buttonKeys(button).find(Boolean);
        if (button.id === 'chat-message-submit' && busy()) throw new Stop('refused', SAY.useSend);
        if (button.disabled && busy()) await idle(ctx);
        if (button.disabled) throw new Stop('refused', SAY.buttonDisabled(label));
        if (button.matches('a[target="_blank"]')) {
            return { ok: true, name: label, message: SAY.opensPage(label), open_url: pageOf(button) };
        }
        const before = topDialog();
        flash(button);
        await sleep(300);
        button.click();
        await sleep(700);
        if (ctx.alerts.length) throw new Stop('failed', ctx.alerts.join(' '));
        const after = topDialog();
        if (after && after !== before) mine.add(after);
        const result = { ok: true, name: label, message: SAY.pressed(label) };
        if (after && after !== before) result.detail = describeDialog(after);
        return result;
    }

    function put(field, value) {
        field.focus({ preventScroll: true });
        field.value = value;
        field.dispatchEvent(new Event('input', { bubbles: true }));
        field.dispatchEvent(new Event('change', { bubbles: true }));
    }

    /** "Patient = on" names the option itself, not the group that it belongs to. */
    function optionNamed(radios, name, value) {
        if (!['', 'on', 'true', 'yes', 'si', plain(name)].includes(plain(value))) return null;
        try {
            return pick(radios, name, (item) => [labelOf(item), item.value], SAY.option);
        } catch {
            return null;
        }
    }

    async function setField(command) {
        const dialog = topDialog();
        guardPermission(dialog);
        const scope = dialog || document;
        const every = [...scope.querySelectorAll('input, textarea, select')].filter((field) =>
            !['hidden', 'checkbox', 'button', 'submit', 'file', 'image'].includes(field.type)
            && (dialog || visible(field)) && !field.disabled);
        const fields = every.filter((field) => field.type !== 'radio');
        const value = String(command.value ?? '');
        let field;
        try {
            field = pick(fields, command.name, (item) => [
                labelOf(item), item.getAttribute('data-config-key'), item.name, item.id, item.placeholder], SAY.field);
        } catch (error) {
            const radios = every.filter((item) => item.type === 'radio');
            if (error.code !== 'not_found' || !radios.length) throw error;
            const radio = optionNamed(radios, command.name, value)
                || pick(radios, value, (item) => [labelOf(item), item.value], SAY.option);
            flash(radio.closest('label') || radio);
            radio.click();
            return { ok: true, name: labelOf(radio), value: radio.value, message: SAY.fieldSet(command.name, labelOf(radio)) };
        }
        const label = labelOf(field) || field.id;
        if (isSecret(field)) throw new Stop('operator_required', SAY.secret(label));
        let wanted = value;
        if (field.tagName === 'SELECT') {
            wanted = pick([...field.options], value, (option) => [option.textContent.trim(), option.value], SAY.option).value;
        }
        flash(field);
        put(field, wanted);
        await sleep(150);
        const same = field.value === wanted || (wanted.trim() !== '' && Number(field.value) === Number(wanted));
        if (!same) throw new Stop('refused', SAY.fieldRefused(label, field.value));
        return { ok: true, name: label, value: shown(field), message: SAY.fieldSet(label, shown(field)) };
    }

    async function readDialog() {
        const dialog = topDialog();
        if (!dialog) return { ok: true, value: '', message: SAY.noDialog };
        return { ok: true, value: titleOf(dialog), message: SAY.openWindow(titleOf(dialog)), detail: describeDialog(dialog) };
    }

    async function closeDialog() {
        const dialog = topDialog();
        if (!dialog) return { ok: true, message: SAY.noDialog };
        guardPermission(dialog);
        const title = titleOf(dialog);
        await dismiss(dialog);
        return { ok: true, value: title, message: SAY.closed(title) };
    }

    // ── Config > Models ─────────────────────────────────────────────────
    const modelKeys = (item) => [item.label, item.key];

    async function modelSetting(name) {
        const values = await _loadConfigSectionValues('models');
        const setting = pick([..._modelSettingsFields], name, modelKeys, SAY.modelField);
        return { setting, value: String(values[setting.key] ?? '') };
    }

    function modelReceipt(setting, asked, value, message) {
        const variables = { [`model.${slug(setting.label)}`]: value, [`model.${slug(setting.key)}`]: value };
        if (slug(asked)) variables[`model.${slug(asked)}`] = value;
        return { ok: true, name: setting.label, value, variables, message };
    }

    async function getModel(command) {
        const { setting, value } = await modelSetting(command.name);
        return modelReceipt(setting, command.name, value, SAY.modelIs(setting.label, value));
    }

    async function catalogName(setting, value) {
        if (setting.kind && !/ollama/i.test(setting.kind)) return value;
        const names = await listOllamaModels({ silent: true });
        if (!names || !names.length) return value;
        const wanted = value.toLowerCase();
        const hit = names.find((name) => name.toLowerCase() === wanted)
            || names.find((name) => name.toLowerCase() === `${wanted}:latest`);
        if (hit) return hit;
        // A spoken name has no colon, dash or dot: "Gemma 4 Cloud" is gemma4:cloud.
        // Speech recognition also writes the last word "cloud" as "Cloth", "Claude" or "crowd".
        const heard = value.replace(/[\s:.-]*\b(?:cloth|clothes|clouds|clout|claude|clod|clown|crowd|loud|nube)\W*$/i, ' cloud');
        for (const said of [value, heard]) {
            const spoken = names.filter((name) => [squash(said), `${squash(said)}latest`].includes(squash(name)));
            if (spoken.length === 1) return spoken[0];
        }
        const stem = wanted.split(/[:\-.]/)[0];
        const near = names.filter((name) => name.toLowerCase().includes(stem));
        throw new Stop('not_found', SAY.modelMissing(value, list((near.length ? near : names).slice(0, 12))));
    }

    async function setModel(command, ctx) {
        const current = await modelSetting(command.name);
        const { setting } = current;
        const value = await catalogName(setting, String(command.value ?? '').trim());
        if (current.value === value) {
            return modelReceipt(setting, command.name, value, SAY.modelAlready(setting.label, value));
        }
        await clearWay();
        const entry = entries().find((item) => item.id === 'config-models');
        const dialog = await clickEntry(entry, ctx);
        const field = await until(() => dialog.querySelector(`[data-config-key="${CSS.escape(setting.key)}"]`), ctx, 5000);
        if (!field) throw new Stop('failed', SAY.modelNotSaved(setting.label));
        await sleep(400);
        field.scrollIntoView({ block: 'center' });
        flash(field);
        put(field, value);
        await sleep(500);
        const save = buttonsOf(dialog).find((button) => ['save', 'guardar'].includes(squash(words(button))));
        if (!save) throw new Stop('failed', SAY.noSave);
        flash(save);
        await sleep(250);
        save.click();
        const end = await until(() => (ctx.alerts.length ? 'alert' : topDialog() !== dialog && 'closed'), ctx, 30000);
        if (end === 'alert') {
            await dismiss(dialog).catch(() => {});
            throw new Stop('failed', ctx.alerts.join(' '));
        }
        const saved = end && (await modelSetting(setting.key)).value;
        if (saved !== value) throw new Stop('failed', SAY.modelNotSaved(setting.label));
        // The tuning window and the reconnect notice follow the save; they only inform.
        await until(() => topDialog(), ctx, 2500);
        await sleep(1500);
        for (let turn = 0; turn < 3 && topDialog(); turn += 1) {
            guardPermission(topDialog());
            window.TlamatiniDialogPolicy.dismissTopDialog();
            await sleep(450);
        }
        return modelReceipt(setting, command.name, value, SAY.modelSaved(setting.label, value));
    }

    // ── About > Usage ───────────────────────────────────────────────────
    async function readUsage(command, ctx) {
        await clearWay();
        const entry = entries().find((item) => item.id === 'usage-button');
        const dialog = await clickEntry(entry, ctx);
        try {
            const url = `${document.getElementById('usage-overlay')?.dataset.url || '/agent/usage/'}?range=7d`;
            let data = null;
            const balance = await until(async () => {
                const response = await fetch(url, { credentials: 'same-origin', headers: { Accept: 'application/json' } });
                if (!response.ok) throw new Stop('failed', SAY.usageHttp(response.status));
                data = await response.json();
                const found = data?.provider?.balance?.data;
                return found && found.kind ? found : null;
            }, ctx, 25000, 1500);
            if (!balance) {
                const problem = data?.provider?.balance || {};
                throw new Stop('unavailable', SAY.usageMissing(problem.message || problem.error || problem.status || ''));
            }
            const variables = { 'usage.kind': balance.kind };
            ['remaining', 'monthly_remaining', 'purchased', 'allowance', 'used', 'percent'].forEach((key) => {
                const number = Number(balance[key]);
                if (balance[key] !== null && balance[key] !== undefined && Number.isFinite(number)) variables[`usage.${key}`] = number;
            });
            const amount = [variables['usage.remaining'], variables['usage.monthly_remaining'], variables['usage.purchased']]
                .find((number) => number !== undefined);
            if (amount === undefined) throw new Stop('unavailable', SAY.usageMissing(''));
            variables['usage.credits_available'] = amount;
            await sleep(1200);
            const detail = Object.entries(variables).map(([key, value]) => `${key}: ${value}`).join('\n');
            return { ok: true, value: amount, variables, message: SAY.usage(amount), detail };
        } finally {
            if (topDialog() === dialog) await dismiss(dialog).catch(() => {});
        }
    }

    // ── The chat itself ─────────────────────────────────────────────────
    const contextText = () => words(document.getElementById('contextInfo'));

    function lastAnswer() {
        const cards = document.querySelectorAll('#chat-log .bot-message .message-content');
        return cut((cards[cards.length - 1]?.innerText || '').trim(), 4000);
    }

    async function setContext(command, ctx) {
        const kind = squash(command.name);
        await idle(ctx);
        await clearWay();
        if (['clear', 'none', 'limpiar', 'borrar', 'ninguno'].includes(kind)) {
            const entry = entries().find((item) => item.id === 'clear-context');
            await clickEntry(entry, ctx);
        } else {
            const type = { directory: 'directory', folder: 'directory', dir: 'directory', directorio: 'directory',
                carpeta: 'directory', file: 'file', archivo: 'file' }[kind];
            if (!type) throw new Stop('bad_request', SAY.contextName);
            const frame = JSON.stringify({ type: `set-${type}-as-context`, message: String(command.value ?? '').trim() });
            if (!sendChatSocketMessage(frame)) throw new Stop('failed', SAY.disconnected);
            if (!await until(busy, ctx, 10000)) throw new Stop('failed', SAY.contextRefused);
        }
        const left = ctx.deadline - performance.now() - 2000;
        const ended = await until(() => !busy(), ctx, Math.max(500, left));
        if (!ended) return { ok: true, message: SAY.contextLoading };
        await sleep(300);
        const value = contextText();
        return { ok: true, value, variables: { 'panel.context': value }, message: SAY.contextSet(value) };
    }

    let selfSends = 0;
    document.addEventListener('keydown', (event) => {
        if (event.isTrusted && event.target?.id === 'chat-message-input') selfSends = 0;
    }, true);

    async function sendMessage(command, ctx) {
        await idle(ctx);
        await clearWay();
        if (selfSends >= MAX_SELF_SENDS) throw new Stop('operator_required', SAY.tooManySends);
        const input = document.getElementById('chat-message-input');
        const send = document.getElementById('chat-message-submit');
        const draft = input.value;
        put(input, String(command.value ?? ''));
        flash(send);
        await sleep(300);
        send.click();
        const started = await until(() => busy() || input.value === '', ctx, 10000);
        if (draft.trim() || !started) put(input, draft);
        if (!started) throw new Stop('failed', SAY.notSent);
        selfSends += 1;
        return { ok: true, message: SAY.sent };
    }

    async function waitIdle(command, ctx) {
        if (ctx.chat && busy()) throw new Stop('refused', SAY.busyAnswer);
        await idle(ctx);
        const value = lastAnswer();
        return { ok: true, value, variables: { 'chat.last_answer': value }, message: SAY.idle };
    }

    // ── Looking around ──────────────────────────────────────────────────
    async function getState() {
        const variables = {};
        const lines = Object.keys(BOXES).map((id) => document.getElementById(id)).filter(Boolean).map((box) => {
            variables[`checkbox.${BOXES[box.id][0]}`] = wordOf(stateOf(box));
            return SAY.isState(labelOf(box), stateOf(box) ? SAY.on : SAY.off);
        });
        document.querySelectorAll('nav [role="menuitemcheckbox"]').forEach((area) => {
            const label = (labelOf(area) || words(area)).replace(/^[^\p{L}]+/u, '');
            variables[`checkbox.${slug(label)}`] = wordOf(stateOf(area));
            lines.push(SAY.isState(label, stateOf(area) ? SAY.on : SAY.off));
        });
        const dialog = topDialog();
        variables['panel.busy'] = wordOf(busy());
        variables['panel.window'] = dialog ? titleOf(dialog) : '';
        variables['panel.context'] = contextText();
        lines.push(busy() ? SAY.busy : SAY.idle);
        lines.push(dialog ? SAY.openWindow(titleOf(dialog)) : SAY.noDialog);
        if (variables['panel.context']) lines.push(SAY.context(variables['panel.context']));
        return { ok: true, variables, message: lines.join(' ') };
    }

    async function listControls() {
        // The tick drawn in front of "Canvas" is always in the text, also while the area is hidden: read
        // as part of the name it says "shown".  So the name goes without it and the real state is said.
        const named = (name, box) => {
            const plain = String(name).replace(/^[^\p{L}\p{N}]+/u, '');
            return box ? SAY.isState(plain, stateOf(box) ? SAY.on : SAY.off).replace(/\.$/, '') : plain;
        };
        const boxed = (element) => (element.matches('[role="menuitemcheckbox"]') ? element : null);
        const menus = entries().filter((entry) => !entry.isMenu).map((entry) => {
            const label = named(entry.label, boxed(entry.element));
            return entry.toggle ? `${words(entry.toggle)} > ${label}` : label;
        });
        const boxes = boxesHere().usable.map((box) => named(labelOf(box) || words(box), box));
        const buttons = pageButtons().map((button) => buttonKeys(button).find(Boolean));
        let models = [];
        try {
            await _loadConfigSectionValues('models');
            models = _modelSettingsFields.map((item) => item.label);
        } catch { /* The rest of the list is still useful. */ }
        const detail = [`${SAY.boxes}: ${boxes.join(', ')}`, `${SAY.menus}: ${menus.join(', ')}`,
            `${SAY.buttons}: ${list(buttons)}`,
            `${SAY.models}: ${models.join(', ')}`].join('\n');
        return { ok: true, message: SAY.menus, detail: cut(detail, MAX_TEXT) };
    }

    const ACTIONS = {
        set_checkbox: setCheckbox,
        get_checkbox: getCheckbox,
        open_menu: openMenu,
        set_model: setModel,
        get_model: getModel,
        read_usage: readUsage,
        set_field: setField,
        press,
        read_dialog: readDialog,
        close_dialog: closeDialog,
        get_state: getState,
        list_controls: listControls,
        set_context: setContext,
        send_message: sendMessage,
        wait_idle: waitIdle,
    };

    // ── Running one action at a time ────────────────────────────────────
    let pass = 0;
    let lane = Promise.resolve();
    let draining = false;
    const deferred = [];

    /** A step in the person's words: "Exec report: off", never the name of an action. */
    const what = (command) => {
        const state = { on: SAY.on, off: SAY.off }[plain(command.value)] || '';
        const named = command.action === 'set_checkbox' && state ? `${command.name}: ${state}` : command.name;
        return named || SAY.deeds[command.action] || 'Tlamatini-Controller';
    };

    async function perform(command, ctx) {
        const action = Object.hasOwn(ACTIONS, command.action) ? ACTIONS[command.action] : null;
        if (!action) throw new Stop('bad_request', SAY.unknownAction(command.action));
        const nativeAlert = window.alert;
        const collect = (text) => { ctx.alerts.push(String(text ?? '')); };
        window.alert = collect;
        pass += 1;
        try {
            return await action(command, ctx);
        } finally {
            pass -= 1;
            if (window.alert === collect) window.alert = nativeAlert;
        }
    }

    /** True for an action that would cut, or change the permissions of, the running answer. */
    function waitsForAnswer(command) {
        if (command.action === 'send_message' || command.action === 'set_context') return true;
        try {
            if (command.action === 'open_menu') return AFTER_ANSWER.has(findEntry(command.name).id);
            if (command.action === 'press') {
                let button;
                try {
                    button = findButton(command.name);
                } catch (error) {
                    if (error.code !== 'not_found' || topDialog()) throw error;
                    return AFTER_ANSWER.has(findEntry(command.name).id);
                }
                return button.disabled || CUTS_ANSWER.test(`${button.id} ${button.className} ${button.getAttribute('onclick') || ''}`);
            }
            if (command.action === 'set_checkbox') {
                const box = findBox(command.name);
                if (SERVER_BOXES.has(box.id)) {
                    const asked = plain(command.value);
                    return !box.disabled && (asked === 'toggle' || stateOf(box) !== (asked === 'on'));
                }
                return box.id === 'ask-execs-enabled' && plain(command.value) !== 'on';
            }
        } catch { /* perform() reports the reason. */ }
        return false;
    }

    async function execute(command) {
        const limit = Math.min(Math.max(Number(command.timeout_ms) || 60000, 1000), 30 * 60 * 1000);
        const ctx = { deadline: performance.now() + limit, alerts: [], chat: command.from_chat === true };
        if (ctx.chat && !READS.has(command.action) && (deferred.length || (busy() && waitsForAnswer(command)))) {
            deferred.push(command);
            drain();
            return { ok: true, name: command.name || '', scheduled: true, message: SAY.scheduled(what(command)) };
        }
        return perform(command, ctx);
    }

    const inLane = (job) => {
        lane = lane.then(job, job);
        return lane;
    };

    /** "Clear history" and "Drop" ask the page's own "Are you sure?". The person already asked for it in
     *  the chat, and the answer that sent the step is over, so nobody is left to press Continue. */
    async function agreeTo(command) {
        const dialog = command.action === 'press' ? topDialog() : null;
        if (!dialog) return;
        const own = dialog.matches('#confirmation-dialog-message') || dialog.querySelector('#confirmation-dialog-message');
        const yes = own ? pick(buttonsOf(dialog), SAY.goOn, buttonKeys, SAY.button) : dialog.querySelector('.tlmpop-btn-danger');
        if (!yes) return;
        flash(yes);
        await sleep(600);
        yes.click();
        while (deferred[1]?.action === 'press' && [SAY.goOn, words(yes), 'continue', 'ok', 'yes', 'si']
            .some((word) => squash(word) === squash(deferred[1].name))) deferred.splice(1, 1);
    }

    async function drain() {
        if (draining) return;
        draining = true;
        try {
            while (deferred.length) {
                const command = deferred[0];
                try {
                    await idle({ deadline: performance.now() + DEFER_LIMIT_MS });
                } catch {
                    deferred.length = 0;
                    window.tlmAlert?.(SAY.gaveUp, 'Tlamatini-Controller');
                    return;
                }
                await sleep(900);
                try {
                    await inLane(async () => {
                        await perform({ ...command, from_chat: false },
                            { deadline: performance.now() + 120000, alerts: [], chat: false });
                        await agreeTo(command);
                    });
                } catch (error) {
                    window.tlmAlert?.(SAY.deferredFailed(what(command), error.message), 'Tlamatini-Controller');
                }
                deferred.shift();
            }
        } finally {
            draining = false;
        }
    }

    // ── The connection ──────────────────────────────────────────────────
    let socket = null;
    let retry = 1000;
    let lastState = '';

    function send(frame) {
        if (socket?.readyState !== WebSocket.OPEN) return;
        socket.send(JSON.stringify(frame));
    }

    function sendState(force) {
        const state = {
            t: 'state',
            client_id: String(window.TlamatiniInteractor?.clientId || ''),
            visible: document.visibilityState === 'visible',
            focused: document.hasFocus(),
        };
        const text = JSON.stringify(state);
        if (!force && text === lastState) return;
        lastState = text;
        send(state);
    }

    async function answer(command) {
        let result;
        try {
            result = await inLane(() => execute(command));
        } catch (error) {
            result = { ok: false, code: error.code || 'failed', message: String(error.message || error) };
            if (!(error instanceof Stop)) console.error('--- Tlamatini-Controller:', error);
        }
        send({ t: 'receipt', id: command.id, result });
    }

    function connect() {
        const scheme = location.protocol === 'https:' ? 'wss:' : 'ws:';
        socket = new WebSocket(`${scheme}//${location.host}${SOCKET_PATH}`);
        socket.onmessage = (event) => {
            let frame;
            try {
                frame = JSON.parse(event.data);
            } catch {
                return;
            }
            if (frame.t === 'hello') {
                retry = 1000;
                sendState(true);
            } else if (frame.t === 'command') {
                answer(frame);
            }
        };
        socket.onclose = (event) => {
            socket = null;
            lastState = '';
            if (event.code === 4401 || event.code === 4403) return;
            const wait = event.code === 4429 ? 60000 : retry;
            retry = Math.min(retry * 2, 30000);
            setTimeout(connect, wait);
        };
    }

    window.TlamatiniController = {
        /** True while an action of the agent runs: the menus open although an answer is being written. */
        hasPass: () => pass > 0,
        get connected() {
            return socket?.readyState === WebSocket.OPEN;
        },
        get waiting() {
            return deferred.length;
        },
    };

    window.addEventListener('focus', () => sendState());
    window.addEventListener('blur', () => sendState());
    document.addEventListener('visibilitychange', () => sendState());
    setInterval(() => sendState(), STATE_MS);
    setInterval(() => send({ t: 'ping' }), PING_MS);
    connect();
}());
