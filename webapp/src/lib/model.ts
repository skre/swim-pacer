// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { readPlan, type Phase } from './plan';
import type { Target } from './metrics';
import { KINDS, type Labels } from './sections';
import { readWatch, type Watch } from './watch';

export interface StoredRecording {
  /** SHA-256 of the raw text */
  id: string;
  name: string;
  raw: string;
  /** ISO time */
  date: string;
  dateEstimated: boolean;
  /** recordings loaded together share this */
  transferId: string;
  labels: Labels;
  /** its own copy, so that the recording stays complete by itself */
  watch?: Watch;
}

export interface Settings {
  target: Target | null;
  tracks: { id: string; visible: boolean }[];
  /** room: what fits on the stick, in bytes; missing for the plain logger */
  lastStick: { bytes: number; at: string; room?: number } | null;
  plan: Phase[];
}

export const DEFAULT_SETTINGS: Settings = { target: null, tracks: [], lastStick: null, plan: [] };

/** The same recording has other line ends when it was exported through tools/split_dump.py. */
export const canonical = (raw: string) => raw.replace(/^\uFEFF/, '').replaceAll('\r\n', '\n').trim();

const isObject = (x: unknown): x is Record<string, unknown> => typeof x === 'object' && x !== null && !Array.isArray(x);
const isTime = (x: unknown): x is number => typeof x === 'number' && Number.isFinite(x);
const isTimes = (x: unknown): x is number[] => Array.isArray(x) && x.every(isTime);
export const isDate = (x: unknown): x is string => typeof x === 'string' && !Number.isNaN(Date.parse(x));

/** Checks labels that come from a file; null if they do not fit. Unknown fields are dropped. */
export function readLabels(x: unknown): Labels | null {
  if (!isObject(x) || x.version !== 1 || !Array.isArray(x.sections)) return null;
  const pool = x.poolLength;
  if (pool !== null && !(isTime(pool) && pool > 0)) return null;
  if (!isTimes(x.addedStrokes) || !isTimes(x.removedStrokes) || typeof x.note !== 'string') return null;
  const sections: Labels['sections'] = [];
  for (const s of x.sections as unknown[]) {
    if (!isObject(s) || !isTime(s.start) || !isTime(s.end) || s.end <= s.start) return null;
    if (sections.length && s.start < sections[sections.length - 1].end - 1e-3) return null;
    const kind = KINDS.find((k) => k === s.kind);
    const source = (['proposed', 'corrected', 'watch'] as const).find((k) => k === s.source);
    if (!kind || !source || typeof s.note !== 'string') return null;
    if (!Number.isInteger(s.lengths) || (s.lengths as number) < 0 || (s.lengths as number) > 1000) return null;
    sections.push({ id: `s${sections.length + 1}`, start: s.start, end: s.end, kind, source, note: s.note, lengths: s.lengths as number });
  }
  return { version: 1, poolLength: pool, sections, addedStrokes: x.addedStrokes, removedStrokes: x.removedStrokes, note: x.note };
}

/** The settings of a backup; what does not fit falls back to the default. */
export function readSettings(x: unknown): Pick<Settings, 'target' | 'tracks' | 'plan'> {
  const { target: t, tracks, plan } = isObject(x) ? x : {};
  const fits = isObject(t) && isTime(t.spm) && t.spm > 0 && isTime(t.tolerance) && t.tolerance >= 0;
  return {
    plan: readPlan(plan),
    target: fits ? { spm: t.spm as number, tolerance: t.tolerance as number } : null,
    tracks: Array.isArray(tracks)
      ? tracks.flatMap((q: unknown) => (isObject(q) && typeof q.id === 'string' ? [{ id: q.id, visible: q.visible === true }] : [])) : [],
  };
}

/** Checks one recording from a file, all but its id. */
export function readRecording(x: unknown): Omit<StoredRecording, 'id'> | null {
  if (!isObject(x) || typeof x.name !== 'string' || typeof x.raw !== 'string' || !isDate(x.date)) return null;
  const labels = readLabels(x.labels);
  if (!labels) return null;
  const watch = readWatch(x.watch);
  if (x.watch !== undefined && !watch) return null;
  return {
    name: x.name, raw: x.raw, date: x.date, labels, dateEstimated: x.dateEstimated === true,
    transferId: typeof x.transferId === 'string' ? x.transferId : '',
    ...(watch ? { watch } : {}),
  };
}
