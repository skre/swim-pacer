// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** Swims recorded by a watch or band, wherever they come from, and how they lie on a stick recording. */
import { readRoute, trackOf, type Route, type Track, type Way } from './route';
import { KINDS, type Kind } from './sections';

/** Times are seconds since the start of the workout. */
export interface WatchLength { start: number; end: number; kind: Kind; strokes: number }
export interface Pulse { t: number[]; bpm: number[] }
export interface Workout {
  id: string;
  /** ISO time */
  start: string;
  duration: number;
  place: 'pool' | 'open' | null;
  /** for lengths whose stroke type the watch does not know */
  kind: Kind;
  device: string;
  /** metres, as the watch says */
  distance: number | null;
  pulse: Pulse;
  lengths: WatchLength[];
  /** Google says that there is a route to fetch */
  gps?: true;
  /** only when the user fetched it */
  route?: Route;
}
/** A workout attached to a recording. offset: the workout's second at which the recording's time is 0. */
export interface Watch { workout: Workout; offset: number;
  /** the recording's date before the workout gave it one */
  before?: Dated }
export interface Dated { date: string; dateEstimated: boolean }

/** When the recording began, as the workout says. */
export const dateBy = ({ workout, offset }: Watch) => new Date(Date.parse(workout.start) + offset * 1000).toISOString();
/** The date a recording has once its workout is taken off. */
export function dateWithout({ date, dateEstimated, watch }: Dated & { watch?: Watch }): Dated {
  if (!watch || dateBy(watch) !== date) return { date, dateEstimated }; // set by the user meanwhile
  return watch.before ?? { date, dateEstimated: true };
}

export const kindOf = (w: Workout, l: WatchLength) => (l.kind === 'schwimmen' ? w.kind : l.kind);

const tracks = new WeakMap<Route, Track>();
/** The route in metres; computed once per route. */
export function track(w: Workout | undefined): Track | undefined {
  if (!w?.route) return undefined;
  if (!tracks.has(w.route)) tracks.set(w.route, trackOf(w.route));
  return tracks.get(w.route);
}
/** The watch's own figure if it has one, else from the route. */
export const distanceOf = (w: Workout) => w.distance ?? (track(w)?.length || null);
/** Share of the swim during which the route was recorded, 0 to 1. */
export function coverageOf(w: Workout): number {
  const way = track(w);
  return way ? Math.max(0, Math.min(w.duration, way.to) - Math.max(0, way.from)) / w.duration : 0;
}
/** The route in the recording's time, if there is one. */
export function wayOf(watch: Watch | undefined): Way | undefined {
  const way = track(watch?.workout);
  if (!way) return undefined;
  const { offset } = watch!;
  return { from: way.from - offset, to: way.to - offset, between: (a, b) => way.between(a + offset, b + offset) };
}

export const ID_PREFIX = 'uhr-';
export type Span = [number, number];
export interface PulseStats { mean: number; max: number }

/** Heart rate inside the spans, in the workout's time. */
export function pulseIn({ t, bpm }: Pulse, spans: Span[]): PulseStats | null {
  const inside = bpm.filter((_, i) => spans.some(([a, b]) => t[i] >= a && t[i] < b));
  if (!inside.length) return null;
  return { mean: inside.reduce((a, b) => a + b, 0) / inside.length, max: inside.reduce((a, b) => Math.max(a, b)) };
}

export const pulseOf = (watch: Watch | undefined, sections: { start: number; end: number }[]) =>
  watch ? pulseIn(watch.workout.pulse, sections.map((s) => [s.start + watch.offset, s.end + watch.offset])) : null;

const STEP_S = 0.5;
const GOOD = 0.7;
const CLEARLY_BETTER = 0.1;
const SAME_PLACE_S = 6;

/**
 * Finds the offset at which the recording's swims and rests fit the watch's lengths.
 * Null when nothing fits well or several places fit about equally.
 */
