// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { describe, expect, test } from 'vitest';
import { averagePulse } from '../src/lib/googleHealth';
import { ALL, pick, rangeOf, refetched, requested, startFilter, type Pick } from '../src/lib/pick';
import type { Workout } from '../src/lib/watch';

const swim = (id: string, patch: Partial<Workout> = {}): Pick => ({
  bpm: null,
  outline: { id, start: '2026-08-26T16:00:00.000Z', duration: 1800, place: 'open', kind: 'schwimmen', device: 'Fitbit Air', distance: null, pulse: { t: [], bpm: [] }, lengths: [], ...patch },
});
const now = new Date(2026, 11, 31, 15);

describe('the period', () => {
  test('presets end today, everything has no end', () => {
    expect(rangeOf('30', now)).toEqual({ from: '2026-12-02', to: '2026-12-31' });
    expect(rangeOf('year', now)).toEqual({ from: '2026-01-01', to: '2026-12-31' });
    expect(rangeOf('all', now)).toEqual({ from: '2015-01-01', to: null });
  });
  test('the last day belongs to it, also across a month and the change to winter time', () => {
    const f = 'exercise.interval.civil_start_time';
    expect(startFilter({ from: '2026-06-01', to: '2026-08-31' })).toBe(`${f} >= "2026-06-01" AND ${f} < "2026-09-01"`);
    expect(startFilter({ from: '2026-10-25', to: '2026-10-25' })).toBe(`${f} >= "2026-10-25" AND ${f} < "2026-10-26"`);
    expect(startFilter({ from: '2015-01-01', to: null })).toBe(`${f} >= "2015-01-01"`);
  });
});

test('filters by place, device, length and what is already there, all together', () => {
  const list = [swim('a'), swim('b', { place: 'pool' }), swim('c', { place: null }), swim('d', { device: 'Pixel Watch' }), swim('e', { duration: 599 })];
  const ids = (f: object) => pick(list, { ...ALL, ...f }, new Set(['a'])).map((p) => p.outline.id);
  expect(ids({})).toEqual(['b', 'c', 'd', 'e']);
  expect(ids({ known: true })).toEqual(['a', 'b', 'c', 'd', 'e']);
  expect(ids({ place: 'open' })).toEqual(['d', 'e']);
  expect(ids({ place: 'unknown' })).toEqual(['c']);
  expect(ids({ device: 'Pixel Watch' })).toEqual(['d']);
  expect(ids({ minutes: 10 })).toEqual(['b', 'c', 'd']);
  expect(ids({ minutes: 10, place: 'open', known: true })).toEqual(['a', 'd']);
});

test('fetching again adds what was asked for and loses nothing', () => {
  const route = { t: [0], lat: [10], lon: [-30] };
  const pulse = { t: [1], bpm: [120] };
  const old = { ...swim('a').outline, kind: 'brust' as const, pulse, route };
  const lengths = [{ start: 0, end: 30, kind: 'schwimmen' as const, strokes: 12 }];
  const fresh = { ...swim('a').outline, lengths };
  expect(refetched(old, fresh, { pulse: false, lengths: true })).toEqual({ ...old, lengths });
  expect(refetched(old, { ...fresh, kind: 'kraul' }, { pulse: true, lengths: false })).toEqual({ ...old, kind: 'kraul', pulse: { t: [], bpm: [] } });
  expect(refetched(undefined, fresh, { pulse: true, lengths: true })).toEqual(fresh);
});

test('the average heart rate comes from the summary, if there is one', () => {
  const p = (metricsSummary?: object) => ({ exercise: { interval: { startTime: '', endTime: '' }, metricsSummary } });
  expect(averagePulse(p({ averageHeartRateBeatsPerMinute: '132' }))).toBe(132);
  expect(averagePulse(p({}))).toBeNull();
  expect(averagePulse(p())).toBeNull();
});

test('what was not asked for is not part of the change', () => {
  const w = swim('a').outline;
  expect(requested(w, { pulse: true, lengths: true })).toEqual(w);
  const change = requested(w, { pulse: false, lengths: false });
  expect('pulse' in change || 'lengths' in change).toBe(false);
  expect(change.device).toBe('Fitbit Air');
});
