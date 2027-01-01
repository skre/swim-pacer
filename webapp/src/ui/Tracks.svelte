<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import { pan, toT, toX, zoomAt } from '../draw/scale';
  import { drawAxis, drawBand, drawPulse, drawRuns, drawSeries, drawStrokes, reach, shade, type Ctx, type Palette } from '../draw/tracks';
  import { goalsOf } from '../draw/report';
  import { fmtNumber, KIND_NAME } from '../lib/format';
  import { strokeRate } from '../lib/metrics';
  import { moveEdge, strokesOf, toggleStroke, type Labels } from '../lib/sections';
  import { kindOf } from '../lib/watch';
  import { TRACKS, trackList } from './trackList';
  import Canvas from './Canvas.svelte';
  import CompareLengths from './CompareLengths.svelte';
  import { app, type Open } from './state.svelte';

  let { open }: { open: Open } = $props();
  let compare = $state(false);
  let choosing = $state(false);
  let correcting = $state(false);
  let area = $state<HTMLElement>();
  let width = $state(0);
  let dragBase: Labels | null = null;

  const { log, det, all } = $derived(open);
  const max = $derived(reach(det.filtered, 60));
  /** The phases swum with the pacer, otherwise the target of the app. */
  const goals = $derived(log.phases.length ? goalsOf(log) : app.settings.target ? [app.settings.target] : []);
  const runs = $derived(strokeRate(app.strokes, app.labels.sections));
  const chosen = $derived(app.labels.sections.find((s) => s.id === app.selected));
  const tracks = $derived(trackList(app.settings.tracks));
  const visible = $derived(tracks.filter((t) => t.visible && (!TRACKS[t.id].watch || open.rec.watch)).map((t) => TRACKS[t.id]));
  const pos = (t: number) => toX(t, app.win, 100);
  const inView = (t: number) => t >= app.win.from && t <= app.win.to;
  /** Every stroke that can be removed or restored. */
  const marks = $derived(correcting ? [
    ...strokesOf(app.labels, det).map((t) => ({ t, gone: false })), ...app.labels.removedStrokes.map((t) => ({ t, gone: true })),
  ].filter((m) => inView(m.t)) : []);

  function drawTrack(id: string) {
    return (c: Ctx, w: number, h: number, p: Palette) => {
      if (chosen) shade(c, [chosen], app.win, w, h, p, () => 0.12);
      if (id === 'spm') return drawRuns(c, runs, app.win, w, h, p, goals, log.cues);
      const { watch } = open.rec;
      if (id === 'pulse') return drawPulse(c, watch!.workout.pulse, watch!.offset, app.win, w, h, p);
      if (id === 'watch') {
        return drawBand(c, watch!.workout.lengths.map((l, i) => ({ id: `s${i}`, start: l.start - watch!.offset, end: l.end - watch!.offset, kind: kindOf(watch!.workout, l), lengths: 1, note: '', source: 'watch' })), app.win, w, h - 4, p);
      }
      const track = TRACKS[id];
      const y = id === 'roll' ? det.filtered : track.values!(log);
      const top = track.symmetric ? reach(y, 60) : Math.max(...range(y));
      const low = track.symmetric ? -top : Math.min(...range(y));
      drawSeries(c, log.t, y, app.win, w, h, low, top === low ? low + 1 : top, p.ink);
      if (id === 'roll' && !correcting) drawStrokes(c, app.strokes, log.t, det.filtered, app.win, w, h, max, p.acc);
    };
  }
  function range(y: Float64Array): number[] {
    const known = y.filter((v) => !Number.isNaN(v));
    return known.length ? known.reduce(([a, b], v) => [Math.min(a, v), Math.max(b, v)], [Infinity, -Infinity]) : [0, 1];
  }

  const timeAt = (e: MouseEvent) => toT(e.clientX - area!.getBoundingClientRect().left, app.win, width);
  /** Dragging a track of the watch shifts it against the recording. */
  let grab: { x: number; offset: number } | null = null;
  let dragged = false;
  function watchDown(e: PointerEvent) {
    grab = { x: e.clientX, offset: open.rec.watch!.offset };
    dragged = false;
    (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
  }
  function watchMove(e: PointerEvent) {
    if (!grab || (!dragged && Math.abs(e.clientX - grab.x) < 4)) return;
    dragged = true;
    app.moveWatch(grab.offset - ((e.clientX - grab.x) / width) * (app.win.to - app.win.from), false);
  }
  function watchUp() {
    if (grab && dragged) app.moveWatch(open.rec.watch!.offset);
    grab = null;
  }

  function click(e: MouseEvent) {
    if (dragged) { dragged = false; return; }
    const t = timeAt(e);
    if (correcting) return app.edit(toggleStroke(app.labels, det, Math.round(t * 1000) / 1000));
    app.cursor = t;
    app.selected = app.labels.sections.find((s) => t >= s.start && t <= s.end)?.id ?? null;
  }
  function wheel(node: HTMLElement) {
    const on = (e: WheelEvent) => {
      if (e.ctrlKey || e.metaKey) app.win = zoomAt(app.win, timeAt(e), Math.exp(e.deltaY / 200), all);
      else if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) app.win = pan(app.win, (e.deltaX / width) * (app.win.to - app.win.from), all);
      else return;
      e.preventDefault();
    };
    node.addEventListener('wheel', on, { passive: false });
    return () => node.removeEventListener('wheel', on);
  }
  const zoom = (factor: number) => (app.win = zoomAt(app.win, app.cursor !== null && inView(app.cursor) ? app.cursor : (app.win.from + app.win.to) / 2, factor, all));

  function edgeKey(e: KeyboardEvent, edge: 'start' | 'end') {
    const step = { ArrowLeft: -0.1, ArrowRight: 0.1 }[e.key];
    if (!step || !chosen) return;
    e.preventDefault();
    app.edit(moveEdge(app.labels, chosen.id, edge, chosen[edge] + step, all.from, all.to));
  }
  function edgeDown(e: PointerEvent) {
    dragBase = app.labels;
    (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
  }
  function edgeMove(e: PointerEvent, edge: 'start' | 'end') {
    if (dragBase && chosen) app.preview(moveEdge(dragBase, chosen.id, edge, timeAt(e), all.from, all.to));
  }
  function edgeUp() {
    if (dragBase && app.labels !== dragBase) app.edit(app.labels);
    dragBase = null;
  }
  function edgeCancel() {
    if (dragBase) app.preview(dragBase);
    dragBase = null;
  }

  const store = (list: typeof tracks) => app.saveSettings({ tracks: list });
  const toggle = (id: string) => store(tracks.map((t) => (t.id === id ? { ...t, visible: !t.visible } : t)));
  function shift(i: number, by: number) {
    const list = [...tracks];
    [list[i], list[i + by]] = [list[i + by], list[i]];
    void store(list);
  }
</script>

<div class="card">
  <div class="row spread wrap bar">
    <div class="seg" role="group" aria-label="Ansicht">
      <button aria-pressed={!compare} onclick={() => (compare = false)}>Spuren</button>
      <button aria-pressed={compare} onclick={() => (compare = true)}>Bahnen vergleichen</button>
    </div>
    {#if !compare}
      <div class="row wrap">
        <button class="small" onclick={() => zoom(0.6)} aria-label="Vergrößern">+</button>
        <button class="small" onclick={() => zoom(1.7)} aria-label="Verkleinern">−</button>
        <button class={['small', { primary: correcting }]} aria-pressed={correcting} onclick={() => (correcting = !correcting)}>Züge korrigieren</button>
        <button class="small" aria-expanded={choosing} onclick={() => (choosing = !choosing)}>Spuren wählen</button>
      </div>
    {/if}
  </div>
  {#if compare}
    <CompareLengths {open} />
  {:else}
    {#if choosing}
      <div class="choose">
        {#each tracks as t, i (t.id)}
          <div class="row">
            <label class="row"><input type="checkbox" checked={t.visible} onchange={() => toggle(t.id)} />{TRACKS[t.id].name}{TRACKS[t.id].watch && !open.rec.watch ? ' (nur mit Uhr)' : ''}</label>
            <button class="small" disabled={!i} aria-label="{TRACKS[t.id].name} nach oben" onclick={() => shift(i, -1)}>↑</button>
            <button class="small" disabled={i === tracks.length - 1} aria-label="{TRACKS[t.id].name} nach unten" onclick={() => shift(i, 1)}>↓</button>
          </div>
        {/each}
      </div>
    {/if}
    {#if correcting}<p class="mut hint">Klicke auf einen Punkt, um einen falschen Zug zu entfernen, oder auf eine freie Stelle, um einen fehlenden zu ergänzen.</p>{/if}
    <div class="tracks" data-testid="tracks">
      <div class="names">
        <div style:height="26px"><b>Abschnitte</b></div>
        {#each visible as t (t.id)}<div style:height="{t.height}px"><b>{t.name}</b><span class="mut">{t.unit}</span></div>{/each}
      </div>
      <div class="area" bind:this={area} bind:clientWidth={width} {@attach wheel}>
        <div class="band">
          {#each app.labels.sections as s (s.id)}
            {#if s.end > app.win.from && s.start < app.win.to}
              {const a = $derived(Math.max(0, pos(s.start)))}
              <button class={['block', { on: s.id === app.selected }]} style:left="{a}%" style:width="calc({Math.min(100, pos(s.end)) - a}% - 2px)" style:background="var(--k-{s.kind})"
                title={KIND_NAME[s.kind]} aria-label="{KIND_NAME[s.kind]} auswählen" tabindex="-1" onclick={() => (app.selected = s.id)}>{KIND_NAME[s.kind]}</button>
            {/if}
          {/each}
        </div>
        <!-- Everything here also works from the section list and the edge sliders. -->
        <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
        <div class={['plots', { correcting }]} onclick={click}>
          {#each visible as t (t.id)}
            <!-- The slider under the tracks does the same by keyboard. -->
            <!-- svelte-ignore a11y_no_static_element_interactions -->
            <div class={['plot', { movable: t.watch }]} style:height="{t.height}px" data-track={t.id}
              onpointerdown={t.watch ? watchDown : null} onpointermove={t.watch ? watchMove : null} onpointerup={t.watch ? watchUp : null} onpointercancel={t.watch ? watchUp : null}>
              <Canvas height={t.height} draw={drawTrack(t.id)} label={t.id === 'roll' ? `Kopfrollen, ${app.strokes.length} Züge` : t.name} />
              {#if t.id === 'roll'}
                {#each marks as m (m.t)}
                  <button class={['mark', { gone: m.gone }]} style:left="{pos(m.t)}%" aria-label="Zug bei {fmtNumber(m.t, 1)} Sekunden {m.gone ? 'wiederherstellen' : 'entfernen'}"
                    onclick={(e) => { e.stopPropagation(); app.edit(toggleStroke(app.labels, det, m.t)); }}></button>
                {/each}
              {/if}
            </div>
          {/each}
        </div>
        {#if app.cursor !== null && inView(app.cursor)}<div class="cursor" style:left="{pos(app.cursor)}%"><span>{fmtNumber(app.cursor, 1)} s</span></div>{/if}
        {#if chosen}
          {#each ['start', 'end'] as const as edge (edge)}
            {#if inView(chosen[edge])}
              <div class="edge" style:left="{pos(chosen[edge])}%" style:--c="var(--k-{chosen.kind})" role="slider" tabindex="0"
                aria-label="{edge === 'start' ? 'Beginn' : 'Ende'} des Abschnitts" aria-valuemin={all.from} aria-valuemax={all.to} aria-valuenow={Number(chosen[edge].toFixed(1))} aria-valuetext="{fmtNumber(chosen[edge], 1)} Sekunden"
                onpointerdown={edgeDown} onpointermove={(e) => edgeMove(e, edge)} onpointerup={edgeUp} onpointercancel={edgeCancel} onkeydown={(e) => edgeKey(e, edge)}></div>
            {/if}
          {/each}
        {/if}
        <Canvas height={20} label="Zeitachse" draw={(c, w, _h, p) => drawAxis(c, app.win, w, 15, p)} />
      </div>
    </div>
  {/if}
</div>

<style>
  .bar { margin-bottom: 14px; }
  .choose { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 8px 24px; background: var(--bg); border-radius: 12px; padding: 14px; margin-bottom: 14px; }
  .choose label { flex: 1; }
  .hint { margin-bottom: 10px; }
  .tracks { display: grid; grid-template-columns: 112px minmax(0, 1fr); }
  .names > div { display: flex; flex-direction: column; justify-content: center; margin-bottom: 9px; border-bottom: 1px solid transparent; }
  .names b { font-weight: 600; font-size: 14px; }
  .names span { font-size: 12px; }
  .area { position: relative; }
  .band { position: relative; height: 26px; margin-bottom: 10px; }
  .block { position: absolute; top: 0; height: 26px; padding: 0 0 0 8px; border-radius: 6px; font-size: 12px; font-weight: 600; color: var(--card); text-align: left; overflow: hidden; text-overflow: ellipsis; box-shadow: none; }
  .block.on { box-shadow: inset 0 0 0 2px var(--ink); }
  .plot { position: relative; margin-bottom: 9px; box-sizing: content-box; border-bottom: 1px solid var(--line); }
  .plots { cursor: pointer; }
  .movable { cursor: ew-resize; touch-action: none; }
  .plots.correcting { cursor: crosshair; }
  .mark { position: absolute; top: 50%; translate: -50% -50%; width: 18px; height: 34px; padding: 0; border-radius: 9px; background: var(--acc); opacity: 0.85; box-shadow: 0 0 0 2px var(--card); }
  .mark.gone { background: var(--card); box-shadow: inset 0 0 0 2px var(--field); }
  .cursor { position: absolute; top: 30px; bottom: 20px; width: 1px; background: var(--ink); pointer-events: none; }
  .cursor span { position: absolute; bottom: 0; left: 5px; font-size: 11px; background: var(--card); padding: 0 4px; border-radius: 4px; white-space: nowrap; }
  .edge { position: absolute; top: 0; bottom: 20px; width: 15px; translate: -50% 0; cursor: ew-resize; touch-action: none; border-radius: 6px; }
  .edge::after { content: ''; position: absolute; inset: 0 5.5px; border-radius: 3px; background: var(--c); }
</style>
