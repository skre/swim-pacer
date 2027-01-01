// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** Talks to firmware/m5sticks3-log and m5sticks3-pacer over their serial commands LS, DUMP and CLEAR, and PLAN of the pacer. */

export interface StickPort {
  write(text: string): Promise<void>;
  /** The next bytes, or null if nothing arrives within timeoutMs. */
  read(timeoutMs: number): Promise<Uint8Array | null>;
  close(): Promise<void>;
}
export interface Listed { name: string; bytes: number }
export interface StickFile { name: string; raw: string }

export class StickError extends Error {
  /**
   * silent: no recordings or no answer; recording: a recording is running; interrupted: the stream ended early;
   * mismatch: bytes got lost; changed: the stick holds something else than expected;
   * plan-silent: no answer to a plan, as from the plain logger; refused: the stick cannot read the plan
   */
  constructor(readonly code: 'silent' | 'recording' | 'interrupted' | 'mismatch' | 'changed' | 'plan-silent' | 'refused') {
    super(code);
    this.name = 'StickError';
  }
}

const LIST_TRIES = 5;
const LIST_WAIT_MS = 1000;
const LIST_QUIET_MS = 700;
const DATA_WAIT_MS = 5000;
const BUSY = 'ERR: Stop recording first.';

const baseName = (path: string) => path.split('/').pop()!;
const decode = (bytes: Uint8Array) => new TextDecoder('utf-8', { ignoreBOM: true }).decode(bytes);

export function parseListing(text: string): Listed[] {
  const found = new Map<string, number>();
  for (const line of text.split('\n')) {
    const m = /^(\S+)\t(\d+) bytes$/.exec(line.trim());
    if (m) found.set(baseName(m[1]), Number(m[2]));
  }
  return [...found].map(([name, bytes]) => ({ name, bytes }));
}

/** Cuts files out of a DUMP by the byte count in their header, so their content may look like anything. */
export class DumpParser {
  private store = new Uint8Array(4096);
  private buffer = this.store.subarray(0, 0); // the part of store that is waiting to be read
  private current: Listed | null = null;
  private out: StickFile[] = [];
  private received = 0;

  constructor(private expected: Listed[]) {}

  get done() { return this.out.length === this.expected.length; }
  get progress() {
    const total = this.expected.reduce((n, f) => n + f.bytes, 0);
    return this.done ? 1 : Math.min(1, (this.received + (this.current ? this.buffer.length : 0)) / Math.max(1, total));
  }

  push(chunk: Uint8Array) {
    const start = this.buffer.byteOffset;
    const length = this.buffer.length + chunk.length;
    if (start + length > this.store.length) {
      const larger = new Uint8Array(2 * length); // doubling keeps thousands of small chunks cheap
      larger.set(this.buffer);
      larger.set(chunk, this.buffer.length);
      this.store = larger;
      this.buffer = larger.subarray(0, length);
    } else {
      this.store.set(chunk, start + this.buffer.length);
      this.buffer = this.store.subarray(start, start + length);
    }
    while (!this.done && (this.current ? this.takeFile(this.current) : this.takeHeader()));
  }

  files(): StickFile[] {
    if (!this.done) throw new StickError('interrupted');
    return this.out;
  }

  private takeHeader(): boolean {
    const end = this.buffer.indexOf(10);
    if (end < 0) return false;
    const line = decode(this.buffer.subarray(0, end)).trim();
    this.buffer = this.buffer.subarray(end + 1);
    if (line === BUSY) throw new StickError('recording');
    const m = /^--- FILE (\S+) \((\d+) bytes\) ---$/.exec(line);
    if (m) {
      this.current = { name: baseName(m[1]), bytes: Number(m[2]) };
      const want = this.expected[this.out.length];
      if (want.name !== this.current.name || want.bytes !== this.current.bytes) throw new StickError('mismatch');
    }
    return true;
  }

