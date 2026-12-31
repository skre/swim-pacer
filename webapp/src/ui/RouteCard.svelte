<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  /** The way of an open-water swim. It is fetched only on request, one swim at a time. */
  import { CLIENT_ID, connect, GoogleError, loadRoute } from '../adapters/google';
  import { drawRoute } from '../draw/route';
  import { fmtNumber } from '../lib/format';
  import { GOOGLE_ERROR } from '../lib/texts';
  import { track, type Workout } from '../lib/watch';
  import Canvas from './Canvas.svelte';
  import { app } from './state.svelte';

  let { workout: w, part }: { workout: Workout; part?: [number, number] } = $props();
  let busy = $state(false);
  let error = $state('');
  const way = $derived(track(w));

  async function load() {
    busy = true;
    error = '';
    try {
      await connect(true);
      await app.changeWorkout(w, { route: await loadRoute(w) });
    } catch (e) {
      error = e instanceof GoogleError ? `${GOOGLE_ERROR[e.code]} ${e.detail}` : 'Die Route konnte nicht gespeichert werden. Ist der Speicher voll?';
    }
    busy = false;
  }
  async function remove() {
    if (await app.ask('Route löschen?', 'Der Ort wird aus dieser App gelöscht. In deinem Google-Konto bleibt er.', 'Route löschen')) await app.changeWorkout(w, { route: undefined });
  }
</script>

<div class="card" data-testid="route">
  <div class="row spread wrap">
    <div><h3>Route</h3><span class="mut">{way ? `Etwa ${fmtNumber(way.length)} m laut GPS${part ? '. Kräftig: der Teil mit dem Stick' : ''}` : 'Wo bist du geschwommen? Nur mit GPS, zum Beispiel von der Uhr.'}</span></div>
    {#if way}<button class="small danger" onclick={remove}>Route löschen</button>
    {:else if CLIENT_ID}<button class="small" disabled={busy} onclick={load}>{busy ? 'Hole Route …' : 'Route von Google holen'}</button>{/if}
  </div>
  {#if error}<p class="bad" role="alert">{error}</p>{/if}
  {#if way}
    <Canvas height={300} label="Route, etwa {fmtNumber(way.length)} Meter" draw={(c, width, h, p) => drawRoute(c, way, width, h, p, part)} />
    <p class="mut">Unter Wasser hat die Uhr keinen Empfang, die Strecke ist deshalb nur ungefähr. Die App zeigt keine Landkarte, weil sie dafür deinen Ort an einen Kartendienst senden müsste.</p>
  {/if}
</div>

<style>
  .mut { display: block; }
  .bad { color: var(--bad); margin-top: 10px; }
</style>
