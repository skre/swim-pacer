// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** KPIs as defined in docs/superpowers/specs/2026-12-31-webapp-design.md. A value without a basis is null. */
import type { Way } from './route';
import { isSwim, type Section } from './sections';

export interface Target { spm: number; tolerance: number }

export interface Kpis {
  swimTime: number;
  distance: number | null;
  spm: number | null;
  strokesPerLength: number | null;
  distancePerStroke: number | null;
  /** seconds per 100 m */
  pace100: number | null;
  swolf: number | null;
  /** strokes per minute, last third minus first third */
  drift: number | null;
  /** 0 to 1 */
  inTarget: number | null;
  aboveTarget: number | null;
}

export type Reason = 'no-lengths' | 'no-pool' | 'no-target' | 'too-few-lengths' | 'no-strokes';
export interface KpiResult { values: Kpis; reasons: Partial<Record<keyof Kpis, Reason>>;
  /** the distance comes from a GPS route */
  gps: boolean;
  /** share of the swim time that the route covers, 0 to 1 */
  coverage: number }

const sum = (xs: number[]) => xs.reduce((a, b) => a + b, 0);
const inside = (s: Section, strokes: number[]) => strokes.filter((t) => t >= s.start && t < s.end);

export function strokeRate(strokes: number[], sections: Section[]): { t: number; spm: number }[][] {
  return sections
    .filter((s) => isSwim(s.kind))
    .map((s) => inside(s, strokes).flatMap((t, i, all) => (i ? [{ t, spm: 60 / (t - all[i - 1]) }] : [])));
}

/** gpsWay: how far the swimmer got, in the recording's time. Used only without a pool. */
export function kpis(sections: Section[], strokes: number[], pool: number | null, target: Target | null, gpsWay?: Way): KpiResult {
  const swims = sections.filter((s) => isSwim(s.kind))
    .map((s) => ({ time: s.end - s.start, strokes: inside(s, strokes).length, lengths: s.lengths }));
  // Time and strokes outside the route must not slow down the pace.
  const covered = pool || !gpsWay ? [] : sections.filter((s) => isSwim(s.kind))
    .map((s) => ({ ...s, start: Math.max(s.start, gpsWay.from), end: Math.min(s.end, gpsWay.to) })).filter((s) => s.end > s.start);
  const way = sum(covered.map((s) => gpsWay!.between(s.start, s.end)));
  const wayTime = sum(covered.map((s) => s.end - s.start));
  const wayStrokes = sum(covered.map((s) => inside(s, strokes).length));
  const swimTime = sum(swims.map((s) => s.time));
  const count = sum(swims.map((s) => s.strokes));

  const whole = swims.filter((s) => s.lengths > 0);
  const lengths = pool ? sum(whole.map((s) => s.lengths)) : 0;
  const wholeTime = sum(whole.map((s) => s.time));
  const wholeStrokes = sum(whole.map((s) => s.strokes));
  const noLength: Reason | null = !pool ? 'no-pool' : !lengths ? 'no-lengths' : null;
  const noLengthStroke = noLength ?? (wholeStrokes ? null : 'no-strokes');

  // One entry per length, so that a section of two lengths weighs twice.
  const single = whole.flatMap((s) => Array(s.lengths).fill({ time: s.time / s.lengths, strokes: s.strokes / s.lengths }));
  const third = Math.max(1, Math.floor(single.length / 3));
  const rate = (part: { time: number; strokes: number }[]) => (sum(part.map((s) => s.strokes)) / sum(part.map((s) => s.time))) * 60;

  const intervals = strokeRate(strokes, sections).flat().map((p) => 60 / p.spm);
  const limit = target ? target.spm + target.tolerance : 0;
  const aboveTime = sum(intervals.filter((d) => 60 / d > limit + 1e-9));
  const noTarget: Reason | null = !target ? 'no-target' : !intervals.length ? 'no-strokes' : null;

  const reasons: KpiResult['reasons'] = {};
  const value = (key: keyof Kpis, reason: Reason | null, compute: () => number) => {
    if (!reason) return compute();
    reasons[key] = reason;
    return null;
  };
  const values: Kpis = {
    swimTime,
    distance: value('distance', way ? null : noLength, () => way || lengths * pool!),
    spm: value('spm', count && swimTime ? null : 'no-strokes', () => (count / swimTime) * 60),
    strokesPerLength: value('strokesPerLength', noLengthStroke, () => wholeStrokes / lengths),
    distancePerStroke: value('distancePerStroke', way ? (wayStrokes ? null : 'no-strokes') : noLengthStroke, () => (way ? way / wayStrokes : (lengths * pool!) / wholeStrokes)),
    pace100: value('pace100', way ? null : noLength, () => (way ? wayTime / way : wholeTime / (lengths * pool!)) * 100),
    swolf: value('swolf', noLengthStroke, () => (wholeTime + wholeStrokes) / lengths),
    drift: value('drift', noLengthStroke ?? (lengths < 3 ? 'too-few-lengths' : null), () => rate(single.slice(-third)) - rate(single.slice(0, third))),
    inTarget: value('inTarget', noTarget, () => 1 - aboveTime / sum(intervals)),
    aboveTarget: value('aboveTarget', noTarget, () => aboveTime / sum(intervals)),
  };
  return { values, reasons, gps: way > 0, coverage: way ? wayTime / swimTime : 0 };
}
