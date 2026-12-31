<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import { onDestroy } from 'svelte';
  import { CLIENT_ID, connect, connected, findSwims, GoogleError, loadRoute, loadSwim, type Found } from '../adapters/google';
  import { fmtDate, fmtDuration, fmtNumber, KIND_NAME } from '../lib/format';
  import { workoutEntry } from '../lib/library';
  import { ALL, pick, rangeOf, refetched, requested, type Filter, type Preset } from '../lib/pick';
  import { STYLES, type Kind } from '../lib/sections';
  import { GOOGLE_ERROR } from '../lib/texts';
  import Modal from './Modal.svelte';
  import { app } from './state.svelte';

  const PLACES = { all: 'Alle', pool: 'Becken', open: 'Freiwasser', unknown: 'Ohne Angabe' };

  let phase = $state<'start' | 'busy' | 'choose'>('start');
  let progress = $state('');
  let error = $state('');
  let preset = $state<Preset | 'own'>('all');
  let own = $state({ from: rangeOf('year', app.now).from, to: rangeOf('year', app.now).to! });
  let found = $state.raw<Found[]>([]);
  let filter = $state<Filter>({ ...ALL });
  let chosen = $state.raw(new Set<string>());
  let parts = $state({ pulse: true, lengths: true });
  let withRoute = $state(false);
  let kind = $state<Kind>('schwimmen');
  let closed = false;

  const badRange = $derived(preset === 'own' && !(own.from && own.to && own.from <= own.to));
  const known = $derived(new Set(app.workouts.map((w) => w.id)));
  const devices = $derived([...new Set(found.map((f) => f.outline.device))]);
  const shown = $derived(pick(found, filter, known));
  const marked = $derived(shown.filter((f) => chosen.has(f.outline.id)));
  const withGps = $derived(marked.filter((f) => f.outline.gps).length);
  const there = $derived(found.filter((f) => known.has(f.outline.id)).length);

  onDestroy(() => { closed = true; }); // also when another tab takes over
  function close() {
    closed = true;
    app.googleOpen = false;
  }
  async function attempt(work: () => Promise<void>, back: typeof phase) {
    phase = 'busy';
    error = '';
    try {
      await work();
    } catch (e) {
      const code = e instanceof GoogleError ? e.code : null;
      error = code || back === 'start' ? GOOGLE_ERROR[code ?? 'api'] : 'Das Training konnte nicht gespeichert werden. Ist der Speicher voll?';
      phase = code === 'expired' ? 'start' : back;
    }
  }
  const search = () => attempt(async () => {
    progress = 'Warte auf die Anmeldung im Fenster von Google …';
    await connect();
    progress = 'Suche deine Schwimmtrainings …';
    found = await findSwims(preset === 'own' ? own : rangeOf(preset, app.now), (n) => { progress = `Suche deine Schwimmtrainings … ${n} Trainings geprüft`; });
    filter = { ...ALL };
    chosen = new Set(found.map((f) => f.outline.id).filter((id) => !known.has(id)));
    phase = 'choose';
  }, 'start');
  const fetchAll = () => attempt(async () => {
    const list = marked;
    let [n, noRoute] = [0, 0];
    if (withRoute && withGps) {
      progress = 'Warte auf die Anmeldung im Fenster von Google …';
      await connect(true);
    }
    for (const f of list) {
      if (closed) return;
      progress = `Hole Training ${++n} von ${list.length} …`;
      const old = app.workouts.find((w) => w.id === f.outline.id);
      const swim = refetched(old, { ...(await loadSwim(f, parts)), kind }, parts);
      if (withRoute && swim.gps) {
        try {
          swim.route = await loadRoute(swim);
        } catch (e) {
          if (!(e instanceof GoogleError && (e.code === 'route' || e.code === 'refused'))) throw e;
          noRoute++;
        }
      }
      if (closed) return;
      await (old ? app.changeWorkout(old, requested(swim, parts)) : app.addWorkout(swim));
      const rest = new Set(chosen);
      rest.delete(swim.id);
      chosen = rest;
    }
    if (closed) return;
    app.say(`${n === 1 ? '1 Schwimmtraining' : `${n} Schwimmtrainings`} geholt.${noRoute ? ` Bei ${noRoute} davon kam keine Route.` : ''}`);
    close();
  }, 'choose');
  function toggle(id: string) {
    const next = new Set(chosen);
    if (!next.delete(id)) next.add(id);
    chosen = next;
  }
  function toggleAll() {
    const next = new Set(chosen);
    const clear = marked.length > 0;
    for (const { outline: { id } } of shown) if (clear) next.delete(id); else next.add(id);
    chosen = next;
  }
  const details = ({ outline: w, bpm }: Found) => [
    workoutEntry(w, false).title, fmtDuration(w.duration), w.distance && `${fmtNumber(w.distance)} m`, bpm && `Puls ${fmtNumber(bpm)}`, w.device, known.has(w.id) && 'schon da',
  ].filter(Boolean).join(', ');
</script>

