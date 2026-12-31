<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import { fmtDuration, fmtNumber, KIND_NAME } from '../lib/format';
  import { pan } from '../draw/scale';
  import { add, isSwim, type Section } from '../lib/sections';
  import { pulseOf } from '../lib/watch';
  import { app, type Open } from './state.svelte';

  let { open }: { open: Open } = $props();
  const count = (s: Section) => app.strokes.filter((t) => t >= s.start && t < s.end).length;

  function pulse(s: Section) {
    const p = pulseOf(open.rec.watch, [s]);
    return p ? `, Puls ${fmtNumber(p.mean)}` : '';
  }

  function choose(s: Section) {
    app.selected = s.id;
    app.cursor = null;
    if (s.start < app.win.from || s.end > app.win.to) app.win = pan(app.win, s.start - (app.win.to - app.win.from) * 0.05 - app.win.from, open.all);
  }
  /** In the middle of the visible part; the user then moves the edges. */
  function create() {
    const third = (app.win.to - app.win.from) / 3;
    const before = new Set(app.labels.sections.map((s) => s.id));
    app.edit(add(app.labels, app.win.from + third, app.win.to - third, 'schwimmen'));
    app.selected = app.labels.sections.find((s) => !before.has(s.id) && s.start === app.win.from + third)?.id ?? null;
  }
</script>

<div class="card">
  <div class="row spread">
    <h3>Abschnitte</h3>
    <div class="row">
      <button class="small" disabled={!app.canUndo} onclick={() => app.undo()} aria-label="Rückgängig" title="Rückgängig">↺</button>
      <button class="small" disabled={!app.canRedo} onclick={() => app.redo()} aria-label="Wiederholen" title="Wiederholen">↻</button>
    </div>
  </div>
  <ul aria-label="Abschnitte">
    {#each app.labels.sections as s, i (s.id)}
      <li>
        <button class={['plain', { on: s.id === app.selected }]} aria-pressed={s.id === app.selected} onclick={() => choose(s)}>
          <i style:background="var(--k-{s.kind})"></i>
          <span><b>{i + 1}. {KIND_NAME[s.kind]}</b><span class="mut">{fmtDuration(s.start)}{open.rec.watch ? '–' : ' bis '}{fmtDuration(s.end)}{pulse(s)}</span></span>
          <span class="right"><b>{fmtNumber(s.end - s.start, 1)} s</b><span class="mut">{#if isSwim(s.kind)}{count(s)} Züge{#if app.labels.poolLength}, {s.lengths === 0 ? 'Teilstück' : s.lengths === 1 ? '1 Bahn' : `${s.lengths} Bahnen`}{/if}{/if}</span></span>
        </button>
      </li>
    {:else}<li class="mut">Noch keine Abschnitte.</li>{/each}
  </ul>
  <div class="row wrap">
    <button class="small" onclick={create}>Neuer Abschnitt</button>
    <button class="small" onclick={() => app.reset()}>Zurück zum Vorschlag</button>
  </div>
</div>

<style>
  ul { list-style: none; padding: 0; margin: 8px -10px 12px; max-height: 46vh; overflow-y: auto; }
  li button { display: grid; grid-template-columns: 4px 1fr auto; gap: 12px; width: 100%; padding: 9px 10px; border-radius: 10px; }
  li button:hover { background: var(--bg); }
  li button.on { background: var(--soft); }
  li.mut { padding: 9px 10px; }
  i { border-radius: 4px; }
  b { display: block; font-weight: 600; }
  .mut { display: block; }
  .right { text-align: right; font-variant-numeric: tabular-nums; }
</style>
