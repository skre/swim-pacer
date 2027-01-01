// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** One recording with its labels as a file that another person can open in the app. */
import { readRecording, type StoredRecording } from './model';

const FORMAT = 'swim-pacer-share';
export type Shared = Omit<StoredRecording, 'id' | 'transferId'>;

export class ShareError extends Error {
  constructor(readonly code: 'format' | 'version') {
    super(code);
    this.name = 'ShareError';
  }
}

export function makeShare({ name, raw, date, dateEstimated, labels, watch }: StoredRecording, include: { pulse?: boolean; route?: boolean } = {}): string {
  const { route, ...rest } = watch?.workout ?? {};
  const workout = { ...rest, ...(include.pulse ? {} : { pulse: { t: [], bpm: [] } }), ...(include.route && route ? { route } : {}) };
  return JSON.stringify({ format: FORMAT, version: 1, name, date, dateEstimated, raw, labels, ...(watch && (include.pulse || include.route) ? { watch: { offset: watch.offset, workout } } : {}) });
}

export function readShare(json: string): Shared {
  let data: { format?: unknown; version?: unknown } | null;
  try {
    data = JSON.parse(json);
  } catch {
    throw new ShareError('format');
  }
  if (data?.format !== FORMAT) throw new ShareError('format');
  if (data.version !== 1) throw new ShareError('version');
  const checked = readRecording(data);
  if (!checked) throw new ShareError('format');
  const { transferId: _, ...shared } = checked;
  return shared;
}
