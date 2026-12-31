<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import { KIND_NAME } from '../lib/format';
  import { isSwim, KINDS, mergeNext, remove, split, update, type Section } from '../lib/sections';
  import { app } from './state.svelte';

  let { section: s, nr, last }: { section: Section; nr: number; last: boolean } = $props();
  const cut = $derived(app.cursor !== null && app.cursor > s.start && app.cursor < s.end ? app.cursor : (s.start + s.end) / 2);

  function erase() {
    app.edit(remove(app.labels, s.id));
    app.selected = null;
  }
</script>

<div class="card">
  <h3>Was war Abschnitt {nr}?</h3>
  <div class="chips" role="radiogroup" aria-label="Art">
    {#each KINDS as k (k)}
      <button class="small" role="radio" aria-checked={s.kind === k} style:--c="var(--k-{k})" onclick={() => app.edit(update(app.labels, s.id, { kind: k }))}>{KIND_NAME[k]}</button>
    {/each}
  </div>
  {#if isSwim(s.kind) && app.labels.poolLength}
    <div class="row spread line">
      <span>Ganze Bahnen</span>
      <span class="row">
        <button class="small" aria-label="Eine Bahn weniger" disabled={!s.lengths} onclick={() => app.edit(update(app.labels, s.id, { lengths: s.lengths - 1 }))}>−</button>
        <b>{s.lengths}</b>
        <button class="small" aria-label="Eine Bahn mehr" onclick={() => app.edit(update(app.labels, s.id, { lengths: s.lengths + 1 }))}>+</button>
      </span>
    </div>
  {/if}
  <label class="line">Notiz<input value={s.note} maxlength="300" oninput={(e) => app.edit(update(app.labels, s.id, { note: e.currentTarget.value }), `note ${s.id}`)} /></label>
  <div class="row wrap line">
    <button class="small" title="Trennt an der markierten Stelle, sonst in der Mitte" onclick={() => app.edit(split(app.labels, s.id, cut))}>Hier trennen</button>
    <button class="small" disabled={last} onclick={() => app.edit(mergeNext(app.labels, s.id))}>Mit nächstem verbinden</button>
    <button class="small danger" onclick={erase}>Löschen</button>
  </div>
  <p class="mut line">Ziehe die beiden Griffe im Bild, um Anfang und Ende zu ändern. Mit den Pfeiltasten geht es in Schritten von 0,1 s.</p>
</div>

<style>
  .chips { display: flex; flex-wrap: wrap; gap: 7px; margin-top: 10px; }
  .chips button { border-radius: 99px; }
  .chips button[aria-checked='true'] { background: var(--c); color: var(--card); box-shadow: none; }
  .line { margin-top: 14px; }
  label { display: grid; gap: 4px; }
  b { min-width: 18px; text-align: center; font-variant-numeric: tabular-nums; }
</style>
