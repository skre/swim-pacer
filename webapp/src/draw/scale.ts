// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** The visible part of a recording, in seconds. */
export interface Win { from: number; to: number }

const MIN_WINDOW_S = 2;

export const toX = (t: number, win: Win, width: number) => ((t - win.from) / (win.to - win.from)) * width;
export const toT = (x: number, win: Win, width: number) => win.from + (x / width) * (win.to - win.from);

export function pan(win: Win, dt: number, all: Win): Win {
  const size = win.to - win.from;
  const from = Math.max(all.from, Math.min(win.from + dt, all.to - size));
  return { from, to: from + size };
}

/** factor below 1 zooms in; the time t stays where it is on the screen. */
export function zoomAt(win: Win, t: number, factor: number, all: Win): Win {
  const old = win.to - win.from;
  const size = Math.min(all.to - all.from, Math.max(MIN_WINDOW_S, old * factor));
  const from = t - ((t - win.from) / old) * size;
  return pan({ from, to: from + size }, 0, all);
}

export function ticks(win: Win, width: number): number[] {
  const perTick = ((win.to - win.from) / width) * 80;
  const step = [1, 2, 5, 10, 15, 30, 60, 120, 300, 600].find((s) => s >= perTick) ?? 1800;
  const out: number[] = [];
  for (let t = Math.ceil(win.from / step) * step; t <= win.to; t += step) out.push(t);
  return out;
}
