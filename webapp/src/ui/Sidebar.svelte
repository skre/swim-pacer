<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import { save } from '../adapters/files';
  import { fmtDate, fmtDuration, fmtNumber, KIND_NAME } from '../lib/format';
  import { arrange } from '../lib/library';
  import OpenFile from './OpenFile.svelte';
  import { app } from './state.svelte';

  const groups = $derived(arrange(app.entries, app.sort, app.now));
  const pool = (tag: string | null) => (tag === 'ow' ? 'Freiwasser' : tag === '25m' ? '25 m' : tag === '50m' ? '50 m' : 'ohne Angabe');

  async function backup() {
    save(await app.backup(), `Swim Pacer Sicherung ${new Date().toLocaleDateString('sv')}.json`);
  }
</script>

<aside>
  <h1>Swim Pacer</h1>
  <button class="primary" onclick={() => (app.stickOpen = true)}>Vom Stick laden</button>
  <OpenFile main />
  <button class="google" onclick={() => (app.googleOpen = true)}>Von Google holen</button>
  <button class="google" onclick={() => (app.planOpen = true)}>Programm planen</button>
  <button class={['plain item', { on: !app.current }]} aria-current={app.current ? undefined : 'page'} onclick={() => app.go(null)}><b>Übersicht</b></button>
  <nav aria-label="Aufnahmen">
    {#if app.entries.length}
      <div class="row spread head">
        <span class="mut">Aufnahmen</span>
        <select class="small" bind:value={app.sort} aria-label="Sortieren nach">
          <option value="date">Datum</option><option value="duration">Dauer</option><option value="spm">Zugfrequenz</option>
        </select>
      </div>
    {/if}
    {#each groups as group (group.heading)}
      {#if group.heading}<div class="mut day">{group.heading}</div>{/if}
      {#each group.entries as e (e.id)}
        {const on = $derived(app.current === e.id)}
        <button class={['plain item', { on }]} aria-current={on ? 'page' : undefined} onclick={() => app.go(e.id)}>
          <b>{e.title}</b>
          <span class="mut">{e.watch ? KIND_NAME[e.style!] : pool(e.tag)}, {fmtDuration(e.duration)}{e.kpis.spm === null ? '' : `, ${fmtNumber(e.kpis.spm)}/min`}{e.pulse ? `, Puls ${fmtNumber(e.pulse.mean)}` : ''}</span>
          {#if e.dateEstimated}<span class="mut">Datum geschätzt</span>{/if}
          {#if !group.heading}<span class="mut">{fmtDate(e.date, app.now)}</span>{/if}
        </button>
      {/each}
    {/each}
  </nav>
  {#if app.entries.length}
    <div class="foot">
      <button class="small" onclick={backup}>Alles sichern</button>
      <p class="mut">Deine Aufnahmen liegen nur in diesem Browser. Sichere sie ab und zu als Datei. „Datei öffnen“ lädt die Sicherung zurück.</p>
    </div>
  {/if}
</aside>

<style>
  aside { padding: 22px 14px; border-right: 1px solid var(--line); display: flex; flex-direction: column; position: sticky; top: 0; height: 100vh; overflow-y: auto; }
  h1 { font-size: 17px; letter-spacing: -0.01em; margin: 0 10px 20px; }
  aside > .primary { margin-bottom: 8px; }
  .google { margin-top: 8px; }
  .item { display: block; width: 100%; padding: 10px 12px; margin-top: 4px; border-radius: 10px; }
  .item:hover { background: var(--line); }
  .item.on { background: var(--soft); }
  .item b { display: block; font-weight: 600; }
  .item span { display: block; }
  .item.plain { box-shadow: none; }
  aside > .item { margin-top: 18px; }
  .head { padding: 18px 10px 4px 12px; }
  .day { padding: 8px 12px 2px; }
  .foot { margin-top: auto; padding: 24px 10px 0; }
  .foot p { margin-top: 8px; }
</style>
