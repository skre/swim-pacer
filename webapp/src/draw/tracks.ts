// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** Canvas drawing without any state of its own; used on the screen and for the report. */
import { fmtDuration, KIND_NAME } from '../lib/format';
import type { Kind, Section } from '../lib/sections';
import type { Pulse } from '../lib/watch';
import { ticks, toX, type Win } from './scale';

export const FONT = '-apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif';
export type Ctx = CanvasRenderingContext2D;

export interface Palette { ink: string; mut: string; line: string; card: string; acc: string; soft: string; rate: string; pulse: string; kind: (k: Kind) => string }

/** Colours of the current theme. */
export function themePalette(): Palette {
  const css = getComputedStyle(document.documentElement);
  const v = (name: string) => css.getPropertyValue(`--${name}`).trim();
  return { ink: v('ink'), mut: v('mut'), line: v('line'), card: v('card'), acc: v('acc'), soft: v('soft'), rate: v('k-ruecken'), pulse: v('pulse'), kind: (k) => v(`k-${k}`) };
}

const PAPER: Record<Kind, string> = {
  schwimmen: '#0b63ce', kraul: '#0b63ce', ruecken: '#0a7565', brust: '#7a4fc4', delfin: '#a34d12', lagen: '#a62a66',
  beine: '#5c6812', technik: '#35607f', pause: '#6b7280', wende: '#474f5c', sonstiges: '#6b7280',
};
/** Always light: for paper and pictures. */
export const PAPER_PALETTE: Palette = {
  ink: '#16181d', mut: '#5d6470', line: '#e4e7ec', card: '#fff', acc: '#0b63ce', soft: '#e8f1fd', rate: '#0a7565', pulse: '#c2255c', kind: (k) => PAPER[k],
};

/** Largest absolute value, at least `least`. */
export const reach = (y: Float64Array, least: number) => y.reduce((m, v) => Math.max(m, Math.abs(v)), least);

/** Draws samples as a line; with many samples per pixel as their range, so no peak is lost. */
export function drawSeries(c: Ctx, t: Float64Array, y: Float64Array, win: Win, w: number, h: number, lo: number, hi: number, color: string, width = 1.5) {
  const Y = (v: number) => h - 4 - ((v - lo) / (hi - lo)) * (h - 8);
  let first = t.findIndex((x) => x >= win.from);
  if (first < 0) return;
  first = Math.max(0, first - 1);
  let last = t.findLastIndex((x) => x <= win.to);
  last = Math.min(t.length - 1, last + 1);
  c.strokeStyle = color;
  c.lineWidth = width;
  c.lineJoin = 'round';
  c.beginPath();
  if (last - first > 3 * w) {
    let px = NaN;
    let [min, max] = [0, 0];
    for (let i = first; i <= last; i++) {
      if (Number.isNaN(y[i])) continue;
      const x = Math.round(toX(t[i], win, w));
      if (x !== px) {
        if (!Number.isNaN(px)) { c.lineTo(px, Y(min)); c.lineTo(px, Y(max)); }
        px = x;
        min = max = y[i];
      }
      min = Math.min(min, y[i]);
      max = Math.max(max, y[i]);
    }
  } else {
    for (let i = first; i <= last; i++) if (!Number.isNaN(y[i])) c.lineTo(toX(t[i], win, w), Y(y[i]));
  }
  c.stroke();
}

export function shade(c: Ctx, sections: Section[], win: Win, w: number, h: number, p: Palette, strength: (s: Section) => number) {
  for (const s of sections) {
    const [a, b] = [Math.max(0, toX(s.start, win, w)), Math.min(w, toX(s.end, win, w))];
    if (b <= a) continue;
    c.globalAlpha = strength(s);
    c.fillStyle = p.kind(s.kind);
    c.fillRect(a, 0, Math.max(1, b - a - 1), h);
  }
  c.globalAlpha = 1;
}

export function drawStrokes(c: Ctx, strokes: number[], t: Float64Array, y: Float64Array, win: Win, w: number, h: number, max: number, color: string) {
  c.fillStyle = color;
  let i = 0;
  for (const s of strokes) {
    if (s < win.from || s > win.to) continue;
    while (i < t.length - 1 && t[i] < s) i++;
    c.beginPath();
    c.arc(toX(s, win, w), h - 4 - ((y[i] + max) / (2 * max)) * (h - 8), strokes.length > 200 ? 3 : 4, 0, 7);
    c.fill();
  }
}

/** start and end missing: the target holds all the time */
export interface Goal { spm: number; tolerance: number; start?: number; end?: number }

