// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { expect, test } from 'vitest';
import { fmtDate, fmtDuration, fmtNumber } from '../src/lib/format';

test('durations', () => {
  expect([0, 9.4, 36.5, 59.6, 73, 3725].map(fmtDuration)).toEqual(['0:00', '0:09', '0:37', '1:00', '1:13', '1:02:05']);
});
test('numbers with a decimal comma, a real minus and a dash for nothing', () => {
  expect([fmtNumber(2.083, 2), fmtNumber(-6, 0), fmtNumber(-0.01, 0), fmtNumber(null, 1), fmtNumber(1234.5, 1)])
    .toEqual(['2,08', '−6', '0', '–', '1.234,5']);
});
test('dates', () => {
  const now = new Date(2026, 11, 31, 8);
  expect(fmtDate(new Date(2026, 11, 31, 0, 1), now)).toBe('Heute');
  expect(fmtDate(new Date(2026, 11, 30, 23, 59), now)).toBe('Gestern');
  expect(fmtDate(new Date(2026, 11, 29), now)).toBe('Dienstag, 29. Dezember');
  expect(fmtDate(new Date(2025, 11, 29), now)).toBe('Montag, 29. Dezember 2025');
});
