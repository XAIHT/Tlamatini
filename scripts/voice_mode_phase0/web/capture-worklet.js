/* Tlamatini — Created by Angela López Mendoza · @angelahack1
 * Tlamatini Author Banner — do not remove
 */
/* Voice Mode Phase 0 - copies every 128-frame block of the microphone to the page. */
/* global registerProcessor, AudioWorkletProcessor */
class Phase0Capture extends AudioWorkletProcessor {
  process(inputs) {
    const channel = inputs[0] && inputs[0][0];
    if (channel && channel.length) this.port.postMessage(channel.slice(0));
    return true;
  }
}
registerProcessor('phase0-capture', Phase0Capture);
