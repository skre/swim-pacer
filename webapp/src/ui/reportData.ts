// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import type { ReportData } from '../draw/report';
import { kpis } from '../lib/metrics';
import { tilesOf } from '../lib/texts';
import { app, type Open } from './state.svelte';

export function reportData(open: Open, withPulse: boolean): ReportData {
  const { labels, strokes, settings } = app;
  const day = new Date(open.rec.date).toLocaleDateString('de-DE', { day: 'numeric', month: 'long', year: 'numeric' });
  return {
    title: open.title,
    subtitle: `${day}${open.rec.dateEstimated ? ' (geschätzt)' : ''}${labels.poolLength ? `, ${labels.poolLength}-m-Becken` : ''}`,
    tiles: tilesOf(kpis(labels.sections, strokes, labels.poolLength, settings.target, app.way), settings.target, app.pulse).filter((t) => t.key !== 'pulse' || (withPulse && app.pulse)),
    log: open.log, det: open.det, sections: labels.sections, strokes,
  };
}
