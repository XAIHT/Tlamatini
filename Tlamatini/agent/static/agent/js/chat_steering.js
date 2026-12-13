/* Tlamatini — Created by Angela López Mendoza · @angelahack1
 * Tlamatini Author Banner — do not remove
 *
 * Steering: type while Tlamatini works (agent/steering.py on the server).
 *
 * While a request runs, the message box stays open and Enter sends what you
 * typed to the RUNNING request instead of starting a new one. With Multi-Turn
 * she reads it at her next step; without it, it goes next, right after the
 * current answer. A message that is just "stop" works like Cancel. The Cancel
 * button itself is unchanged. The Steer button beside it (shown only while she
 * works) does exactly what Enter does, for anyone who would rather click.
 *
 * Contracts (do NOT weaken):
 * - Only a REQUEST opens the box (openComposer). Context loading keeps it
 *   locked, exactly as before.
 * - A card read during the run is drawn WITHOUT touching the busy state: the
 *   run is still going (window.TlamatiniSteeredCard in agent_page_chat.js).
 * - Nothing she typed is lost: a message that was not sent (Cancel, a full
 *   queue) goes back into the message box.
 */
/* global isMultiTurnEnabled, isExecReportEnabled, isAcpxEnabled, isAskExecsEnabled, isStepByStepEnabled, defaultChatInputPlaceholder */
(function () {
    'use strict';
    const input = document.getElementById('chat-message-input');
    const send = document.getElementById('chat-message-submit');
    const strip = document.getElementById('steer-queue');
    if (!input || !send || !strip) return;
    // Optional: a page without the button keeps Enter-only steering.
    const steerButton = document.getElementById('chat-steer-button');
    const actions = send.closest('.chat-composer-actions');

    // The whole message, alone, means Cancel (agent/steering.py keeps the same list).
    const STOP_WORDS = new Set(['stop', 'cancel', 'abort', 'halt']);
    const STEER_PLACEHOLDER = 'Tlamatini is working. Type here, then press Enter or click Steer to steer her. Type stop to cancel.';
    const EMPTY_STEER_NOTE = 'Type your message in the box first, then click Steer (or press Enter).';
    const NOTE_MS = 9000;
    let open = false;
    let noteTimer = null;

    function idlePlaceholder() {
        return typeof defaultChatInputPlaceholder === 'string' ? defaultChatInputPlaceholder : 'Send a message...';
    }

    function isStopRequest(text) {
        const word = String(text || '')
            .replace(/^[\s¡¿]+/, '')
            .replace(/[\s.!¡¿?…]+$/, '')
            .toLowerCase();
        return STOP_WORDS.has(word);
    }

    function canSteer() {
        return open && isChatSocketOpen() && inLongOperation === true && lapseLoadingContext !== true
            && !userCancelledRun && !input.disabled && /cancel/i.test(send.textContent || '');
    }

    // Right after disableControlsDuringOperation() for a request: the box opens again.
    function openComposer() {
        if (lapseLoadingContext === true || inLongOperation !== true) return;
        open = true;
        input.readOnly = false;
        input.style.backgroundColor = '#40414F';
        input.placeholder = STEER_PLACEHOLDER;
        input.dataset.steering = 'on';
        syncSteerButton();
    }

    // enableControlsAfterOperation(): the request is over.
    function closeComposer() {
        open = false;
        delete input.dataset.steering;
        if (input.placeholder === STEER_PLACEHOLDER) input.placeholder = idlePlaceholder();
        syncSteerButton();
    }

    // The Steer button stands beside Cancel only while the box is open, and is
    // dimmed while the box is empty. The row widens so Cancel keeps its room.
    function syncSteerButton() {
        if (actions) {
            if (open) actions.dataset.steering = 'on';
            else delete actions.dataset.steering;
        }
        if (!steerButton) return;
        steerButton.hidden = !open;
        steerButton.setAttribute('aria-disabled', open && input.value.trim() ? 'false' : 'true');
    }

    // A click on Steer does what Enter does while she works (sendFromInput),
    // so "stop" alone still works like Cancel.
    function steerFromButton(event) {
        if (event) event.preventDefault();
        if (!canSteer()) {
            syncSteerButton();
            return;
        }
        if (input.value.trim()) {
            sendFromInput();
        } else {
            showNote(EMPTY_STEER_NOTE);
        }
        input.focus();
    }

    function newSteerId() {
        try {
            const bytes = new Uint8Array(8);
            window.crypto.getRandomValues(bytes);
            return 'st-' + Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
        } catch (err) {
            return 'st-' + Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
        }
    }

    function rememberInHistory(text) {
        try {
            chatHistory.push(text);
            historyIndex = chatHistory.length;
            tempInput = '';
            sessionStorage.setItem('chatHistory', JSON.stringify(chatHistory));
            sessionStorage.setItem('historyIndex', String(historyIndex));
        } catch (err) {
            console.warn('[steering] input history not saved:', err);
        }
    }

    function chipFor(id) {
        if (!id) return null;
        return Array.from(strip.querySelectorAll('.steer-chip'))
            .find((chip) => chip.dataset.steerId === String(id)) || null;
    }

    function syncStrip() {
        strip.hidden = !strip.querySelector('.steer-chip, .steer-note');
    }

    function chipNote(state, when) {
        if (state === 'sending') return 'Sending it to Tlamatini…';
        return when === 'next'
            ? 'Waiting: she answers it right after this reply.'
            : 'Waiting: she reads it at her next step.';
    }

    function putChip(id, text, state, when) {
        if (!id) return;
        let chip = chipFor(id);
        if (!chip) {
            chip = document.createElement('div');
            chip.className = 'steer-chip';
            chip.dataset.steerId = String(id);
            const icon = document.createElement('span');
            icon.className = 'steer-chip-icon';
            icon.setAttribute('aria-hidden', 'true');
            icon.textContent = '✍';
            const words = document.createElement('span');
            words.className = 'steer-chip-text';
            words.textContent = text;
            const note = document.createElement('span');
            note.className = 'steer-chip-note';
            chip.append(icon, words, note);
            strip.appendChild(chip);
        }
        chip.dataset.state = state;
        chip.querySelector('.steer-chip-note').textContent = chipNote(state, when);
        syncStrip();
    }

    function removeChip(id) {
        const chip = chipFor(id);
        if (chip) chip.remove();
        syncStrip();
    }

    function showNote(text) {
        let note = strip.querySelector('.steer-note');
        if (!note) {
            note = document.createElement('div');
            note.className = 'steer-note';
            note.setAttribute('role', 'status');
            strip.appendChild(note);
        }
        note.textContent = text;
        syncStrip();
        clearTimeout(noteTimer);
        noteTimer = setTimeout(() => { note.remove(); syncStrip(); }, NOTE_MS);
    }

    // Put words that were not sent back into the message box, ahead of any draft.
    function giveBack(steers) {
        const words = steers.map((steer) => steer.text).filter((t) => t && String(t).trim()).join('\n\n');
        if (!words) return;
        const draft = input.value;
        const fromVoice = window.TlamatiniChat.voiceInput || steers.some((steer) => steer.voice_input === true);
        window.TlamatiniChat.setDraft(draft.trim() ? words + '\n\n' + draft : words, fromVoice);
        syncSteerButton();
    }

    // Enter while she works (agent_page_chat.js::handleHistoryKeydown).
    function sendFromInput() {
        if (!sendSteer(input.value, window.TlamatiniChat.voiceInput)) return false;
        window.TlamatiniChat.setDraft('');
        syncSteerButton();
        return true;
    }

    // Voice Mode steers directly, preserving any unsubmitted message in the composer.
    function sendSpoken(text) {
        return sendSteer(text, true);
    }

    function sendSteer(text, fromVoice) {
        if (!text.trim()) return false;
        if (isStopRequest(text)) {
            const cancelRun = window.TlamatiniChat && window.TlamatiniChat.cancelRun;
            if (typeof cancelRun === 'function') cancelRun();
            return true;
        }
        const steerId = newSteerId();
        const sent = sendChatSocketMessage(JSON.stringify({
            type: 'steer',
            message: text,
            voice_input: fromVoice,
            steer_id: steerId,
            // The getter only reads the id: steering must not stop the tutor.
            interactor_client_id: (window.TlamatiniInteractor && window.TlamatiniInteractor.clientId) || '',
            multi_turn_enabled: isMultiTurnEnabled(),
            exec_report_enabled: isExecReportEnabled(),
            acpx_enabled: isAcpxEnabled(),
            ask_execs_enabled: isAskExecsEnabled(),
            step_by_step_enabled: isStepByStepEnabled(),
        }));
        if (!sent) return false;
        rememberInHistory(text);
        putChip(steerId, text, 'sending');
        return true;
    }

    function markRead(card, step) {
        if (!card || !card.querySelector) return;
        card.classList.add('steered-message');
        const header = card.querySelector('.username');
        if (!header || header.querySelector('.steer-read-badge')) return;
        const badge = document.createElement('span');
        badge.className = 'steer-read-badge';
        badge.textContent = step ? `✍ read while working (step ${step})` : '✍ read while working';
        badge.title = 'You sent this while Tlamatini was working. She read it and adjusted what she was doing.';
        header.insertBefore(badge, header.children[1] || null);
    }

    // `steer-update` frames from the server (consumers.py::steer_update).
    function onUpdate(detail) {
        const state = detail && detail.state;
        if (state === 'queued') {
            putChip(detail.steer_id, detail.text || '', 'queued', detail.when);
        } else if (state === 'read') {
            removeChip(detail.steer_id);
            const render = window.TlamatiniSteeredCard;
            const card = typeof render === 'function'
                ? render(detail.username || '', detail.text || '', detail.message_id || null)
                : null;
            markRead(card, detail.step);
        } else if (state === 'next') {
            (detail.steer_ids || []).forEach(removeChip);
        } else if (state === 'dropped' || state === 'returned' || state === 'refused') {
            const steers = detail.steers || [];
            steers.forEach((steer) => removeChip(steer.steer_id));
            giveBack(steers);
            showNote(detail.reason || (state === 'dropped'
                ? 'Not sent: the request was cancelled. Your words are back in the message box.'
                : 'Not sent. Your words are back in the message box.'));
        }
    }

    ['input', 'keyup', 'change', 'cut', 'focus'].forEach((type) => input.addEventListener(type, syncSteerButton));
    input.addEventListener('paste', () => setTimeout(syncSteerButton, 0));
    if (steerButton) steerButton.addEventListener('click', steerFromButton);

    window.TlamatiniSteering = { canSteer, sendFromInput, sendSpoken, openComposer, closeComposer, onUpdate, isStopRequest, syncSteerButton };
})();
