// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { describe, expect, test } from 'vitest';
import { arrange, overview, titleOf, toEntry, trend, workoutEntry, type Entry } from '../src/lib/library';
import { kpis } from '../src/lib/metrics';
import { parseLog } from '../src/lib/log';
import { detect } from '../src/lib/detect';
import { propose } from '../src/lib/sections';
import { coverageOf, type Workout } from '../src/lib/watch';

const now = new Date(2026, 11, 31, 8);
const none = kpis([], [], 25, null).values;
/** One length of 25 m in `time` seconds with `strokes` strokes. */
function entry(name: string, date: Date, time = 20, strokes = 14, duration = time): Entry {
  const kpi = kpis([{ id: 's1', start: 0, end: time, kind: 'kraul', lengths: 1, note: '', source: 'proposed' }],
    Array.from({ length: strokes }, (_, i) => ((i + 0.5) * time) / strokes), 25, null).values;
  return { id: `${name}${+date}`, name, title: titleOf(name), date, dateEstimated: false, transferId: '', duration, tag: '25m', kpis: kpi, lengths: 1, watch: false, counted: true, gps: false, pulse: null };
}
const names = (groups: ReturnType<typeof arrange>) => groups.map((g) => [g.heading, g.entries.map((e) => e.title)]);

test('titles', () => {
  expect(['swim_003_25m.csv', 'swim_012_ow.csv', 'Training Montag.csv'].map(titleOf)).toEqual(['Aufnahme 3', 'Aufnahme 12', 'Training Montag']);
});

describe('arrange', () => {
  test('groups by local day, newest first, higher numbers first', () => {
    const list = [
      entry('swim_001_25m.csv', new Date(2026, 11, 30, 23, 59)), entry('swim_002_25m.csv', new Date(2026, 11, 31, 0, 1)),
      entry('swim_009_25m.csv', new Date(2026, 11, 29, 9)), entry('swim_010_25m.csv', new Date(2026, 11, 29, 9)),
      entry('swim_001_25m.csv', new Date(2025, 11, 31)),
    ];
    expect(names(arrange(list, 'date', now))).toEqual([
      ['Heute', ['Aufnahme 2']], ['Gestern', ['Aufnahme 1']],
      ['Dienstag, 29. Dezember', ['Aufnahme 10', 'Aufnahme 9']], ['Mittwoch, 31. Dezember 2025', ['Aufnahme 1']]]);
  });
  test('later loads of a day come first, also when the stick counts from 1 again', () => {
    const list = [entry('swim_004_25m.csv', new Date(2026, 11, 31, 7)), entry('swim_001_25m.csv', new Date(2026, 11, 31, 7, 30))];
    expect(names(arrange(list, 'date', now))).toEqual([['Heute', ['Aufnahme 1', 'Aufnahme 4']]]);
  });
  test('the day the clocks change is one day', () => {
    const list = [entry('swim_001_25m.csv', new Date(2026, 9, 25, 0, 30)), entry('swim_002_25m.csv', new Date(2026, 9, 25, 23, 30))];
    expect(arrange(list, 'date', new Date(2026, 9, 26, 0, 10)).map((g) => [g.heading, g.entries.length])).toEqual([['Gestern', 2]]);
  });
  test('other orders have one group without a heading, missing values last', () => {
    const a = entry('swim_001_25m.csv', now, 20, 10, 30);
    const b = entry('swim_002_25m.csv', now, 20, 15, 20);
    const c = { ...entry('swim_003_25m.csv', now, 20, 1, 50), kpis: none };
    expect(names(arrange([a, c, b], 'spm', now))).toEqual([[null, ['Aufnahme 2', 'Aufnahme 1', 'Aufnahme 3']]]);
    expect(names(arrange([a, c, b], 'duration', now))).toEqual([[null, ['Aufnahme 3', 'Aufnahme 1', 'Aufnahme 2']]]);
    expect(arrange([], 'date', now)).toEqual([]);
  });
});

