// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** Routes from a GPX file, such as from a phone in a swim buoy. */
import type { Route } from './route';
import { ID_PREFIX, type Workout } from './watch';

export interface Gpx { start: string; route: Route }
export const GPX_PREFIX = `${ID_PREFIX}gpx-`;

/** null without at least two points that have a time. */
export function parseGpx(xml: string): Gpx | null {
  const byTime = new Map<number, [number, number]>();
  for (const [, attributes, inner] of xml.matchAll(/<trkpt\s([^>]*)>([\s\S]*?)<\/trkpt>/g)) {
    const degrees = (name: string) => Number(new RegExp(`\\b${name}\\s*=\\s*["']([^"']+)["']`).exec(attributes)?.[1] ?? NaN);
    const time = Date.parse(/<time>\s*([^<\s]+)\s*<\/time>/.exec(inner)?.[1] ?? '');
    const [lat, lon] = [degrees('lat'), degrees('lon')];
    if (Number.isFinite(time) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 && !byTime.has(time)) byTime.set(time, [lat, lon]);
  }
  if (byTime.size < 2) return null;
  const sorted = [...byTime].sort((a, b) => a[0] - b[0]);
  const start = sorted[0][0];
  return { start: new Date(start).toISOString(), route: { t: sorted.map(([t]) => (t - start) / 1000), lat: sorted.map(([, p]) => p[0]), lon: sorted.map(([, p]) => p[1]) } };
}

/** Adds the route to the swim it was recorded during, or makes a swim of it. */
export function joinGpx({ start, route }: Gpx, workouts: Workout[]): { workout: Workout; isNew: boolean } {
  const duration = route.t[route.t.length - 1];
  const shift = (w: Workout) => (Date.parse(start) - Date.parse(w.start)) / 1000;
  const overlap = (w: Workout) => Math.min(w.duration, shift(w) + duration) - Math.max(0, shift(w));
  const own = (w: Workout) => Number(w.id.startsWith(GPX_PREFIX));
  const [match] = workouts.filter((w) => w.place !== 'pool' && overlap(w) >= Math.min(w.duration, duration) / 2)
    .sort((a, b) => own(a) - own(b) || overlap(b) - overlap(a));
  if (match) {
    const by = shift(match);
    const inside = route.t.map((t, i) => ({ t: t + by, i })).filter(({ t }) => t >= 0 && t <= match.duration);
    if (inside.length > 1) {
      return { isNew: false, workout: { ...match, route: { t: inside.map((p) => p.t), lat: inside.map((p) => route.lat[p.i]), lon: inside.map((p) => route.lon[p.i]) } } };
    }
  }
  return {
    isNew: true,
    workout: { id: GPX_PREFIX + Date.parse(start), start, duration, place: 'open', kind: 'schwimmen', device: 'GPX-Datei', distance: null, pulse: { t: [], bpm: [] }, lengths: [], route },
  };
}
