// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** The list of recordings and the numbers of the start page. */
import { detect, type Detection } from './detect';
import { daysBetween, fmtDate } from './format';
import { isGpx, sameTraining } from './gpx';
import { parseLog, type Tag } from './log';
import { kpis, type Kpis, type Target } from './metrics';
import type { StoredRecording } from './model';
import { isSwim, strokesOf, type Kind, type Section } from './sections';
import { distanceOf, pulseIn, pulseOf, track, wayOf, type PulseStats, type Span, type Workout } from './watch';

export interface Entry {
  id: string;
  name: string;
  title: string;
  date: Date;
  dateEstimated: boolean;
  transferId: string;
  duration: number;
  tag: Tag;
  kpis: Kpis;
  lengths: number;
  /** a swim of the watch instead of a recording of the stick */
  watch: boolean;
  style?: Kind;
  /** false for a swim that is attached to a recording, which already counts */
  counted: boolean;
  /** distance, pace and distance per stroke are estimates from a GPS route */
  gps: boolean;
  /** during the swim sections */
  pulse: PulseStats | null;
  /** the swim attached to a recording, and when the stick saw no swimming, in the swim's time */
  training?: { workout: Workout; rests: Span[] };
}
export type SortBy = 'date' | 'duration' | 'spm';
export type Period = 7 | 30 | 'all';
export type TrendKpi = 'spm' | 'distancePerStroke' | 'pace100' | 'swolf' | 'pulse';

const numberOf = (name: string) => Number(/^swim_(\d+)_/.exec(name)?.[1] ?? NaN);

export function titleOf(name: string): string {
  const n = numberOf(name);
  return Number.isNaN(n) ? name.replace(/\.[a-z]+$/i, '') : `Aufnahme ${n}`;
}

/** What an entry needs from the raw text; slow to compute, never changes. */
export interface Basis { duration: number; tag: Tag; det: Pick<Detection, 'strokes'> }
export function basisOf(raw: string): Basis {
  const rec = parseLog(raw);
  return { duration: rec.t[rec.t.length - 1] - rec.t[0], tag: rec.tag, det: { strokes: detect(rec).strokes } };
}

export function toEntry(r: StoredRecording, target: Target | null, { duration, tag, det }: Basis = basisOf(r.raw)): Entry {
  const { sections, poolLength } = r.labels;
  const { values, gps } = kpis(sections, strokesOf(r.labels, det), poolLength, target, wayOf(r.watch));
  return {
    id: r.id, name: r.name, title: titleOf(r.name), date: new Date(r.date), dateEstimated: r.dateEstimated,
    transferId: r.transferId, duration, tag,
    kpis: values, gps,
    lengths: poolLength ? sections.reduce((n, s) => n + (isSwim(s.kind) ? s.lengths : 0), 0) : 0,
    watch: false, counted: true, pulse: pulseOf(r.watch, sections.filter((s) => isSwim(s.kind))),
    ...(r.watch ? { training: { workout: r.watch.workout, rests: restsOf(sections, r.watch.offset) } } : {}),
  };
}
const restsOf = (sections: Section[], offset: number) =>
  sections.filter((s) => !isSwim(s.kind)).map((s): Span => [s.start + offset, s.end + offset]);

/** What is left of the spans without the cuts. */
const without = (spans: Span[], cuts: Span[]) => cuts.reduce((left, [from, to]) =>
  left.flatMap(([a, b]): Span[] => [[a, Math.min(b, from)], [Math.max(a, to), b]]).filter(([a, b]) => b > a), spans);

const PLACE = { pool: 'Becken', open: 'Freiwasser' };
/** rests: known from a recording; they matter only if the watch has no lengths of its own. */
export function workoutEntry(w: Workout, attached: boolean, rests: Span[] = []): Entry {
  const date = new Date(w.start);
  const swims: Span[] = w.lengths.length ? w.lengths.map((l) => [l.start, l.end]) : without([[0, w.duration]], rests);
  const swimTime = swims.reduce((sum, [a, b]) => sum + b - a, 0);
  const distance = distanceOf(w);
  const way = w.distance === null ? track(w) : undefined;
  let pace = distance && (swimTime / distance) * 100;
  if (way) {
    // Time without a signal must not slow down the pace.
    const seen = swims.map(([a, b]) => [Math.max(a, way.from), Math.min(b, way.to)]).filter(([a, b]) => b > a);
    const metres = seen.reduce((sum, [a, b]) => sum + way.between(a, b), 0);
    pace = metres ? (seen.reduce((sum, [a, b]) => sum + b - a, 0) / metres) * 100 : null;
  }
  return {
    id: w.id, name: w.device, date, dateEstimated: false, transferId: '', duration: w.duration, tag: null, lengths: 0,
    title: `${w.place ? PLACE[w.place] : 'Schwimmen'} um ${date.toLocaleTimeString('de-DE', { hour: '2-digit', minute: '2-digit' })}`,
    kpis: { ...kpis([], [], null, null).values, swimTime, distance, pace100: pace },
    watch: true, style: w.kind, counted: !attached, gps: !!way && !!distance, pulse: pulseIn(w.pulse, swims),
  };
}

