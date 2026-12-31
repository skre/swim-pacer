// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** The list of recordings and the numbers of the start page. */
import { detect, type Detection } from './detect';
import { daysBetween, fmtDate } from './format';
import { parseLog, type Tag } from './log';
import { kpis, type Kpis, type Target } from './metrics';
import type { StoredRecording } from './model';
import { isSwim, strokesOf } from './sections';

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
}
export type SortBy = 'date' | 'duration' | 'spm';
export type Period = 7 | 30 | 'all';
export type TrendKpi = 'spm' | 'distancePerStroke' | 'pace100' | 'swolf';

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
  return {
    id: r.id, name: r.name, title: titleOf(r.name), date: new Date(r.date), dateEstimated: r.dateEstimated,
    transferId: r.transferId, duration, tag,
    kpis: kpis(sections, strokesOf(r.labels, det), poolLength, target).values,
    lengths: poolLength ? sections.reduce((n, s) => n + (isSwim(s.kind) ? s.lengths : 0), 0) : 0,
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
  return period === 'all' ? entries : entries.filter((e) => daysBetween(e.date, now) < period);
}

/** Totals first, then rates, so that long recordings weigh more than short ones. */
function combine(entries: Entry[]) {
  let [swimTime, strokes, distance, lengths, wholeTime, wholeStrokes] = [0, 0, 0, 0, 0, 0];
  for (const { kpis: k, lengths: n } of entries) {
    swimTime += k.swimTime;
    strokes += ((k.spm ?? 0) * k.swimTime) / 60;
    if (k.distance === null || k.pace100 === null) continue;
    distance += k.distance;
    lengths += n;
    wholeTime += (k.pace100 * k.distance) / 100;
    wholeStrokes += (k.strokesPerLength ?? 0) * n;
  }
  return {
    swimTime,
    distance: distance || null,
    spm: strokes ? (strokes / swimTime) * 60 : null,
    pace100: distance ? (wholeTime / distance) * 100 : null,
    distancePerStroke: wholeStrokes ? distance / wholeStrokes : null,
    swolf: wholeStrokes ? (wholeTime + wholeStrokes) / lengths : null,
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
