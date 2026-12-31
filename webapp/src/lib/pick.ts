// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** Choosing which swims to fetch. Google filters by date only; the rest is done on the list it returns. */
import type { Workout } from './watch';

/** Days as YYYY-MM-DD, both included; to null: no end. */
export interface Range { from: string; to: string | null }
export type Preset = '30' | 'year' | 'all';

const day = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;

export function rangeOf(preset: Preset, now: Date): Range {
  if (preset === 'all') return { from: '2015-01-01', to: null };
  return { from: day(preset === 'year' ? new Date(now.getFullYear(), 0, 1) : new Date(now.getFullYear(), now.getMonth(), now.getDate() - 29)), to: day(now) };
}

export function startFilter({ from, to }: Range): string {
  const field = 'exercise.interval.civil_start_time';
  const end = to && new Date(Date.parse(to) + 86_400_000).toISOString().slice(0, 10);
  return `${field} >= "${from}"${end ? ` AND ${field} < "${end}"` : ''}`;
}

/** A swim to choose from; bpm: its average heart rate, if the watch gave one. */
export interface Pick { outline: Workout; bpm: number | null }

export interface Filter {
  place: 'all' | 'pool' | 'open' | 'unknown';
  /** '' for every device */
  device: string;
  minutes: number;
  /** also those already in the app */
  known: boolean;
}
export const ALL: Filter = { place: 'all', device: '', minutes: 0, known: false };

export const pick = <T extends Pick>(list: T[], f: Filter, known: ReadonlySet<string>): T[] => list.filter(({ outline: w }) =>
  (f.place === 'all' || f.place === (w.place ?? 'unknown')) && (!f.device || f.device === w.device)
  && w.duration >= f.minutes * 60 && (f.known || !known.has(w.id)));

export interface Parts { pulse: boolean; lengths: boolean }

/** A fetched swim without what was not asked for, so that no copy of it loses anything. */
export function requested({ pulse, lengths, ...rest }: Workout, parts: Parts): Partial<Workout> {
  return { ...rest, ...(parts.pulse ? { pulse } : {}), ...(parts.lengths ? { lengths } : {}) };
}

/** Joins a swim fetched again with the one in the app: what was not asked for stays as it is. */
export function refetched(old: Workout | undefined, fresh: Workout, parts: Parts): Workout {
  if (!old) return fresh;
  return {
    ...old, ...fresh,
    kind: fresh.kind === 'schwimmen' ? old.kind : fresh.kind,
    pulse: parts.pulse ? fresh.pulse : old.pulse,
    lengths: parts.lengths ? fresh.lengths : old.lengths,
  };
}
