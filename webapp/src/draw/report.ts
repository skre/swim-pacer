// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** The chart of a whole recording for paper, and the picture with title and KPIs. */
import type { Detection } from '../lib/detect';
import type { Recording } from '../lib/log';
import { strokeRate } from '../lib/metrics';
import { spansOf, TOLERANCE } from '../lib/plan';
import type { Section } from '../lib/sections';
import { drawAxis, drawBand, drawRuns, drawSeries, drawStrokes, FONT, PAPER_PALETTE as P, reach, shade, type Ctx, type Goal } from './tracks';

export interface ReportData { title: string; subtitle: string; tiles: { label: string; value: string; unit: string }[]; log: Recording; det: Detection; sections: Section[]; strokes: number[] }
export const CHART_HEIGHT = 330;

/** What the pacer asked for; none where it gave no signal. */
export const goalsOf = (log: Recording): Goal[] => spansOf(log).filter((s) => s.mode !== 'R').map((s) => ({ ...s, tolerance: TOLERANCE }));

export function drawChart(c: Ctx, { log, det, sections, strokes }: ReportData, w: number) {
  const win = { from: log.t[0], to: Math.max(log.t[log.t.length - 1], log.t[0] + 0.1) };
  const at = (y: number, draw: () => void) => { c.save(); c.translate(0, y); draw(); c.restore(); };
  at(0, () => drawBand(c, sections, win, w, 24, P));
  at(32, () => {
    const max = reach(det.filtered, 60);
    shade(c, sections, win, w, 170, P, () => 0.07);
    drawSeries(c, log.t, det.filtered, win, w, 170, -max, max, P.ink, 1.3);
    drawStrokes(c, strokes, log.t, det.filtered, win, w, 170, max, P.acc);
  });
  at(212, () => drawRuns(c, strokeRate(strokes, sections), win, w, 84, P, goalsOf(log), log.cues));
  drawAxis(c, win, w, 318, P);
}

export function renderPicture(data: ReportData): HTMLCanvasElement {
  const [w, h, pad, scale] = [1200, 690, 48, 2];
  const canvas = document.createElement('canvas');
  canvas.width = w * scale;
  canvas.height = h * scale;
  const c = canvas.getContext('2d')!;
  c.scale(scale, scale);
  c.fillStyle = P.card;
  c.fillRect(0, 0, w, h);
  c.fillStyle = P.ink;
  c.font = `700 32px ${FONT}`;
  c.fillText(data.title, pad, 70, w - 2 * pad);
  c.fillStyle = P.mut;
  c.font = `16px ${FONT}`;
  c.fillText(data.subtitle, pad, 98, w - 2 * pad);
  const cell = (w - 2 * pad) / 5;
  data.tiles.slice(0, 10).forEach((tile, i) => {
    const [x, y] = [pad + (i % 5) * cell, 146 + Math.floor(i / 5) * 76];
    c.fillStyle = P.mut;
    c.font = `14px ${FONT}`;
    c.fillText(tile.label, x, y);
    c.fillStyle = P.ink;
    c.font = `650 26px ${FONT}`;
    c.fillText(tile.value, x, y + 30);
    const used = c.measureText(tile.value).width;
    c.fillStyle = P.mut;
    c.font = `14px ${FONT}`;
    c.fillText(tile.unit, x + used + 6, y + 30, cell - used - 16);
  });
  c.translate(pad, 318);
  drawChart(c, data, w - 2 * pad);
  return canvas;
}
