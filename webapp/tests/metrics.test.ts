// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { describe, expect, test } from 'vitest';
import { kpis, strokeRate } from '../src/lib/metrics';
import type { Kind, Section } from '../src/lib/sections';

const sec = (start: number, end: number, lengths = 1, kind: Kind = 'kraul'): Section =>
  ({ id: `${start}`, start, end, lengths, kind, note: '', source: 'proposed' });
const spread = (start: number, end: number, n: number) => Array.from({ length: n }, (_, i) => start + ((i + 0.5) * (end - start)) / n);

const two = [sec(0, 15.7), sec(15.7, 18.2, 0, 'pause'), sec(18.2, 39)];
const strokes = [...spread(0, 15.7, 10), ...spread(18.2, 39, 14)];

describe('kpis', () => {
  test('two lengths of 25 m', () => {
    const { values: v, reasons } = kpis(two, strokes, 25, null);
    expect(v.swimTime).toBeCloseTo(36.5);
    expect(v.distance).toBe(50);
    expect(v.spm).toBeCloseTo(39.45, 2);
    expect(v.strokesPerLength).toBe(12);
    expect(v.distancePerStroke).toBeCloseTo(2.083, 3);
    expect(v.pace100).toBeCloseTo(73);
    expect(v.swolf).toBeCloseTo(30.25);
    expect([v.drift, reasons.drift]).toEqual([null, 'too-few-lengths']);
    expect([v.inTarget, reasons.inTarget]).toEqual([null, 'no-target']);
  });
  test('a partial length counts for time and stroke rate only', () => {
    const { values: v } = kpis([...two, sec(40, 46, 0)], [...strokes, 41, 42, 43], 25, null);
    expect(v.swimTime).toBeCloseTo(42.5);
    expect(v.spm).toBeCloseTo((27 / 42.5) * 60);
    expect([v.distance, v.strokesPerLength, v.pace100]).toEqual([50, 12, expect.closeTo(73)]);
  });
  test('strokes inside a rest do not count', () => {
    expect(kpis(two, [...strokes, 17], 25, null).values.strokesPerLength).toBe(12);
  });
  test('a section of two lengths', () => {
    const { values: v } = kpis([sec(0, 40, 2)], spread(0, 40, 26), 25, null);
    expect([v.distance, v.strokesPerLength, v.swolf]).toEqual([50, 13, 33]);
  });
  test('fatigue compares the last third with the first', () => {
    const four = [0, 20, 40, 60].map((s) => sec(s, s + 20));
    const st = [14, 14, 13, 12].flatMap((n, i) => spread(i * 20, i * 20 + 20, n));
    expect(kpis(four, st, 25, null).values.drift).toBeCloseTo(-6);
  });
  test('target share is weighted by time', () => {
    const { values: v } = kpis([sec(0, 10)], [1, 2.5, 3.5], 25, { spm: 40, tolerance: 2 });
    expect(v.inTarget).toBeCloseTo(0.6);
    expect(v.aboveTarget).toBeCloseTo(0.4);
  });
  test('says why something is missing and never returns NaN', () => {
    const none = kpis([sec(0, 30)], [], 25, { spm: 40, tolerance: 2 });
    expect(none.reasons).toMatchObject({ spm: 'no-strokes', distancePerStroke: 'no-strokes', inTarget: 'no-strokes' });
    expect(none.values.distance).toBe(25);
    expect(kpis([sec(0, 30, 0)], [1, 2], 25, null).reasons.pace100).toBe('no-lengths');
    expect(kpis([sec(0, 30, 0)], [1, 2], null, null).reasons.pace100).toBe('no-pool');
    for (const r of [none, kpis([], [], 25, null), kpis([], [], null, null)])
      for (const x of Object.values(r.values)) expect(x === null || Number.isFinite(x)).toBe(true);
  });
});

test('stroke rate has one run per swim section', () => {
  const runs = strokeRate([1, 2.5, 4, 20, 21.5], [sec(0, 10), sec(10, 15, 0, 'pause'), sec(15, 30)]);
  expect(runs).toEqual([[{ t: 2.5, spm: 40 }, { t: 4, spm: 40 }], [{ t: 21.5, spm: 40 }]]);
});