export function align(swims: Span[], recordingEnd: number, { lengths, duration }: Workout): number | null {
  if (!lengths.length) return null;
  const mask = (spans: Span[], end: number) =>
    Uint8Array.from({ length: Math.max(1, Math.round(end / STEP_S)) }, (_, i) => Number(spans.some(([a, b]) => i * STEP_S >= a && i * STEP_S < b)));
  const rec = mask(swims, recordingEnd);
  const all = mask(lengths.map((l) => [l.start, l.end]), duration);
  const n = rec.length;
  const a = rec.reduce((x, y) => x + y, 0);
  if (!a || a === n) return null;
  const fits: { offset: number; fit: number }[] = [];
  for (let k = 0; k + n <= all.length; k++) {
    let [b, both] = [0, 0];
    for (let i = 0; i < n; i++) { b += all[k + i]; both += all[k + i] & rec[i]; }
    if (b && b < n) fits.push({ offset: k * STEP_S, fit: (n * both - a * b) / Math.sqrt(a * (n - a) * b * (n - b)) });
  }
  if (!fits.length) return null;
  const best = fits.reduce((x, y) => (y.fit > x.fit ? y : x));
  const rival = Math.max(-1, ...fits.filter((f) => Math.abs(f.offset - best.offset) > SAME_PLACE_S).map((f) => f.fit));
  return best.fit >= GOOD && best.fit - rival >= CLEARLY_BETTER ? best.offset : null;
}

/** A day; whatever is longer is no swim. */
export const MAX_DURATION_S = 86_400;

const isObject = (x: unknown): x is Record<string, unknown> => typeof x === 'object' && x !== null && !Array.isArray(x);
const num = (x: unknown): x is number => typeof x === 'number' && Number.isFinite(x);

/** Checks a workout that comes from a file; null if it does not fit. */
export function readWorkout(x: unknown): Workout | null {
  if (!isObject(x) || typeof x.id !== 'string' || !/^uhr-[\w-]+$/.test(x.id) || typeof x.device !== 'string') return null;
  if (typeof x.start !== 'string' || Number.isNaN(Date.parse(x.start)) || !num(x.duration) || x.duration <= 0 || x.duration > MAX_DURATION_S) return null;
  if (!isObject(x.pulse) || !Array.isArray(x.lengths)) return null;
  const { t, bpm } = x.pulse;
  if (!Array.isArray(t) || !Array.isArray(bpm) || t.length !== bpm.length || !t.every(num)) return null;
  if (t.some((v, i) => i && v <= t[i - 1]) || !bpm.every((v) => num(v) && v > 0 && v < 300)) return null;
  const lengths: WatchLength[] = [];
  for (const l of x.lengths as unknown[]) {
    if (!isObject(l) || !num(l.start) || !num(l.end) || l.end <= l.start || !num(l.strokes)) return null;
    const kind = KINDS.find((k) => k === l.kind);
    if (!kind) return null;
    lengths.push({ start: l.start, end: l.end, kind, strokes: l.strokes });
  }
  const route = readRoute(x.route);
  if (x.route !== undefined && !route) return null;
  return {
    id: x.id, start: x.start, duration: x.duration, place: x.place === 'pool' || x.place === 'open' ? x.place : null,
    kind: KINDS.find((k) => k === x.kind) ?? 'schwimmen',
    device: x.device, distance: num(x.distance) ? x.distance : null, pulse: { t, bpm }, lengths, ...(x.gps === true ? { gps: true } : {}), ...(route ? { route } : {}),
  };
}

export function readWatch(x: unknown): Watch | null {
  const workout = isObject(x) ? readWorkout(x.workout) : null;
  if (!workout || !isObject(x) || !num(x.offset)) return null;
  const b = x.before;
  const before = isObject(b) && typeof b.date === 'string' && !Number.isNaN(Date.parse(b.date)) ? { date: b.date, dateEstimated: b.dateEstimated === true } : null;
  return { workout, offset: x.offset, ...(before ? { before } : {}) };
}
