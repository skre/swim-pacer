<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  /** Attaches a swim of the watch to the recording and sets where the two overlap. */
  import { fmtDate, fmtDuration } from '../lib/format';
  import { workoutEntry } from '../lib/library';
  import Modal from './Modal.svelte';
  import { app, type Open } from './state.svelte';

  let { open }: { open: Open } = $props();
  let choosing = $state(false);
  const watch = $derived(open.rec.watch);
  const far = (start: string) => Math.abs(Date.parse(start) - Date.parse(open.rec.date));
  const nearest = $derived(app.workouts.toSorted((a, b) => far(a.start) - far(b.start)));
</script>

<div class="card">
  {#if watch}
    {const w = $derived(watch.workout)}
    <div class="row spread wrap">
      <div><h3>{w.pulse.t.length ? 'Puls' : 'Training'} von {w.device}</h3><span class="mut">{fmtDate(new Date(w.start), app.now)}, {workoutEntry(w, false).title}</span></div>
      <div class="row">
        <button class="small" onclick={() => app.alignWatch()}>Automatisch anpassen</button>
        <button class="small danger" onclick={() => app.detach()}>Entfernen</button>
      </div>
    </div>
    <label>
      <span>Die Aufnahme beginnt {watch.offset < 0 ? `${fmtDuration(-watch.offset)} vor dem Training` : `bei ${fmtDuration(watch.offset)} des Trainings`}</span>
      <input type="range" min={-Math.ceil(open.all.to)} max={Math.ceil(w.duration)} step="1" value={watch.offset} aria-label="Beginn der Aufnahme im Training"
        aria-valuetext="{Math.round(watch.offset)} Sekunden" oninput={(e) => app.moveWatch(Number(e.currentTarget.value), false)} onchange={(e) => app.moveWatch(Number(e.currentTarget.value))} />
    </label>
    <p class="mut">Der Stick kennt keine Uhrzeit. Schiebe, bis die Bahnen der Uhr zu den Abschnitten passen und der Puls in den Pausen fällt. Du kannst auch die Spur „Puls“ seitlich ziehen.</p>
  {:else}
    <div class="row spread wrap">
      <div><h3>Puls und Route</h3><span class="mut">Hattest du beim Schwimmen eine Uhr, ein Band oder ein Handy dabei?</span></div>
      <button class="small" onclick={() => (choosing = true)}>Uhr oder Route hinzufügen</button>
    </div>
  {/if}
</div>
{#if choosing}
  <Modal title="Welches Training war das?" onclose={() => (choosing = false)}>
    {#if nearest.length}
      <p class="mut">Die Aufnahme bekommt Datum und Uhrzeit von diesem Training.</p>
      <div class="list">
        {#each nearest as w (w.id)}
          <button class="plain" onclick={() => { choosing = false; void app.attach(w); }}>
            <b>{fmtDate(new Date(w.start), app.now)}</b><span class="mut">{workoutEntry(w, false).title}, {fmtDuration(w.duration)}, {w.pulse.t.length ? w.device : 'ohne Puls'}</span>
          </button>
        {/each}
      </div>
    {:else}<p>Hole zuerst deine Schwimmtrainings von Google, oder öffne die GPX-Datei vom Handy. Danach wählst du hier das passende aus.</p>{/if}
    <div class="actions"><button onclick={() => (choosing = false)}>Abbrechen</button><button class={{ primary: !nearest.length }} onclick={() => (app.googleOpen = true)}>Von Google holen</button></div>
  </Modal>
{/if}

<style>
  .mut { display: block; }
  label { display: grid; gap: 6px; margin: 14px 0 6px; }
  input { width: 100%; padding: 0; border: 0; accent-color: var(--pulse); }
  .list { max-height: 44vh; overflow-y: auto; margin: 12px -10px 0; }
  .list button { display: block; width: 100%; padding: 9px 10px; border-radius: 9px; }
  .list button:hover { background: var(--soft); }
  b { display: block; font-weight: 600; }
</style>
