// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

import type { Mode } from './plan';
import type { Kind } from './sections';
export function fmtDuration(seconds: number): string {
  const s = Math.round(seconds);
  const two = (n: number) => String(n).padStart(2, '0');
  const h = Math.floor(s / 3600);
  const m = Math.floor(s / 60) % 60;
  return h ? `${h}:${two(m)}:${two(s % 60)}` : `${m}:${two(s % 60)}`;
}

export function fmtNumber(x: number | null, digits = 0): string {
  if (x === null) return '–';
  const text = Math.abs(x).toLocaleString('de-DE', { minimumFractionDigits: digits, maximumFractionDigits: digits });
  return x < 0 && /[1-9]/.test(text) ? `−${text}` : text;
}

/** Calendar days from a to b in local time, also across a change of the clocks. */
export function daysBetween(a: Date, b: Date): number {
  const day = (d: Date) => Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 86_400_000;
  return day(b) - day(a);
}

export function fmtDate(d: Date, now: Date): string {
  const ago = daysBetween(d, now);
  if (ago === 0) return 'Heute';
  if (ago === 1) return 'Gestern';
  return d.toLocaleDateString('de-DE', {
    weekday: 'long', day: 'numeric', month: 'long',
    ...(d.getFullYear() === now.getFullYear() ? {} : { year: 'numeric' }),
  });
}

export const KIND_NAME: Record<Kind, string> = {
  schwimmen: 'Schwimmen', kraul: 'Kraul', ruecken: 'Rücken', brust: 'Brust', delfin: 'Delfin', lagen: 'Lagen',
  beine: 'Beine', technik: 'Technik', pause: 'Pause', wende: 'Wende', sonstiges: 'Sonstiges',
};

export const MODE_NAME: Record<Mode, string> = { M: 'Metronom', D: 'nur bei Abweichung', R: 'kein Signal' };
