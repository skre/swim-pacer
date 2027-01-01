// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** Routes from a GPX file, such as from a phone in a swim buoy. */
import type { Route } from './route';
import { ID_PREFIX, MAX_DURATION_S, type Workout } from './watch';

export interface Gpx { start: string; route: Route }
export const GPX_PREFIX = `${ID_PREFIX}gpx-`;

/** A longer break without a point begins another swim. */
const BREAK_MS = 30 * 60_000;
/** Phones without a time fix write 1970. */
const FIRST_GPX = Date.parse('2001-01-01');

/** The routes in a file, one per swim; none without at least two points that have a time. */
export function parseGpx(xml: string): Gpx[] {
  const byTime = new Map<number, [number, number]>();
  for (const [, attributes, inner] of xml.matchAll(/<trkpt\s([^>]*)>([\s\S]*?)<\/trkpt>/g)) {
    const degrees = (name: string) => Number(new RegExp(`\\b${name}\\s*=\\s*["']([^"']+)["']`).exec(attributes)?.[1] ?? NaN);
    const time = Date.parse(/<time>\s*([^<\s]+)\s*<\/time>/.exec(inner)?.[1] ?? '');
    const [lat, lon] = [degrees('lat'), degrees('lon')];
    const valid = time >= FIRST_GPX && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 && (lat !== 0 || lon !== 0);
    if (valid && !byTime.has(time)) byTime.set(time, [lat, lon]);
  }
  const parts: [number, [number, number]][][] = [];
  for (const p of [...byTime].sort((a, b) => a[0] - b[0])) {
    const last = parts.at(-1);
    if (last && p[0] - last[last.length - 1][0] <= BREAK_MS) last.push(p);
    else parts.push([p]);
  }
  return parts.filter((p) => p.length > 1 && p[p.length - 1][0] - p[0][0] <= MAX_DURATION_S * 1000).map((p) => ({
    start: new Date(p[0][0]).toISOString(),
    route: { t: p.map(([t]) => (t - p[0][0]) / 1000), lat: p.map(([, q]) => q[0]), lon: p.map(([, q]) => q[1]) },
  }));
}

type Span = Pick<Workout, 'start' | 'duration'>;
export const isGpx = (w: Workout) => w.id.startsWith(GPX_PREFIX);
/** Seconds that both have in common. */
function overlap(a: Span, b: Span): number {
  const shift = (Date.parse(b.start) - Date.parse(a.start)) / 1000;
  return Math.min(a.duration, shift + b.duration) - Math.max(0, shift);
}
const sameSwim = (w: Workout, g: Span) => w.place !== 'pool' && overlap(w, g) >= Math.min(w.duration, g.duration) / 2;

/** Adds the route to the swim it was recorded during, or makes a swim of it. */
export function joinGpx({ start, route }: Gpx, workouts: Workout[]): { workout: Workout; isNew: boolean } {
  const span = { start, duration: route.t[route.t.length - 1] };
  const [match] = workouts.filter((w) => sameSwim(w, span))
    .sort((a, b) => Number(isGpx(a)) - Number(isGpx(b)) || overlap(b, span) - overlap(a, span));
  if (match) {
    const by = (Date.parse(start) - Date.parse(match.start)) / 1000;
    const inside = route.t.map((t, i) => ({ t: t + by, i })).filter(({ t }) => t >= 0 && t <= match.duration);
    if (inside.length > 1) {
      return { isNew: false, workout: { ...match, route: { t: inside.map((p) => p.t), lat: inside.map((p) => route.lat[p.i]), lon: inside.map((p) => route.lon[p.i]) } } };
    }
  }
  return {
    isNew: true,
    workout: { id: GPX_PREFIX + Date.parse(start), ...span, place: 'open', kind: 'schwimmen', device: 'GPX-Datei', distance: null, pulse: { t: [], bpm: [] }, lengths: [], route },
  };
}

/** A new swim of the watch takes the route of a GPX file that was loaded before. */
export function withGpx(w: Workout, workouts: Workout[]): Workout {
  const file = w.route ? undefined : workouts.find((g) => isGpx(g) && g.route && sameSwim(w, g));
  return file ? joinGpx({ start: file.start, route: file.route! }, [w]).workout : w;
}

/** One swim, be it known by watch or by GPX file. */
export const sameTraining = (a: Workout, b: Workout) => a.id === b.id || (isGpx(a) !== isGpx(b) && sameSwim(a, b));

/** The same swim is in the list by watch and by GPX file, or attached to a recording, which counts itself. */
export function countedTwice(w: Workout, workouts: Workout[], attached: Workout[]): boolean {
  const twin = (o: Workout) => isGpx(o) !== isGpx(w) && sameSwim(o, w);
  return attached.some((a) => a.id === w.id || twin(a)) || (isGpx(w) && workouts.some(twin));
}
