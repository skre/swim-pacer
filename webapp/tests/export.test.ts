// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { expect, test } from 'vitest';
import { sectionsCsv } from '../src/lib/exportCsv';
import type { StoredRecording } from '../src/lib/model';
import type { Section } from '../src/lib/sections';
import { makeShare, readShare } from '../src/lib/shareFile';

const sec = (p: Partial<Section>): Section => ({ id: 's1', start: 0, end: 20, kind: 'kraul', lengths: 1, note: '', source: 'corrected', ...p });
const strokes = Array.from({ length: 12 }, (_, i) => 1 + i * 1.5);
const rows = (csv: string) => csv.slice(1).split('\r\n').map((r) => r.split(';'));

test('the table opens in German Excel', () => {
  const csv = sectionsCsv([sec({}), sec({ id: 's2', start: 20, end: 23.46, kind: 'pause', lengths: 0 })], strokes, 25);
  expect(csv.startsWith('\uFEFFNr.;Beginn (s);Ende (s);Dauer (s);Art;Bahnen;Züge;Züge pro Minute;')).toBe(true);
  expect(rows(csv)[1]).toEqual(['1', '0,0', '20,0', '20,0', 'Kraul', '1', '12', '36,0', '12,0', '2,08', '80,0', '']);
  expect(rows(csv)[2]).toEqual(['2', '20,0', '23,5', '3,5', 'Pause', '', '', '', '', '', '', '']);
  expect(csv.endsWith('\r\n')).toBe(true);
});

test('notes are quoted and cannot become formulas', () => {
  const note = (n: string) => sectionsCsv([sec({ note: n })], strokes, 25).trimEnd().split('80,0;')[1];
  expect(note('a;b')).toBe('"a;b"');
  expect(note('sagt "ja"\nund')).toBe('"sagt ""ja""\nund"');
  expect(['=1+1', '+1', '-1', '@x'].map(note)).toEqual(["'=1+1", "'+1", "'-1", "'@x"]);
});

const rec: StoredRecording = {
  id: 'abc', name: 'swim_001_25m.csv', raw: 'x\r\ny', date: '2026-12-29T10:00:00.000Z', dateEstimated: true, transferId: 'secret-transfer',
  labels: { version: 1, poolLength: 25, sections: [sec({ note: 'locker' })], addedStrokes: [1], removedStrokes: [2], note: 'gut' },
};

test('a shared file brings back the same recording and nothing else', () => {
  const json = makeShare(rec);
  expect(readShare(json)).toEqual({ name: rec.name, raw: rec.raw, date: rec.date, dateEstimated: true, labels: rec.labels });
  expect(json).not.toContain('secret-transfer');
});

test('foreign and newer files are refused', () => {
  const code = (json: string) => { try { readShare(json); } catch (e) { return (e as { code: string }).code; } return 'ok'; };
  expect(code('nope')).toBe('format');
  expect(code('{"a":1}')).toBe('format');
  expect(code(JSON.stringify({ ...JSON.parse(makeShare(rec)), version: 2 }))).toBe('version');
  expect(code(JSON.stringify({ ...JSON.parse(makeShare(rec)), labels: { version: 1 } }))).toBe('format');
});

test('heart rate is shared only when asked for', () => {
  const watch = { offset: 5, workout: {
    id: 'uhr-1', start: '2026-08-26T16:00:00.000Z', duration: 60, place: null, kind: 'brust' as const, device: 'Uhr', distance: null, pulse: { t: [5], bpm: [177] }, lengths: [] } };
  expect(makeShare({ ...rec, watch })).not.toMatch(/177|watch|uhr-1/);
  expect(readShare(makeShare({ ...rec, watch }, { pulse: true })).watch).toEqual(watch);
});

test('the place is shared only when asked for, apart from the heart rate', () => {
  const route = { t: [0, 1], lat: [10.5, 10.6], lon: [-30.5, -30.6] };
  const workout = { id: 'uhr-1', start: '2026-08-26T16:00:00.000Z', duration: 60, place: null, kind: 'brust' as const, device: 'Uhr', distance: null, pulse: { t: [5], bpm: [177] }, lengths: [], route };
  const share = (what: { pulse?: boolean; route?: boolean }) => makeShare({ ...rec, watch: { offset: 5, workout } }, what);
  expect(share({ pulse: true })).not.toMatch(/route|10\.5/);
  expect(share({ route: true })).not.toContain('177');
  expect(readShare(share({ route: true })).watch!.workout.route).toEqual(route);
  expect(readShare(share({ pulse: true, route: true })).watch!.workout).toEqual(workout);
});

test('the table has a heart rate column only with a watch', () => {
  const csv = rows(sectionsCsv([sec({}), sec({ id: 's2', start: 20, end: 25 })], strokes, 25, (s) => (s.start ? null : { mean: 141.6, max: 150 })));
  expect(csv.map((r) => r[11])).toEqual(['Puls', '142', '', undefined]);
  expect(csv[0][12]).toBe('Notiz');
});

test('columns that come from GPS say so', () => {
  const way = { from: 0, to: 100, between: (a: number, b: number) => b - a };
  expect(sectionsCsv([sec({})], strokes, null, undefined, way)).toContain('Weg pro Zug (m, GPS);Tempo (s pro 100 m, GPS)');
  expect(sectionsCsv([sec({})], strokes, 25, undefined, way)).not.toContain('GPS');
});