describe('overview', () => {
  test('adds up and weights by time instead of averaging averages', () => {
    const o = overview([entry('a.csv', now, 10, 10), entry('b.csv', now, 30, 10)], 'all', now);
    expect(o).toMatchObject({ sessions: 1, swimTime: 40, distance: 50, spm: 30, pace100: 80, distancePerStroke: 2.5 });
  });
  test('7 days are today and the six before', () => {
    const list = [0, 6, 7].map((d) => entry('a.csv', new Date(2026, 11, 31 - d, 7)));
    expect(overview(list, 7, now).sessions).toBe(2);
    expect(overview(list, 30, now).sessions).toBe(3);
  });
  test('nothing recorded', () => {
    expect(overview([], 7, now)).toMatchObject({ sessions: 0, swimTime: 0, distance: null, spm: null, pace100: null });
  });
});

test('trend has one weighted value per day in order, without days that lack it', () => {
  const list = [
    entry('a.csv', new Date(2026, 11, 30, 9), 10, 10), entry('b.csv', new Date(2026, 11, 30, 18), 30, 10),
    entry('c.csv', new Date(2026, 11, 28, 9), 20, 10), { ...entry('d.csv', new Date(2026, 11, 29)), kpis: none },
  ];
  expect(trend(list, 'spm', 30, now).map((p) => [p.day.getDate(), p.value])).toEqual([[28, 30], [30, 30]]);
  expect(trend(list, 'swolf', 30, now).map((p) => p.value)).toEqual([30, 30]);
});

test('an entry is computed from the stored recording', () => {
  const raw = '# tag=25m\nt_ms,ax,ay,az,gx,gy,gz,temp_c\n' + Array.from({ length: 1001 }, (_, i) => `${i * 20},0,0,1,${(150 * Math.sin((i / 50) * 4.4)).toFixed(1)},0,0,20`).join('\n');
  const rec = parseLog(raw);
  const labels = propose(detect(rec), 0, 20, 25);
  const e = toEntry({ id: 'x', name: 'swim_004_25m.csv', raw, date: now.toISOString(), dateEstimated: true, transferId: 't', labels }, null);
  expect(e).toMatchObject({ title: 'Aufnahme 4', duration: 20, tag: '25m', lengths: 1, dateEstimated: true });
  expect(e.kpis.distance).toBe(25);
  expect(e.kpis.spm).toBeGreaterThan(38);
});

describe('swims of the watch', () => {
  const swim: Workout = {
    id: 'uhr-1', start: new Date(2026, 11, 30, 18, 5).toISOString(), duration: 600, place: 'open', kind: 'brust', device: 'Uhr', distance: 900,
    pulse: { t: [0, 300, 599], bpm: [100, 140, 150] }, lengths: [],
  };
  test('are entries with time and heart rate, but without anything the watch does not know', () => {
    const e = workoutEntry(swim, false);
    expect(e).toMatchObject({ id: 'uhr-1', title: 'Freiwasser um 18:05', duration: 600, watch: true, counted: true, pulse: { mean: 130, max: 150 } });
    expect(e.kpis).toMatchObject({ swimTime: 600, spm: null, distance: 900, distancePerStroke: null });
    expect(e.kpis.pace100).toBeCloseTo(600 / 9);
    const lengths = [{ start: 0, end: 100, kind: 'kraul' as const, strokes: 0 }, { start: 200, end: 350, kind: 'kraul' as const, strokes: 0 }];
    expect(workoutEntry({ ...swim, lengths }, false)).toMatchObject({ kpis: { swimTime: 250 }, pulse: { mean: 120, max: 140 } }); // rests do not count
  });
  test('add swim time without thinning the stroke rate, and count once when attached', () => {
    const stick = entry('a.csv', now, 60, 40);
    expect(overview([stick, workoutEntry(swim, false)], 'all', now)).toMatchObject({ sessions: 2, swimTime: 660, spm: 40, distance: 925, distancePerStroke: 25 / 40, swolf: 100, pulse: 130 });
    expect(overview([stick, workoutEntry(swim, true)], 'all', now)).toMatchObject({ sessions: 1, swimTime: 60, pulse: null });
    expect(trend([stick, workoutEntry(swim, false)], 'pulse', 'all', now).map((p) => p.value)).toEqual([130]);
  });
});