export function drawRuns(c: Ctx, runs: { t: number; spm: number }[][], win: Win, w: number, h: number, p: Palette, goals: Goal[], cues: { t: number }[] = []) {
  const all = runs.flat().map((q) => q.spm);
  const lo = Math.min(25, ...all, ...goals.map((g) => g.spm - g.tolerance)) - 3;
  const hi = Math.min(120, Math.max(50, ...goals.map((g) => g.spm + g.tolerance), ...all) + 3);
  const Y = (v: number) => h - 5 - ((Math.min(v, hi) - lo) / (hi - lo)) * (h - 10);
  c.fillStyle = p.acc;
  for (const g of goals) {
    const [a, b] = [Math.max(0, toX(g.start ?? win.from, win, w)), Math.min(w, toX(g.end ?? win.to, win, w))];
    if (b <= a) continue;
    const [top, bottom] = [Y(g.spm + g.tolerance), Y(Math.max(lo, g.spm - g.tolerance))];
    c.globalAlpha = 0.16;
    c.fillRect(a, top, b - a, bottom - top);
    c.globalAlpha = 1;
  }
  c.strokeStyle = p.rate;
  c.fillStyle = p.rate;
  c.lineWidth = 2;
  for (const run of runs) {
    c.beginPath();
    for (const q of run) c.lineTo(toX(q.t, win, w), Y(q.spm));
    c.stroke();
    if (run.length === 1) c.fillRect(toX(run[0].t, win, w) - 2, Y(run[0].spm) - 2, 4, 4);
  }
  c.fillStyle = p.pulse;
  for (const { t } of cues) {
    const x = toX(t, win, w);
    c.beginPath();
    c.moveTo(x - 5, 0);
    c.lineTo(x + 5, 0);
    c.lineTo(x, 8);
    c.fill();
  }
  c.font = `11px ${FONT}`;
  c.fillStyle = p.mut;
  for (const v of [30, 40, 50, 60, 80, 100]) if (v > lo + 2 && v < hi - 2 && (v <= 60 || hi > 85)) c.fillText(String(v), 2, Y(v) + 4);
}

const PULSE_GAP_S = 15;
/** offset: the second of the pulse's own time at which win's time is 0. Always scaled to the whole curve. */
export function drawPulse(c: Ctx, { t, bpm }: Pulse, offset: number, win: Win, w: number, h: number, p: Palette) {
  if (!t.length) return;
  const lo = bpm.reduce((a, b) => Math.min(a, b)) - 5;
  const hi = bpm.reduce((a, b) => Math.max(a, b)) + 5;
  const Y = (v: number) => h - 4 - ((v - lo) / (hi - lo)) * (h - 8);
  const step = [10, 20, 40, 80].find((s) => ((hi - lo) / s) * 24 < h) ?? 80;
  c.font = `11px ${FONT}`;
  const lines: number[] = [];
  for (let v = Math.ceil(lo / step) * step; v < hi; v += step) lines.push(v);
  c.fillStyle = p.line;
  for (const v of lines) c.fillRect(0, Y(v), w, 1);
  c.strokeStyle = p.pulse;
  c.lineWidth = 2;
  c.lineJoin = 'round';
  c.beginPath();
  for (let i = 0; i < t.length; i++) {
    const x = toX(t[i] - offset, win, w);
    if (i && t[i] - t[i - 1] <= PULSE_GAP_S) c.lineTo(x, Y(bpm[i]));
    else c.moveTo(x, Y(bpm[i]));
  }
  c.stroke();
  for (const v of lines) {
    const y = Math.min(h - 2, Math.max(10, Y(v) + 4));
    c.fillStyle = p.card;
    c.fillRect(0, y - 10, 25, 13);
    c.fillStyle = p.mut;
    c.fillText(String(v), 2, y);
  }
}

export function drawAxis(c: Ctx, win: Win, w: number, y: number, p: Palette) {
  c.font = `12px ${FONT}`;
  c.fillStyle = p.mut;
  c.textAlign = 'center';
  for (const t of ticks(win, w)) {
    const x = toX(t, win, w);
    if (x > 12 && x < w - 12) c.fillText(fmtDuration(t), x, y);
  }
  c.textAlign = 'left';
}

export function drawBand(c: Ctx, sections: Section[], win: Win, w: number, h: number, p: Palette) {
  c.font = `600 12px ${FONT}`;
  for (const s of sections) {
    const [a, b] = [toX(s.start, win, w), toX(s.end, win, w)];
    c.fillStyle = p.kind(s.kind);
    c.beginPath();
    c.roundRect(a, 0, Math.max(2, b - a - 2), h, 5);
    c.fill();
    if (b - a > c.measureText(KIND_NAME[s.kind]).width + 14) {
      c.fillStyle = p.card;
      c.fillText(KIND_NAME[s.kind], a + 7, h / 2 + 4);
    }
  }
}
