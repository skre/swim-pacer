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

export interface Detection {
  strokes: number[];
  turns: [number, number][];
  filtered: Float64Array;
  dt: number;
}

export function detect(rec: Recording, mode = resolveMode(rec.tag)): Detection {
  const dt = medianStep(rec.t);
  const filtered = mode === 'openwater' ? bandpass(rec.gx, dt) : lowpass1(rec.gx, dt, LOWPASS_HZ);
  let turns: [number, number][] = [];
  if (mode === 'pool') {
    const norm = rec.gx.map((x, i) => Math.sqrt(x * x + rec.gy[i] ** 2 + rec.gz[i] ** 2));
    turns = findTurns(rec.t, lowpass1(norm, dt, NORM_LOWPASS_HZ));
  }
  return { strokes: findStrokes(rec.t, filtered, turns), turns, filtered, dt };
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