test('a swim with a route for its second half has the right pace and is marked as an estimate', () => {
  const half = Array.from({ length: 1801 }, (_, i) => i + 1800);
  const w: Workout = { id: 'uhr-1', start: now.toISOString(), duration: 3600, place: 'open', kind: 'brust', device: 'Uhr', distance: null, pulse: { t: [], bpm: [] }, lengths: [],
    route: { t: half, lat: half.map((t) => 10 + t / 111_195), lon: half.map(() => -30) } };
  const e = workoutEntry(w, false);
  expect(e.gps).toBe(true);
  expect(e.kpis.pace100).toBeGreaterThan(98);
  expect(e.kpis.pace100).toBeLessThan(103);
  expect(coverageOf(w)).toBeCloseTo(0.5);
  expect(overview([e], 'all', now).gps).toBe(true);
  expect(overview([workoutEntry({ ...w, distance: 900 }, false)], 'all', now).gps).toBe(false);
});

describe('a recording with its swim attached', () => {
  // 45 minutes by the watch; the stick ran for 10 of them: 60 s swimming, 30 s rest, again and again.
  const swim: Workout = { id: 'uhr-1', start: now.toISOString(), duration: 2700, place: 'open', kind: 'brust', device: 'Uhr', distance: 1500, pulse: { t: [0, 2000], bpm: [100, 150] }, lengths: [] };
  const attached = (workout: Workout, name = 'a.csv', time = 60, rests: [number, number][] = []): Entry => ({ ...entry(name, now, time, 40), training: { workout, rests } });

  test('time, distance, pace and heart rate are the whole swim, strokes are the stick', () => {
    expect(overview([attached(swim), workoutEntry(swim, true)], 'all', now)).toMatchObject({ sessions: 1, swimTime: 2700, distance: 1500, pace100: 180, pulse: 125, spm: 40, distancePerStroke: 25 / 40, swolf: 100 });
  });
  test('two recordings of one swim count it once, also when one has it as a GPX file', () => {
    const gpx: Workout = { ...swim, id: 'uhr-gpx-1', distance: null, pulse: { t: [], bpm: [] } };
    for (const other of [swim, gpx]) {
      expect(overview([attached(other, 'b.csv'), attached(swim)], 'all', now)).toMatchObject({ swimTime: 2700, distance: 1500, spm: 40, pulse: 125 });
    }
  });
  test('rests that the stick saw are no swim time, unless the watch has its own lengths', () => {
    expect(overview([attached(swim, 'a.csv', 60, [[-50, 100], [90, 300], [2600, 2800]])], 'all', now)).toMatchObject({ swimTime: 2300, pace100: 2300 / 15 });
    const lengths = [{ start: 0, end: 1000, kind: 'brust' as const, strokes: 0 }];
    expect(overview([attached({ ...swim, lengths }, 'a.csv', 60, [[100, 300]])], 'all', now).swimTime).toBe(1000);
  });
  test('a recording longer than the swim keeps its own numbers', () => {
    expect(overview([attached({ ...swim, duration: 50 })], 'all', now)).toMatchObject({ swimTime: 60, distance: 25 });
  });
  test('without a distance of the watch, the recording gives it', () => {
    expect(overview([attached({ ...swim, distance: null })], 'all', now)).toMatchObject({ swimTime: 2700, distance: 25, pace100: 240 });
  });
  test('rests come from the labels, in the time of the swim', () => {
    const raw = '# tag=ow\nt_ms,ax,ay,az,gx,gy,gz,temp_c\n0,0,0,1,0,0,0,20\n90000,0,0,1,0,0,0,20';
    const labels = { version: 1 as const, poolLength: null, addedStrokes: [], removedStrokes: [], note: '', sections: [
      { id: 's1', start: 0, end: 60, kind: 'kraul' as const, lengths: 0, note: '', source: 'corrected' as const },
      { id: 's2', start: 60, end: 90, kind: 'pause' as const, lengths: 0, note: '', source: 'corrected' as const }] };
    const e = toEntry({ id: 'x', name: 'a.csv', raw, date: now.toISOString(), dateEstimated: false, transferId: 't', labels, watch: { workout: swim, offset: 100 } }, null);
    expect(e.training).toEqual({ workout: swim, rests: [[160, 190]] });
  });
});
