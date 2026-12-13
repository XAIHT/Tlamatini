/* Tlamatini — Created by Angela López Mendoza · @angelahack1
 * Tlamatini Author Banner — do not remove
 * Voice Mode: a hands-free conversation in the chat.
 *
 * While you talk, this page streams 20 ms microphone frames to /ws/voice-mode/;
 * the Ear decides when you have really finished and sends back your words. They go
 * through the ordinary chat form, so they are saved in the chat history exactly
 * like typed messages.
 * Phase 2: with the Multi-Turn box off her answer arrives sentence by sentence
 * while it is still being written, each with its audio (Kokoro or Supertonic),
 * and plays at once through Web Audio; without a neural voice each sentence is
 * read by the browser voice. With Multi-Turn on, the browser voice reads the whole
 * answer when it arrives. Then the microphone opens again.
 * Talking over her (barge-in): while she speaks in her own voice the microphone
 * stays open (the browser's echo canceller removes her voice) and the Ear watches.
 * Talking over her pauses her voice within 300 ms; if you go on, she stops and
 * listens, and the chat keeps only what she really said. A short "mm-hm" lets her
 * go on where she paused. Her lips follow the loudness of her real voice. With the
 * browser voice the turns never overlap (half-duplex): Space skips.
 * Phase 3: a whole spoken "stop", "be quiet" or "repeat" is a command, never a message;
 * a Multi-Turn answer is spoken in her own voice too ("say"); while a spoken request runs
 * the Ear keeps listening: "stop" cancels it and other words steer her (the steering box);
 * with Ask Execs she asks "May I run ...?" aloud and a spoken yes or no answers the dialog.
 *   Esc ends Voice Mode · M mutes · Space skips.
 */
