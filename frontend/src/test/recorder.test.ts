import { describe, expect, it } from "vitest";
import { TARGET_RATE, encodeWav } from "@/lib/recorder";

async function bytes(b: Blob): Promise<DataView> {
  return new DataView(await new Promise<ArrayBuffer>((res) => { const r = new FileReader(); r.onload = () => res(r.result as ArrayBuffer); r.readAsArrayBuffer(b); }));
}

describe("encodeWav", () => {
  it("writes the 16 kHz mono 16-bit PCM WAV the server's Whisper expects", async () => {
    const v = await bytes(encodeWav(new Float32Array([0, 0.5, -0.5, 1, -1, 2]), TARGET_RATE));
    const tag = (o: number) => String.fromCharCode(v.getUint8(o), v.getUint8(o + 1), v.getUint8(o + 2), v.getUint8(o + 3));
    expect([tag(0), tag(8), tag(12), tag(36)]).toEqual(["RIFF", "WAVE", "fmt ", "data"]);
    expect(v.getUint16(20, true)).toBe(1); // PCM
    expect(v.getUint16(22, true)).toBe(1); // mono
    expect(v.getUint32(24, true)).toBe(16000);
    expect(v.getUint16(34, true)).toBe(16); // bits
    expect(v.getUint32(40, true)).toBe(12); // 6 samples * 2 bytes
    expect(v.byteLength).toBe(44 + 12);
    const s = (i: number) => v.getInt16(44 + i * 2, true);
    expect([s(0), s(1), s(2), s(3), s(4), s(5)]).toEqual([0, 16383, -16384, 32767, -32768, 32767]); // out-of-range is clipped
  });
});