  private takeFile({ name, bytes }: Listed): boolean {
    const end = this.buffer.indexOf(10, bytes + 1); // the line after the content is the END marker
    if (end < 0) {
      if (this.buffer.length > bytes + 300) throw new StickError('mismatch');
      return false;
    }
    const m = /^\n--- END (\S+) ---$/.exec(decode(this.buffer.subarray(bytes, end)).trimEnd());
    if (!m || baseName(m[1]) !== name) throw new StickError('mismatch');
    this.out.push({ name, raw: decode(this.buffer.subarray(0, bytes)) });
    this.received += bytes;
    this.buffer = this.buffer.subarray(end + 1);
    this.current = null;
    return true;
  }
}

/** Any failure of the cable or the port becomes 'interrupted'. */
async function guarded<T>(work: () => Promise<T>): Promise<T> {
  try {
    return await work();
  } catch (e) {
    throw e instanceof StickError ? e : new StickError('interrupted');
  }
}

/** Opening the port can restart the stick, so ask until it answers. The list has no end mark: silence ends it. */
async function list(port: StickPort): Promise<Listed[]> {
  let text = '';
  for (let i = 0; i < LIST_TRIES; i++) {
    await port.write('LS\n');
    let chunk = await port.read(LIST_WAIT_MS);
    while (chunk) {
      text += decode(chunk);
      chunk = await port.read(LIST_QUIET_MS);
    }
    const found = parseListing(text);
    if (found.length) return found;
  }
  throw new StickError('silent');
}

export function transfer(port: StickPort, onProgress: (share: number) => void = () => {}): Promise<StickFile[]> {
  return guarded(async () => {
    const parser = new DumpParser(await list(port));
    await port.write('DUMP\n');
    while (!parser.done) {
      const chunk = await port.read(DATA_WAIT_MS);
      if (!chunk) break;
      parser.push(chunk);
      onProgress(parser.progress);
    }
    return parser.files();
  });
}

/** Empties the stick, but only if it holds exactly the files that were saved. */
export function clear(port: StickPort, saved: Listed[]): Promise<void> {
  return guarded(async () => {
    const key = (files: Listed[]) => files.map((f) => `${f.name} ${f.bytes}`).sort().join('\n');
    if (key(await list(port)) !== key(saved)) throw new StickError('changed');
    await port.write('CLEAR\n');
    let answer = '';
    while (!answer.includes('OK: LittleFS cleared.')) {
      const chunk = await port.read(DATA_WAIT_MS);
      if (!chunk) throw new StickError('interrupted');
      answer += decode(chunk);
      if (answer.includes(BUSY)) throw new StickError('recording');
    }
  });
}

/** Sends a plan as written by writePlan. The stick repeats what it stored. */
export function sendPlan(port: StickPort, plan: string): Promise<void> {
  return guarded(async () => {
    let answer = '';
    for (let i = 0; i < LIST_TRIES; i++) {
      await port.write(`PLAN ${plan}\n`);
      let chunk = await port.read(LIST_WAIT_MS);
      while (chunk) {
        answer += decode(chunk);
        const lines = answer.split('\n').slice(0, -1).map((l) => l.trim());
        if (lines.includes(`PLAN ${plan}`)) return;
        if (lines.includes(BUSY)) throw new StickError('recording');
        if (lines.includes('ERR: Bad plan.')) throw new StickError('refused');
        chunk = await port.read(LIST_QUIET_MS);
      }
    }
    throw new StickError('plan-silent');
  });
}

/** Splits a saved terminal capture of DUMP by its marker lines, like tools/split_dump.py. */
export function splitDump(text: string): StickFile[] {
  const files: StickFile[] = [];
  let name: string | null = null;
  let lines: string[] = [];
  for (const line of text.split(/\r?\n/)) {
    const start = /^--- FILE\s+([^\s(]+)(?:\s*\([^)]*\))?\s*---$/.exec(line.trim());
    if (start) {
      name = baseName(start[1]);
      lines = [];
    } else if (name && /^--- END\s+\S+\s*---$/.test(line.trim())) {
      files.push({ name, raw: `${lines.join('\n').trim()}\n` });
      name = null;
    } else if (name && !/^(ERR|OK):/.test(line)) {
      lines.push(line);
    }
  }
  return files;
}
