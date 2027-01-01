// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { describe, expect, test } from 'vitest';
import type { Detection } from '../src/lib/detect';
import {
  add, History, mergeNext, moveEdge, propose, remove, setPool, split, strokesOf, toggleStroke, update, type Labels,
} from '../src/lib/sections';

const det = (turns: [number, number][], strokes: number[] = []): Detection => ({ turns, strokes, filtered: new Float64Array(), dt: 0.02 });
const shape = (l: Labels) => l.sections.map((s) => [s.start, s.end, s.kind, s.lengths]);
const id = (l: Labels, i: number) => l.sections[i].id;
/** 0–20 swim, 20–25 rest, 25–45 swim */
const base = () => propose(det([[20, 25]]), 0, 45, 25);

describe('proposal', () => {
  test('turns are rests, long gaps are swimming, short gaps are other', () => {
    expect(shape(propose(det([[15, 18], [39, 42], [43.5, 53]]), 0, 53, 25))).toEqual([
      [0, 15, 'schwimmen', 1], [15, 18, 'pause', 0], [18, 39, 'schwimmen', 1],
      [39, 42, 'pause', 0], [42, 43.5, 'sonstiges', 0], [43.5, 53, 'pause', 0],
    ]);
  });
  test.each([[10, 25, 1], [9.9, 25, 0], [20, 50, 1], [19.9, 50, 0], [60, null, 0]])(
    '%d s in a pool of %s m is %d lengths', (duration, pool, lengths) => {
      expect(propose(det([]), 0, duration, pool).sections[0].lengths).toBe(lengths);
    });
  test('a recording of one sample has no sections', () => expect(propose(det([]), 0, 0, 25).sections).toEqual([]));
  test('starts at the first sample, not at zero', () => expect(propose(det([]), 3, 30, 25).sections[0].start).toBe(3));
  test('everything is marked as proposed with unique ids', () => {
    const l = base();
    expect(l.sections.every((s) => s.source === 'proposed')).toBe(true);
    expect(new Set(l.sections.map((s) => s.id)).size).toBe(3);
  });
});

describe('moving an edge', () => {
  test('a shared edge moves both sections', () => {
    const l = moveEdge(base(), id(base(), 0), 'end', 22, 0, 45);
    expect(shape(l).slice(0, 2)).toEqual([[0, 22, 'schwimmen', 1], [22, 25, 'pause', 0]]);
    expect(l.sections[0].source).toBe('corrected');
    expect(l.sections[2].source).toBe('proposed');
  });
  test('never passes the neighbour', () => {
    expect(moveEdge(base(), id(base(), 0), 'end', 99, 0, 45).sections[0].end).toBeCloseTo(24.8);
    expect(moveEdge(base(), id(base(), 2), 'start', 1, 0, 45).sections[2].start).toBeCloseTo(20.2);
  });
  test('stays inside the recording and keeps a minimum length', () => {
    expect(moveEdge(base(), id(base(), 0), 'start', -5, 0, 45).sections[0].start).toBe(0);
    expect(moveEdge(base(), id(base(), 2), 'end', 99, 0, 45).sections[2].end).toBe(45);
    expect(moveEdge(base(), id(base(), 2), 'end', 3, 0, 45).sections[2].end).toBeCloseTo(25.2);
  });
  test('stops at a section across a gap', () => {
    const gap = remove(base(), id(base(), 1));
    expect(moveEdge(gap, id(gap, 0), 'end', 40, 0, 45).sections[0].end).toBe(25);
  });
  test('leaves the original untouched', () => {
    const l = base();
    moveEdge(l, id(l, 0), 'end', 22, 0, 45);
    expect(l.sections[0].end).toBe(20);
  });
});