export function arrange(entries: Entry[], by: SortBy, now: Date): { heading: string | null; entries: Entry[] }[] {
  if (!entries.length) return [];
  if (by !== 'date') {
    const key = (e: Entry) => (by === 'duration' ? e.duration : e.kpis.spm) ?? -Infinity;
    return [{ heading: null, entries: entries.toSorted((a, b) => key(b) - key(a)) }];
  }
  const newestFirst = entries.toSorted((a, b) =>
    +b.date - +a.date || (numberOf(b.name) || 0) - (numberOf(a.name) || 0));
  return [...Map.groupBy(newestFirst, (e) => fmtDate(e.date, now))].map(([heading, group]) => ({ heading, entries: group }));
}

function within(entries: Entry[], period: Period, now: Date): Entry[] {
  return entries.filter((e) => e.counted && (period === 'all' || daysBetween(e.date, now) < period));
}

/**
 * What counts for time, distance, pace and heart rate: a swim of the watch stands for the recordings
 * made during it, unless these are longer. Strokes always come from the recordings.
 */
function wholeSwims(entries: Entry[]): Entry[] {
  const groups: Entry[][] = [];
  for (const e of entries) {
    const group = e.training && groups.find(([first]) => first.training && sameTraining(first.training.workout, e.training!.workout));
    if (group) group.push(e);
    else groups.push([e]);
  }
  return groups.flatMap((group) => {
    const trainings = group.flatMap((e) => e.training ?? []);
    if (!trainings.length) return group;
    const { workout } = trainings.find((t) => !isGpx(t.workout)) ?? trainings[0];
    const swim = workoutEntry(workout, true, trainings.filter((t) => t.workout.id === workout.id).flatMap((t) => t.rests));
    if (swim.kpis.swimTime < group.reduce((sum, e) => sum + e.kpis.swimTime, 0)) return group;
    // A watch without a distance leaves it to the recordings.
    return swim.kpis.distance === null ? [swim, ...group.map((e) => ({ ...e, pulse: null, kpis: { ...e.kpis, swimTime: 0 } }))] : [swim];
  });
}

/** Totals first, then rates, so that long recordings weigh more than short ones. */
function combine(entries: Entry[]) {
  let [swimTime, strokes, strokeTime, beats, beatTime, distance, wholeTime, strokeWay, wayStrokes, lengths, lengthsTime, lengthsStrokes] = Array<number>(12).fill(0);
  const whole = wholeSwims(entries);
  for (const { kpis: k, pulse } of whole) {
    swimTime += k.swimTime;
    if (pulse) {
      beats += pulse.mean * k.swimTime;
      beatTime += k.swimTime;
    }
    if (k.distance === null || k.pace100 === null) continue;
    distance += k.distance;
    wholeTime += (k.pace100 * k.distance) / 100;
  }
  for (const { kpis: k, lengths: n } of entries) {
    if (k.spm !== null) {
      strokes += (k.spm * k.swimTime) / 60;
      strokeTime += k.swimTime;
    }
    if (k.distance === null || k.pace100 === null) continue;
    if (k.distancePerStroke) {
      strokeWay += k.distance;
      wayStrokes += k.distance / k.distancePerStroke;
    }
    if (k.strokesPerLength === null) continue;
    lengths += n;
    lengthsTime += (k.pace100 * k.distance) / 100;
    lengthsStrokes += k.strokesPerLength * n;
  }
  return {
    gps: [...whole, ...entries].some((e) => e.gps),
    swimTime,
    distance: distance || null,
    spm: strokes ? (strokes / strokeTime) * 60 : null,
    pulse: beatTime ? beats / beatTime : null,
    pace100: distance ? (wholeTime / distance) * 100 : null,
    distancePerStroke: wayStrokes ? strokeWay / wayStrokes : null,
    swolf: lengths ? (lengthsTime + lengthsStrokes) / lengths : null,
  };
}

export function overview(entries: Entry[], period: Period, now: Date) {
  const chosen = within(entries, period, now);
  return { sessions: new Set(chosen.map((e) => e.date.toDateString())).size, ...combine(chosen) };
}

export function trend(entries: Entry[], kpi: TrendKpi, period: Period, now: Date): { day: Date; value: number }[] {
  const days = Map.groupBy(within(entries, period, now), (e) => e.date.toDateString());
  return [...days]
    .map(([day, group]) => ({ day: new Date(day), value: combine(group)[kpi] }))
    .filter((p): p is { day: Date; value: number } => p.value !== null)
    .sort((a, b) => +a.day - +b.day);
}
