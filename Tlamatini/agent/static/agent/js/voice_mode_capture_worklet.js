/* Tlamatini — Created by Angela López Mendoza · @angelahack1
 * Tlamatini Author Banner — do not remove
 * Voice Mode capture (runs on the browser's audio thread): the microphone, at
 * whatever rate the browser uses, becomes 16 kHz 16-bit mono frames of 20 ms
 * (320 samples), each sent with its loudness. Nothing here decides anything;
 * the page chooses when frames go to the server.
 */
/* global registerProcessor, AudioWorkletProcessor, sampleRate */
class TlmVoiceCapture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.step = 16000 / sampleRate;   // output samples per input sample
    this.carry = 0;
    this.acc = 0;
    this.count = 0;
    this.frame = new Int16Array(320);
    this.fill = 0;
    this.energy = 0;
    this.running = true;
    this.port.onmessage = event => {
      if (event.data && event.data.type === 'stop') this.running = false;
    };
  }

  push(value) {
    const v = value > 1 ? 1 : (value < -1 ? -1 : value);
    this.frame[this.fill++] = v < 0 ? v * 0x8000 : v * 0x7fff;
    this.energy += v * v;
    if (this.fill === this.frame.length) {
      const rms = Math.sqrt(this.energy / this.frame.length);
      this.port.postMessage({ pcm: this.frame.buffer, rms }, [this.frame.buffer]);
      this.frame = new Int16Array(320);
      this.fill = 0;
      this.energy = 0;
    }
  }

  process(inputs) {
    if (!this.running) return false;
    const input = inputs[0];
    if (!input || !input.length || !input[0]) return true;
    const channels = input.length;
    const length = input[0].length;
    for (let i = 0; i < length; i++) {
      let sample = 0;
      for (let c = 0; c < channels; c++) sample += input[c][i];
      // A box filter over each output period: enough for speech, and cheap.
      this.acc += sample / channels;
      this.count++;
      this.carry += this.step;
      if (this.carry >= 1) {
        const v = this.acc / this.count;
        while (this.carry >= 1) {
          this.carry -= 1;
          this.push(v);
        }
        this.acc = 0;
        this.count = 0;
      }
    }
    return true;
  }
}

registerProcessor('tlm-voice-capture', TlmVoiceCapture);
