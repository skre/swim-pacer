// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** Labels beside a recording: sections and stroke corrections. Every edit returns a new object. */
import type { Detection } from './detect';

export const KINDS = [
  'schwimmen', 'kraul', 'ruecken', 'brust', 'delfin', 'lagen', 'beine', 'technik', 'pause', 'wende', 'sonstiges',
] as const;
export type Kind = (typeof KINDS)[number];

export interface Section {
  id: string;
  start: number;
  end: number;
  kind: Kind;
  lengths: number;
  note: string;
  source: 'proposed' | 'corrected' | 'watch';
}

export interface Labels {
  version: 1;
  poolLength: number | null;
  sections: Section[];
  addedStrokes: number[];
  removedStrokes: number[];
  note: string;
}

/** Shortest section, in seconds. */
export const MIN_S = 0.2;
/** What a whole swim can be; the first stands for not known. */
export const STYLES: readonly Kind[] = ['schwimmen', 'kraul', 'ruecken', 'brust', 'delfin', 'lagen'];
const MIN_SWIM_S = 3;
/** Faster than 0.4 s per metre is not a swum length (10 s for 25 m). */
const MIN_S_PER_M = 0.4;
const SAME = 1e-3;

export const isSwim = (kind: Kind) => kind !== 'pause' && kind !== 'wende' && kind !== 'sonstiges';

function proposedLengths(kind: Kind, duration: number, pool: number | null): number {
  return isSwim(kind) && pool && duration >= pool * MIN_S_PER_M - 1e-9 ? 1 : 0;
}

function make(id: number, start: number, end: number, kind: Kind, pool: number | null, source: Section['source']): Section {
  return { id: `s${id}`, start, end, kind, lengths: proposedLengths(kind, end - start, pool), note: '', source };
}

const nextId = (l: Labels) => Math.max(0, ...l.sections.map((s) => Number(s.id.slice(1)))) + 1;
const withSections = (l: Labels, sections: Section[]): Labels => ({ ...l, sections });

export function propose(det: Detection, start: number, end: number, pool: number | null): Labels {
  const sections: Section[] = [];
  const put = (a: number, b: number, kind: Kind) => {
    if (b - a > SAME) sections.push(make(sections.length + 1, a, b, kind, pool, 'proposed'));
  };
  let at = start;
  for (const [a, b] of [...det.turns, [end, end]]) {
    put(at, a, a - at >= MIN_SWIM_S ? 'schwimmen' : 'sonstiges');
    put(a, b, 'pause');
    at = b;
  }
  return { version: 1, poolLength: pool, sections, addedStrokes: [], removedStrokes: [], note: '' };
}

/** An edge shared with the neighbour moves both. from and to are the ends of the recording. */
export function moveEdge(l: Labels, id: string, edge: 'start' | 'end', t: number, from: number, to: number): Labels {
  const i = l.sections.findIndex((s) => s.id === id);
  if (i < 0) return l;
  const self = l.sections[i];
  const j = edge === 'start' ? i - 1 : i + 1;
  const other: Section | undefined = l.sections[j];
  const far = edge === 'start' ? 'end' : 'start';
  const shared = other && Math.abs(other[far] - self[edge]) < SAME;
  const [lo, hi] =
    edge === 'end'
      ? [self.start + MIN_S, shared ? other.end - MIN_S : (other?.start ?? to)]
      : [shared ? other.start + MIN_S : (other?.end ?? from), self.end - MIN_S];
  if (lo > hi) return l; // no room, next to a very short section
  const at = Math.min(hi, Math.max(lo, t));
  return withSections(l, l.sections.map((s, k) =>
    k === i ? { ...s, [edge]: at, source: 'corrected' }
    : k === j && shared ? { ...s, [far]: at, source: 'corrected' }
    : s));
}

/** A part of an existing section, with lengths by the proposal rule. */
function part(s: Section, start: number, end: number, pool: number | null, id = s.id): Section {
  return { ...s, id, start, end, lengths: proposedLengths(s.kind, end - start, pool), source: 'corrected' };
}

export function split(l: Labels, id: string, t: number): Labels {
  const s = l.sections.find((x) => x.id === id);
  if (!s || t - s.start < MIN_S || s.end - t < MIN_S) return l;
  const halves = [part(s, s.start, t, l.poolLength), part(s, t, s.end, l.poolLength, `s${nextId(l)}`)];
  return withSections(l, l.sections.flatMap((x) => (x === s ? halves : [x])));
}

