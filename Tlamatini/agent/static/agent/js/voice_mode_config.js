/* Tlamatini — Created by Angela López Mendoza · @angelahack1
 * Tlamatini Author Banner — do not remove
 * Config → Voice Mode: how long she waits after you stop talking, the language you speak
 * and which voice says her answers. Saved in this browser (localStorage
 * 'tlm_voice_mode_v1'); voice_mode.js reads it each time Voice Mode starts, and the server
 * checks it again (voice_mode_settings.validate_settings).
 * Her voice files (voice_packs.py, Angela's decision of 2026-12-04): installed Tlamatini ships
 * without them. This dialog shows each one and downloads it only when you ask; choosing her
 * processor voice without its files asks on Save. window.TlmVoicePacks is the same small API
 * for voice_mode.js, which asks once on the first Talk.
 */
(function () {
  'use strict';
  const overlay = document.getElementById('tlm-voice-mode-overlay');
  const form = document.getElementById('tlm-voice-mode-form');
  if (!overlay || !form) return;
  const KEY = 'tlm_voice_mode_v1';
  const CHOICES = {
    preset: ['snappy', 'balanced', 'patient'],
    language: ['auto', 'en', 'es'],
    voice: ['auto', 'processor', 'orpheus', 'browser'],
  };
  // The server's own defaults (voice_mode_settings.DEFAULTS): this edition speaks English.
  const DEFAULTS = { preset: 'balanced', language: 'en', voice: 'auto' };
  const feedback = document.getElementById('tlm-voice-mode-feedback');

  // ------------------------------------------------------------ her voice files
  const packBox = document.getElementById('tlm-voice-packs');
  const packNote = document.getElementById('tlm-voice-packs-note');
  const packNoteText = packNote ? packNote.textContent : '';
  const PACK_URL = '/agent/voice_packs/';
  const PACK_T = {
    size: {
      her_voice: 'About 2.1 GB, for an NVIDIA graphics card: her own voice, and faster listening.',
      processor_voice: 'About 400 MB, for any computer; it can be slow on a modest one.',
    },
    installed: 'Installed on this computer.',
    notHere: 'Not for this computer: ',
    downloading: (done, total) => 'Downloading… ' + mb(done) + ' of ' + mb(total) + ' MB.',
    installing: 'Checking and installing…',
    failed: why => 'The download failed: ' + (why || 'no reason given') + '. You can try again.',
    cancelled: 'Cancelled: nothing was kept. ',
    missing: 'Not on this computer yet. ',
    developer: 'This source checkout already speaks with its developer voice environment; '
      + 'these downloads are for installed Tlamatini.',
    download: 'Download', cancel: 'Cancel', retry: 'Try again',
    unreachable: 'I couldn’t ask the server about the voice files.',
    askTitle: 'Her processor voice',
    askPrimary: 'Her processor voice needs its files on this computer.',
    askSecondary: size => 'Download them now (' + size + ')? Until they are ready the browser voice speaks.',
    askYes: 'Download', askNo: 'Not now',
    started: 'Saved. Her processor voice is downloading; the browser voice speaks until it is ready.',
  };
  let packData = null, packTimer = null;

  function mb(bytes) { return Math.round((Number(bytes) || 0) / 1e6).toLocaleString('en-US'); }
  function sizeText(bytes) {
    const n = Number(bytes) || 0;
    return n >= 1e9 ? (n / 1e9).toFixed(1) + ' GB' : Math.round(n / 1e6) + ' MB';
  }
  function csrf() {
    const field = document.querySelector('input[name="csrfmiddlewaretoken"]');
    if (field && field.value) return field.value;
    return typeof window.getCsrfToken === 'function' ? window.getCsrfToken() : '';
  }
  async function packApi(path, pack) {
    const init = { credentials: 'same-origin' };
    if (pack) {
      init.method = 'POST';
      init.headers = { 'Content-Type': 'application/json', 'X-CSRFToken': csrf() };
      init.body = JSON.stringify({ pack });
    }
    try {
      const response = await fetch(PACK_URL + path, init);
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        data.ok = false;
        data.error = data.error || 'the server answered ' + response.status;
      }
      return data;
    } catch (error) {
      return { ok: false, error: PACK_T.unreachable };
    }
  }
  // Each pack is offered once per browser (the first Talk, or Save with her processor voice);
  // afterwards this dialog's Download button is always there.
  const ASKED = 'tlm_voice_pack_asked_v1';
  function askedPacks() {
    try { return JSON.parse(localStorage.getItem(ASKED) || '{}') || {}; } catch (error) { return {}; }
  }
  const packs = {
    status: () => packApi(''),
    start: pack => packApi('start/', pack),
    cancel: pack => packApi('cancel/', pack),
    busy: item => !!item && (item.state === 'downloading' || item.state === 'installing'),
    asked: pack => !!askedPacks()[pack],
    markAsked: pack => {
      try {
        const all = askedPacks();
        all[pack] = true;
        localStorage.setItem(ASKED, JSON.stringify(all));
      } catch (error) { /* without storage it is asked again next time */ }
    },
    sizeText,
  };

  function paintPack(row, name, data) {
    const item = (data.packs || {})[name] || {};
    const status = row.querySelector('[data-role="status"]');
    const action = row.querySelector('[data-role="action"]');
    const bar = row.querySelector('[data-role="bar"]');
    const gpu = data.gpu || {};
    let state, text, kind = '', label = '';
    if (item.installed) { state = 'installed'; text = PACK_T.installed; }
    else if (item.state === 'downloading') {
      state = 'downloading'; text = PACK_T.downloading(item.done, item.total || item.download_bytes);
      kind = 'cancel'; label = PACK_T.cancel;
    } else if (item.state === 'installing') { state = 'installing'; text = PACK_T.installing; }
    else if (name === 'her_voice' && gpu.ok === false) { state = 'unavailable'; text = PACK_T.notHere + (gpu.reason || ''); }
    else if (item.state === 'failed') { state = 'failed'; text = PACK_T.failed(item.error); kind = 'start'; label = PACK_T.retry; }
    else {
      state = item.state === 'cancelled' ? 'cancelled' : 'missing';
      text = (state === 'cancelled' ? PACK_T.cancelled : PACK_T.missing) + PACK_T.size[name];
      kind = 'start'; label = PACK_T.download;
    }
    row.dataset.state = state;
    if (status) status.textContent = text;
    if (action) {
      action.hidden = !kind;
      action.dataset.kind = kind;
      action.textContent = label;
      action.disabled = false;
    }
    if (bar) {
      const total = Number(item.total || item.download_bytes) || 0;
      const share = state === 'installing' ? 100 : total ? Math.min(100, 100 * (Number(item.done) || 0) / total) : 0;
      bar.hidden = state !== 'downloading' && state !== 'installing';
      if (bar.firstElementChild) bar.firstElementChild.style.width = share.toFixed(1) + '%';
    }
  }
  function paintPacks(data) {
    if (!packBox) return;
    if (!data || data.ok === false) {
      if (packNote) packNote.textContent = PACK_T.unreachable;
      return;
    }
    packData = data;
    if (packNote) packNote.textContent = data.developer_voice ? PACK_T.developer : packNoteText;
    packBox.querySelectorAll('.tlm-voice-pack').forEach(row => paintPack(row, row.dataset.pack, data));
  }
  // While the dialog is open and a download runs, its progress is read every 1.5 s.
  async function refreshPacks() {
    clearTimeout(packTimer);
    if (!packBox) return;
    const data = await packs.status();
    if (!isOpen()) return;
    paintPacks(data);
    if (data && data.packs && Object.values(data.packs).some(packs.busy)) {
      packTimer = setTimeout(refreshPacks, 1500);
    }
  }
  packBox?.addEventListener('click', async event => {
    const action = event.target.closest('[data-role="action"]');
    const row = action && action.closest('.tlm-voice-pack');
    if (!row || !row.dataset.pack || action.disabled) return;
    action.disabled = true;
    const result = action.dataset.kind === 'cancel'
      ? await packs.cancel(row.dataset.pack) : await packs.start(row.dataset.pack);
    if (result && result.ok === false) notice(result.error || PACK_T.unreachable);
    refreshPacks();
  });
  // Her processor voice chosen without its files: ask on Save. True when the download started
  // (the dialog then stays open and shows it).
  async function askProcessorVoice() {
    const data = packData || await packs.status();
    if (!data || data.ok === false || data.developer_voice || typeof window.tlmConfirm !== 'function') return false;
    const item = (data.packs || {}).processor_voice;
    if (!item || item.installed || packs.busy(item) || packs.asked('processor_voice')) return false;
    const yes = await window.tlmConfirm(PACK_T.askPrimary, PACK_T.askSecondary(sizeText(item.download_bytes)),
      PACK_T.askTitle, { confirmLabel: PACK_T.askYes, cancelLabel: PACK_T.askNo });
    packs.markAsked('processor_voice');
    if (!yes) return false;
    const result = await packs.start('processor_voice');
    notice(result && result.ok !== false ? PACK_T.started : (result && result.error) || PACK_T.unreachable);
    refreshPacks();
    return true;
  }

  // ------------------------------------------------------------ the settings
  function read() {
    let raw;
    try { raw = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (error) { raw = {}; }
    const value = { ...DEFAULTS };
    Object.keys(CHOICES).forEach(key => { if (CHOICES[key].includes(raw[key])) value[key] = raw[key]; });
    return value;
  }
  function notice(text) {
    if (!feedback) return;
    feedback.textContent = text || '';
    feedback.hidden = !text;
  }
  function isOpen() { return overlay.style.display !== 'none'; }
  function close() {
    clearTimeout(packTimer);
    overlay.style.display = 'none';
    document.getElementById('config-menu-button')?.focus();
  }
  function populate(value) {
    Object.keys(CHOICES).forEach(key => {
      const box = form.querySelector('input[name="tlm-voice-mode-' + key + '"][value="' + value[key] + '"]');
      if (box) box.checked = true;
    });
  }
  function collect() {
    const value = {};
    Object.keys(CHOICES).forEach(key => {
      const box = form.querySelector('input[name="tlm-voice-mode-' + key + '"]:checked');
      value[key] = box && CHOICES[key].includes(box.value) ? box.value : DEFAULTS[key];
    });
    return value;
  }
  function open(event) {
    event?.preventDefault();
    if ((inLongOperation || lapseLoadingContext) && !window.TlamatiniController?.hasPass()) return;
    populate(read());
    notice(window.TlmVoiceMode?.isLive?.()
      ? 'Voice Mode is on now: these settings apply the next time you start it.' : '');
    overlay.style.display = 'flex';
    requestAnimationFrame(() => form.querySelector('input[name="tlm-voice-mode-preset"]:checked')?.focus());
    refreshPacks();
  }
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const value = collect();
    try {
      localStorage.setItem(KEY, JSON.stringify(value));
    } catch (error) {
      notice('Browser storage is unavailable, so these settings cannot be saved.');
      return;
    }
    if (value.voice === 'processor' && await askProcessorVoice()) return;
    close();
  });
  form.addEventListener('keydown', event => {
    if (event.key !== 'Tab') return;
    const targets = Array.from(form.querySelectorAll('button,input'))
      .filter(element => !element.disabled && element.getClientRects().length);
    const first = targets[0], last = targets.at(-1);
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
  });
  document.getElementById('tlm-voice-mode-close')?.addEventListener('click', close);
  document.getElementById('tlm-voice-mode-cancel')?.addEventListener('click', close);
  // Shared modal policy: an outside click never discards the choices (Esc and ✕ cancel).
  document.getElementById('tlm-voice-mode-reset')?.addEventListener('click', () => {
    populate(DEFAULTS);
    notice('The recommended settings are back in this dialog. Save to apply them.');
  });
  window.OpenVoiceModeDialog = open;
  window.TLM_VOICE_MODE_SETTINGS = { read, isOpen };
  window.TlmVoicePacks = packs;
}());
