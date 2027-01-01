// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** The stick on a USB port, through Web Serial (Chrome and Edge on a computer). */
import type { StickPort } from '../lib/stickProtocol';

interface SerialPortLike {
  readonly readable: ReadableStream<Uint8Array> | null;
  readonly writable: WritableStream<Uint8Array> | null;
  open(o: { baudRate: number; bufferSize?: number }): Promise<void>;
  close(): Promise<void>;
  setSignals(s: { dataTerminalReady?: boolean; requestToSend?: boolean }): Promise<void>;
}
const serial = () => (navigator as { serial?: { requestPort(): Promise<SerialPortLike> } }).serial;

export const hasSerial = () => !!serial();

/** Asks the user to choose the port; null if they cancel. */
export async function choosePort(): Promise<SerialPortLike | null> {
  try {
    return await serial()!.requestPort();
  } catch (e) {
    if ((e as DOMException).name === 'NotFoundError') return null;
    throw e;
  }
}

export async function openStick(port: SerialPortLike): Promise<StickPort> {
  await port.open({ baudRate: 115200, bufferSize: 65536 });
  try {
    await port.setSignals({ dataTerminalReady: true, requestToSend: false });
  } catch (e) {
    await port.close().catch(() => {}); // an open port could not be opened again
    throw e;
  }
  const reader = port.readable!.getReader();
  const writer = port.writable!.getWriter();
  let pending: Promise<ReadableStreamReadResult<Uint8Array>> | null = null;
  return {
    write: (text) => writer.write(new TextEncoder().encode(text)),
    async read(timeoutMs) {
      pending ??= reader.read(); // a read that timed out goes on and is picked up by the next call
      let timer: ReturnType<typeof setTimeout>;
      const late = new Promise<null>((resolve) => { timer = setTimeout(resolve, timeoutMs, null); });
      const result = await Promise.race([pending, late]).finally(() => clearTimeout(timer));
      if (!result) return null;
      pending = null;
      if (result.done) throw new Error('closed');
      return result.value;
    },
    async close() {
      pending?.catch(() => {});
      await reader.cancel().catch(() => {});
      reader.releaseLock();
      writer.releaseLock();
      await port.close().catch(() => {});
    },
  };
}