describe('other edits', () => {
  test('split sets lengths by the proposal rule', () => {
    expect(shape(split(base(), id(base(), 0), 12)).slice(0, 2)).toEqual([[0, 12, 'schwimmen', 1], [12, 20, 'schwimmen', 0]]);
  });
  test('split outside or right at the edge changes nothing', () => {
    expect(shape(split(base(), id(base(), 0), 30))).toEqual(shape(base()));
    expect(shape(split(base(), id(base(), 0), 0.1))).toEqual(shape(base()));
  });
  test('merge takes the type of the longer one and adds the lengths', () => {
    expect(shape(mergeNext(base(), id(base(), 1)))).toEqual([[0, 20, 'schwimmen', 1], [20, 45, 'schwimmen', 1]]);
    expect(shape(mergeNext(base(), id(base(), 2)))).toEqual(shape(base()));
  });
  test('adding over others trims, removes and divides them', () => {
    expect(shape(add(base(), 18, 27, 'technik')).map((s) => s.slice(0, 3))).toEqual([
      [0, 18, 'schwimmen'], [18, 27, 'technik'], [27, 45, 'schwimmen']]);
    expect(shape(add(base(), 5, 15, 'brust'))).toEqual([
      [0, 5, 'schwimmen', 0], [5, 15, 'brust', 1], [15, 20, 'schwimmen', 0], [20, 25, 'pause', 0], [25, 45, 'schwimmen', 1]]);
  });
  test('changing the type between swimming and rest resets the lengths', () => {
    expect(update(base(), id(base(), 0), { kind: 'pause' }).sections[0].lengths).toBe(0);
    expect(update(base(), id(base(), 0), { kind: 'brust' }).sections[0].lengths).toBe(1);
    expect(update(base(), id(base(), 0), { lengths: 3 }).sections[0]).toMatchObject({ lengths: 3, source: 'corrected' });
    expect(update(update(base(), id(base(), 0), { lengths: 3 }), id(base(), 0), { kind: 'brust' }).sections[0].lengths).toBe(3);
  });
  test('a new pool length changes only untouched sections', () => {
    const l = setPool(update(base(), id(base(), 0), { lengths: 2 }), 50);
    expect(l.poolLength).toBe(50);
    expect(l.sections.map((s) => s.lengths)).toEqual([2, 0, 1]);
    expect(setPool(base(), null).poolLength).toBeNull();
  });
});

test('strokes can be removed, restored and added', () => {
  const d = det([], [1, 2, 3]);
  let l = toggleStroke(propose(d, 0, 45, 25), d, 2);
  expect(strokesOf(l, d)).toEqual([1, 3]);
  l = toggleStroke(l, d, 2.5);
  expect(strokesOf(l, d)).toEqual([1, 2.5, 3]);
  l = toggleStroke(l, d, 2.5);
  l = toggleStroke(l, d, 2);
  expect(strokesOf(l, d)).toEqual([1, 2, 3]);
});

test('undo and redo', () => {
  const [a, b, c] = [base(), split(base(), id(base(), 0), 12), remove(base(), id(base(), 0))];
  const h = new History(a);
  expect([h.canUndo, h.canRedo]).toEqual([false, false]);
  h.push(b);
  h.undo();
  expect(h.current).toEqual(a);
  h.redo();
  expect(h.current).toEqual(b);
  h.undo();
  h.push(c);
  expect(h.canRedo).toBe(false);
  h.undo();
  h.undo();
  expect(h.current).toEqual(a);
});

test('typing counts as one step', () => {
  const h = new History(base());
  const note = (n: string) => h.push(update(h.current, 's1', { note: n }), 'note s1');
  note('a'); note('ab');
  h.undo();
  expect(h.current.sections[0].note).toBe('');
  h.redo();
  expect(h.current.sections[0].note).toBe('ab');
  note('abc');
  h.undo();
  expect(h.current.sections[0].note).toBe('ab');
});

test('a section shorter than the minimum never pushes an edge out of the recording or into its neighbour', () => {
  const l = propose(det([[0.06, 12], [14.9, 14.9]]), 0, 15, 25);
  for (const s of l.sections) for (const edge of ['start', 'end'] as const) for (const t of [-5, 0.03, 7, 14.95, 99]) {
    const moved = moveEdge(l, s.id, edge, t, 0, 15).sections;
    expect(moved[0].start).toBeGreaterThanOrEqual(0);
    expect(moved.at(-1)!.end).toBeLessThanOrEqual(15);
    moved.forEach((m, i) => { expect(m.end).toBeGreaterThan(m.start); if (i) expect(m.start).toBeGreaterThanOrEqual(moved[i - 1].end); });
  }
});

test('corrected lengths survive a detour over open water', () => {
  const l = update(base(), 's1', { lengths: 3 });
  expect(setPool(setPool(l, null), 25).sections.map((s) => s.lengths)).toEqual([3, 0, 1]);
  const halves = setPool(split(propose(det([]), 0, 40, null), 's1', 20), 25);
  expect(halves.sections.map((s) => s.lengths)).toEqual([1, 1]);
});
