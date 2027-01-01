// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/**
 * Stroke and turn detection: a direct port of tools/plot_swim_log.py with its defaults.
 * tests/detect.test.ts holds both equal. Change the Python first, regenerate the fixtures, then change this.
 */
import { resolveMode, type Recording } from './log';

const LOWPASS_HZ = 2.5;
const NORM_LOWPASS_HZ = 1.5;
const BAND_HZ = [0.4, 2.5] as const;
const TURN_DPS = 15;
const TURN_MIN_S = 2;
const TURN_PAD_S = 0.2;
const HYSTERESIS_DPS = 20;
const REFRACTORY_S = 0.45;
const AXIS_MEMORY_S = 15;
const AXIS_SETTLE_S = 8;

export interface Detection {
  strokes: number[];
  turns: [number, number][];
  filtered: Float64Array;
  dt: number;
}

export function detect(rec: Recording, mode = resolveMode(rec.tag)): Detection {
  const dt = medianStep(rec.t);
  const norm = lowpass1(rec.gx.map((x, i) => Math.sqrt(x * x + rec.gy[i] ** 2 + rec.gz[i] ** 2)), dt, NORM_LOWPASS_HZ);
  const axes = [rec.gx, rec.gy, rec.gz].map((g) => (mode === 'openwater' ? bandpass(g, dt) : lowpass1(g, dt, LOWPASS_HZ)));
  const filtered = rollRate(axes, norm, dt);
  const turns = mode === 'pool' ? findTurns(rec.t, norm) : [];
  return { strokes: findStrokes(rec.t, filtered, turns), turns, filtered, dt };
}

/** The rate about the axis the head turns about most, however the stick is worn: roll_axes() of the Python. */
function rollRate([x, y, z]: Float64Array[], norm: Float64Array, dt: number): Float64Array {
  const keep = 1 - dt / AXIS_MEMORY_S;
  let xx = 0, xy = 0, xz = 0, yy = 0, yz = 0, zz = 0;
  let a = 1, b = 0, c = 0;
  let known = false;
  let moved = 0;
  let settled = x.length - 1;
  const axes = new Float64Array(3 * x.length);
  x.forEach((gx, i) => {
    const gy = y[i];
    const gz = z[i];
    const size = Math.sqrt(gx * gx + gy * gy + gz * gz);
    if (norm[i] >= TURN_DPS && ++moved * dt >= AXIS_SETTLE_S) settled = Math.min(settled, i);
    if (norm[i] >= TURN_DPS && size > 0) {
      if (!known) [a, b, c, known] = [gx / size, gy / size, gz / size, true];
      const w = 1 / Math.max(size, 20);
      xx = keep * xx + w * gx * gx;
      xy = keep * xy + w * gx * gy;
      xz = keep * xz + w * gx * gz;
      yy = keep * yy + w * gy * gy;
      yz = keep * yz + w * gy * gz;
      zz = keep * zz + w * gz * gz;
      const u = xx * a + xy * b + xz * c;
      const v = xy * a + yy * b + yz * c;
      const q = xz * a + yz * b + zz * c;
      const length = Math.sqrt(u * u + v * v + q * q);
      if (length > 0) [a, b, c] = [u / length, v / length, q / length];
    }
    axes.set([a, b, c], 3 * i);
  });
  // The time before the axis was settled gets the axis found then.
  return x.map((gx, i) => {
    const at = 3 * Math.max(i, settled);
    return gx * axes[at] + y[i] * axes[at + 1] + z[i] * axes[at + 2];
  });
}

function medianStep(t: Float64Array): number {
  if (t.length < 2) return 0.02;
  const steps = Float64Array.from({ length: t.length - 1 }, (_, i) => t[i + 1] - t[i]).sort();
  const mid = steps.length >> 1;
  return steps.length % 2 ? steps[mid] : (steps[mid - 1] + steps[mid]) / 2;
}

export function lowpass1(x: Float64Array, dt: number, fc: number): Float64Array {
  const alpha = dt / (1 / (2 * Math.PI * fc) + dt);
  const y = new Float64Array(x.length);
  y[0] = x[0];
  for (let i = 1; i < x.length; i++) y[i] = y[i - 1] + alpha * (x[i] - y[i - 1]);
  return y;
}

/** Keeps only the frequencies from lo to hi. Sums those few bins directly instead of a full FFT. */
export function bandpass(x: Float64Array, dt: number, lo: number = BAND_HZ[0], hi: number = BAND_HZ[1]): Float64Array {
  const n = x.length;
  if (n < 8) return x.slice();
  const mean = x.reduce((a, b) => a + b, 0) / n;
  const cos = Float64Array.from({ length: n }, (_, i) => Math.cos((2 * Math.PI * i) / n));
  const sin = Float64Array.from({ length: n }, (_, i) => Math.sin((2 * Math.PI * i) / n));
  const y = new Float64Array(n);
  for (let k = 0; k <= n >> 1; k++) {
    const freq = k / (n * dt);
    if (freq < lo || freq > hi) continue;
    let re = 0;
    let im = 0;
    for (let i = 0, p = 0; i < n; i++, p = (p + k) % n) {
      re += (x[i] - mean) * cos[p];
      im += (x[i] - mean) * sin[p];
    }
    const weight = (k === 0 || 2 * k === n ? 1 : 2) / n;
    for (let i = 0, p = 0; i < n; i++, p = (p + k) % n) y[i] += weight * (re * cos[p] + im * sin[p]);
  }
  return y;
}

function findTurns(t: Float64Array, norm: Float64Array): [number, number][] {
  const turns: [number, number][] = [];
  let start: number | null = null;
  const close = (end: number) => {
    if (start !== null && end - start >= TURN_MIN_S) turns.push([start, end]);
    start = null;
  };
  for (let i = 0; i < t.length; i++) {
    if (norm[i] < TURN_DPS) start ??= t[i];
    else if (start !== null) close(t[i - 1]);
  }
  close(t[t.length - 1]);
  return turns;
}

function findStrokes(t: Float64Array, g: Float64Array, turns: [number, number][]): number[] {
  const strokes: number[] = [];
  let lobe = 0;
  let last = -1e9;
  for (let i = 0; i < t.length; i++) {
    if (turns.some(([a, b]) => a - TURN_PAD_S <= t[i] && t[i] <= b + TURN_PAD_S)) {
      lobe = 0;
    } else if (g[i] > HYSTERESIS_DPS) {
      if (lobe === -1 && t[i] - last >= REFRACTORY_S) {
        strokes.push(t[i]);
        last = t[i];
      }
      lobe = 1;
    } else if (g[i] < -HYSTERESIS_DPS) {
      lobe = -1;
    }
  }
  return strokes;
}
