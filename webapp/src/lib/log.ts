// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** Reads the CSV files written by firmware/m5sticks3-log. Same rules as load_log in tools/plot_swim_log.py. */

export type Tag = string | null;

export const COLUMNS = ['t_ms', 'ax', 'ay', 'az', 'gx', 'gy', 'gz', 'temp_c'] as const;

export interface Recording {
  tag: Tag;
  /** seconds */
  t: Float64Array;
  ax: Float64Array;
  ay: Float64Array;
  az: Float64Array;
  gx: Float64Array;
  gy: Float64Array;
  gz: Float64Array;
  temp: Float64Array;
}

export class LogError extends Error {
  constructor(readonly code: 'empty' | 'columns' | 'number') {
    super(code);
    this.name = 'LogError';
  }
}

export function parseLog(text: string): Recording {
  let tag: Tag = null;
  const lines: string[] = [];
  for (const raw of text.replace(/^\uFEFF/, '').split('\n')) {
    const line = raw.trim();
    if (!line || line.startsWith('--- ')) continue;
    if (line.startsWith('#')) {
      tag = /tag=([A-Za-z0-9_-]+)/.exec(line)?.[1] ?? tag;
      continue;
    }
    lines.push(line);
  }
  if (!lines.length) throw new LogError('empty');

  const header = lines[0].split(',').map((c) => c.trim());
  const index = COLUMNS.map((c) => header.indexOf(c));
  if (index.includes(-1)) throw new LogError('columns');

  const rows: number[][] = [];
  for (let i = 1; i < lines.length; i++) {
    const cells = lines[i].split(',');
    const row = index.map((k) => (cells[k]?.trim() ? Number(cells[k]) : NaN));
    // The logger writes nan when the temperature sensor did not answer; nothing depends on that value.
    const noTemp = /^nan$/i.test(cells[index[7]]?.trim() ?? '');
    if (row.every((x, k) => Number.isFinite(x) || (k === 7 && noTemp))) rows.push(row);
    else if (i < lines.length - 1) throw new LogError('number'); // only the last line may be cut off
  }
  if (!rows.length) throw new LogError('empty');

  const col = (k: number) => Float64Array.from(rows, (r) => r[k]);
  return {
    tag,
    t: Float64Array.from(rows, (r) => r[0] / 1000),
    ax: col(1), ay: col(2), az: col(3),
    gx: col(4), gy: col(5), gz: col(6),
    temp: col(7),
  };
}

export function poolLength(tag: Tag): 25 | 50 | null {
  return tag === '25m' ? 25 : tag === '50m' ? 50 : null;
}

export function resolveMode(tag: Tag): 'pool' | 'openwater' {
  return tag && ['ow', 'openwater', 'open_water'].includes(tag.toLowerCase()) ? 'openwater' : 'pool';
}
