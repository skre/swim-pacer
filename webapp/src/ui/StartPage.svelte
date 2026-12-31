<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import { toX } from '../draw/scale';
  import { FONT, type Ctx, type Palette } from '../draw/tracks';
  import { fmtDate, fmtDuration, fmtNumber } from '../lib/format';
  import { arrange, overview, trend, type Period, type TrendKpi } from '../lib/library';
  import Canvas from './Canvas.svelte';
  import OpenFile from './OpenFile.svelte';
  import { app } from './state.svelte';

  const PERIODS: [Period, string][] = [[7, '7 Tage'], [30, '30 Tage'], ['all', 'Alle']];
  const KPI: Record<TrendKpi, { name: string; text: (x: number) => string }> = {
    spm: { name: 'Zugfrequenz pro Minute', text: (x) => fmtNumber(x) },
    distancePerStroke: { name: 'Weg pro Zug in Metern', text: (x) => fmtNumber(x, 2) },
    pace100: { name: 'Tempo pro 100 m', text: fmtDuration },
    swolf: { name: 'SWOLF', text: (x) => fmtNumber(x) },
    pulse: { name: 'Puls im Schnitt', text: (x) => fmtNumber(x) },
  };
  let kpi = $state<TrendKpi>('spm');

  const o = $derived(overview(app.entries, app.period, app.now));
  const points = $derived(trend(app.entries, kpi, app.period, app.now));
  const latest = $derived(arrange(app.entries, 'date', app.now).flatMap((g) => g.entries).slice(0, 5));
  const day = (d: Date) => d.toLocaleDateString('de-DE', { day: 'numeric', month: 'short' });
  const rough = (text: string) => (o.gps && text !== '–' ? `ca. ${text}` : text);
  const tiles = $derived([
    { label: 'Trainings', value: String(o.sessions), unit: o.sessions === 1 ? 'Tag' : 'Tage' },
    { label: 'Schwimmzeit', value: fmtDuration(o.swimTime), unit: o.swimTime >= 3600 ? 'Std.' : 'Min.' },
    { label: 'Strecke', value: rough(o.distance && o.distance >= 1000 ? fmtNumber(o.distance / 1000, 1) : fmtNumber(o.distance)), unit: o.distance === null ? '' : o.distance >= 1000 ? 'km' : 'm' },
    { label: 'Zugfrequenz', value: fmtNumber(o.spm), unit: 'pro min' },
    { label: 'Tempo', value: rough(o.pace100 === null ? '–' : fmtDuration(o.pace100)), unit: 'pro 100 m' },
    { label: 'Weg pro Zug', value: rough(fmtNumber(o.distancePerStroke, 2)), unit: 'm' },
  ]);

  function draw(c: Ctx, w: number, h: number, p: Palette) {
    const values = points.map((q) => q.value);
    const target = kpi === 'spm' ? app.settings.target : null;
    const known = target ? [...values, target.spm - target.tolerance, target.spm + target.tolerance] : values;
    const margin = Math.max((Math.max(...known) - Math.min(...known)) * 0.25, Math.max(...known) * 0.04);
    const [lo, hi] = [Math.min(...known) - margin, Math.max(...known) + margin];
    const Y = (v: number) => h - 34 - ((v - lo) / (hi - lo)) * (h - 58);
    const span = { from: +points[0].day, to: Math.max(+points[points.length - 1].day, +points[0].day + 1) };
    const X = (d: Date) => (points.length === 1 ? w / 2 : 34 + toX(+d, span, w - 68));
    if (target) {
      c.fillStyle = p.acc;
      c.globalAlpha = 0.1;
      c.fillRect(0, Y(target.spm + target.tolerance), w, Y(target.spm - target.tolerance) - Y(target.spm + target.tolerance));
      c.globalAlpha = 1;
      c.font = `12px ${FONT}`;
      c.fillStyle = p.mut;
      c.fillText('Zielbereich', 6, Y(target.spm - target.tolerance) - 6);
    }
    c.strokeStyle = c.fillStyle = p.acc;
    c.lineWidth = 2.4;
    c.lineJoin = 'round';
    c.beginPath();
    for (const q of points) c.lineTo(X(q.day), Y(q.value));
    c.stroke();
    c.textAlign = 'center';
    let free = -Infinity;
    for (const q of points) {
      const x = X(q.day);
      c.fillStyle = p.acc;
      c.beginPath();
      c.arc(x, Y(q.value), 4.5, 0, 7);
      c.fill();
      if (x < free) continue;
      free = x + 62;
      c.fillStyle = p.ink;
      c.font = `600 13px ${FONT}`;
      c.fillText(KPI[kpi].text(q.value), x, Y(q.value) - 11);
      c.fillStyle = p.mut;
      c.font = `12px ${FONT}`;
      c.fillText(day(q.day), x, h - 8);
    }
  }