/* global isChatSocketOpen, inLongOperation, lapseLoadingContext, chatSocket */
(function () {
  'use strict';
  const button = document.getElementById('voice-mode-button');
  const stage = document.getElementById('voice-stage');
  const form = document.getElementById('chat-form');
  const input = document.getElementById('chat-message-input');
  const send = document.getElementById('chat-message-submit');
  const chatLog = document.getElementById('chat-log');
  if (!button || !stage || !form || !input || !send) return;
  const label = document.getElementById('voice-stage-label');
  const caption = document.getElementById('voice-stage-caption');
  const noteLine = document.getElementById('voice-stage-note');
  const meter = document.getElementById('voice-stage-meter');
  const muteButton = document.getElementById('voice-stage-mute');
  const endButton = document.getElementById('voice-stage-end');
  const buttonLabel = button.querySelector('.voice-mode-label');
  const workletUrl = button.dataset.worklet || '';

  // Every word Voice Mode shows or speaks on its own (the edition's language).
  const T = {
    talk: 'Talk', end: 'End', mute: 'Mute', unmute: 'Unmute',
    startTitle: 'Voice Mode: talk with Tlamatini hands-free (Ctrl+Alt+V)',
    stopTitle: 'End Voice Mode (Esc)',
    startLabel: 'Start Voice Mode: talk with Tlamatini hands-free',
    stopLabel: 'End Voice Mode',
    starting: 'Starting Voice Mode…',
    loading: 'Getting ready to listen… The first time takes a little longer.',
    listening: 'Listening… talk whenever you like.',
    hearing: 'I’m hearing you…',
    thinking: 'Thinking…',
    waitingChat: 'Waiting for the chat to be free…',
    speaking: 'Speaking… Space skips the rest.',
    muted: 'Microphone muted. Press M or Unmute to talk again.',
    you: 'You: ',
    her: 'Tlamatini: ',
    again: 'I didn’t catch that. Please say it again.',
    sttFailed: 'I couldn’t write that down. Please say it again.',
    needsSecure: 'Voice Mode needs this page opened on this computer (localhost) or over HTTPS.',
    noMic: 'I couldn’t open your microphone. Allow it for this page and try again.',
    noChat: 'The chat is disconnected. Reconnect, then start Voice Mode again.',
    busy: 'The chat is busy. Start Voice Mode when it has finished.',
    lost: 'The listening service stopped, so Voice Mode is off.',
    unavailable: 'I couldn’t start the listening service. The Tlamatini log says why.',
    takenOver: 'Voice Mode moved to another tab.',
    idle: 'Voice Mode turned off after five quiet minutes.',
    limit: 'Voice Mode turned off after an hour. Start it again any time.',
    simpleVad: 'Using simple voice detection on this computer.',
    sttCpu: 'Recognizing on the processor: the graphics card was not available.',
    keptDraft: 'Your last words are in the message box.',
    code: ' (I put the code on the screen.) ',
    table: ' (I put a table on the screen.) ',
    rest: ' The rest is on the screen.',
    spoken: 'spoken',
    spokenTitle: 'Sent by voice in Voice Mode',
    browserVoice: 'Speaking with the browser voice: her own voice is not available on this computer.',
    processorVoiceOff: 'Speaking with the browser voice: her processor voice is not available on this computer.',
    voiceLost: 'Her own voice stopped; the browser voice speaks for now.',
    cut: 'interrupted',
    cutTitle: 'You talked over her: the chat keeps only what she really said.',
    noGpuVoice: 'No graphics card here, so the browser voice speaks. Her processor voice can be chosen in Config → Voice Mode.',
    englishOnly: 'Orpheus speaks English only: the browser voice says the rest.',
    working: 'Working on it… Say “stop” to cancel, or talk to steer me.',
    hearingWorking: 'I’m listening while I work…',
    multiTurnSlow: 'Multi-Turn is on, so my answers will take much longer than usual. I have to work through '
      + 'the whole chain, step by step, before I can answer you, so they won’t come as fast as my usual '
      + 'answers in Voice Mode.',
    stepByStepOn: 'Step-by-Step is on. I’ll give you one step at a time, and I’ll wait for you to tell me '
      + 'you’re ready before I go on to the next one.',
    execReportOn: 'Exec report is on. With each answer I’ll put on the screen the full list of executions I '
      + 'ran to solve your request, and whether each one succeeded.',
    askExecsOn: 'Ask Execs is on. Before I run a command, change or delete files, or reach another '
      + 'computer, I’ll ask you first; just answer yes or no.',
    acpxOn: 'ACPX is on. Now I can call other coding agents, like Claude, Codex or Gemini, and use my '
      + 'skills to solve your requests.',
    compactModeOn: 'Compact mode is on. I’ll keep my requests small so they fit the model, and I’ll only use '
      + 'the tools you tick in Config.',
    selfModifyOn: 'Self-modify is on. I now carry the knowledge of my own design and source code, so I can '
      + 'explain how I work and improve myself if you ask me.',
    internetOn: 'Internet context is on. When a question needs it, I’ll search the internet first, so my '
      + 'answers can include up-to-date information.',
    stopped: 'Stopped.',
    cancelled: 'I stopped that request.',
    nothingToRepeat: 'There is nothing to repeat yet.',
    steered: 'Got it: I’ll take that into account.',
    steerFailed: 'I couldn’t pass that on while working. Say it again when I finish.',
    tooLong: 'That was long: please say it again in a shorter sentence.',
    aTool: 'that tool',
    ask: tool => 'May I run ' + tool + '? Please say yes or no.',
    askAgain: 'Sorry, please say yes or no.',
    allowed: 'Okay, running it.',
    denied: 'Okay, I won’t run it.',
    askOnScreen: 'Please answer the question on the screen.',
    packTitle: { her_voice: 'Her own voice', processor_voice: 'Her processor voice' },
    packOffer: {
      her_voice: 'I can speak with my own voice on this computer’s graphics card.',
      processor_voice: 'I can speak with my processor voice on this computer.',
    },
    packWhy: size => 'It needs a one-time download of about ' + size + '. Download it now? '
      + 'Until it is ready I speak with the browser voice.',
    packDownload: 'Download', packNotNow: 'Not now',
    packLater: 'Config → Voice Mode can download my voice any time.',
    packProgress: share => 'Downloading my voice… ' + share + '%',
    packReady: {
      her_voice: 'My own voice is ready: end Voice Mode and press Talk again to hear it.',
      processor_voice: 'My processor voice is ready: end Voice Mode and press Talk again to hear it.',
    },
    packFailed: why => 'My voice could not be downloaded: ' + (why || 'no reason given') + '.',
    packCancelled: 'The download of my voice was cancelled.',
  };

  const TAIL_MS = 300;                  // after she speaks, before the microphone opens
  const GAP_MS = 180;                   // the pause between two of her sentences
  const AUDIO_WAIT_MS = 10000;          // her voice this late for a sentence: the browser voice says it
  const FADE_MS = 30;                   // her voice fades this fast when you talk over her
  const IDLE_MS = 5 * 60 * 1000;        // listening this long with nobody talking ends it
  const LIMIT_MS = 60 * 60 * 1000;      // one session lasts at most an hour
  const MAX_SPOKEN = 8000;              // characters of one answer read aloud
  const MAX_BUFFERED = 64 * 1024;       // a slow link drops audio instead of queueing it
  const STORE = 'tlm_voice_mode_v1';
  const PRESETS = ['snappy', 'balanced', 'patient'];
  const LANGUAGES = ['auto', 'en', 'es'];
  const VOICES = ['auto', 'processor', 'orpheus', 'browser'];   // Config → Voice Mode (voice_mode_config.js)
  const SAY_WAIT_MS = 4000;             // "say" not answered this soon: the browser voice says it
  const ASK_TRIES = 2;                  // her question unanswered this often: the dialog stays for the mouse
  const OWNER = 'voice-mode';           // Voice Mode owns the speakers while it is on (voice_runtime.js)

  let state = 'off';
  let socket = null, ctx = null, stream = null, node = null, sink = null, source = null;
  let turnId = 0, seq = 0, mediaMs = 0, streaming = false, muted = false, ending = false;
  let awaiting = null, badgeText = '', farewell = '', speech = null, voiceListening = null;
  let idleTimer = null, limitTimer = null, retryTimer = null, noteTimer = null, flashTimer = null;
  let skippedAt = 0;
  // Phase 2: the answer being spoken sentence by sentence, and her voice's own player.
  let reply = null, player = null, playing = null, neural = false, finalAt = 0;
  // Talking over her: the Ear watches while she speaks; her voice can pause and go on.
  let watching = false, paused = false, pauseTimer = null, playerGain = null, lipRaf = 0;
  // Phase 3: her last answer (for "repeat"), the watch while she works, her question to you.
  let lastAnswer = '', thinkingWatch = false, asking = null, sayTimer = null, englishNoted = false;
  let sayPending = null, sayQueue = [];
  let packPoll = null;                  // her voice files downloading: progress in the note line
  let boxesSeen = {}, boxesWaiting = [], boxTimer = null, settleTimer = null;   // her toolbar's boxes, said aloud
  let boxBatch = false;                 // a click (not the page or the server) changed a box since the last settle
  const boxAskedUntil = {};             // Compact mode / Self-modify clicked: their words wait for the server
  const stats = { answers: 0, sentences: 0, neuralSentences: 0, firstSoundMs: null, engine: '',
    watches: 0, pauses: 0, resumes: 0, interruptions: 0, pauseMs: null, cuts: 0, lipFrames: 0, lipMax: 0,
    commands: 0, repeats: 0, stops: 0, steers: 0, says: 0, thinkingWatches: 0, asked: 0, answered: 0,
    boxNotices: 0, avatarBoxNotices: 0, yields: 0, portraitStops: 0 };

  // ------------------------------------------------------------------ helpers
  function isLive() { return state !== 'off'; }
  function chatOpen() {
    try { return typeof isChatSocketOpen === 'function' && isChatSocketOpen(); } catch (e) { return false; }
  }
  function chatReady() {
    return chatOpen() && !inLongOperation && !lapseLoadingContext && !input.disabled
      && !/cancel|stop|disconnected/i.test(send.textContent || '');
  }
  function loadSettings() {
    let saved;
    try { saved = JSON.parse(localStorage.getItem(STORE) || '{}') || {}; } catch (e) { saved = {}; }
    const result = {};
    if (PRESETS.includes(saved.preset)) result.preset = saved.preset;
    if (LANGUAGES.includes(saved.language)) result.language = saved.language;
    if (VOICES.includes(saved.voice)) result.voice = saved.voice;
    return result;
  }
  function hintWords() {
    let name;
    try {
      const holder = document.getElementById('user_username');
      name = holder ? String(JSON.parse(holder.textContent || '""') || '') : '';
    } catch (e) { name = ''; }
    return ['Tlamatini', name].filter(Boolean).join(', ');
  }
  function setVoiceListening(on) {
    if (voiceListening === on) return;
    voiceListening = on;
    try { window.TLM_VOICE?.setListening(on); } catch (e) { /* The voice engine is optional. */ }
  }
  function setLevel(level) {
    const value = Math.max(0, Math.min(1, Number(level) || 0)).toFixed(3);
    if (meter) meter.style.setProperty('--voice-level', value);
    button.style.setProperty('--voice-level', value);
  }
  function refreshButton() {
    button.disabled = !isLive() && !chatReady();
  }
  function paint(next, text) {
    const wasLive = isLive();
    state = next;
    const live = isLive();
    clearTimeout(flashTimer);
    button.dataset.state = next;
    stage.dataset.state = next;
    stage.hidden = !live;
    button.setAttribute('aria-pressed', live ? 'true' : 'false');
    button.title = live ? T.stopTitle : T.startTitle;
    button.setAttribute('aria-label', live ? T.stopLabel : T.startLabel);
    if (buttonLabel) buttonLabel.textContent = live ? T.end : T.talk;
    if (text !== undefined && label) label.textContent = text;
    if (muteButton) {
      muteButton.textContent = muted ? T.unmute : T.mute;
      muteButton.setAttribute('aria-pressed', muted ? 'true' : 'false');
      muteButton.disabled = !['listening', 'hearing', 'muted'].includes(next);
    }
    refreshButton();
    setVoiceListening(next === 'listening' || next === 'hearing');
    if (next !== 'listening' && next !== 'hearing') setLevel(0);
    if (wasLive !== live) {
      // One voice at a time (Angela, 2026-12-07): the moment Talk is pressed whatever the avatar or the
      // narration is saying stops, so you hear that Voice Mode is starting, and nothing of theirs plays
      // over her until Voice Mode ends - here and in your other pages of Tlamatini.
      try { if (live) window.TLM_VOICE?.claim?.(OWNER); else window.TLM_VOICE?.release?.(OWNER); } catch (e) { /* The voice engine is optional. */ }
      document.dispatchEvent(new CustomEvent('tlm-voice-mode-changed', { detail: { live, state: next } }));
    }
  }
  function note(text) {
    if (!noteLine || !text) return;
    clearTimeout(noteTimer);
    noteLine.textContent = text;
    noteTimer = setTimeout(() => { noteLine.textContent = ''; }, 7000);
  }
  // Which voice speaks, said once at the start (Config → Voice Mode chooses it).
  function voiceNotes(voice) {
    neural = !!voice.engine && voice.engine !== 'browser';
    if (neural || voice.pending || voice.chosen) return;    // "chosen": the browser voice was asked for
    const problems = (voice.problems || []).map(String);
    if (problems.some(text => /NVIDIA/i.test(text))) note(T.noGpuVoice);
    else if (voice.choice === 'processor') note(T.processorVoiceOff);    // its files are missing or broken
    else if (voice.reason || problems.length) note(T.browserVoice);
  }
  // Her voice files (voice_packs.py): without them she speaks with the browser voice. The first
  // Talk asks once (Angela, 2026-12-04); Config → Voice Mode always offers them. The download
  // runs on the server; its progress shows in the note line while Voice Mode is on.
  async function offerVoicePack(offer) {
    const packs = window.TlmVoicePacks;
    if (!offer || !offer.pack || !packs) return;
    if (packs.busy(offer)) { followVoicePack(offer.pack); return; }
    if (packs.asked(offer.pack) || typeof window.tlmConfirm !== 'function') return;
    packs.markAsked(offer.pack);
    const yes = await window.tlmConfirm(T.packOffer[offer.pack] || T.packOffer.her_voice,
      T.packWhy(packs.sizeText(offer.download_bytes)), T.packTitle[offer.pack] || T.packTitle.her_voice,
      { confirmLabel: T.packDownload, cancelLabel: T.packNotNow });
    if (!yes) { note(T.packLater); return; }
    const result = await packs.start(offer.pack);
    if (!result || result.ok === false) { note(T.packFailed(result && result.error)); return; }
    followVoicePack(offer.pack);
  }
  function followVoicePack(pack) {
    clearInterval(packPoll);
    packPoll = setInterval(async () => {
      if (!isLive()) { clearInterval(packPoll); packPoll = null; return; }
      const data = await window.TlmVoicePacks.status();
      const item = data && data.packs && data.packs[pack];
      if (!item || !isLive()) return;
      if (item.installed || item.state === 'failed' || item.state === 'cancelled') {
        clearInterval(packPoll);
        packPoll = null;
        note(item.installed ? T.packReady[pack] || T.packReady.her_voice
          : item.state === 'failed' ? T.packFailed(item.error) : T.packCancelled);
        return;
      }
      const total = Number(item.total || item.download_bytes) || 0;
      note(T.packProgress(total ? Math.floor(100 * (Number(item.done) || 0) / total) : 0));
    }, 2000);
  }
  // A short message while Voice Mode is off (it could not start, or it ended).
  function flash(text) {
    if (isLive() || !text || !label) return;
    clearTimeout(flashTimer);
    stage.hidden = false;
    stage.dataset.state = 'notice';
    label.textContent = text;
    if (caption) caption.textContent = '';
    flashTimer = setTimeout(() => {
      if (!isLive()) { stage.hidden = true; stage.dataset.state = 'off'; }
    }, 7000);
  }
  function transmit(message) {
    if (!socket || socket.readyState !== WebSocket.OPEN) return false;
    try { socket.send(JSON.stringify(message)); return true; } catch (e) { return false; }
  }
  function armIdle() {
    clearTimeout(idleTimer);
    idleTimer = setTimeout(() => {
      if (state === 'listening' || state === 'muted') end('idle', false, T.idle);
    }, IDLE_MS);
  }
  function armLimit() {
    clearTimeout(limitTimer);
    limitTimer = setTimeout(() => { if (isLive()) end('limit', false, T.limit); }, LIMIT_MS);
  }
  function editable(target) {
    return !!(target && (target.isContentEditable || /^(input|textarea|select)$/i.test(target.tagName || '')));
  }
  function clip(text) {
    const words = String(text || '');
    return words.length > 280 ? words.slice(0, 277) + '…' : words;
  }
  function multiTurnOn() {
    try { return typeof window.isMultiTurnEnabled === 'function' && !!window.isMultiTurnEnabled(); } catch (e) { return false; }
  }
  // A spoken request of yours still runs, and its answer is not being spoken yet.
  function working() { return !!awaiting && !awaiting.streamed; }

  // -------------------------------------------------------------- microphone
  async function openAudio() {
    const Context = window.AudioContext || window.webkitAudioContext;
    stream = await navigator.mediaDevices.getUserMedia({ audio: {
      channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: false } });
    try {
      // Asking for 16 kHz lets the browser resample with its own filter.
      ctx = new Context({ latencyHint: 'interactive', sampleRate: 16000 });
      source = ctx.createMediaStreamSource(stream);
    } catch (e) {
      try { ctx?.close()?.catch?.(() => { /* Already closed. */ }); } catch (x) { /* Already closed. */ }
      ctx = new Context({ latencyHint: 'interactive' });
      source = ctx.createMediaStreamSource(stream);
    }
    await ctx.audioWorklet.addModule(workletUrl);
    node = new AudioWorkletNode(ctx, 'tlm-voice-capture',
      { numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [1] });
    sink = ctx.createGain();
    sink.gain.value = 0;                 // keeps the worklet running, plays nothing
    source.connect(node);
    node.connect(sink);
    sink.connect(ctx.destination);
    node.port.onmessage = onFrame;
    if (ctx.state === 'suspended') await ctx.resume();
  }
  function releaseAudio() {
    try { node?.port.postMessage({ type: 'stop' }); } catch (e) { /* Already stopped. */ }
    try { source?.disconnect(); } catch (e) { /* Already disconnected. */ }
    try { node?.disconnect(); } catch (e) { /* Already disconnected. */ }
    try { sink?.disconnect(); } catch (e) { /* Already disconnected. */ }
    try { stream?.getTracks().forEach(track => track.stop()); } catch (e) { /* Already stopped. */ }
    try { ctx?.close()?.catch?.(() => { /* Already closed. */ }); } catch (e) { /* Already closed. */ }
    node = sink = source = stream = ctx = null;
    setVoiceListening(false);
  }
  function onFrame(event) {
    const data = event.data;
    if (!data || !data.pcm) return;
    if (!streaming || muted) return;
    const rms = Number(data.rms) || 0;
    setLevel((20 * Math.log10(Math.max(rms, 1e-6)) + 60) / 50);
    if (!socket || socket.readyState !== WebSocket.OPEN || socket.bufferedAmount > MAX_BUFFERED) return;
    const pcm = new Uint8Array(data.pcm);
    const frame = new ArrayBuffer(16 + pcm.byteLength);
    const view = new DataView(frame);
    view.setUint8(0, 0x54); view.setUint8(1, 0x56);    // "TV"
    view.setUint8(2, 1); view.setUint8(3, 1);            // version 1 · microphone PCM
    view.setUint32(4, seq >>> 0, true);
    view.setUint32(8, mediaMs >>> 0, true);
    view.setUint32(12, turnId >>> 0, true);
    new Uint8Array(frame, 16).set(pcm);
    seq = (seq + 1) >>> 0;
    mediaMs = (mediaMs + 20) >>> 0;
    try { socket.send(frame); } catch (e) { /* The close handler ends Voice Mode. */ }
  }

  // -------------------------------------------------------------- the server
  function connect() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const current = new WebSocket(protocol + '//' + window.location.host + '/ws/voice-mode/');
    current.binaryType = 'arraybuffer';
    socket = current;
    current.onopen = () => {
      if (socket !== current) return;
      transmit({ action: 'hello', settings: loadSettings(), hint: hintWords() });
    };
    current.onmessage = event => {
      if (socket !== current) return;
      if (event.data instanceof ArrayBuffer) { onSpeechFrame(event.data); return; }
      if (typeof event.data !== 'string') return;
      let data;
      try { data = JSON.parse(event.data); } catch (e) { return; }
      onEvent(data);
    };
    current.onclose = event => {
      if (socket !== current) return;
      socket = null;
      if (!isLive()) return;
      if (event.code === 4409) stop(T.takenOver);
      else if (event.code === 4401 || event.code === 4403) stop(T.noChat);
      else stop(T.lost);
    };
    current.onerror = () => { if (socket === current) current.close(); };
  }
  function onEvent(data) {
    if (!data || !isLive()) return;
    switch (data.event) {
      case 'starting':
        if (state === 'starting') paint('starting', T.loading);
        break;
      case 'ready': {
        farewell = String(data.farewell || '');
        armLimit();
        const ear = data.ear || {};
        if (ear.vad && ear.vad !== 'silero') note(T.simpleVad);
        voiceNotes(data.voice || {});
        offerVoicePack((data.voice || {}).offer);
        const greeting = String(data.greeting || '');
        if (caption && greeting) caption.textContent = T.her + greeting;
        // The greeting arrives next as her first spoken answer (turn 0).
        // Multi-Turn already ticked: right after the greeting she says her answers take longer.
        if (boxOn('multi-turn-enabled')) { boxesWaiting.push('multi-turn-enabled'); sayBoxes(); }
        break;
      }
      case 'voice':
        neural = !!(data.voice && data.voice.engine && data.voice.engine !== 'browser');
        offerVoicePack((data.voice || {}).offer);
        break;
      case 'answer_start':
        beginReply(data);
        break;
      case 'sentence':
        addSentence(data);
        break;
      case 'speech':
        speechHeader(data);
        break;
      case 'speech_end':
        speechEnd(data, data.complete === false);
        break;
      case 'speech_error':
        if (data.code === 'language_not_spoken' && !englishNoted) { englishNoted = true; note(T.englishOnly); }
        speechEnd(data, true);
        break;
      case 'answer_done':
        endReply(data);
        break;
      case 'barge':                      // you are talking over her
        if (data.phase === 'pause') pauseVoice(data);
        else if (data.phase === 'resume') resumeVoice(data);
        break;
      case 'interrupt':                  // ...and it was not just "mm-hm": she stops
        interrupted(data);
        break;
      case 'truncated':                  // the chat now keeps only what she really said
        showTruncated(data);
        break;
      case 'thinking_hear':              // Phase 3: you are talking while she works
        if (thinkingWatch && data.turn_id === turnId) paint('thinking', T.hearingWorking);
        break;
      case 'thinking_quiet':             // ...it was only a cough, an "mm-hm" or her echo
        if (thinkingWatch && data.turn_id === turnId) paint('thinking', T.working);
        break;
      case 'thinking_heard':             // ...your words: "stop" cancels, other words steer her
        if (thinkingWatch && data.turn_id === turnId) onThinkingHeard(data);
        break;
      case 'speech_start':
        if (data.turn_id === turnId && state === 'listening') { paint('hearing', T.hearing); armIdle(); }
        break;
      case 'dropped':
        if (data.turn_id !== turnId) break;
        if (state === 'hearing') paint('listening', T.listening);
        if (data.reason && data.reason !== 'too_short') note(T.again);
        armIdle();
        break;
      case 'final':
        if (data.turn_id === turnId && (state === 'listening' || state === 'hearing')) onFinal(data);
        break;
      case 'notice':
        if (data.code === 'stt_cpu') note(T.sttCpu);
        else if (data.code === 'mouth_lost' || data.code === 'mouth_unavailable') {
          neural = false;
          note(T.voiceLost);
          useBrowserVoice();
        }
        break;
      case 'error':
        if (data.code === 'ear_lost') stop(T.lost);
        else if (data.code === 'ear_unavailable') stop(T.unavailable);
        else {
          note(data.code === 'stt_failed' ? T.sttFailed : T.again);
          if (state === 'hearing') paint('listening', T.listening);
        }
        break;
      case 'taken_over':
        stop(T.takenOver);
        break;
      case 'rejected':
        console.warn('[Voice Mode] The server refused a command:', data.message);
        if (sayPending) sayFailed(sayPending);   // the browser voice says it instead
        break;
      default:
        break;
    }
  }

  // ------------------------------------------------------------------- turns
  function listen() {
    if (!isLive() || ending || !socket || socket.readyState !== WebSocket.OPEN) return;
    clearTimeout(retryTimer);
    if (muted) { paint('muted', T.muted); armIdle(); return; }
    watching = false;
    paused = false;
    thinkingWatch = false;
    turnId += 1;
    streaming = true;
    // While her yes-or-no question waits, one short word ("sí") is a whole answer.
    transmit({ action: 'listen', turn_id: turnId, answer: !!asking });
    paint('listening', T.listening);
    armIdle();
  }
  function onFinal(data) {
    streaming = false;                 // it is her turn now
    finalAt = performance.now();
    clearTimeout(idleTimer);
    const text = String(data.text || '').trim();
    if (!text) { listen(); return; }
    if (caption) caption.textContent = T.you + text;
    if (data.goodbye) { end('goodbye', true); return; }
    if (asking) { answerQuestion(data); return; }
    if (data.command) { onCommand(data.command); return; }
    // Your words while your Multi-Turn request still runs steer it, as if typed there.
    if (working() && multiTurnOn()) { steer(text); backToThinking(); return; }
    deliver(text);
  }
  // A whole spoken "stop", "be quiet" or "repeat" is a command: it never goes to the chat.
  function onCommand(command) {
    stats.commands += 1;
    if (command === 'goodbye') { end('goodbye', true); return; }
    if (command === 'repeat') {
      if (lastAnswer) { stats.repeats += 1; sayText(lastAnswer, 'repeat'); return; }
      note(T.nothingToRepeat);
    } else if (command === 'stop' && working()) {
      cancelRequest();
      return;
    } else {
      note(T.stopped);                 // she is quiet already
    }
    if (working()) backToThinking(); else listen();
  }

  // ------------------------------------------------- while she works (Phase 3)
  // A spoken Multi-Turn request runs: the Ear keeps listening but never takes the turn,
  // so "stop" cancels the request and other words steer her through the steering box.
  function startThinking() {
    if (!isLive() || ending || muted || thinkingWatch || !working() || !multiTurnOn()) return;
    if (!stream || !node || !socket || socket.readyState !== WebSocket.OPEN) return;
    thinkingWatch = true;
    streaming = true;
    stats.thinkingWatches += 1;
    transmit({ action: 'watch', turn_id: turnId, thinking: true });
    paint('thinking', T.working);
  }
  function stopThinking() {
    if (!thinkingWatch) return;
    thinkingWatch = false;
    streaming = false;
    transmit({ action: 'pause' });
  }
  // Her question or notice is over and your request still runs: back to waiting for it.
  function backToThinking() {
    if (!isLive() || ending || thinkingWatch) return;
    if (!working()) { listen(); return; }       // nothing of yours runs: your turn
    if (streaming || watching) transmit({ action: 'pause' });
    streaming = false;
    watching = false;
    paused = false;
    paint('thinking', T.thinking);
    startThinking();
  }
  function onThinkingHeard(data) {
    paint('thinking', T.working);
    if (data.long) { note(T.tooLong); return; }
    const text = String(data.text || '').trim();
    if (!text) return;
    if (caption) caption.textContent = T.you + text;
    if (data.command) { onCommand(data.command); return; }
    steer(text);
  }
  // Your words go to the steering box, exactly as if you had typed them there.
  function steer(text) {
    const steering = window.TlamatiniSteering;
    try {
      if (steering && steering.isStopRequest(text)) { cancelRequest(); return; }
    } catch (e) { /* Steering is optional. */ }
    let sent = false;
    try {
      if (steering && steering.canSteer()) {
        sent = steering.sendSpoken(text);
      }
    } catch (e) { sent = false; }
    if (sent) { stats.steers += 1; note(T.steered); } else note(T.steerFailed);
  }
  // "stop" while she works: the same as pressing Cancel.
  function cancelRequest() {
    stats.stops += 1;
    stopThinking();
    asking = null;
    try { window.TlamatiniChat?.cancelRun?.(); } catch (e) { /* The chat shows why. */ }
    awaiting = null;
    badgeText = '';
    sayText(T.cancelled, 'notice');
  }

  // ----------------------------- her toolbar's boxes, said aloud (Angela, 2026-12-05)
  // Ticking a box while Voice Mode is on changes how she works, so she says what it does, in her
  // own voice and in a few words. Multi-Turn also makes every answer much slower, so she says it
  // right after her greeting too when it was already ticked. In the order she says them (Step-by-
  // Step ticks Multi-Turn with it):
  const BOXES = [['step-by-step-enabled', 'stepByStepOn'], ['multi-turn-enabled', 'multiTurnSlow'],
    ['exec-report-enabled', 'execReportOn'], ['ask-execs-enabled', 'askExecsOn'], ['acpx-enabled', 'acpxOn'],
    ['compact-mode-enabled', 'compactModeOn'], ['self-modify-enabled', 'selfModifyOn'],
    ['internetEnabled', 'internetOn']];
  const WITH_MULTI_TURN = ['exec-report-enabled', 'ask-execs-enabled'];   // they work only with Multi-Turn
  const BOX_SETTLE_MS = 500;            // one click can tick more than one box (Step-by-Step, a catalog card)
  // Compact mode and Self-modify are switched by the server a moment after the click: their words wait
  // for its answer, this long at most.
  const SERVER_BOXES = ['compact-mode-enabled', 'self-modify-enabled'];
  const BOX_ASKED_MS = 10000;
  function boxOn(id) {
    const box = document.getElementById(id);
    return !!(box && box.checked) && (!WITH_MULTI_TURN.includes(id) || multiTurnOn());
  }
  function boxText(id) {
    const entry = BOXES.find(item => item[0] === id);
    return entry ? T[entry[1]] : '';
  }
  function seeBoxes() {
    const seen = {};
    BOXES.forEach(([id]) => { seen[id] = boxOn(id); });
    return seen;
  }
  // A box changed: once the click has settled, she says every box that is on now and was not;
  // a box unticked before she said it is not said. With Voice Mode off the avatar says it, in the
  // same words (Angela, 2026-12-07: "uniformize the avatar voice with the rendered voice mode").
  // Only what you change is said: a box the page or the server sets by itself (a restored toolbar,
  // a model that locks Compact mode) only moves what she has seen.
  function onBoxesChanged(byClick) {
    if (byClick) boxBatch = true;
    else if (settleTimer) return;      // a settle is on its way: it reads the server's answer too
    clearTimeout(settleTimer);
    settleTimer = setTimeout(() => {
      settleTimer = null;
      const before = boxesSeen;
      boxesSeen = seeBoxes();
      const fresh = freshBoxes(before, boxBatch);
      boxBatch = false;
      if (ending) return;
      if (!isLive()) { avatarSays(fresh); return; }
      BOXES.forEach(([id]) => {
        if (fresh.includes(id)) boxesWaiting.push(id);
        if (!boxesSeen[id]) {
          boxesWaiting = boxesWaiting.filter(item => item !== id);
          sayQueue = sayQueue.filter(item => item.text !== boxText(id));
        }
      });
      sayBoxes();
    }, BOX_SETTLE_MS);
  }
  // The boxes ticked since `before`: by a click, or by the server answering a click on Compact mode
  // or Self-modify.
  function freshBoxes(before, batch) {
    const now = Date.now();
    return BOXES.map(([id]) => id).filter(id => boxesSeen[id] && !before[id]
      && (batch || (boxAskedUntil[id] || 0) > now));
  }
  // With Voice Mode off the avatar says a ticked box - its balloon and her browser voice, in the
  // order Voice Mode says them; Silent mode keeps only the balloon (avatar.js: TlmAvatar.say).
  function avatarSays(ids) {
    const avatar = window.TlmAvatar;
    if (!ids.length || !avatar || typeof avatar.say !== 'function') return;
    ids.forEach(id => {
      const text = boxText(id);
      if (!text) return;
      stats.avatarBoxNotices += 1;
      try { avatar.say(text, 'box:' + id); } catch (e) { /* The avatar is optional. */ }
    });
  }
  function sayBoxes() {
    clearTimeout(boxTimer);
    if (!isLive() || ending || !boxesWaiting.length) return;
    if (state === 'hearing' || state === 'sending') {                       // your words go first
      boxTimer = setTimeout(sayBoxes, 250);
      return;
    }
    const ids = boxesWaiting;
    boxesWaiting = [];
    ids.forEach(id => {
      const text = boxText(id);
      if (!text || !boxOn(id) || sayQueue.some(item => item.text === text)
          || (sayPending && sayPending.text === text)) return;              // once is enough
      stats.boxNotices += 1;
      // Before her greeting, or while a request of yours sent without Multi-Turn still runs (its
      // answer comes on a turn of its own), she says it right after that.
      if (state === 'starting' || (awaiting && !awaiting.multiTurn)) sayQueue.push({ text, kind: 'notice' });
      else sayText(text, 'notice');
    });
  }

  // --------------------------------------------- Ask Execs by voice (Phase 3)
  function spokenTool(detail) {
    const name = String(detail.agent_display || detail.tool_name || '')
      .replace(/^chat_agent_/i, '').replace(/[_-]+/g, ' ').trim();
    return name || T.aTool;
  }
  // The Proceed/Deny dialog opened (agent_page_dialogs.js): she asks it aloud.
  function onPermission(event) {
    const detail = (event && event.detail) || {};
    if (!isLive() || ending || !detail.request_id || (asking && asking.id === detail.request_id)) return;
    asking = { id: detail.request_id, tool: spokenTool(detail), tries: 0 };
    stats.asked += 1;
    sayText(T.ask(asking.tool), 'question');
  }
  // Your spoken answer to her question: "yes" runs it; "no" or "stop" does not.
  function answerQuestion(data) {
    const current = asking;
    if (data.command === 'repeat') { sayText(T.ask(current.tool), 'question'); return; }
    const decision = data.answer === 'yes' ? 'proceed'
      : (data.answer === 'no' || data.command === 'stop') ? 'deny' : '';
    if (decision) {
      asking = null;
      let done;
      try { done = !!window.TlmExecPermission?.answer(decision, current.id); } catch (e) { done = false; }
      if (done) { stats.answered += 1; note(decision === 'proceed' ? T.allowed : T.denied); }
      backToThinking();
      return;
    }
    current.tries += 1;
    if (current.tries < ASK_TRIES) { sayText(T.askAgain, 'question'); return; }
    asking = null;                     // the dialog stays on the screen for the mouse
    note(T.askOnScreen);
    backToThinking();
  }
  // The dialog closed another way (the mouse, Esc, the run ended): she stops asking.
  function onPermissionClosed(event) {
    const current = asking;
    const id = event && event.detail && event.detail.request_id;
    if (!current || (id && id !== current.id)) return;
    asking = null;
    sayQueue = sayQueue.filter(item => item.kind !== 'question');
    if (sayPending && sayPending.kind === 'question') sayPending.cancelled = true;
    const r = reply;
    if (r && r.kind === 'question') {
      transmit({ action: 'skip', turn_id: r.turn });
      stopPlaying();
      finishReply(r);
      return;
    }
    if (speech) { try { speech.abort(); } catch (e) { /* Already done. */ } return; }
    if (state === 'listening' || state === 'hearing') backToThinking();
  }
  // Your words go through the ordinary chat form: same flags, same history.
  function deliver(text) {
    clearTimeout(retryTimer);
    if (!isLive()) return;
    if (!chatOpen()) { keepAsDraft(text); stop(T.noChat); return; }
    if (!chatReady()) {
      paint('sending', T.waitingChat);
      retryTimer = setTimeout(() => deliver(text), 250);
      return;
    }
    const draft = input.value;
    const draftFromVoice = window.TlamatiniChat.voiceInput;
    awaiting = { text, multiTurn: multiTurnOn() };   // with or without Multi-Turn: which lane answers it
    badgeText = text;
    window.TlamatiniChat.setDraft(text, true);
    paint('thinking', T.thinking);
    form.dataset.voiceMode = 'true';
    try { form.requestSubmit(send); } catch (e) { /* Checked below: the words stay in the box. */ }
    finally { delete form.dataset.voiceMode; }
    if (input.value === text) {        // the chat did not take it
      awaiting = null;
      badgeText = '';
      window.TlamatiniChat.setDraft(draft, draftFromVoice);
      keepAsDraft(text);
      stop(T.noChat);
      return;
    }
    if (draft) window.TlamatiniChat.setDraft(draft, draftFromVoice);
    startThinking();                   // Multi-Turn: listen for "stop" and steering while she works
  }
  function keepAsDraft(text) {
    const current = input.value || '';
    const transcript = current ? current + (/\s$/.test(current) ? '' : ' ') + text : text;
    window.TlamatiniChat.setDraft(transcript, true);
    note(T.keptDraft);
  }
  function plainText(html) {
    try {
      const doc = new DOMParser().parseFromString(String(html || ''), 'text/html');
      return doc.body ? doc.body.textContent || '' : '';
    } catch (e) { return String(html || ''); }
  }
  function lastBotMessage() {
    try {
      const all = chatLog ? chatLog.querySelectorAll('.bot-message') : [];
      return all.length ? all[all.length - 1] : null;
    } catch (e) { return null; }
  }
  // What she reads aloud: the answer's words, without the code, tables and
  // the execution report (those stay on the screen).
  function spokenText(node, fallback) {
    let text = '';
    try {
      const body = node && (node.querySelector('.automated-message-body') || node.querySelector('.automated-message'));
      if (body) {
        const clone = body.cloneNode(true);
        clone.querySelectorAll('pre').forEach(item => item.replaceWith(document.createTextNode(T.code)));
        clone.querySelectorAll('table').forEach(item => item.replaceWith(document.createTextNode(T.table)));
        // A file she made is drawn as a "load in canvas" link, with a "save all received
        // files" link after it: screen controls, not her words (2026-12-04, both were read).
        clone.querySelectorAll('.chat-load-canvas-link').forEach((item, index) =>
          item.replaceWith(document.createTextNode(index ? ' ' : T.code)));
        clone.querySelectorAll('.automated-message-execreport,.exec-report-table,.exec-denied-banner,'
          + 'button,.create-flow,.save-files-anchor,.username,.message-timestamp,.copy-button,script,style,svg,img')
          .forEach(item => item.remove());
        text = clone.textContent || '';
      }
    } catch (e) { text = ''; }
    if (!text.trim()) text = plainText(fallback);
    text = text.replace(/BEGIN-CODE<<<[^>]*>>>[\s\S]*?END-CODE/g, T.code)
      .replace(/END-RESPONSE/g, ' ').replace(/\s+/g, ' ').trim();
    if (text.length > MAX_SPOKEN) text = text.slice(0, MAX_SPOKEN).replace(/\s+\S*$/, '') + '.' + T.rest;
    return text;
  }
  function markSpoken() {
    try {
      const all = chatLog ? chatLog.querySelectorAll('.user-message') : [];
      const last = all.length ? all[all.length - 1] : null;
      if (!last || last.querySelector('.voice-mode-badge')) return;
      const badge = document.createElement('span');
      badge.className = 'voice-mode-badge';
      badge.title = T.spokenTitle;
      badge.textContent = '🎙 ' + T.spoken;
      (last.querySelector('.username') || last).appendChild(badge);
    } catch (e) { /* A missing badge never affects the conversation. */ }
  }
  function squeeze(text) { return String(text || '').replace(/\s+/g, ' ').trim(); }
  // Her fixed status lines ("I'm working on your request", a self-healing
  // retry, ...) are never the answer, whatever the chat's busy flags say.
  function isStatusLine(message) {
    const text = String(message || '');
    if (text.toLowerCase().includes('referenced rephrase:')) return true;
    for (const name of ['isSelfHealingStatusMessage', 'isBusyMessageRequest', 'isBusyMessageContext',
      'isSessionRestoredInfoMessage']) {
      try { if (typeof window[name] === 'function' && window[name](text)) return true; } catch (e) { /* Optional matcher. */ }
    }
    return false;
  }
  // Every chat message passes here. Her status lines keep the chat busy; the
  // first line of hers that leaves the chat free is the answer to your words.
  function onChatMessage(username, message) {
    if (!isLive() || !awaiting) return;
    if (username !== 'Tlamatini') {
      if (badgeText && squeeze(plainText(message)) === squeeze(badgeText)) { markSpoken(); badgeText = ''; }
      return;
    }
    if (isStatusLine(message)) return;
    setTimeout(() => {
      if (!isLive() || !awaiting) return;
      if (inLongOperation || lapseLoadingContext) return;   // still working
      const spokenAlready = awaiting.streamed;
      awaiting = null;
      badgeText = '';
      if (spokenAlready) return;         // she already said it, sentence by sentence
      answer(spokenText(lastBotMessage(), message));
    }, 0);
  }
  function answer(text) {
    if (text) lastAnswer = text;
    if (caption) caption.textContent = T.her + clip(text);
    sayText(text, 'answer');           // Phase 3: her own voice when she has one, else the browser voice
  }
  function speak(text, after) {
    const words = String(text || '').trim();
    streaming = false;
    if (speech) { const old = speech; speech = null; try { old.abort(); } catch (e) { /* Already done. */ } }
    const next = () => setTimeout(() => {
      if (isLive() && state === 'speaking' && !speech && typeof after === 'function') after();
    }, TAIL_MS);
    paint('speaking', T.speaking);
    const voice = window.TLM_VOICE;
    if (!words || !voice || typeof voice.speak !== 'function') { next(); return; }
    // One voice at a time: her own voice fades out and stops first, then the browser voice begins.
    const quieted = yieldVoice();
    const controller = new AbortController();
    speech = controller;
    const done = () => {
      if (speech !== controller) return;
      speech = null;
      if (reply) pumpReply();          // an answer that waited for the browser voice goes on now
      next();
    };
    try { voice.prime?.(); } catch (e) { /* Optional. */ }
    const speakNow = () => {
      if (speech !== controller) return;
      voice.speak(words, { force: true, owner: OWNER, signal: controller.signal }).then(done, done);
    };
    if (quieted) setTimeout(speakNow, FADE_MS + 20); else speakNow();
  }
  // ------------------------------------------------ her voice, sentence by sentence
  // Her own player: Web Audio (path B, chosen in Phase 0), created on the click that
  // starts Voice Mode so the browser lets it play.
  function playerContext() {
    const Context = window.AudioContext || window.webkitAudioContext;
    if (!Context) return null;
    if (!player || player.state === 'closed') {
      try { player = new Context({ latencyHint: 'interactive' }); } catch (e) { player = null; }
      playerGain = null;
    }
    if (player && !playerGain) {
      // Every sentence plays through one gain, so talking over her can fade her voice.
      try { playerGain = player.createGain(); playerGain.connect(player.destination); } catch (e) { playerGain = null; }
    }
    if (player && player.state === 'suspended' && !paused) player.resume().catch(() => { /* Resumed on the next gesture. */ });
    return player;
  }
  function stopPlaying() {
    const current = playing;
    playing = null;
    if (!current) return;
    try { current.source?.stop(); } catch (e) { /* Already stopped. */ }
    try { current.speech?.abort(); } catch (e) { /* Already done. */ }
  }
  function closePlayer() {
    stopPlaying();
    stopLips();
    try { player?.close()?.catch?.(() => { /* Already closed. */ }); } catch (e) { /* Already closed. */ }
    player = null;
    playerGain = null;
  }
  function beginReply(data) {
    if (data.turn_id !== turnId) return;
    const said = sayPending && sayPending.turn === data.turn_id ? sayPending : null;
    if (said) { clearTimeout(sayTimer); sayPending = null; }
    stopPlaying();
    paused = false;
    if (thinkingWatch) { thinkingWatch = false; streaming = false; }   // the server ended that watch
    reply = { turn: data.turn_id, items: new Map(), next: 1, total: null, done: false, busy: false,
      first: true, neural: data.voice === 'neural', kind: String(data.kind || 'answer'), parts: [] };
    if (!said && awaiting) awaiting.streamed = true;   // the conversation lane answers your words
    stats.answers += 1;
    if (said && said.cancelled) {      // her question was answered with the mouse meanwhile
      transmit({ action: 'skip', turn_id: data.turn_id });
      finishReply(reply);
    }
  }
  function replyItem(data) {
    const r = reply;
    if (!r || data.turn_id !== r.turn) return null;
    return r.items.get(data.sentence_id) || null;
  }
  function addSentence(data) {
    const r = reply;
    if (!r || data.turn_id !== r.turn || r.items.has(data.sentence_id)) return;
    r.items.set(data.sentence_id, { id: data.sentence_id, text: String(data.text || ''), audio: !!data.audio,
      ready: !data.audio, chunks: [], rate: 0, engine: '' });
    if (r.kind === 'answer') { r.parts.push(String(data.text || '')); lastAnswer = r.parts.join(' '); }
    pumpReply();
  }
  function speechHeader(data) {
    const item = replyItem(data);
    if (!item) return;
    item.rate = Number(data.rate) || 24000;
    item.engine = String(data.engine || '');
    item.envelope = Array.isArray(data.envelope) ? data.envelope : [];     // her loudness, for her lips
    item.envelopeMs = Number(data.envelope_ms) || 20;
  }
  function speechEnd(data, failed) {
    const item = replyItem(data);
    if (!item || item.ready) return;
    if (failed || !item.chunks.length) item.audio = false;   // the browser voice says this one
    item.ready = true;
    pumpReply();
  }
  function onSpeechFrame(buffer) {
    const r = reply;
    if (!r || buffer.byteLength <= 16) return;
    const view = new DataView(buffer);
    if (view.getUint8(0) !== 0x54 || view.getUint8(1) !== 0x56 || view.getUint8(2) !== 1
        || view.getUint8(3) !== 2 || view.getUint32(12, true) !== r.turn) return;
    const item = r.items.get(view.getUint32(4, true));
    if (!item || item.ready) return;
    const usable = (buffer.byteLength - 16) & ~1;
    item.chunks.push(new Int16Array(buffer.slice(16, 16 + usable)));
  }
  // Her own voice stopped: the browser voice says every sentence still waiting for audio.
  function useBrowserVoice() {
    const r = reply;
    if (!r) return;
    r.items.forEach(item => {
      if (!item.ready) { item.audio = false; item.ready = true; }
    });
    pumpReply();
  }
  function endReply(data) {
    const r = reply;
    if (!r || data.turn_id !== r.turn) return;
    r.total = Number(data.sentences) || 0;
    r.done = true;
    pumpReply();
  }
  // One sentence at a time, in order; each one waits only for its own audio.
  function pumpReply() {
    const r = reply;
    if (!r || r.busy || !isLive()) return;
    if (speech) return;                // never over the browser voice: speak() goes on when it is done
    if (r.done && r.next > r.total) { finishReply(r); return; }
    const item = r.items.get(r.next);
    if (!item) return;
    if (!item.ready) {
      if (!item.waiting) {
        item.waiting = setTimeout(() => {
          if (reply !== r || item.ready) return;
          item.audio = false;     // her voice did not come in time: the browser voice says it
          item.ready = true;
          pumpReply();
        }, AUDIO_WAIT_MS);
      }
      return;
    }
    r.busy = true;
    const after = () => {
      if (reply !== r) return;
      mark(r.turn, item.id, 'end');      // you heard all of it
      r.busy = false;
      r.next += 1;
      setTimeout(pumpReply, GAP_MS);
    };
    if (caption) caption.textContent = T.her + (item.text.length > 280 ? item.text.slice(0, 277) + '…' : item.text);
    if (state !== 'speaking') paint('speaking', T.speaking);
    if (r.first) {
      r.first = false;
      if (finalAt) stats.firstSoundMs = Math.round(performance.now() - finalAt);
    }
    stats.sentences += 1;
    mark(r.turn, item.id, 'start');
    if (item.audio && item.chunks.length && playPcm(item, after)) {
      stats.neuralSentences += 1;
      stats.engine = item.engine;
      startWatch(r);                     // her own voice: you may talk over her
      return;
    }
    speakSentence(item.text, after);
  }
  function playPcm(item, after) {
    const context = playerContext();
    if (!context) return false;
    let total = 0;
    item.chunks.forEach(chunk => { total += chunk.length; });
    if (!total) return false;
    let buffer;
    try { buffer = context.createBuffer(1, total, item.rate || 24000); } catch (e) { return false; }
    const channel = buffer.getChannelData(0);
    let offset = 0;
    item.chunks.forEach(chunk => {
      for (let i = 0; i < chunk.length; i += 1) channel[offset + i] = chunk[i] / 32768;
      offset += chunk.length;
    });
    const source = context.createBufferSource();
    source.buffer = buffer;
    if (playerGain && !paused) {
      try {
        playerGain.gain.cancelScheduledValues(context.currentTime);
        playerGain.gain.setValueAtTime(1, context.currentTime);
      } catch (e) { /* It plays at full volume anyway. */ }
    }
    source.connect(playerGain || context.destination);
    const current = { source, item, startedAt: context.currentTime, duration: buffer.duration };
    playing = current;
    source.onended = () => { if (playing === current) { playing = null; stopLips(); } after(); };
    try { source.start(); } catch (e) { playing = null; return false; }
    current.startedAt = context.currentTime;
    startLips(current);
    return true;
  }
  function speakSentence(text, after) {
    const voice = window.TLM_VOICE;
    if (!text || !voice || typeof voice.speak !== 'function') { setTimeout(after, 0); return; }
    const controller = new AbortController();
    const current = { speech: controller };
    playing = current;
    const done = () => { if (playing === current) playing = null; after(); };
    try { voice.prime?.(); } catch (e) { /* Optional. */ }
    voice.speak(text, { force: true, owner: OWNER, signal: controller.signal }).then(done, done);
  }
  function finishReply(r) {
    if (reply !== r) return;
    reply = null;
    setTimeout(() => {
      if (isLive() && !ending && !reply && !speech && ['speaking', 'thinking', 'starting'].includes(state)) afterSpeaking();
    }, TAIL_MS);
  }
  // ---------------------------------------------- her voice for any text (Phase 3)
  // Her own voice says a text the page has - a Multi-Turn answer, a repeat, her question,
  // a short notice - as a turn of its own (so its audio never mixes with another answer's).
  // One at a time, in order. Without her own voice, or when the server does not take it,
  // the browser voice says it.
  function sayText(text, kind) {
    const words = String(text || '').trim();
    if (!isLive() || ending) return;
    if (!words) { afterSpeaking(); return; }
    if (reply || sayPending || speech) { sayQueue.push({ text: words, kind }); return; }
    stopThinking();
    if (streaming || watching) { transmit({ action: 'pause' }); streaming = false; watching = false; }
    if (caption) caption.textContent = T.her + clip(words);
    if (!neural || !socket || socket.readyState !== WebSocket.OPEN) { speak(words, afterSpeaking); return; }
    turnId += 1;
    const pending = { turn: turnId, text: words, kind };
    sayPending = pending;
    stats.says += 1;
    if (state !== 'speaking') paint('thinking', T.thinking);
    if (!transmit({ action: 'say', turn_id: turnId, text: words, kind })) { sayFailed(pending); return; }
    clearTimeout(sayTimer);
    sayTimer = setTimeout(() => sayFailed(pending), SAY_WAIT_MS);
  }
  function sayFailed(pending) {
    if (sayPending !== pending) return;
    clearTimeout(sayTimer);
    sayPending = null;
    if (pending.cancelled) { afterSpeaking(); return; }
    speak(pending.text, afterSpeaking);      // the browser voice says it
  }
  // She finished saying something: what comes next.
  function afterSpeaking() {
    if (!isLive() || ending || reply || sayPending || speech) return;
    if (sayQueue.length) { const next = sayQueue.shift(); sayText(next.text, next.kind); return; }
    if (asking) { listen(); return; }        // your answer to her question
    if (working()) { backToThinking(); return; }
    listen();
  }
  // ------------------------------------------------------- talking over her
  function mark(turn, sentenceId, event, extra) {
    transmit(Object.assign({ action: 'mark', turn_id: turn, sentence_id: sentenceId, event }, extra || {}));
  }
  // While she speaks in her own voice the microphone stays open: the browser's echo
  // canceller removes her voice (Phase 0, path B), so the Ear hears only you.
  function startWatch(r) {
    if (watching || !r || reply !== r || !isLive() || muted || !stream || !node) return;
    watching = true;
    streaming = true;
    stats.watches += 1;
    transmit({ action: 'watch', turn_id: r.turn });
  }
  function fadeTo(value, context) {
    if (!context || !playerGain) return;
    try {
      const now = context.currentTime;
      playerGain.gain.cancelScheduledValues(now);
      playerGain.gain.setValueAtTime(playerGain.gain.value, now);
      playerGain.gain.linearRampToValueAtTime(value, now + FADE_MS / 1000);
    } catch (e) { /* No fade: the change is immediate. */ }
  }
  // You began talking over her: her voice fades out and waits.
  function pauseVoice(data) {
    const r = reply;
    if (!r || data.turn_id !== r.turn || paused) return;
    paused = true;
    stats.pauses += 1;
    const context = player;
    const began = performance.now();
    fadeTo(0, context);
    clearTimeout(pauseTimer);
    pauseTimer = setTimeout(() => {
      if (!paused || !context || player !== context) return;
      context.suspend().then(() => { stats.pauseMs = Math.round(performance.now() - began); })
        .catch(() => { /* Faded out anyway. */ });
    }, FADE_MS + 10);
    paint('hearing', T.hearing);
  }
  // It was only "mm-hm" (or a cough): she goes on from where she paused.
  function resumeVoice(data) {
    const r = reply;
    if (!r) {
      // Her answer ended while you said it: your turn, as after any answer.
      const wasPaused = paused;
      paused = false;
      clearTimeout(pauseTimer);
      if (wasPaused && player && player.state === 'suspended') player.resume().catch(() => { /* Next answer. */ });
      if (isLive() && !ending && !speech && state === 'hearing') listen();
      return;
    }
    if (!paused || data.turn_id !== r.turn) return;
    paused = false;
    clearTimeout(pauseTimer);
    stats.resumes += 1;
    const context = player;
    if (context) {
      context.resume().then(() => { if (!paused && player === context) fadeTo(1, context); })
        .catch(() => { /* It resumes with the next sentence. */ });
    }
    paint('speaking', T.speaking);
  }
  // You went on talking: she stops, and what you are saying becomes your next turn.
  // The page tells the server where she was, so the chat keeps only what you heard.
  function interrupted(data) {
    const r = reply;
    if (r && data.turn_id === r.turn) {
      const current = playing;
      let sentenceId = 0, mediaMs = 0, durationMs = 0;
      if (current && current.item && player) {
        sentenceId = current.item.id;
        mediaMs = Math.max(0, Math.round((heardTime(player) - current.startedAt) * 1000));
        durationMs = Math.round((current.duration || 0) * 1000);
      }
      mark(r.turn, sentenceId, 'cut', { media_ms: mediaMs, duration_ms: durationMs });
      stats.cuts += 1;
      reply = null;
    }
    stats.interruptions += 1;
    silenceVoice();
    watching = false;
    if (Number.isInteger(data.new_turn_id) && data.new_turn_id > turnId) turnId = data.new_turn_id;
    streaming = true;
    if (caption) caption.textContent = '';
    paint('hearing', T.hearing);
    armIdle();
  }
  function silenceVoice() {
    const context = player;
    const current = playing;
    playing = null;
    paused = false;
    clearTimeout(pauseTimer);
    stopLips();
    const suspended = !!context && context.state === 'suspended';
    if (!suspended) fadeTo(0, context);
    setTimeout(() => {
      try { current?.source?.stop(); } catch (e) { /* Already stopped. */ }
      try { current?.speech?.abort(); } catch (e) { /* Already done. */ }
      if (!context || player !== context) return;
      (context.state === 'suspended' ? context.resume() : Promise.resolve()).then(() => {
        try {
          playerGain?.gain.cancelScheduledValues(context.currentTime);
          playerGain?.gain.setValueAtTime(1, context.currentTime);
        } catch (e) { /* The next sentence sets it. */ }
      }).catch(() => { /* The next answer resumes it. */ });
    }, suspended ? 0 : FADE_MS + 10);
  }
  // One voice at a time. When the browser voice (the avatar's) must speak - her goodbye
  // when you end Voice Mode in the middle of an answer, or a text her own voice could not
  // say - her own voice yields first: the sentence you hear fades out and the rest of that
  // answer is dropped, so the two voices never talk over each other.
  function yieldVoice() {
    const r = reply;
    const sounding = !!playing;
    if (!r && !sounding) return false;
    reply = null;
    watching = false;
    if (r) {
      r.items.forEach(item => clearTimeout(item.waiting));
      if (!ending) transmit({ action: 'skip', turn_id: r.turn });   // the server stops sending it
    }
    stats.yields += 1;
    silenceVoice();
    return sounding;                   // true: her voice is fading out right now
  }
  // The chat card of her cut answer shows what she really said, marked "interrupted".
  function showTruncated(data) {
    try {
      const id = Number(data.message_id);
      const card = id > 0 && chatLog ? chatLog.querySelector('.message[data-message-id="' + id + '"]') : null;
      const body = card && card.querySelector('.automated-message');
      if (!body) return;
      body.textContent = String(data.text || '');
      if (!card.querySelector('.voice-mode-cut')) {
        const badge = document.createElement('span');
        badge.className = 'voice-mode-badge voice-mode-cut';
        badge.title = T.cutTitle;
        badge.textContent = '✂ ' + T.cut;
        (card.querySelector('.username') || card).appendChild(badge);
      }
    } catch (e) { /* The saved answer is already shortened; the card only shows it. */ }
  }
  // Her lips follow the loudness of her real voice (the Mouth's 20 ms envelope).
  function startLips(current) {
    stopLips();
    const presence = window.TlamatiniPresence;
    const envelope = current && current.item && current.item.envelope;
    if (!presence || typeof presence.setMouthLevel !== 'function' || !envelope || !envelope.length) return;
    const step = Math.max(5, Number(current.item.envelopeMs) || 20) / 1000;
    const tick = () => {
      if (playing !== current || !player) {
        lipRaf = 0;
        try { presence.setMouthLevel(0); } catch (e) { /* Optional. */ }
        return;
      }
      const index = Math.floor(Math.max(0, heardTime(player) - current.startedAt) / step);
      const level = paused || index >= envelope.length ? 0 : Number(envelope[index]) || 0;
      try { presence.setMouthLevel(level); } catch (e) { /* Optional. */ }
      stats.lipFrames += 1;
      if (level > stats.lipMax) stats.lipMax = level;
      lipRaf = requestAnimationFrame(tick);
    };
    lipRaf = requestAnimationFrame(tick);
  }
  function stopLips() {
    if (!lipRaf) return;
    try { cancelAnimationFrame(lipRaf); } catch (e) { /* Already stopped. */ }
    lipRaf = 0;
    try { window.TlamatiniPresence?.setMouthLevel?.(0); } catch (e) { /* Optional. */ }
  }
  // The player's time of the sound you HEAR now: the speakers lag the render clock
  // by the device's latency, so her lips (and a cut) follow what reached your ears.
  function heardTime(context) {
    try {
      const stamp = context.getOutputTimestamp && context.getOutputTimestamp();
      if (stamp && stamp.contextTime > 0) return stamp.contextTime;
    } catch (e) { /* Use the render clock. */ }
    return Math.max(0, context.currentTime - (context.outputLatency || context.baseLatency || 0));
  }
  // Stop what she is saying now and the rest of it: Space, or a click on her portrait.
  // Only Space notes the time: Space on a focused Talk button also clicks it, and that
  // click must not end Voice Mode. A click on her portrait never presses Talk.
  function skip(byKey = true) {
    if (state !== 'speaking') return false;
    const r = reply;
    if (r) {
      if (byKey) skippedAt = Date.now();
      transmit({ action: 'skip', turn_id: r.turn });
      finishReply(r);
      stopPlaying();
      return true;
    }
    if (!speech) return false;
    if (byKey) skippedAt = Date.now();
    try { speech.abort(); } catch (e) { /* Already done. */ }
    return true;
  }
  // Her portrait, clicked while Voice Mode is on (avatar.js asks here first). Voice Mode owns
  // the speakers then, so the avatar never adds a voice of its own: a click while she talks
  // stops her at once, as Space does, and a click while she is quiet only shows the avatar's
  // balloon - its words are never said over the open microphone or over an answer on its way.
  function portraitClick() {
    if (!isLive()) return '';
    if (!skip(false)) return 'quiet';
    stats.portraitStops += 1;
    return 'stopped';
  }
  function toggleMute() {
    if (!['listening', 'hearing', 'muted'].includes(state)) return;
    if (muted) {
      muted = false;
      listen();
      return;
    }
    muted = true;
    streaming = false;
    transmit({ action: 'pause' });
    paint('muted', T.muted);
    armIdle();
  }

  // ------------------------------------------------------------ start / end
  async function start() {
    if (isLive()) return;
    if (!window.isSecureContext || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia
        || typeof window.AudioWorkletNode !== 'function') {
      flash(T.needsSecure);
      return;
    }
    if (!chatOpen()) { flash(T.noChat); return; }
    if (!chatReady()) { flash(T.busy); return; }
    try { if (window.TLM_DICTATION?.isActive()) window.TLM_DICTATION.cancel(); } catch (e) { /* Optional. */ }
    try { window.TLM_VOICE?.prime(); } catch (e) { /* Optional. */ }
    playerContext();                   // her voice's player: made on this click, so it may play
    reply = null; neural = false; finalAt = 0;
    lastAnswer = ''; thinkingWatch = false; asking = null; sayPending = null; sayQueue = []; englishNoted = false;
    clearTimeout(sayTimer);
    // A box ticked a moment before Talk and not said yet: she says it right after her greeting.
    const boxesBefore = boxesSeen;
    boxesSeen = seeBoxes(); clearTimeout(boxTimer); clearTimeout(settleTimer); settleTimer = null;
    boxesWaiting = freshBoxes(boxesBefore, boxBatch); boxBatch = false;
    muted = false; ending = false; turnId = 0; seq = 0; mediaMs = 0;
    farewell = ''; awaiting = null; badgeText = '';
    if (caption) caption.textContent = '';
    if (noteLine) noteLine.textContent = '';
    paint('starting', T.starting);
    sayBoxes();
    try {
      await openAudio();
    } catch (error) {
      console.warn('[Voice Mode] The microphone could not be opened:', error);
      if (state === 'starting') stop(T.noMic); else releaseAudio();
      return;
    }
    if (state !== 'starting') { releaseAudio(); return; }
    connect();
  }
  // End by choice: say goodbye when asked to, then stop.
  function end(reason, sayGoodbye, message) {
    if (!isLive() || ending) return;
    ending = true;
    clearTimeout(retryTimer); clearTimeout(idleTimer); clearTimeout(limitTimer);
    streaming = false;
    awaiting = null;
    thinkingWatch = false; asking = null; sayPending = null; sayQueue = [];
    clearTimeout(sayTimer); clearTimeout(boxTimer); clearTimeout(settleTimer); settleTimer = null; boxBatch = false; boxesWaiting = [];
    transmit({ action: 'end', reason });
    const bye = sayGoodbye ? farewell : '';
    releaseAudio();
    if (bye) speak(bye, () => stop(message));
    else stop(message);
  }
  // Stop now: no more listening, speaking or waiting, and the socket closes.
  function stop(message) {
    clearTimeout(retryTimer); clearTimeout(idleTimer); clearTimeout(limitTimer); clearTimeout(pauseTimer);
    streaming = false; awaiting = null; badgeText = ''; ending = false; muted = false;
    watching = false; paused = false;
    thinkingWatch = false; asking = null; sayPending = null; sayQueue = [];
    clearTimeout(sayTimer); clearTimeout(boxTimer); clearTimeout(settleTimer); settleTimer = null; boxBatch = false; boxesWaiting = [];
    if (speech) { const old = speech; speech = null; try { old.abort(); } catch (e) { /* Already done. */ } }
    reply = null;
    closePlayer();
    releaseAudio();
    const current = socket;
    socket = null;
    if (current) { try { current.close(1000); } catch (e) { /* Already closed. */ } }
    paint('off');
    if (message) flash(message);
  }

  // ------------------------------------------------------------------ wiring
  button.addEventListener('click', () => {
    if (Date.now() - skippedAt < 700) return;   // that Space skipped her answer
    if (!isLive()) start();
    else if (ending) stop();           // a second click skips the goodbye
    else end('user', true);
  });
  if (endButton) endButton.addEventListener('click', () => { if (ending) stop(); else end('user', true); });
  if (muteButton) muteButton.addEventListener('click', toggleMute);
  document.addEventListener('keydown', event => {
    if (event.defaultPrevented) return;
    const key = event.key;
    if (event.ctrlKey && event.altKey && !event.shiftKey && !event.metaKey && (key === 'v' || key === 'V')) {
      event.preventDefault();
      if (isLive()) end('user', true); else start();
      return;
    }
    if (!isLive()) return;
    if (key === 'Escape') {
      // dialog_policy.js runs first and keeps an Escape that closes a dialog.
      event.preventDefault();
      if (ending) stop(); else end('user', false);
      return;
    }
    if (event.ctrlKey || event.altKey || event.metaKey || editable(event.target)) return;
    if ((key === 'm' || key === 'M') && !event.repeat) { event.preventDefault(); toggleMute(); }
    else if (key === ' ' && state === 'speaking') { event.preventDefault(); skip(); }
  });
  try {
    if (typeof window.appendChatMessage === 'function') {
      const original = window.appendChatMessage;
      window.appendChatMessage = function (username, message) {
        const result = original.apply(this, arguments);
        try { onChatMessage(username, message); } catch (e) { /* Voice Mode never breaks the chat. */ }
        return result;
      };
    }
  } catch (e) { /* Without the hook Voice Mode still listens; answers are then not read. */ }
  try {
    chatSocket.addEventListener('close', () => { if (isLive()) stop(T.noChat); else refreshButton(); });
    chatSocket.addEventListener('open', refreshButton);
  } catch (e) { /* The chat socket may not exist yet. */ }
  new MutationObserver(refreshButton).observe(send, { attributes: true, childList: true, characterData: true, subtree: true });
  new MutationObserver(refreshButton).observe(input, { attributes: true, attributeFilter: ['disabled'] });
  window.addEventListener('pagehide', () => { if (isLive()) stop(); });
  // Ask Execs by voice: the Proceed/Deny dialog tells Voice Mode when it opens and closes.
  document.addEventListener('tlm:exec-permission', onPermission);
  document.addEventListener('tlm:exec-permission-closed', onPermissionClosed);
  // A toolbar box ticked by hand, by a catalog card or by Step-by-Step: she says what it does.
  document.addEventListener('change', event => {
    const id = event.target && event.target.id;
    if (!BOXES.some(item => item[0] === id)) return;
    if (SERVER_BOXES.includes(id)) boxAskedUntil[id] = Date.now() + BOX_ASKED_MS;
    onBoxesChanged(true);
  });
  // Compact mode and Self-modify change when the server answers; what the page or the server sets
  // by itself (a restored toolbar, a model that locks a box) only moves what she has seen.
  document.addEventListener('tlm:compact-mode-state', () => onBoxesChanged(false));
  function seeRestoredBoxes() { if (!isLive() && !settleTimer) boxesSeen = seeBoxes(); }
  if (document.readyState === 'complete') setTimeout(seeRestoredBoxes, 1500);
  else window.addEventListener('load', () => setTimeout(seeRestoredBoxes, 1500));
  window.TlmVoiceMode = {
    isLive, start, end: () => end('user', false), state: () => state,
    asking: () => !!asking, thinking: () => thinkingWatch,
    // Her portrait was clicked: Voice Mode stops her voice or keeps quiet (one voice at a time).
    portraitClick,
    // For the visible tests: what she spoke and how soon (no words, only counts and times).
    stats: () => Object.assign({}, stats, { neural }),
    // ... and the words each toolbar box makes her say.
    boxNotices: () => BOXES.map(([id, key]) => ({ id, text: T[key] })),
    // A click on Compact mode or Self-modify is waiting for the server: the avatar does not read the
    // server's "is ON" confirmation, because it says that box in these words (avatar.js).
    boxAsked: id => (boxAskedUntil[id] || 0) > Date.now(),
  };
  paint('off');
}());
