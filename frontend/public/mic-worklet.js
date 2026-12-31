// Runs on the browser's audio thread. Turns the microphone into 16 kHz mono, 16-bit, in
// pieces of 64 ms, and measures how loud it is.
const TARGET = 16000;
const PIECE = 1024;

class Mic extends AudioWorkletProcessor {
  constructor() {
    super();
    this.ratio = sampleRate / TARGET;
    this.position = 0;
    this.sum = 0;
    this.count = 0;
    this.out = new Int16Array(PIECE);
    this.filled = 0;
    this.energy = 0;
  }

  process(inputs) {
    const channel = inputs[0] && inputs[0][0];
    if (!channel) return true;
    for (let i = 0; i < channel.length; i++) {
      // Averaging the samples that fall into one output sample also removes most of the
      // sound that is too high for 16 kHz.
      this.sum += channel[i];
      this.count++;
      this.position++;
      if (this.position < this.ratio) continue;
      this.position -= this.ratio;
      const value = Math.max(-1, Math.min(1, this.sum / this.count));
      this.sum = this.count = 0;
      this.energy += value * value;
      this.out[this.filled++] = value * 32767;
      if (this.filled === PIECE) {
        const piece = this.out;
        this.port.postMessage({ samples: piece.buffer, level: Math.sqrt(this.energy / PIECE) }, [piece.buffer]);
        this.out = new Int16Array(PIECE);
        this.filled = 0;
        this.energy = 0;
      }
    }
    return true;
  }
}

registerProcessor("mic", Mic);
