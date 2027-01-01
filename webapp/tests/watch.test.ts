// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { describe, expect, test } from 'vitest';
import { align, dateWithout, kindOf, pulseIn, readWatch, readWorkout, type Workout } from '../src/lib/watch';
import { isSwimPoint, toWorkout } from '../src/lib/googleHealth';

const start = '2026-08-26T16:00:00Z';
const at = (s: number) => new Date(Date.parse(start) + s * 1000).toISOString();
const source = (displayName: string) => ({ device: { displayName }, platform: 'FITBIT' });
const exercise = (exerciseType = 'SWIMMING_POOL', extra = {}) => ({
  name: 'users/123456/dataTypes/exercise/dataPoints/abc-9', dataSource: source('Fitbit Air'),
  exercise: { exerciseType, interval: { startTime: start, endTime: at(600) }, ...extra },
});
const beat = (s: number, bpm: number, device = 'Fitbit Air') =>
  ({ dataSource: source(device), heartRate: { beatsPerMinute: String(bpm), sampleTime: { physicalTime: at(s) } } });

describe('from Google', () => {
  test('only real swims are taken', () => {
    const types = ['SWIMMING', 'SWIMMING_POOL', 'SWIMMING_OPEN_WATER', 'SWIM_RUN', 'SYNCHRONIZED_SWIMMING', 'BIKING'];
    expect(types.filter((x) => isSwimPoint(exercise(x)))).toEqual(types.slice(0, 3));
    expect(isSwimPoint({})).toBe(false);
  });

  test('a swim with heart rate and lengths', () => {
    const w = toWorkout(exercise('SWIMMING_POOL', { metricsSummary: { distanceMillimeters: 50000 } }),
      [beat(10, 130), beat(0, 120), beat(10, 131), beat(5, 90, 'Google Pixel Watch')],
      [{ swimLengthsData: { interval: { startTime: at(40), endTime: at(70) }, strokeCount: '20', swimStrokeType: 'BREASTSTROKE' } },
        { swimLengthsData: { interval: { startTime: at(5), endTime: at(35) } } }]);
    expect(w).toMatchObject({ id: 'uhr-abc-9', start: at(0), duration: 600, place: 'pool', kind: 'schwimmen', device: 'Fitbit Air', distance: 50 });
    expect(w.pulse).toEqual({ t: [0, 10], bpm: [120, 130] }); // sorted, one per moment, only from the device that recorded the swim
    expect(w.lengths).toEqual([{ start: 5, end: 35, kind: 'schwimmen', strokes: 0 }, { start: 40, end: 70, kind: 'brust', strokes: 20 }]);
    expect(JSON.stringify(w)).not.toContain('123456'); // the Google user number stays out
  });

  test('a swim entered by hand uses the heart rate there is', () => {
    const w = toWorkout({ ...exercise('SWIMMING'), dataSource: { platform: 'FITBIT' } }, [beat(5, 90, 'Google Pixel Watch')], []);
    expect(w).toMatchObject({ device: 'Von Hand eingetragen', place: null, distance: null, pulse: { t: [5], bpm: [90] } });
  });
});

const workout = (lengths: [number, number][], duration = 1800): Workout => ({
  id: 'uhr-1', start, duration, place: 'pool', kind: 'schwimmen', device: 'Uhr', distance: null, pulse: { t: [], bpm: [] },
  lengths: lengths.map(([a, b]) => ({ start: a, end: b, kind: 'schwimmen', strokes: 0 })),
});

describe('heart rate in a time span', () => {
  const pulse = { t: [0, 1, 2, 3, 4], bpm: [100, 110, 120, 130, 200] };
  test('mean and highest', () => expect(pulseIn(pulse, [[1, 3], [3, 4]])).toEqual({ mean: 120, max: 130 }));
  test('nothing measured gives nothing, never zero', () => expect(pulseIn(pulse, [[10, 20]])).toBeNull());
});