</script>

<main>
  {#if !app.entries.length}
    <div class="card empty">
      <h2>Willkommen beim Swim Pacer</h2>
      <p>Lade deine erste Aufnahme. Sie bleibt auf diesem Computer.</p>
      <div class="row wrap">
        <button class="primary" onclick={() => (app.stickOpen = true)}>Vom Stick laden</button>
        <OpenFile />
        <button onclick={() => (app.googleOpen = true)}>Von Google holen</button>
      </div>
      <p class="mut">Du kannst Dateien auch einfach in das Fenster ziehen.</p>
    </div>
  {:else}
    <header class="row spread wrap">
      <h2>Übersicht</h2>
      <div class="seg" role="group" aria-label="Zeitraum">
        {#each PERIODS as [value, name] (value)}<button aria-pressed={app.period === value} onclick={() => (app.period = value)}>{name}</button>{/each}
      </div>
    </header>
    <div class="card tiles six">
      {#each tiles as t (t.label)}<div class="tile"><span class="mut">{t.label}</span><strong>{t.value} <small>{t.unit}</small></strong></div>{/each}
    </div>
    {#if o.gps}<p class="mut note">„ca.“ heißt: ganz oder zum Teil aus GPS-Routen geschätzt, auch im Verlauf.</p>{/if}
    <div class="card">
      <div class="row spread">
        <h3>Verlauf</h3>
        <select class="small" bind:value={kpi} aria-label="Kennzahl">
          {#each Object.entries(KPI) as [key, { name }] (key)}<option value={key}>{name}</option>{/each}
        </select>
      </div>
      {#if points.length}
        <Canvas height={220} {draw} label="{KPI[kpi].name}: {points.map((q) => `${day(q.day)} ${KPI[kpi].text(q.value)}`).join(', ')}" />
      {:else}
        <p class="mut none">In diesem Zeitraum gibt es dafür noch keine Werte.</p>
      {/if}
    </div>
    <div class="card">
      <h3>Letzte Aufnahmen</h3>
      {#each latest as e (e.id)}
        <button class="plain line" onclick={() => app.go(e.id)}>
          <span><b>{e.title}</b><span class="mut">{fmtDate(e.date, app.now)}{e.dateEstimated ? ' (geschätzt)' : ''}</span></span>
          <span class="right"><b>{fmtDuration(e.duration)}</b><span class="mut">{e.kpis.spm === null && e.pulse ? `Puls ${fmtNumber(e.pulse.mean)}` : `${fmtNumber(e.kpis.spm)}/min`}</span></span>
        </button>
      {/each}
    </div>
  {/if}
</main>

<style>
  header { margin-bottom: 20px; }
  .six { grid-template-columns: repeat(6, minmax(0, 1fr)); }
  .six .tile:first-child { border: 0; padding-left: 0; }
  .note { margin: -8px 4px 16px; font-size: 13px; }
  .none { padding: 40px 0; text-align: center; }
  .empty { max-width: 560px; margin: 12vh auto 0; padding: 40px; display: grid; gap: 16px; }
  .line { display: flex; justify-content: space-between; width: 100%; padding: 12px 0; border-top: 1px solid var(--line); border-radius: 0; }
  h3 + .line { border: 0; }
  .line b, .line .mut { display: block; }
  .line b { font-weight: 600; }
  .right { text-align: right; font-variant-numeric: tabular-nums; }
  @media (max-width: 1150px) { .six { grid-template-columns: repeat(3, minmax(0, 1fr)); } .six .tile:nth-child(3n + 1) { border: 0; padding-left: 0; } }
</style>
