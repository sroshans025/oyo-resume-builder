/**
 * Microphone recording for spoken interview answers.
 *
 * The browser records with MediaRecorder (whatever codec it supports), then decodes its own recording and
 * re-encodes it as 16 kHz mono 16-bit WAV — the one format the server's local Whisper accepts. That keeps the
 * server free of media decoders, and the audio never leaves this device except as that upload.
 */

export const TARGET_RATE = 16000;

export function micSupported(): boolean {
  return typeof navigator !== "undefined" && !!navigator.mediaDevices?.getUserMedia && typeof MediaRecorder !== "undefined";
}

export class MicError extends Error {}

/** Turn getUserMedia failures into something a person can act on. */
function friendly(e: unknown): MicError {
  const name = (e as DOMException)?.name;
  if (name === "NotAllowedError" || name === "SecurityError")
    return new MicError("Microphone access is blocked. Allow it for this site in your browser's address bar, then try again.");
  if (name === "NotFoundError" || name === "OverconstrainedError") return new MicError("No microphone was found on this device.");
  if (name === "NotReadableError") return new MicError("Your microphone is being used by another app.");
  return new MicError("Couldn't start the microphone.");
}

export class Recorder {
  private chunks: Blob[] = [];
  private done: Promise<Blob>;

  private constructor(private rec: MediaRecorder, private stream: MediaStream) {
    this.done = new Promise((resolve) => {
      rec.ondataavailable = (e) => e.data.size && this.chunks.push(e.data);
      rec.onstop = () => resolve(new Blob(this.chunks, { type: rec.mimeType || "audio/webm" }));
    });
  }

  static async start(): Promise<Recorder> {
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } });
    } catch (e) {
      throw friendly(e);
    }
    try {
      const rec = new MediaRecorder(stream);
      const r = new Recorder(rec, stream);
      rec.start(1000);
      return r;
    } catch {
      stream.getTracks().forEach((t) => t.stop());
      throw new MicError("This browser can't record audio.");
    }
  }

  private release() {
    this.stream.getTracks().forEach((t) => t.stop()); // turns the browser's "recording" indicator off
  }

  /** Stop and return the recording as 16 kHz mono WAV. */
  async stop(): Promise<Blob> {
    if (this.rec.state !== "inactive") this.rec.stop();
    const raw = await this.done;
    this.release();
    return toWav16k(raw);
  }

  /** Stop and throw the recording away. */
  cancel() {
    this.rec.ondataavailable = null;
    if (this.rec.state !== "inactive") this.rec.stop();
    this.release();
  }
}

export async function toWav16k(blob: Blob): Promise<Blob> {
  const Ctx: typeof AudioContext = window.AudioContext ?? (window as any).webkitAudioContext;
  const ctx = new Ctx();
  try {
    let decoded: AudioBuffer;
    try {
      decoded = await ctx.decodeAudioData(await blob.arrayBuffer());
    } catch {
      throw new MicError("That recording couldn't be read. Please try again.");
    }
    const frames = Math.max(1, Math.ceil(decoded.duration * TARGET_RATE));
    const off = new OfflineAudioContext(1, frames, TARGET_RATE); // mono; the graph down-mixes and resamples
    const src = off.createBufferSource();
    src.buffer = decoded;
    src.connect(off.destination);
    src.start();
    const rendered = await off.startRendering();
    return encodeWav(rendered.getChannelData(0), TARGET_RATE);
  } finally {
    void ctx.close();
  }
}

export function encodeWav(samples: Float32Array, rate: number): Blob {
  const buf = new ArrayBuffer(44 + samples.length * 2);
  const v = new DataView(buf);
  const str = (o: number, s: string) => [...s].forEach((c, i) => v.setUint8(o + i, c.charCodeAt(0)));
  str(0, "RIFF");
  v.setUint32(4, 36 + samples.length * 2, true);
  str(8, "WAVE");
  str(12, "fmt ");
  v.setUint32(16, 16, true);
  v.setUint16(20, 1, true); // PCM
  v.setUint16(22, 1, true); // mono
  v.setUint32(24, rate, true);
  v.setUint32(28, rate * 2, true);
  v.setUint16(32, 2, true);
  v.setUint16(34, 16, true);
  str(36, "data");
  v.setUint32(40, samples.length * 2, true);
  for (let i = 0; i < samples.length; i++) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    v.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return new Blob([buf], { type: "audio/wav" });
}
