<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import { pan, toT, toX, zoomAt } from '../draw/scale';
  import { drawSeries, reach, shade, type Ctx, type Palette } from '../draw/tracks';
  import { fmtDuration } from '../lib/format';
  import Canvas from './Canvas.svelte';
  import { app, type Open } from './state.svelte';

  let { open }: { open: Open } = $props();
  const H = 64;
  let width = $state(0);
  let grab: number | null = null;
  const left = $derived(toX(app.win.from, open.all, 100));
  const size = $derived(toX(app.win.to, open.all, 100) - left);

  function draw(c: Ctx, w: number, h: number, p: Palette) {
    shade(c, app.labels.sections, open.all, w, h, p, () => 0.18);
    const max = reach(open.det.filtered, 60);
    drawSeries(c, open.log.t, open.det.filtered, open.all, w, h, -max, max, p.mut, 1);
  }
  const at = (e: PointerEvent) => toT(e.clientX - (e.currentTarget as HTMLElement).getBoundingClientRect().left, open.all, width);
  function down(e: PointerEvent) {
    const t = at(e);
    if (t < app.win.from || t > app.win.to) app.win = pan(app.win, t - (app.win.from + app.win.to) / 2, open.all);
    grab = t - app.win.from;
    (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
  }
  function move(e: PointerEvent) {
    if (grab !== null) app.win = pan(app.win, at(e) - grab - app.win.from, open.all);
  }
  function key(e: KeyboardEvent) {
    const step = (app.win.to - app.win.from) / 10;
    const mid = (app.win.from + app.win.to) / 2;
    if (e.key === 'ArrowLeft') app.win = pan(app.win, -step, open.all);
    else if (e.key === 'ArrowRight') app.win = pan(app.win, step, open.all);
    else if (e.key === '+') app.win = zoomAt(app.win, mid, 0.7, open.all);
    else if (e.key === '-') app.win = zoomAt(app.win, mid, 1.4, open.all);
    else return;
    e.preventDefault();
  }
</script>

<div class="card">
  <div class="row spread"><h3>Ganze Aufnahme</h3><span class="mut">Fenster ziehen, um den Ausschnitt zu wählen</span></div>
  <div class="strip" bind:clientWidth={width} role="slider" tabindex="0" aria-label="Sichtbarer Ausschnitt"
    aria-valuemin={open.all.from} aria-valuemax={open.all.to} aria-valuenow={app.win.from}
    aria-valuetext="{fmtDuration(app.win.from)} bis {fmtDuration(app.win.to)}"
    onpointerdown={down} onpointermove={move} onpointerup={() => (grab = null)} onpointercancel={() => (grab = null)} onkeydown={key}>
    <Canvas height={H} {draw} label="Kopfrollen über die ganze Aufnahme" />
    <div class="window" style:left="{left}%" style:width="{size}%"></div>
  </div>
</div>

<style>
  .strip { position: relative; margin-top: 10px; cursor: grab; touch-action: none; border-radius: 6px; }
  .strip:active { cursor: grabbing; }
  .window { position: absolute; inset: 0 auto; border: 2.5px solid var(--acc); border-radius: 7px; pointer-events: none; min-width: 8px; }
</style>
