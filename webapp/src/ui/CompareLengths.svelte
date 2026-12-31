<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import { drawAxis, drawSeries, drawStrokes, reach, type Ctx, type Palette } from '../draw/tracks';
  import { fmtNumber, KIND_NAME } from '../lib/format';
  import { isSwim, type Section } from '../lib/sections';
  import { pulseOf } from '../lib/watch';
  import Canvas from './Canvas.svelte';
  import { app, type Open } from './state.svelte';

  let { open }: { open: Open } = $props();
  const swims = $derived(app.labels.sections.map((s, i) => ({ s, nr: i + 1 })).filter(({ s }) => isSwim(s.kind)));
  const longest = $derived(Math.max(...swims.map(({ s }) => s.end - s.start)));
  const count = (s: Section) => app.strokes.filter((t) => t >= s.start && t < s.end).length;

  const pulse = (s: Section) => pulseOf(open.rec.watch, [s]);

  function drawOne(s: Section) {
    return (c: Ctx, w: number, h: number, p: Palette) => {
      const win = { from: s.start, to: s.start + longest };
      const max = reach(open.det.filtered, 60);
      c.beginPath();
      c.rect(0, 0, ((s.end - s.start) / longest) * w, h);
      c.clip();
      drawSeries(c, open.log.t, open.det.filtered, win, w, h, -max, max, p.ink);
      drawStrokes(c, app.strokes.filter((t) => t >= s.start && t < s.end), open.log.t, open.det.filtered, win, w, h, max, p.kind(s.kind));
    };
  }
</script>

<div data-testid="compare">
  {#each swims as { s, nr } (s.id)}
    <div class="one">
      <div><b>Abschnitt {nr}</b><span class="mut">{KIND_NAME[s.kind]}{s.lengths ? '' : ', Teilstück'}</span><span class="mut">{fmtNumber(s.end - s.start, 1)} s, {count(s)} Züge</span>{#if pulse(s)}<span class="mut">Puls {fmtNumber(pulse(s)!.mean)}</span>{/if}</div>
      <Canvas height={96} draw={drawOne(s)} label="Kopfrollen in Abschnitt {nr}, {count(s)} Züge" />
    </div>
  {:else}
    <p class="mut">In dieser Aufnahme gibt es keinen Schwimmabschnitt.</p>
  {/each}
  {#if swims.length}<div class="one axis"><div></div><Canvas height={20} label="Zeitachse" draw={(c, w, _h, p) => drawAxis(c, { from: 0, to: longest }, w, 15, p)} /></div>{/if}
</div>

<style>
  .one { display: grid; grid-template-columns: 140px minmax(0, 1fr); align-items: center; border-top: 1px solid var(--line); padding: 6px 0; }
  .one:first-child, .axis { border: 0; }
  b { font-weight: 600; font-size: 14px; }
  .mut { display: block; font-size: 12px; }
</style>
