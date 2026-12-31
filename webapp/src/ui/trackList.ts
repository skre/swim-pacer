// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import type { Recording } from '../lib/log';

export interface Track { id: string; name: string; unit: string; height: number; symmetric?: boolean; values?: (r: Recording) => Float64Array; shown?: boolean; watch?: boolean }

const list: Track[] = [
  { id: 'roll', name: 'Kopfrollen', unit: 'Punkte: Züge', height: 150, symmetric: true, shown: true },
  { id: 'spm', name: 'Zugfrequenz', unit: 'pro Minute', height: 70, shown: true },
  { id: 'pulse', name: 'Puls', unit: 'pro Minute', height: 80, shown: true, watch: true },
  { id: 'watch', name: 'Bahnen der Uhr', unit: '', height: 28, shown: true, watch: true },
  { id: 'gy', name: 'Drehung Y', unit: 'Grad pro s', height: 80, symmetric: true, values: (r) => r.gy },
  { id: 'gz', name: 'Drehung Z', unit: 'Grad pro s', height: 80, symmetric: true, values: (r) => r.gz },
  { id: 'acc', name: 'Beschleunigung', unit: 'Gesamt', height: 80, values: (r) => r.ax.map((x, i) => Math.hypot(x, r.ay[i], r.az[i])) },
  { id: 'temp', name: 'Temperatur', unit: 'im Gerät', height: 50, values: (r) => r.temp },
];

export const TRACKS: Record<string, Track> = Object.fromEntries(list.map((t) => [t.id, t]));

/** The saved order, without tracks that no longer exist and with new ones at the end. */
export function trackList(saved: { id: string; visible: boolean }[]) {
  const known = saved.filter((s) => TRACKS[s.id]);
  return [...known, ...list.filter((t) => !known.some((s) => s.id === t.id)).map((t) => ({ id: t.id, visible: !!t.shown }))];
}
