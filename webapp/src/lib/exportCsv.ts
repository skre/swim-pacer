// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { KIND_NAME } from './format';
import { kpis } from './metrics';
import { isSwim, type Section } from './sections';

const HEADER = [
  'Nr.', 'Beginn (s)', 'Ende (s)', 'Dauer (s)', 'Art', 'Bahnen', 'Züge', 'Züge pro Minute', 'Züge pro Bahn',
  'Weg pro Zug (m)', 'Tempo (s pro 100 m)', 'Notiz',
];

const num = (x: number | null, digits: number) => (x === null ? '' : x.toFixed(digits).replace('.', ','));

/** Quoted where needed; a leading = + - @ would make Excel run the note as a formula. */
function text(s: string): string {
  const safe = /^[=+\-@\t\r]/.test(s) ? `'${s}` : s;
  return /[;"\r\n]/.test(safe) ? `"${safe.replaceAll('"', '""')}"` : safe;
}

/** Semicolons, decimal commas and a byte order mark: opens directly in a German Excel. */
export function sectionsCsv(sections: Section[], strokes: number[], pool: number | null): string {
  const rows = sections.map((s, i) => {
    const swim = isSwim(s.kind);
    const v = kpis([s], strokes, pool, null).values;
    const count = strokes.filter((t) => t >= s.start && t < s.end).length;
    return [
      String(i + 1), num(s.start, 1), num(s.end, 1), num(s.end - s.start, 1), KIND_NAME[s.kind],
      swim ? String(s.lengths) : '', swim ? String(count) : '', num(v.spm, 1), num(v.strokesPerLength, 1),
      num(v.distancePerStroke, 2), num(v.pace100, 1), text(s.note),
    ];
  });
  return `\uFEFF${[HEADER, ...rows].map((r) => r.join(';')).join('\r\n')}\r\n`;
}
