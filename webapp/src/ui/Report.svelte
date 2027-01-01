<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  /** Only visible on paper. */
  import { CHART_HEIGHT, drawChart } from '../draw/report';
  import { fmtDuration, fmtNumber, KIND_NAME } from '../lib/format';
  import { kpis } from '../lib/metrics';
  import { isSwim } from '../lib/sections';
  import { pulseOf } from '../lib/watch';
  import { reportData } from './reportData';
  import { app, type Open } from './state.svelte';

  let { open }: { open: Open } = $props();
  const data = $derived(reportData(open, app.reportPulse));
  const withPulse = $derived(app.reportPulse && !!open.rec.watch);
  const WIDTH = 1000;
  let canvas: HTMLCanvasElement;

  $effect(() => {
    canvas.width = WIDTH * 2;
    canvas.height = CHART_HEIGHT * 2;
    const c = canvas.getContext('2d')!;
    c.scale(2, 2);
    drawChart(c, data, WIDTH);
  });
</script>

<article class="print" data-testid="report">
  <h2>{data.title}</h2>
  <p class="sub">{data.subtitle}</p>
  <div class="tiles">{#each data.tiles as t (t.label)}<div><span>{t.label}</span><strong>{t.value}</strong> <small>{t.unit}</small></div>{/each}</div>
  <canvas bind:this={canvas}></canvas>
  <table>
    <thead><tr><th>Nr.</th><th>Art</th><th>Beginn</th><th>Dauer</th><th>Bahnen</th><th>Züge/min</th><th>Tempo/100 m{app.way && !app.labels.poolLength ? ' (GPS)' : ''}</th>{#if withPulse}<th>Puls</th>{/if}<th>Notiz</th></tr></thead>
    <tbody>
      {#each app.labels.sections as s, i (s.id)}
        {const v = $derived(kpis([s], app.strokes, app.labels.poolLength, null, app.way).values)}
        <tr>
          <td>{i + 1}</td><td>{KIND_NAME[s.kind]}</td><td>{fmtDuration(s.start)}</td><td>{fmtNumber(s.end - s.start, 1)} s</td>
          <td>{isSwim(s.kind) ? s.lengths || 'Teilstück' : ''}</td><td>{isSwim(s.kind) ? fmtNumber(v.spm) : ''}</td>
          <td>{v.pace100 === null ? '' : fmtDuration(v.pace100)}</td>{#if withPulse}<td>{fmtNumber(pulseOf(open.rec.watch, [s])?.mean ?? null)}</td>{/if}<td>{s.note}</td>
        </tr>
      {/each}
    </tbody>
  </table>
</article>

<style>
  article { color: #16181d; font-size: 11px; print-color-adjust: exact; }
  h2 { font-size: 22px; }
  .sub { color: #5d6470; margin: 2px 0 14px; }
  .tiles { grid-template-columns: repeat(5, 1fr); gap: 10px; margin-bottom: 16px; }
  .tiles span { display: block; color: #5d6470; }
  .tiles strong { font-size: 17px; }
  canvas { width: 100%; margin-bottom: 14px; }
  table { width: 100%; border-collapse: collapse; }
  th, td { text-align: left; padding: 4px 6px; border-bottom: 1px solid #e4e7ec; }
  tr { break-inside: avoid; }
  thead { display: table-header-group; }
</style>
