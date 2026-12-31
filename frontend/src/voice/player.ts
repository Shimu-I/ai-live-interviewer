import { toBytes } from "./words";

export type Piece = { turn: number; line: number; text: string; seconds: number; audio: string };

/** Plays the interviewer's lines one after another without gaps. */
export class Player {
  private ctx: AudioContext | null = null;
  private meter: AnalyserNode | null = null;
  private samples = new Float32Array(512);
  private queue: { piece: Piece; sound: Promise<AudioBuffer | null> }[] = [];
  private source: AudioBufferSourceNode | null = null;
  private busy = false;
  private generation = 0;
  private startedAt = 0;
  current: Piece | null = null;

  constructor(private onStart: (piece: Piece) => void, private onIdle: () => void) {}

  /** Must be called from a click: browsers only allow sound after one. */
  async unlock(): Promise<void> {
    if (!this.ctx) {
      this.ctx = new AudioContext();
      this.meter = this.ctx.createAnalyser();
      this.meter.fftSize = 512;
      this.meter.connect(this.ctx.destination);
    }
    await this.ctx.resume();
  }

  add(piece: Piece): void {
    const ctx = this.ctx;
    // Decoding starts at once, so the next line is ready when this one ends.
    const sound = ctx ? ctx.decodeAudioData(toBytes(piece.audio)).catch(() => null) : Promise.resolve(null);
    this.queue.push({ piece, sound });
    void this.next();
  }

  private async next(): Promise<void> {
    if (this.busy) return;
    const item = this.queue.shift();
    if (!item) {
      this.onIdle();
      return;
    }
    this.busy = true;
    const mine = this.generation;
    const sound = await item.sound;
    if (mine !== this.generation) return;
    const done = () => {
      if (mine !== this.generation) return;
      this.busy = false;
      this.source = null;
      this.current = null;
      void this.next();
    };
    this.current = item.piece;
    this.startedAt = this.ctx?.currentTime ?? 0;
    this.onStart(item.piece);
    if (!this.ctx || !this.meter || !sound) {
      done(); // unplayable: move on, don't stop the interview
      return;
    }
    this.source = this.ctx.createBufferSource();
    this.source.buffer = sound;
    this.source.connect(this.meter);
    this.source.onended = done;
    this.source.start();
  }

  /** How far into the current line we are, 0 to 1. */
  progress(): number {
    if (!this.current || !this.ctx) return 1;
    return Math.min(1, (this.ctx.currentTime - this.startedAt) / Math.max(0.05, this.current.seconds));
  }

  level = (): number => {
    if (!this.meter || !this.source) return 0;
    this.meter.getFloatTimeDomainData(this.samples);
    let sum = 0;
    for (const v of this.samples) sum += v * v;
    return Math.sqrt(sum / this.samples.length);
  };

  hush(): void {
    this.generation++;
    this.queue = [];
    this.busy = false;
    this.current = null;
    const source = this.source;
    this.source = null;
    if (source) {
      source.onended = null;
      try {
        source.stop();
      } catch {
        // It had already ended by itself.
      }
    }
  }

  get idle(): boolean {
    return !this.busy && this.queue.length === 0;
  }

  hold = () => this.ctx?.suspend();
  release = () => this.ctx?.resume();

  close(): void {
    this.hush();
    void this.ctx?.close();
    this.ctx = null;
  }
}