describe('time shift', () => {
  const w = workout([[100, 125], [140, 170], [200, 224], [300, 330], [333, 360], [500, 525], [600, 640]]);
  test('finds where the recording lies in the swim', () => {
    // the same rests, seen by the stick from second 280 on, up to a second off
    expect(align([[20.6, 80], [220, 244.3]], 260, w)).toBeCloseTo(280, -0.5);
  });
  test('gives nothing when several places fit equally well', () => {
    const even = workout(Array.from({ length: 20 }, (_, i): [number, number] => [i * 40, i * 40 + 30]));
    expect(align([[5, 35], [45, 75]], 80, even)).toBeNull();
  });
  test('gives nothing without rests, lengths or a match', () => {
    expect(align([[0, 100]], 100, w)).toBeNull();
    expect(align([[5, 10]], 20, workout([]))).toBeNull();
    expect(align([], 20, w)).toBeNull();
  });
});

describe('data from a file', () => {
  const good = { ...workout([[0, 30]]), pulse: { t: [0, 1], bpm: [100, 101] } };
  test('a good swim comes back unchanged', () => {
    expect(readWorkout(JSON.parse(JSON.stringify(good)))).toEqual(good);
    expect(readWatch({ workout: good, offset: -3.5 })).toEqual({ workout: good, offset: -3.5 });
  });
  test.each([
    ['not an object', 5], ['a foreign id', { ...good, id: 'x' }], ['a broken date', { ...good, start: 'gestern' }],
    ['uneven lists', { ...good, pulse: { t: [0], bpm: [] } }], ['time running back', { ...good, pulse: { t: [1, 0], bpm: [100, 100] } }],
    ['impossible heart rate', { ...good, pulse: { t: [0], bpm: [900] } }], ['a length that ends before it starts', { ...good, lengths: [{ start: 5, end: 1, kind: 'kraul', strokes: 0 }] }],
  ])('refuses %s', (_, x) => expect(readWorkout(x)).toBeNull());
});

test('the stroke type given by the user fills only what the watch does not know', () => {
  const w: Workout = { ...workout([[0, 30], [40, 70]]), kind: 'brust' };
  w.lengths[1].kind = 'kraul';
  expect(w.lengths.map((l) => kindOf(w, l))).toEqual(['brust', 'kraul']);
});

test('a swim without a sensible duration is not taken', () => {
  for (const duration of [0, -5, 90_000]) expect(readWorkout({ id: 'uhr-1', start: '2026-08-26T16:00:00Z', duration, place: null, kind: 'brust', device: 'x', distance: null, pulse: { t: [], bpm: [] }, lengths: [] })).toBeNull();
});
test('the date before the swim was attached is kept with it', () => {
  const workout = { id: 'uhr-1', start: '2026-08-26T16:00:00Z', duration: 60, place: null, kind: 'brust', device: 'x', distance: null, pulse: { t: [], bpm: [] }, lengths: [] };
  const before = { date: '2026-12-31T08:00:00.000Z', dateEstimated: true };
  expect(readWatch({ workout, offset: 1, before })).toMatchObject({ offset: 1, before });
  expect(readWatch({ workout, offset: 1, before: { date: 'x' } })).toEqual({ workout: expect.anything(), offset: 1 });
});
describe('the date after a swim is taken off again', () => {
  const workout = { start: '2026-08-26T16:00:00.000Z' } as Workout;
  const dated = { date: '2026-08-26T16:00:10.000Z', dateEstimated: false };
  const before = { date: '2026-12-31T08:00:00.000Z', dateEstimated: true };
  test('is the one from before', () => expect(dateWithout({ ...dated, watch: { workout, offset: 10, before } })).toEqual(before));
  test('is an estimate if nothing else is known', () => expect(dateWithout({ ...dated, watch: { workout, offset: 10 } })).toEqual({ ...dated, dateEstimated: true }));
  test('stays if the user set it meanwhile', () => {
    const own = { date: '2026-08-25T10:00:00.000Z', dateEstimated: false };
    expect(dateWithout({ ...own, watch: { workout, offset: 10, before } })).toEqual(own);
  });
});