<Modal title="Schwimmtrainings von Google" onclose={close}>
  {#if !CLIENT_ID}
    <p>Diese Installation hat noch keine Kennung für Google. Wie du sie einmalig einrichtest, steht in der Datei README.md im Ordner „webapp“.</p>
    <div class="actions"><button onclick={close}>Schließen</button></div>
  {:else if phase === 'start'}
    <p>Holt Schwimmtrainings, die deine Uhr oder dein Band aufgezeichnet hat. Die App darf nur lesen. Die Werte bleiben auf diesem Computer.</p>
    <div class="fields">
      <label class="wide">Zeitraum
        <select bind:value={preset}><option value="all">Alles</option><option value="year">Dieses Jahr</option><option value="30">Letzte 30 Tage</option><option value="own">Von … bis …</option></select></label>
      {#if preset === 'own'}
        <label>Von <input type="date" bind:value={own.from} /></label>
        <label>Bis <input type="date" bind:value={own.to} /></label>
      {/if}
    </div>
    {#if badRange}<p class="bad">Das Ende muss nach dem Anfang liegen.</p>{/if}
    {#if error}<p class="bad" role="alert">{error}</p>{/if}
    <div class="actions"><button onclick={close}>Abbrechen</button><button class="primary" disabled={badRange} onclick={search}>{connected() ? 'Suchen' : 'Mit Google verbinden'}</button></div>
  {:else if phase === 'busy'}
    <p role="status">{progress}</p>
    <div class="actions"><button onclick={close}>Abbrechen</button></div>
  {:else}
    {#if error}<p class="bad" role="alert">{error}</p>{/if}
    {#if found.length}
      <p>{found.length === 1 ? '1 Schwimmtraining' : `${found.length} Schwimmtrainings`} gefunden{there ? there === found.length ? ', schon in der App' : `, davon ${there} schon in der App` : ''}.</p>
      <div class="fields">
        <label>Wo <select bind:value={filter.place}>{#each Object.entries(PLACES) as [value, name] (value)}<option {value}>{name}</option>{/each}</select></label>
        <label>Gerät <select bind:value={filter.device}><option value="">Alle</option>{#each devices as d (d)}<option>{d}</option>{/each}</select></label>
        <label>Dauer <select bind:value={filter.minutes}><option value={0}>Jede</option>{#each [5, 10, 20, 30] as m (m)}<option value={m}>ab {m} Minuten</option>{/each}</select></label>
      </div>
      {#if there}<label class="check"><input type="checkbox" bind:checked={filter.known} /> Auch zeigen, was schon in der App ist</label>{/if}
      {#if shown.length}
        <div class="list">
          {#each shown as f (f.outline.id)}
            <label class="check"><input type="checkbox" checked={chosen.has(f.outline.id)} onchange={() => toggle(f.outline.id)} />
              <span><b>{fmtDate(new Date(f.outline.start), app.now)}</b><span class="mut">{details(f)}</span></span></label>
          {/each}
        </div>
        <button class="small" onclick={toggleAll}>{marked.length ? 'Keine auswählen' : 'Alle auswählen'}</button>
        <fieldset>
          <legend>Was holen?</legend>
          <label class="check"><input type="checkbox" bind:checked={parts.pulse} /> Puls</label>
          <label class="check"><input type="checkbox" bind:checked={parts.lengths} /> Bahnen</label>
          {#if withGps}<label class="check"><input type="checkbox" bind:checked={withRoute} /> Route (dein Ort), bei {withGps} vorhanden</label>{/if}
        </fieldset>
        <p class="style"><label for="style">Schwimmart, wenn die Uhr sie nicht kennt</label>
          <select id="style" bind:value={kind}>{#each STYLES as k (k)}<option value={k}>{k === 'schwimmen' ? 'keine Angabe' : KIND_NAME[k]}</option>{/each}</select></p>
      {:else}<p class="mut none">{there === found.length ? 'Hier ist nichts Neues dabei.' : 'Kein Training passt zu diesen Filtern.'}</p>{/if}
    {:else}
      <p>In diesem Zeitraum gibt es keine Schwimmtrainings. Hast du dich mit dem Konto deiner Uhr angemeldet, und ist sie abgeglichen?</p>
    {/if}
    <div class="actions"><button onclick={() => { error = ''; phase = 'start'; }}>Zeitraum ändern</button><button onclick={close}>Schließen</button><button class="primary" disabled={!marked.length} onclick={fetchAll}>{marked.length} holen</button></div>
  {/if}
</Modal>

<style>
  .bad { color: var(--bad); margin-top: 12px; }
  .fields { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 14px; }
  .fields label { display: grid; gap: 4px; flex: 1 1 130px; color: var(--mut); font-size: 13px; }
  .fields select, .fields input { width: 100%; color: var(--ink); }
  .fields .wide { flex-basis: 100%; }
  .check { display: flex; gap: 10px; align-items: center; }
  .fields + .check { margin-top: 12px; }
  .list { max-height: 32vh; overflow-y: auto; margin: 12px -8px; }
  .list .check { padding: 8px; border-radius: 9px; }
  .list .check:hover { background: var(--bg); }
  b, .list .mut { display: block; }
  b { font-weight: 600; }
  .none { padding: 24px 0; text-align: center; }
  fieldset { display: flex; flex-wrap: wrap; gap: 8px 18px; border: 0; padding: 0; margin: 14px 0 0; }
  legend { font-weight: 600; padding: 0; margin-bottom: 6px; }
  .style { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-top: 14px; }
</style>
