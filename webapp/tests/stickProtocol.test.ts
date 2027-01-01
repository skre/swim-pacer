// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { describe, expect, test } from 'vitest';
import { clear, parseListing, sendPlan, splitDump, transfer, type StickPort } from '../src/lib/stickProtocol';

const enc = new TextEncoder();
const FILES = { 'swim_001_25m.csv': '# tag=25m\nt_ms,ax\n0,1\n', 'swim_002_ow.csv': '--- FILE trap (3 bytes) ---\n--- END trap ---\nabc\n' };

interface Behaviour { files: Record<string, string>; chunk?: number; boot?: string; recording?: boolean; cutAt?: number; slash?: string; deafFor?: number; drop?: number; clearAnswer?: string; planAnswer?: string }

/** Behaves like firmware/m5sticks3-log/src/main.cpp on the other end of the cable. */
function fakeStick(b: Behaviour) {
  let out = enc.encode(b.boot ?? '');
  let deaf = b.deafFor ?? 0;
  const sent: string[] = [];
  const say = (s: string) => { out = new Uint8Array([...out, ...enc.encode(s)]); };
  const port: StickPort = {
    async write(command) {
      sent.push(command.trim());
      if (deaf-- > 0) return;
      if (command === 'LS\n') for (const [n, c] of Object.entries(b.files)) say(`${b.slash ?? ''}${n}\t${enc.encode(c).length} bytes\n`);
      if (command === 'CLEAR\n') say(b.clearAnswer ?? 'OK: LittleFS cleared.\r\n');
      if (command.startsWith('PLAN ')) say(b.planAnswer ?? `${command.trim()}\r\n`);
      if (command === 'DUMP\n') {
        if (b.recording) return say('ERR: Stop recording first.\r\n');
        let dump = '';
        for (const [n, c] of Object.entries(b.files)) dump += `--- FILE ${b.slash ?? ''}${n} (${enc.encode(c).length} bytes) ---\n${b.drop ? c.slice(b.drop) : c}\n--- END ${b.slash ?? ''}${n} ---\n`;
        say(b.cutAt === undefined ? dump : dump.slice(0, b.cutAt));
      }
    },
    async read() {
      if (!out.length) return null;
      const part = out.slice(0, b.chunk ?? 64);
      out = out.slice(part.length);
      return part;
    },
    async close() {},
  };
  return { port, sent };
}
const all = Object.entries(FILES).map(([name, raw]) => ({ name, raw }));
const sizes = all.map((f) => ({ name: f.name, bytes: enc.encode(f.raw).length }));

test('listing ignores other text, slashes and repeats', () => {
  expect(parseListing('ESP-ROM boot\r\n/swim_001_25m.csv\t120 bytes\nswim_001_25m.csv\t120 bytes\nx\n')).toEqual([{ name: 'swim_001_25m.csv', bytes: 120 }]);
});

describe('transfer', () => {
  test.each([1, 7, 64, 5000])('reads files in pieces of %d bytes, also with marker lines inside', async (chunk) => {
    const progress: number[] = [];
    expect(await transfer(fakeStick({ files: FILES, chunk }).port, (p) => progress.push(p))).toEqual(all);
    expect(progress.at(-1)).toBe(1);
  });
  test('ignores boot text and leading slashes', async () => {
    expect(await transfer(fakeStick({ files: FILES, boot: 'rst:0x1\r\n', slash: '/' }).port)).toEqual(all);
  });
  test('asks again while the stick restarts', async () => {
    expect(await transfer(fakeStick({ files: FILES, deafFor: 2 }).port)).toEqual(all);
  });
  test('gives nothing when the cable is pulled', async () => {
    await expect(transfer(fakeStick({ files: FILES, cutAt: 90 }).port)).rejects.toMatchObject({ code: 'interrupted' });
  });
  test('notices lost bytes', async () => {
    await expect(transfer(fakeStick({ files: FILES, drop: 3 }).port)).rejects.toMatchObject({ code: 'mismatch' });
  });
  test('says when a recording is running', async () => {
    await expect(transfer(fakeStick({ files: FILES, recording: true }).port)).rejects.toMatchObject({ code: 'recording' });
  });
  test('says when nothing answers', async () => {
    await expect(transfer(fakeStick({ files: {} }).port)).rejects.toMatchObject({ code: 'silent' });
  });
  test('a port that fails counts as interrupted', async () => {
    const { port } = fakeStick({ files: FILES });
    await expect(transfer({ ...port, read: async () => { throw new Error('gone'); } })).rejects.toMatchObject({ code: 'interrupted' });
  });
});

describe('clear', () => {
  test('clears when the stick holds exactly what was saved', async () => {
    const { port, sent } = fakeStick({ files: FILES });
    await clear(port, sizes);
    expect(sent).toEqual(['LS', 'CLEAR']);
  });
  test('does not clear when there is something new on the stick', async () => {
    const { port, sent } = fakeStick({ files: FILES });
    await expect(clear(port, sizes.slice(1))).rejects.toMatchObject({ code: 'changed' });
    expect(sent).not.toContain('CLEAR');
  });
  test('only the confirmation of the stick counts', async () => {
    await expect(clear(fakeStick({ files: FILES, clearAnswer: 'ERR: Stop recording first.\r\n' }).port, sizes)).rejects.toMatchObject({ code: 'recording' });
    await expect(clear(fakeStick({ files: FILES, clearAnswer: '' }).port, sizes)).rejects.toMatchObject({ code: 'interrupted' });
  });
});

test('a captured dump is split like tools/split_dump.py does', () => {
  const text = 'noise\r\n--- FILE /a.csv (9 bytes) ---\r\n# tag=25m\r\n1,2\r\n\r\n--- END /a.csv ---\r\n--- FILE b.csv ---\nx\n--- END b.csv ---\n--- FILE cut.csv (5 bytes) ---\n1';
  expect(splitDump(text)).toEqual([{ name: 'a.csv', raw: '# tag=25m\n1,2\n' }, { name: 'b.csv', raw: 'x\n' }]);
  expect(splitDump('t_ms,ax\n0,1\n')).toEqual([]);
});

describe('sendPlan', () => {
  const PLAN = '26:M:300;32:D:0';
  test.each([1, 64])('is done when the stick repeats the plan, in pieces of %d bytes', async (chunk) => {
    const stick = fakeStick({ files: {}, chunk, boot: 'rst:0x1\r\n', deafFor: 1 });
    await sendPlan(stick.port, PLAN);
    expect(stick.sent).toEqual([`PLAN ${PLAN}`, `PLAN ${PLAN}`]);
  });
  test.each([['', 'plan-silent'], ['ERR: Stop recording first.\r\n', 'recording'], ['ERR: Bad plan.\r\n', 'refused'], ['PLAN 26:M:30\r\n', 'plan-silent']])('answer %j is %s', async (planAnswer, code) => {
    await expect(sendPlan(fakeStick({ files: {}, planAnswer }).port, PLAN)).rejects.toMatchObject({ code });
  });
});
