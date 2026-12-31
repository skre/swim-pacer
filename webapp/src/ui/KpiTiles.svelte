<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import { kpis } from '../lib/metrics';
  import { tilesOf } from '../lib/texts';
  import Modal from './Modal.svelte';
  import { app } from './state.svelte';

  const tiles = $derived(tilesOf(kpis(app.labels.sections, app.strokes, app.labels.poolLength, app.settings.target, app.metres), app.settings.target, app.pulse));
  let explained = $state<string | null>(null);
  let editing = $state(false);
  let spm = $state<number | null>(null);
  let tolerance = $state<number | null>(null);
  const valid = $derived(!!spm && spm >= 10 && spm <= 120 && tolerance !== null && tolerance >= 0 && tolerance <= 20);

  function edit() {
    spm = app.settings.target?.spm ?? 40;
    tolerance = app.settings.target?.tolerance ?? 2;
    editing = true;
  }
  async function store(target: boolean) {
    editing = false;
    await app.setTarget(target ? { spm: spm!, tolerance: tolerance! } : null);
  }
</script>

<div class="card">
  <div class="tiles">
    {#each tiles as t (t.key)}
      <button class="plain tile" aria-expanded={explained === t.key} title="Was heißt das?" onclick={() => (explained = explained === t.key ? null : t.key)}>
        <span class="mut">{t.label}</span><strong>{t.value} <small>{t.unit}</small></strong>
      </button>
    {/each}
  </div>
  <div class="row spread wrap foot">
    <p class="mut" aria-live="polite">{tiles.find((t) => t.key === explained)?.help ?? 'Klicke auf eine Kennzahl, um zu lesen, was sie bedeutet.'}</p>
    <button class="small" onclick={edit}>{app.settings.target ? 'Ziel ändern' : 'Ziel festlegen'}</button>
  </div>
</div>
{#if editing}
  <Modal title="Dein Ziel" onclose={() => (editing = false)}>
    <p>Das Ziel gilt für alle Aufnahmen.</p>
    <form onsubmit={(e) => { e.preventDefault(); if (valid) void store(true); }}>
      <label>Zugfrequenz <input type="number" min="10" max="120" bind:value={spm} /> <span class="mut">pro Minute</span></label>
      <label>Toleranz <input type="number" min="0" max="20" bind:value={tolerance} /> <span class="mut">Züge darüber sind noch in Ordnung</span></label>
      <div class="actions">
        {#if app.settings.target}<button type="button" class="danger" onclick={() => store(false)}>Kein Ziel</button>{/if}
        <button type="button" onclick={() => (editing = false)}>Abbrechen</button>
        <button class="primary" disabled={!valid}>Speichern</button>
      </div>
    </form>
  </Modal>
{/if}

<style>
  .tiles { grid-template-columns: repeat(5, minmax(0, 1fr)); }
  .tile:hover .mut { color: var(--acc); }
  .tile:nth-child(5n + 1) { border: 0; padding-left: 0; }
  .foot { border-top: 1px solid var(--line); margin-top: 18px; padding-top: 14px; }
  .foot p { flex: 1; min-width: 240px; }
  label { display: grid; grid-template-columns: 110px 80px 1fr; gap: 10px; align-items: center; margin-top: 14px; }
</style>
