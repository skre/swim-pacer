// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { describe, expect, test } from 'vitest';
import { joinGpx, parseGpx } from '../src/lib/gpx';
import { readWorkout, type Workout } from '../src/lib/watch';

const START = Date.parse('2026-08-26T16:00:00Z');
const at = (s: number) => new Date(START + s * 1000).toISOString();
const point = (s: number, lat = 10 + s / 1e5, lon = -30) => `<trkpt lat="${lat}" lon="${lon}"><ele>1</ele><time>${at(s)}</time></trkpt>`;
const gpx = (from: number, to: number) => parseGpx(`<?xml version="1.0"?><gpx><trk><trkseg>${Array.from({ length: to - from + 1 }, (_, i) => point(from + i)).join('\n')}</trkseg></trk></gpx>`)!;
const swim = (patch: Partial<Workout> = {}): Workout => ({ id: 'uhr-1', start: at(0), duration: 600, place: 'open', kind: 'brust', device: 'Uhr', distance: null, pulse: { t: [], bpm: [] }, lengths: [], ...patch });

describe('reading', () => {
  test('points in order with their times, whatever the order and quotes of the attributes', () => {
    const g = parseGpx(`<gpx>${point(5, 10.1, -30.2)}<trkpt lon='-30' lat='10'>\n<time>2026-08-26T18:00:00+02:00</time></trkpt></gpx>`)!;
    expect(g).toEqual({ start: at(0), route: { t: [0, 5], lat: [10, 10.1], lon: [-30, -30.2] } });
  });
  test('no use without times, with a single point, or when it is something else', () => {
    expect(parseGpx('<gpx><trkpt lat="1" lon="1"></trkpt><trkpt lat="1" lon="2"></trkpt></gpx>')).toBeNull();
    expect(parseGpx(`<gpx>${point(1)}</gpx>`)).toBeNull();
    expect(parseGpx('<html></html>')).toBeNull();
  });
});

describe('joining', () => {
  test('goes to the swim of the same time, without the walk to the water', () => {
    const { workout, isNew } = joinGpx(gpx(-100, 700), [swim({ id: 'uhr-2', start: at(-9000) }), swim()]);
    expect(isNew).toBe(false);
    expect(workout).toMatchObject({ id: 'uhr-1', kind: 'brust', duration: 600 });
    expect([workout.route!.t[0], workout.route!.t.at(-1)]).toEqual([0, 600]);
    expect(workout.route!.lat[0]).toBeCloseTo(10, 9);
  });
  test('becomes a swim of its own if none fits, the same one every time', () => {
    for (const others of [[], [swim({ start: at(550) })], [swim({ place: 'pool' })]]) {
      const { workout, isNew } = joinGpx(gpx(0, 600), others);
      expect(isNew).toBe(true);
      expect(workout).toMatchObject({ id: `uhr-gpx-${START}`, start: at(0), duration: 600, place: 'open' });
      expect(readWorkout(JSON.parse(JSON.stringify(workout)))).toEqual(workout);
      const again = joinGpx(gpx(0, 600), [{ ...workout, kind: 'kraul', route: undefined }]);
      expect(again.isNew).toBe(false);
      expect(again.workout).toEqual({ ...workout, kind: 'kraul' });
    }
  });
  test('prefers the swim of the watch to its own earlier entry', () => {
    const own = joinGpx(gpx(0, 700), []).workout;
    expect(joinGpx(gpx(0, 700), [own, swim()]).workout.id).toBe('uhr-1');
  });
});
