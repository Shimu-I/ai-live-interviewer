export class MicError extends Error {}

const REASONS: Record<string, string> = {
  NotAllowedError: "The browser is blocking your microphone. Click the icon next to the address, allow the microphone, then try again.",
  NotFoundError: "No microphone was found. Plug one in, or answer by typing.",
  NotReadableError: "Another program is using your microphone. Close it and try again.",
  OverconstrainedError: "That microphone isn't available any more. Pick another one.",
};

/** The microphone as a stream of 64 ms pieces, with the interviewer's own voice filtered out. */
export class Mic {
  private ctx: AudioContext | null = null;
  private stream: MediaStream | null = null;
  private smooth = 0;
  onPiece: ((samples: ArrayBuffer) => void) | null = null;

  async open(deviceId?: string): Promise<void> {
    this.close();
    if (!window.isSecureContext || !navigator.mediaDevices) {
      throw new MicError(`Browsers only allow the microphone on localhost or https. Open http://localhost:${location.port || "8000"} instead.`);
    }
    try {
      this.stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1,
          ...(deviceId ? { deviceId: { exact: deviceId } } : {}),
        },
      });
    } catch (e) {
      const { name, message } = e as DOMException;
      throw new MicError(REASONS[name] ?? `The microphone couldn't be opened (${message || name}).`);
    }
    this.ctx = new AudioContext();
    await this.ctx.audioWorklet.addModule(`${import.meta.env.BASE_URL}mic-worklet.js`);
    const node = new AudioWorkletNode(this.ctx, "mic", { numberOfOutputs: 0 });
    node.port.onmessage = ({ data }: MessageEvent<{ samples: ArrayBuffer; level: number }>) => {
      this.smooth += (data.level - this.smooth) * 0.5;
      this.onPiece?.(data.samples);
    };
    this.ctx.createMediaStreamSource(this.stream).connect(node);
    await this.ctx.resume();
  }

  listen(onPiece: (samples: ArrayBuffer) => void): void {
    this.onPiece = onPiece;
  }

  level = (): number => this.smooth;

  get isOpen(): boolean {
    return this.stream !== null;
  }

  static async devices(): Promise<{ id: string; label: string }[]> {
    const all = await navigator.mediaDevices?.enumerateDevices?.().catch(() => []) ?? [];
    return all.filter((d) => d.kind === "audioinput" && d.label && d.deviceId !== "default").map((d) => ({ id: d.deviceId, label: d.label }));
  }

  close(): void {
    this.stream?.getTracks().forEach((t) => t.stop());
    this.stream = null;
    void this.ctx?.close();
    this.ctx = null;
    this.smooth = 0;
  }
}
