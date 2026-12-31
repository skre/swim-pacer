<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import { untrack } from 'svelte';
  import Modal from './Modal.svelte';
  import { app, type Open } from './state.svelte';

  let { open, onclose }: { open: Open; onclose: () => void } = $props();
  const { rec } = untrack(() => open); // the dialog is opened anew for every recording
  const old = new Date(rec.date);
  const together = app.entries.filter((e) => e.transferId && e.transferId === rec.transferId);
  let date = $state(old.toLocaleDateString('sv')); // yyyy-mm-dd in local time
  let everyone = $state(together.length > 1 && together.every((e) => e.dateEstimated));

  function submit(e: SubmitEvent) {
    e.preventDefault();
    const [y, m, d] = date.split('-').map(Number);
    if (!d) return;
    const ids = everyone ? together.map((x) => x.id) : [rec.id];
    onclose();
    void app.setDate(ids, new Date(y, m - 1, d, old.getHours(), old.getMinutes()).toISOString());
  }
</script>

<Modal title="Wann war das?" {onclose}>
  <p>Der Stick speichert kein Datum. Die App nimmt den Tag, an dem du die Aufnahme geladen hast.</p>
  <form onsubmit={submit}>
    <label>Datum <input type="date" bind:value={date} required /></label>
    {#if together.length > 1}<label><input type="checkbox" bind:checked={everyone} /> Für alle {together.length} Aufnahmen, die zusammen geladen wurden</label>{/if}
    <div class="actions"><button type="button" onclick={onclose}>Abbrechen</button><button class="primary">Speichern</button></div>
  </form>
</Modal>

<style>label { display: flex; gap: 10px; align-items: center; margin-top: 14px; }</style>
