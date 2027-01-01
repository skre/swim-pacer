// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { expect, test } from 'vitest';
import { pan, ticks, toT, toX, zoomAt } from '../src/draw/scale';

const all = { from: 0, to: 60 };

test('time and pixels convert back and forth', () => {
  const win = { from: 10, to: 30 };
  expect(toX(15, win, 800)).toBe(200);
  expect(toT(toX(17.3, win, 800), win, 800)).toBeCloseTo(17.3);
});
test('zoom keeps the time under the pointer', () => {
  const win = zoomAt({ from: 10, to: 30 }, 15, 0.5, all);
  expect(win).toEqual({ from: 12.5, to: 22.5 });
});
test('zoom and pan stay inside the recording', () => {
  expect(zoomAt({ from: 10, to: 30 }, 11, 10, all)).toEqual(all);
  const small = zoomAt({ from: 10, to: 13 }, 11, 0.01, all);
  expect(small.to - small.from).toBeCloseTo(2);
  expect(pan({ from: 10, to: 30 }, -50, all)).toEqual({ from: 0, to: 20 });
  expect(pan({ from: 10, to: 30 }, 50, all)).toEqual({ from: 40, to: 60 });
});
test('a recording shorter than the smallest window is shown whole', () => {
  expect(zoomAt({ from: 0, to: 1 }, 0.5, 0.5, { from: 0, to: 1 })).toEqual({ from: 0, to: 1 });
});
test('ticks are round numbers and not crowded', () => {
  expect(ticks({ from: 13, to: 42 }, 700)).toEqual([15, 20, 25, 30, 35, 40]);
  expect(ticks({ from: 0, to: 600 }, 700).length).toBeLessThan(12);
});
