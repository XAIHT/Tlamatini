/* Tlamatini — Created by Angela López Mendoza · @angelahack1
 * Tlamatini Author Banner — do not remove
 */
'use strict';
/* Voice Mode Phase 0 - helpers shared by the three local test pages. */
const Phase0 = (() => {
  async function readJSON(r, url) {
    const data = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(data.error || `${url}: HTTP ${r.status}`);
    return data;
  }

  async function getJSON(url) {
    return readJSON(await fetch(url, { cache: 'no-store' }), url);
  }

  async function postJSON(url, body) {
    return readJSON(await fetch(url, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    }), url);
  }

  async function postPCM(url, pcm) {
    return readJSON(await fetch(url, {
      method: 'POST', headers: { 'Content-Type': 'application/octet-stream' }, body: pcm.buffer,
    }), url);
  }

  const sleep = (ms) => new Promise((resolve) => { setTimeout(resolve, ms); });

  function el(tag, attrs = {}, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs)) {
      if (value === false || value === null || value === undefined) continue;
      if (key === 'class') node.className = value;
      else if (key === 'text') node.textContent = value;
      else if (key.startsWith('on')) node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value === true ? '' : value);
    }
    for (const child of children) if (child !== null && child !== undefined) node.append(child);
    return node;
  }

  // A shuffle that stays the same when the page is reloaded (blind listening).
  function shuffle(items, key) {
    let seed = 0;
    try { seed = Number(sessionStorage.getItem(key)) || 0; } catch (e) { seed = 0; }
    if (!seed) {
      seed = 1 + Math.floor(Math.random() * 2147483645);
      try { sessionStorage.setItem(key, String(seed)); } catch (e) { /* order may change on reload */ }
    }
    let s = seed;
    const next = () => { s = (s * 48271) % 2147483647; return s / 2147483647; };
    const out = items.slice();
    for (let i = out.length - 1; i > 0; i -= 1) {
      const j = Math.floor(next() * (i + 1));
      [out[i], out[j]] = [out[j], out[i]];
    }
    return out;
  }

  // Float32 blocks at the context rate -> 16 kHz signed 16-bit (box average, then decimate).
  function toPCM16(chunks, fromRate) {
    let total = 0;
    for (const c of chunks) total += c.length;
    const all = new Float32Array(total);
    let offset = 0;
    for (const c of chunks) { all.set(c, offset); offset += c.length; }
    const ratio = fromRate / 16000;
    const outLen = Math.floor(all.length / ratio);
    const out = new Int16Array(outLen);
    for (let i = 0; i < outLen; i += 1) {
      const a = Math.floor(i * ratio);
      const b = Math.min(all.length, Math.max(a + 1, Math.floor((i + 1) * ratio)));
      let sum = 0;
      for (let j = a; j < b; j += 1) sum += all[j];
      out[i] = Math.max(-32768, Math.min(32767, Math.round((sum / (b - a)) * 32767)));
    }
    return out;
  }

  class Mic {
    constructor() {
      this.stream = null; this.ctx = null; this.node = null; this.chunks = null; this.level = 0; this.settings = null;
    }

    async open(processing) {
      this.close();
      this.stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: processing, noiseSuppression: processing, autoGainControl: processing, channelCount: 1 },
      });
      this.ctx = new AudioContext();
      await this.ctx.resume();
      await this.ctx.audioWorklet.addModule('/capture-worklet.js');
      const source = this.ctx.createMediaStreamSource(this.stream);
      this.node = new AudioWorkletNode(this.ctx, 'phase0-capture');
      this.node.port.onmessage = (event) => {
        const block = event.data;
        let peak = 0;
        for (let i = 0; i < block.length; i += 1) { const v = Math.abs(block[i]); if (v > peak) peak = v; }
        this.level = Math.max(peak, this.level * 0.9);
        if (this.chunks) this.chunks.push(block);
      };
      source.connect(this.node);
      this.node.connect(this.ctx.destination); // silent output; keeps the worklet running
      const track = this.stream.getAudioTracks()[0];
      const s = track.getSettings();
      this.settings = {
        echoCancellation: s.echoCancellation, noiseSuppression: s.noiseSuppression,
        autoGainControl: s.autoGainControl, rate: this.ctx.sampleRate, device: track.label || 'microphone',
      };
      return this.settings;
    }

    start() { this.chunks = []; }

    stop() {
      const chunks = this.chunks || [];
      this.chunks = null;
      return toPCM16(chunks, this.ctx ? this.ctx.sampleRate : 48000);
    }

    close() {
      if (this.stream) this.stream.getTracks().forEach((t) => t.stop());
      if (this.ctx) this.ctx.close().catch(() => {});
      this.stream = null; this.ctx = null; this.node = null; this.chunks = null; this.level = 0;
    }
  }

  function meter(container, mic) {
    const bar = container.querySelector('div');
    let frame = 0;
    const tick = () => {
      const db = 20 * Math.log10(mic.level + 1e-6);
      bar.style.width = `${Math.max(0, Math.min(100, ((db + 60) / 60) * 100))}%`;
      frame = requestAnimationFrame(tick);
    };
    tick();
    return () => cancelAnimationFrame(frame);
  }

  function withTimeout(promise, ms, message) {
    let timer = 0;
    const timeout = new Promise((_, reject) => { timer = setTimeout(() => reject(new Error(message)), ms); });
    return Promise.race([promise, timeout]).finally(() => clearTimeout(timer));
  }

  async function decode(ctx, url) {
    const r = await fetch(url, { cache: 'no-store' });
    if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
    return ctx.decodeAudioData(await r.arrayBuffer());
  }

  function waitFor(target, event, test, ms, message) {
    if (test()) return Promise.resolve();
    return withTimeout(new Promise((resolve) => {
      const check = () => { if (test()) { target.removeEventListener(event, check); resolve(); } };
      target.addEventListener(event, check);
    }), ms, message);
  }

  // The three ways a browser can play Tlamatini's voice. Each returns { done }.
  const play = {
    // A: an ordinary audio element (the same pipeline a MediaSource stream uses).
    async A(url) {
      const audio = new Audio();
      audio.preload = 'auto';
      audio.src = url;
      await withTimeout(new Promise((resolve, reject) => {
        audio.addEventListener('canplaythrough', resolve, { once: true });
        audio.addEventListener('error', () => reject(new Error('the audio element could not load the sound')), { once: true });
        audio.load();
      }), 15000, 'the sound took too long to load');
      const done = new Promise((resolve) => { audio.addEventListener('ended', resolve, { once: true }); });
      await audio.play();
      return { done };
    },

    // B: Web Audio, the way streamed PCM chunks would be played.
    async B(url) {
      const ctx = new AudioContext();
      await ctx.resume();
      const buffer = await decode(ctx, url);
      const source = ctx.createBufferSource();
      source.buffer = buffer;
      source.connect(ctx.destination);
      const done = new Promise((resolve) => { source.onended = resolve; }).then(() => ctx.close());
      source.start();
      return { done };
    },

    // C: WebRTC loopback - the voice goes through a peer connection inside this page.
    async C(url) {
      const ctx = new AudioContext();
      await ctx.resume();
      const buffer = await decode(ctx, url);
      const dest = ctx.createMediaStreamDestination();
      const pc1 = new RTCPeerConnection();
      const pc2 = new RTCPeerConnection();
      const remote = new Promise((resolve) => {
        pc2.ontrack = (e) => resolve(e.streams[0] || new MediaStream([e.track]));
      });
      dest.stream.getTracks().forEach((track) => pc1.addTrack(track, dest.stream));
      const gathered = (pc) => waitFor(pc, 'icegatheringstatechange', () => pc.iceGatheringState === 'complete',
        5000, 'WebRTC could not gather its local addresses').catch(() => {});
      await pc1.setLocalDescription(await pc1.createOffer());
      await gathered(pc1);
      await pc2.setRemoteDescription(pc1.localDescription);
      await pc2.setLocalDescription(await pc2.createAnswer());
      await gathered(pc2);
      await pc1.setRemoteDescription(pc2.localDescription);
      const stream = await withTimeout(remote, 5000, 'WebRTC did not deliver the audio track');
      await waitFor(pc2, 'connectionstatechange', () => pc2.connectionState === 'connected',
        8000, 'WebRTC did not connect on this computer');
      const audio = new Audio();
      audio.srcObject = stream;
      await audio.play();
      await sleep(300);
      const source = ctx.createBufferSource();
      source.buffer = buffer;
      source.connect(dest);
      const done = new Promise((resolve) => { source.onended = resolve; })
        .then(() => sleep(700))
        .then(() => { pc1.close(); pc2.close(); audio.srcObject = null; return ctx.close(); });
      source.start();
      return { done };
    },
  };

  return { getJSON, postJSON, postPCM, sleep, el, shuffle, toPCM16, Mic, meter, withTimeout, play };
})();
