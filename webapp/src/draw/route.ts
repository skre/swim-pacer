// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** The way of a swim, north up, without a map behind it: loading one would tell its provider the place. */
import type { Track } from '../lib/route';
import { FONT, type Ctx, type Palette } from './tracks';

const PAD = 34;

/** part: the time span to stand out, such as the one covered by a recording. */
export function drawRoute(c: Ctx, { points }: Track, w: number, h: number, p: Palette, part?: [number, number]) {
  const xs = points.map((q) => q.x);
  const ys = points.map((q) => q.y);
  const low = (v: number[]) => v.reduce((a, b) => Math.min(a, b));
  const high = (v: number[]) => v.reduce((a, b) => Math.max(a, b));
  const [x0, x1, y0, y1] = [low(xs), high(xs), low(ys), high(ys)];
  const scale = Math.min((w - 2 * PAD) / Math.max(x1 - x0, 20), (h - 2 * PAD) / Math.max(y1 - y0, 20));
  const X = (x: number) => w / 2 + (x - (x0 + x1) / 2) * scale;
  const Y = (y: number) => h / 2 - (y - (y0 + y1) / 2) * scale;
  const line = (list: Track['points'], color: string, width: number) => {
    c.strokeStyle = color;
    c.lineWidth = width;
    c.lineJoin = c.lineCap = 'round';
    c.beginPath();
    for (const q of list) c.lineTo(X(q.x), Y(q.y));
    c.stroke();
  };
  line(points, part ? p.mut : p.acc, part ? 2 : 3);
  if (part) line(points.filter((q) => q.t >= part[0] && q.t <= part[1]), p.acc, 5);

  c.font = `600 12px ${FONT}`;
  for (const [q, name, below] of [[points[points.length - 1], 'Ende', true], [points[0], 'Start', false]] as const) {
    c.beginPath();
    c.arc(X(q.x), Y(q.y), 6, 0, 7);
    c.fillStyle = below ? p.card : p.ink;
    c.fill();
    c.strokeStyle = p.ink;
    c.lineWidth = 2;
    c.stroke();
    c.fillStyle = p.ink;
    c.textAlign = 'center';
    c.fillText(name, X(q.x), Y(q.y) + (below ? 22 : -12));
  }
  c.textAlign = 'left';

  const metres = [500, 200, 100, 50, 20, 10, 5].find((m) => m * scale < w / 4) ?? 5;
  c.fillStyle = p.mut;
  c.fillRect(6, h - 8, metres * scale, 2);
  c.font = `12px ${FONT}`;
  c.fillText(`${metres} m`, 6, h - 14);
  c.fillText('N ↑', w - 28, 16);
}
