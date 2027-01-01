// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { execFileSync } from 'node:child_process';
import { existsSync, mkdtempSync, readdirSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, expect, test } from 'vitest';
import { bandpass, detect } from '../src/lib/detect';
import { parseLog } from '../src/lib/log';

const ROOT = join(import.meta.dirname, '../..');
const FIXTURES = join(import.meta.dirname, 'fixtures');

interface Expected { strokes: number[]; turns: [number, number][]; filtered_every_25th: number[] }

function compare(csv: string, json: string) {
  const got = detect(parseLog(readFileSync(csv, 'utf8')));
  const want: Expected = JSON.parse(readFileSync(json, 'utf8'));
  const off = (a: number[], b: number[]) => Math.max(0, ...a.map((x, i) => Math.abs(x - b[i])));
  expect(got.strokes.length).toBe(want.strokes.length);
  expect(got.turns.length).toBe(want.turns.length);
  expect(off(got.strokes, want.strokes)).toBeLessThan(0.001);
  expect(off(got.turns.flat(), want.turns.flat())).toBeLessThan(0.001);
  const sampled = [...got.filtered].filter((_, i) => i % 25 === 0);
  expect(sampled.length).toBe(want.filtered_every_25th.length);
  expect(off(sampled, want.filtered_every_25th)).toBeLessThan(200e-6);
}

describe('detection equals tools/plot_swim_log.py', () => {
  const names = readdirSync(FIXTURES).filter((f) => f.endsWith('.csv'));
  test('has all eight synthetic recordings', () => expect(names.length).toBe(8));
  test.each(names)('%s', (name) => compare(join(FIXTURES, name), join(FIXTURES, name.replace('.csv', '.json'))));

  const python = join(ROOT, '.venv/bin/python');
  const priv = join(ROOT, 'notes-private');
  const real = existsSync(priv) && existsSync(python) ? readdirSync(priv).filter((f) => /^swim_.*\.csv$/.test(f)) : [];
  test.skipIf(!real.length)('real recordings on this computer', { timeout: 60_000 }, () => {
    const dir = mkdtempSync(join(tmpdir(), 'swim-expected-'));
    try {
      execFileSync(python, [join(ROOT, 'tools/make_webapp_fixtures.py'), '--check-private', dir]);
      for (const name of real) compare(join(priv, name), join(dir, name.replace('.csv', '.json')));
    } finally {
      rmSync(dir, { recursive: true });
    }
  });
});

test('the way the stick is worn does not matter', () => {
  const strokes = (name: string) => detect(parseLog(readFileSync(join(FIXTURES, `${name}.csv`), 'utf8'))).strokes.length;
  expect(Math.abs(strokes('lengthwise') - strokes('swim_002_50m'))).toBeLessThanOrEqual(1);
  expect(Math.abs(strokes('askew') - strokes('swim_002_50m'))).toBeLessThanOrEqual(1);
});

test('one sample gives no strokes and no turns', () => {
  const d = detect(parseLog('t_ms,ax,ay,az,gx,gy,gz,temp_c\n0,0,0,1,5,0,0,20'));
  expect([d.strokes, d.turns, d.dt]).toEqual([[], [], 0.02]);
});

test('ten minutes of open water take under two seconds', () => {
  const x = Float64Array.from({ length: 30_001 }, (_, i) => 100 * Math.sin(i / 12));
  const start = performance.now();
  bandpass(x, 0.02);
  expect(performance.now() - start).toBeLessThan(2000);
});
