<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  /** A swim that only the watch recorded. */
  import { drawAxis, drawPulse, shade, type Ctx, type Palette } from '../draw/tracks';
  import { fmtDate, fmtDuration, fmtNumber, KIND_NAME } from '../lib/format';
  import { workoutEntry } from '../lib/library';
  import { STYLES, type Kind } from '../lib/sections';
  import { WHOLE } from '../lib/texts';
  import { coverageOf, kindOf, pulseIn, type Workout } from '../lib/watch';
  import Canvas from './Canvas.svelte';
  import RouteCard from './RouteCard.svelte';
  import { app } from './state.svelte';

  let { swim: w }: { swim: Workout } = $props();
  const entry = $derived(workoutEntry(w, false));
  const win = $derived({ from: 0, to: w.duration });
  const lengths = $derived(w.lengths.map((l, i) => ({ ...l, kind: kindOf(w, l), id: `s${i + 1}`, lengths: 1, note: '', source: 'watch' as const })));
  const share = $derived(entry.gps ? coverageOf(w) : 1);
  const tiles = $derived([
    { label: 'Dauer', value: fmtDuration(w.duration), unit: '' },
    ...(w.lengths.length ? [{ label: 'Schwimmzeit', value: fmtDuration(entry.kpis.swimTime), unit: '' }, { label: 'Bahnen laut Uhr', value: String(w.lengths.length), unit: '' }] : []),
    ...(entry.kpis.distance ? [{ label: w.distance ? 'Strecke laut Uhr' : 'Strecke laut GPS', value: fmtNumber(entry.kpis.distance), unit: share < WHOLE ? `m, ${fmtNumber(share * 100)} % der Zeit` : 'm' }] : []),
    ...(entry.kpis.pace100 ? [{ label: 'Tempo', value: fmtDuration(entry.kpis.pace100), unit: entry.gps ? 'pro 100 m (GPS)' : 'pro 100 m' }] : []),
    { label: 'Puls im Schnitt', value: fmtNumber(entry.pulse?.mean ?? null), unit: 'pro min' },
    { label: 'Höchster Puls', value: fmtNumber(entry.pulse?.max ?? null), unit: 'pro min' },
  ]);
  async function choose(e: Event & { currentTarget: HTMLSelectElement }) {
    const select = e.currentTarget;
    await app.setSwimKind(select.value as Kind);
    select.value = w.kind; // the old one if it could not be saved
  }
  function draw(c: Ctx, width: number, h: number, p: Palette) {
    shade(c, lengths, win, width, h, p, () => 0.14);
    drawPulse(c, w.pulse, 0, win, width, h, p);
  }
</script>

<main>
  <header class="row spread wrap">
    <div><h2>{entry.title}</h2><p class="mut">{fmtDate(entry.date, app.now)}, {w.device}</p>
      <select class="small" aria-label="Schwimmart" value={w.kind} onchange={choose}>{#each STYLES as k (k)}<option value={k}>{k === 'schwimmen' ? 'Schwimmart wählen' : KIND_NAME[k]}</option>{/each}</select></div>
    <button class="small danger" onclick={() => app.removeSwim()}>Aus der App löschen</button>
  </header>
  <div class="card tiles">{#each tiles as t (t.label)}<div class="tile"><span class="mut">{t.label}</span><strong>{t.value} <small>{t.unit}</small></strong></div>{/each}</div>
  <div class="card">
    <div class="row spread"><h3>Puls</h3>{#if w.lengths.length}<span class="mut">Farbig hinterlegt: Bahnen laut Uhr</span>{/if}</div>
    {#if w.pulse.t.length}
      <Canvas height={260} {draw} label="Pulskurve, im Schnitt {fmtNumber(entry.pulse?.mean ?? null)}, höchstens {fmtNumber(entry.pulse?.max ?? null)}" />
      <Canvas height={20} label="Zeitachse" draw={(c, width, _h, p) => drawAxis(c, win, width, 15, p)} />
    {:else}<p class="mut none">Für dieses Training gibt es keine Pulswerte.</p>{/if}
    <p class="mut">Zugfrequenz und Kopfrollen fehlen, weil der Stick nicht dabei war.</p>
  </div>
  {#if w.place !== 'pool'}<RouteCard workout={w} />{/if}
  {#if w.lengths.length}
    <div class="card">
      <h3>Bahnen laut Uhr</h3>
      <div class="scroll">
        <table>
          <thead><tr><th>Nr.</th><th>Beginn</th><th>Dauer</th><th>Art</th><th>Puls</th></tr></thead>
          <tbody>{#each w.lengths as l, i (i)}<tr><td>{i + 1}</td><td>{fmtDuration(l.start)}</td><td>{fmtNumber(l.end - l.start)} s</td><td>{KIND_NAME[kindOf(w, l)]}</td><td>{fmtNumber(pulseIn(w.pulse, [[l.start, l.end]])?.mean ?? null)}</td></tr>{/each}</tbody>
        </table>
      </div>
    </div>
  {/if}
</main>

<style>
  select { margin-top: 6px; }
  header { margin-bottom: 20px; }
  .tiles { grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); }
  .tile:first-child { border: 0; padding-left: 0; }
  .none { padding: 40px 0; text-align: center; }
  .scroll { max-height: 420px; overflow-y: auto; margin-top: 8px; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th { position: sticky; top: 0; background: var(--card); color: var(--mut); font-weight: 500; font-size: 13px; }
  th, td { text-align: left; padding: 7px 8px; border-bottom: 1px solid var(--line); }
</style>
