// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** The GPS route of a swim. A watch loses the signal under water, so all metres from it are estimates. */

/** t: seconds since the start of the workout; lat, lon: degrees. */
export interface Route { t: number[]; lat: number[]; lon: number[] }

const METRES_PER_DEGREE = 111_195;
/** Faster than anybody swims. */
const MAX_SPEED = 3;
const SMOOTH_S = 7;
/** Smaller moves are taken for noise. */
const MIN_MOVE_M = 5;

/** Reads the TCX file of the Google Health API; null without a single place. */
export function parseTcx(xml: string, start: string): Route | null {
  const byTime = new Map<number, [number, number]>();
  for (const [point] of xml.matchAll(/<Trackpoint[\s>][\s\S]*?<\/Trackpoint>/g)) {
    const value = (tag: string) => new RegExp(`<${tag}>\\s*([^<\\s]+)\\s*</${tag}>`).exec(point)?.[1];
    const t = (Date.parse(value('Time') ?? '') - Date.parse(start)) / 1000;
    const [lat, lon] = [Number(value('LatitudeDegrees') ?? NaN), Number(value('LongitudeDegrees') ?? NaN)];
    const valid = Number.isFinite(t) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 && (lat !== 0 || lon !== 0);
    if (valid && !byTime.has(t)) byTime.set(t, [lat, lon]);
  }
  if (!byTime.size) return null;
  const sorted = [...byTime].sort((a, b) => a[0] - b[0]);
  return { t: sorted.map(([t]) => t), lat: sorted.map(([, p]) => p[0]), lon: sorted.map(([, p]) => p[1]) };
}

export interface Track extends Way {
  /** the smoothed way in metres: x to the east, y to the north */
  points: { t: number; x: number; y: number }[];
  length: number;
}
/** Metres by GPS. Only between from and to is anything known. */
export interface Way {
  from: number;
  to: number;
  /** metres swum between two moments */
  between(a: number, b: number): number;
}

export function trackOf({ t, lat, lon }: Route): Track {
  const shrink = Math.cos((lat[lat.length >> 1] * Math.PI) / 180);
  const reachable = (a: Track['points'][number] | undefined, b: Track['points'][number]) =>
    // A few metres are always allowed: two noisy points a second apart are no jump.
    !a || Math.hypot(b.x - a.x, b.y - a.y) <= MAX_SPEED * (b.t - a.t) + 2 * MIN_MOVE_M;
  let real: Track['points'] = [];
  let other: Track['points'] = []; // points that fit each other but not the way so far
  for (let i = 0; i < t.length; i++) {
    const p = { t: t[i], x: (lon[i] - lon[0]) * METRES_PER_DEGREE * shrink, y: (lat[i] - lat[0]) * METRES_PER_DEGREE };
    if (reachable(real.at(-1), p)) {
      real.push(p);
      other = [];
      continue;
    }
    if (reachable(other.at(-1), p)) other.push(p);
    else other = [p];
    if (other.length > real.length) [real, other] = [other, []]; // the way so far was the mistake
  }
  let [from, to] = [0, 0];
  const points = real.map(({ t: now }) => {
    while (real[from].t < now - SMOOTH_S) from++;
    while (to < real.length && real[to].t <= now + SMOOTH_S) to++;
    const near = real.slice(from, to);
    return { t: now, x: near.reduce((s, p) => s + p.x, 0) / near.length, y: near.reduce((s, p) => s + p.y, 0) / near.length };
  });
  const marks = [{ ...points[0], d: 0 }];
  for (const p of points) {
    const last = marks[marks.length - 1];
    const move = Math.hypot(p.x - last.x, p.y - last.y);
    if (move >= MIN_MOVE_M) marks.push({ ...p, d: last.d + move });
  }
  const upTo = (time: number) => {
    const i = marks.findIndex((m) => m.t >= time);
    if (i < 0) return marks[marks.length - 1].d;
    if (i === 0) return 0;
    const [a, b] = [marks[i - 1], marks[i]];
    return a.d + ((b.d - a.d) * (time - a.t)) / (b.t - a.t);
  };
  return { points, length: marks[marks.length - 1].d, from: points[0].t, to: points[points.length - 1].t, between: (a, b) => upTo(b) - upTo(a) };
}

/** Checks a route that comes from a file. */
export function readRoute(x: unknown): Route | null {
  const { t, lat, lon } = (x ?? {}) as Record<string, unknown>;
  const numbers = (list: unknown): list is number[] => Array.isArray(list) && list.every((v) => typeof v === 'number' && Number.isFinite(v));
  if (!numbers(t) || !numbers(lat) || !numbers(lon) || !t.length || t.length !== lat.length || t.length !== lon.length) return null;
  if (t.some((v, i) => i && v <= t[i - 1]) || lat.some((v) => Math.abs(v) > 90) || lon.some((v) => Math.abs(v) > 180)) return null;
  return { t, lat, lon };
}
