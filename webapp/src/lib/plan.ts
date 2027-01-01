// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** The phases of a swim as firmware/pacer-core/src/program.h reads them, and how well they were kept. */
import type { Recording } from './log';

/** M: a tick for every arm stroke; D: a cue only when off target; R: no signal */
export type Mode = 'M' | 'D' | 'R';
/** seconds 0: until the button is pressed */
export interface Phase { spm: number; mode: Mode; seconds: number }

export const MODES: readonly Mode[] = ['M', 'D', 'R'];
export const MAX_PHASES = 12;
export const SPM_MIN = 15;
export const SPM_MAX = 60;
export const MAX_SECONDS = 36000;
/** As tolerance_spm in firmware/pacer-core/src/pacer.h. */
export const TOLERANCE = 2;

export const isPhase = (p: unknown): p is Phase => {
  const { spm, mode, seconds } = (p ?? {}) as Partial<Phase>;
  return Number.isInteger(spm) && spm! >= SPM_MIN && spm! <= SPM_MAX && MODES.includes(mode!)
    && Number.isInteger(seconds) && seconds! >= 0 && seconds! <= MAX_SECONDS;
};

/** Checks a plan that comes from storage or a file; empty if it does not fit. */
export function readPlan(x: unknown): Phase[] {
  if (!Array.isArray(x) || x.length > MAX_PHASES || !x.every(isPhase)) return [];
  return x.map(({ spm, mode, seconds }) => ({ spm, mode, seconds }));
}

export const writePlan = (plan: Phase[]) => plan.map((p) => `${p.spm}:${p.mode}:${p.seconds}`).join(';');

export interface Span { start: number; end: number; spm: number; mode: Mode }

/** The phases of a recording, without the time after the plan. */
export function spansOf({ phases, t }: Recording): Span[] {
  const last = t[t.length - 1];
  return phases.map((p, i) => ({ start: p.t, end: Math.min(last, phases[i + 1]?.t ?? last), spm: p.spm, mode: p.mode }))
    .filter((s) => s.spm > 0 && s.end > s.start);
}

export interface PhaseResult extends Span {
  measured: number | null;
  /** 0 to 1 */
  inTarget: number | null;
  fast: number;
  slow: number;
}

/** runs: the stroke rates of the swum sections, see strokeRate. */
export function phaseResults(r: Recording, runs: { t: number; spm: number }[][]): PhaseResult[] {
  return spansOf(r).map((s) => {
    const inside = (t: number) => t >= s.start && t < s.end;
    const rates = runs.flat().filter((q) => inside(q.t));
    const time = (qs: typeof rates) => qs.reduce((n, q) => n + 60 / q.spm, 0);
    const all = time(rates);
    const cues = r.cues.filter((c) => inside(c.t));
    return {
      ...s,
      measured: all ? (rates.length / all) * 60 : null,
      inTarget: all ? time(rates.filter((q) => Math.abs(q.spm - s.spm) <= TOLERANCE + 1e-9)) / all : null,
      fast: cues.filter((c) => c.kind === 'fast').length,
      slow: cues.filter((c) => c.kind === 'slow').length,
    };
  });
}
