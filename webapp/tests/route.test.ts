// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { describe, expect, test } from 'vitest';
import { kpis } from '../src/lib/metrics';
import { tilesOf } from '../src/lib/texts';
import { parseTcx, readRoute, trackOf, type Route } from '../src/lib/route';

const start = '2026-08-26T16:00:00.000Z';
const M = 1 / 111_195; // degrees of latitude per metre
/** A made-up place in the open sea. */
const route = (metres: [t: number, north: number, east: number][]): Route => ({
  t: metres.map((m) => m[0]), lat: metres.map((m) => 10 + m[1] * M), lon: metres.map((m) => -30 + (m[2] * M) / Math.cos((10 * Math.PI) / 180)),
});
const line = (seconds: number, speed: number, from = 0) => Array.from({ length: seconds + 1 }, (_, i): [number, number, number] => [from + i, 0, i * speed]);

describe('reading the file from Google', () => {
  const point = (time: string, place: string) => `<Trackpoint><Time>${time}</Time>${place}<HeartRateBpm><Value>120</Value></HeartRateBpm></Trackpoint>`;
  const place = (lat: number, lon: number) => `<Position>\n<LatitudeDegrees>${lat}</LatitudeDegrees><LongitudeDegrees>${lon}</LongitudeDegrees></Position>`;
  test('takes points with a place, in order, once per moment', () => {
    const xml = `<Track>${point('2026-08-26T16:00:05Z', place(10.1, -30.2))}${point('2026-08-26T18:00:01.500+02:00', place(10, -30))}${point('2026-08-26T16:00:06Z', '')}${point('2026-08-26T16:00:05Z', place(1, 1))}${point('2026-08-26T16:00:09Z', place(0, 0))}</Track>`;
    expect(parseTcx(xml, start)).toEqual({ t: [1.5, 5], lat: [10, 10.1], lon: [-30, -30.2] });
  });
  test('no place at all is no route', () => {
    expect(parseTcx(`<Track>${point('2026-08-26T16:00:05Z', '')}</Track>`, start)).toBeNull();
    expect(parseTcx('', start)).toBeNull();
  });
});

describe('metres', () => {
  test('a straight swim', () => {
    const t = trackOf(route(line(600, 1)));
    expect(t.length).toBeGreaterThan(585);
    expect(t.length).toBeLessThanOrEqual(600);
    expect(t.between(100, 200)).toBeCloseTo(100, -0.5);
    expect(t.between(-50, 5000)).toBe(t.length);
  });
  test('a noisy signal while resting adds next to nothing', () => {
    let seed = 7;
    const noise = () => ((seed = (seed * 16807) % 2147483647) / 2147483647 - 0.5) * 8; // up to 4 m off
    const rest = Array.from({ length: 600 }, (_, i): [number, number, number] => [i, noise(), noise()]);
    expect(trackOf(route(rest)).length).toBeLessThan(15);
    const swim = Array.from({ length: 601 }, (_, i): [number, number, number] => [i, noise(), i + noise()]);
    expect(trackOf(route(swim)).length / 600).toBeCloseTo(1, 1);
  });
  test('a jump nobody can swim is ignored', () => {
    const jump = line(300, 1);
    jump[150] = [150, 800, 150];
    expect(trackOf(route(jump)).length).toBeLessThan(301);
  });
  test('a wrong start does not count', () => {
    const swim = line(1000, 1);
    for (const off of [300, 1000, 5e6]) {
      const length = trackOf(route([[0, off, 0], [1, off, 1], ...swim.slice(2)])).length;
      expect(length).toBeGreaterThan(980);
      expect(length).toBeLessThan(1001);
    }
  });
  test('one point has no length', () => expect(trackOf(route([[0, 0, 0]])).length).toBe(0));
});

test('open water gets distance, pace and distance per stroke from the route', () => {
  const s = { id: 's1', start: 0, end: 100, kind: 'brust' as const, lengths: 0, note: '', source: 'corrected' as const };
  const strokes = Array.from({ length: 50 }, (_, i) => i * 2 + 1);
  const pause = { ...s, id: 's2', start: 100, end: 150, kind: 'pause' as const };
  const metres = { from: 0, to: 1000, between: (a: number, b: number) => b - a };
  const { values, reasons, gps } = kpis([s, pause], strokes, null, null, metres);
  expect(gps).toBe(true);
  expect(values).toMatchObject({ distance: 100, pace100: 100, distancePerStroke: 2, swolf: null, strokesPerLength: null });
  expect(reasons).toMatchObject({ swolf: 'no-pool' });
  expect(kpis([s], strokes, null, null, { ...metres, between: () => 0 }).values).toMatchObject({ distance: null, pace100: null, distancePerStroke: null });
  expect(kpis([{ ...s, lengths: 1 }], strokes, 25, null, metres).values.distance).toBe(25); // in a pool the lengths decide
});

test('a route from a file is checked', () => {
  const good = route(line(3, 1));
  expect(readRoute(good)).toEqual(good);
  for (const bad of [5, {}, { ...good, lat: [1] }, { ...good, lat: [1, 2, 3, 95] }, { ...good, t: [3, 2, 1, 0] }]) expect(readRoute(bad)).toBeNull();
});

test('a route for a part of the swim gives the right pace, not a slow one', () => {
  const s = { id: 's1', start: 0, end: 100, kind: 'brust' as const, lengths: 0, note: '', source: 'corrected' as const };
  const strokes = Array.from({ length: 50 }, (_, i) => i * 2 + 1);
  const way = { from: 60, to: 500, between: (a: number, b: number) => Math.max(b, 60) - Math.max(a, 60) };
  const { values, coverage } = kpis([s], strokes, null, null, way);
  expect(coverage).toBeCloseTo(0.4);
  expect(values).toMatchObject({ swimTime: 100, distance: 40, pace100: 100, distancePerStroke: 2 });
  const tiles = tilesOf(kpis([s], strokes, null, null, way), null, null);
  expect(tiles.find((t) => t.key === 'distance')!.unit).toBe('m (GPS, 40 % der Zeit)');
  expect(tiles.find((t) => t.key === 'pace100')!.unit).toBe('pro 100 m (GPS)');
  expect(tiles.find((t) => t.key === 'distancePerStroke')!.unit).toBe('m (GPS)');
});