export function mergeNext(l: Labels, id: string): Labels {
  const i = l.sections.findIndex((s) => s.id === id);
  const [a, b] = [l.sections[i], l.sections[i + 1]];
  if (!a || !b) return l;
  const longer = b.end - b.start > a.end - a.start ? b : a;
  const merged: Section = {
    ...a, end: b.end, kind: longer.kind, source: 'corrected',
    lengths: isSwim(longer.kind) ? a.lengths + b.lengths : 0,
    note: [a.note, b.note].filter(Boolean).join(' '),
  };
  return withSections(l, l.sections.toSpliced(i, 2, merged));
}

export function remove(l: Labels, id: string): Labels {
  return withSections(l, l.sections.filter((s) => s.id !== id));
}

export function add(l: Labels, start: number, end: number, kind: Kind): Labels {
  if (end - start < MIN_S) return l;
  let id = nextId(l);
  const sections = [make(id++, start, end, kind, l.poolLength, 'corrected')];
  for (const s of l.sections) {
    if (s.end <= start || s.start >= end) {
      sections.push(s);
      continue;
    }
    if (start - s.start >= MIN_S) sections.push(part(s, s.start, start, l.poolLength));
    if (s.end - end >= MIN_S) sections.push(part(s, end, s.end, l.poolLength, s.start < start ? `s${id++}` : s.id));
  }
  return withSections(l, sections.sort((a, b) => a.start - b.start));
}

export function update(l: Labels, id: string, patch: Partial<Pick<Section, 'kind' | 'lengths' | 'note'>>): Labels {
  return withSections(l, l.sections.map((s) => {
    if (s.id !== id) return s;
    const next: Section = { ...s, ...patch, source: 'corrected' };
    if (isSwim(next.kind) !== isSwim(s.kind)) next.lengths = proposedLengths(next.kind, s.end - s.start, l.poolLength);
    return next;
  }));
}

/** Lengths the user has set stay; sections edited while there was no pool length get a proposal. */
export function setPool(l: Labels, pool: number | null): Labels {
  if (!pool) return { ...l, poolLength: null };
  const sections = l.sections.map((s) =>
    s.source === 'proposed' || (!l.poolLength && !s.lengths) ? { ...s, lengths: proposedLengths(s.kind, s.end - s.start, pool) } : s);
  return { ...l, poolLength: pool, sections };
}

const has = (list: number[], t: number) => list.some((x) => Math.abs(x - t) < SAME);
const without = (list: number[], t: number) => list.filter((x) => Math.abs(x - t) >= SAME);

export function strokesOf(l: Labels, det: Pick<Detection, 'strokes'>): number[] {
  return [...det.strokes.filter((t) => !has(l.removedStrokes, t)), ...l.addedStrokes].sort((a, b) => a - b);
}

/** Removes the stroke at t, or adds one if there is none. */
export function toggleStroke(l: Labels, det: Detection, t: number): Labels {
  if (has(l.addedStrokes, t)) return { ...l, addedStrokes: without(l.addedStrokes, t) };
  if (has(l.removedStrokes, t)) return { ...l, removedStrokes: without(l.removedStrokes, t) };
  if (has(det.strokes, t)) return { ...l, removedStrokes: [...l.removedStrokes, t] };
  return { ...l, addedStrokes: [...l.addedStrokes, t] };
}

export class History {
  private past: Labels[] = [];
  private future: Labels[] = [];
  private key: string | null = null;
  constructor(public current: Labels) {}
  get canUndo() { return this.past.length > 0; }
  get canRedo() { return this.future.length > 0; }
  /** Pushes in a row with the same key count as one step. */
  push(l: Labels, key: string | null = null) {
    if (l === this.current) return;
    if (key === null || key !== this.key) this.past.push(this.current);
    this.key = key;
    this.future = [];
    this.current = l;
  }
  undo() {
    const l = this.past.pop();
    this.key = null;
    if (!l) return;
    this.future.push(this.current);
    this.current = l;
  }
  redo() {
    const l = this.future.pop();
    if (!l) return;
    this.past.push(this.current);
    this.current = l;
  }
}
