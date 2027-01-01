// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** Turns answers of the Google Health API (v4) into workouts. Only the fields used here are named. */
import type { Kind } from './sections';
import { ID_PREFIX, type Workout } from './watch';

interface Interval { startTime: string; endTime: string }
export interface DataPoint {
  name?: string;
  dataSource?: { platform?: string; device?: { displayName?: string } };
  exercise?: {
    exerciseType?: string; interval: Interval;
    metricsSummary?: { distanceMillimeters?: number; averageHeartRateBeatsPerMinute?: string };
    exerciseMetadata?: { hasGps?: boolean };
  };
  heartRate?: { beatsPerMinute: string; sampleTime: { physicalTime: string } };
  swimLengthsData?: { interval: Interval; strokeCount?: string; swimStrokeType?: string };
}

const PLACE: Record<string, Workout['place']> = { SWIMMING: null, SWIMMING_POOL: 'pool', SWIMMING_OPEN_WATER: 'open' };
const STYLE: Record<string, Kind> = { FREESTYLE: 'kraul', BACKSTROKE: 'ruecken', BREASTSTROKE: 'brust', BUTTERFLY: 'delfin' };

export const isSwimPoint = (p: DataPoint) => (p.exercise?.exerciseType ?? '') in PLACE;
const deviceOf = (p: DataPoint) => p.dataSource?.device?.displayName;

export const averagePulse = (p: DataPoint) => Number(p.exercise?.metricsSummary?.averageHeartRateBeatsPerMinute) || null;

/** The workout without heart rate and lengths, enough for a list to choose from. */
export function outline(p: DataPoint): Workout {
  const { exerciseType, interval, metricsSummary: m, exerciseMetadata } = p.exercise!;
  const start = Date.parse(interval.startTime);
  // The last part of the name is enough; the rest holds the Google user number.
  const id = p.name?.split('/').at(-1)?.replace(/[^\w-]/g, '') || String(start);
  return {
    id: ID_PREFIX + id, start: new Date(start).toISOString(), duration: (Date.parse(interval.endTime) - start) / 1000,
    place: PLACE[exerciseType!], kind: 'schwimmen', device: deviceOf(p) ?? 'Von Hand eingetragen',
    distance: m?.distanceMillimeters ? m.distanceMillimeters / 1000 : null, pulse: { t: [], bpm: [] }, lengths: [],
    ...(exerciseMetadata?.hasGps ? { gps: true } : {}),
  };
}

export function toWorkout(p: DataPoint, beats: DataPoint[], lengths: DataPoint[]): Workout {
  const w = outline(p);
  const since = (time: string) => (Date.parse(time) - Date.parse(w.start)) / 1000;
  const own = beats.filter((b) => deviceOf(b) && deviceOf(b) === deviceOf(p));
  const byTime = new Map<number, number>();
  for (const { heartRate: h } of own.length ? own : beats) {
    const [t, bpm] = [since(h!.sampleTime.physicalTime), Number(h!.beatsPerMinute)];
    if (Number.isFinite(t) && !byTime.has(t) && bpm > 0 && bpm < 300) byTime.set(t, bpm);
  }
  const sorted = [...byTime].sort((a, b) => a[0] - b[0]);
  return {
    ...w,
    pulse: { t: sorted.map(([t]) => t), bpm: sorted.map(([, bpm]) => bpm) },
    lengths: lengths.map(({ swimLengthsData: l }) => ({
      start: since(l!.interval.startTime), end: since(l!.interval.endTime),
      kind: STYLE[l!.swimStrokeType ?? ''] ?? 'schwimmen', strokes: Number(l!.strokeCount) || 0,
    })).filter((l) => l.end > l.start).sort((a, b) => a.start - b.start),
  };
}
