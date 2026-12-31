<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import { CLIENT_ID, connect, findSwims, GoogleError, loadSwim, type Found } from '../adapters/google';
  import { fmtDate, fmtDuration, KIND_NAME } from '../lib/format';
  import { workoutEntry } from '../lib/library';
  import { GOOGLE_ERROR } from '../lib/texts';
  import { STYLES, type Kind } from '../lib/sections';
  import Modal from './Modal.svelte';
  import { app } from './state.svelte';

  let phase = $state<'start' | 'busy' | 'choose'>('start');
  let progress = $state('');
  let error = $state('');
  let found = $state.raw<Found[]>([]);
  let chosen = $state.raw(new Set<string>());
  let kind = $state<Kind>('schwimmen');
  let closed = false;

  const known = $derived(new Set(app.workouts.map((w) => w.id)));
  const fresh = $derived(found.filter((f) => !known.has(f.outline.id)));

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
      error = code ? GOOGLE_ERROR[code] : 'Das Training konnte nicht gespeichert werden. Ist der Speicher voll?';
      phase = code === 'expired' ? 'start' : back;
    }
  }
  const search = () => attempt(async () => {
    progress = 'Warte auf die Anmeldung im Fenster von Google …';
    await connect();
    progress = 'Suche deine Schwimmtrainings …';
    found = await findSwims((n) => { progress = `Suche deine Schwimmtrainings … ${n} Trainings geprüft`; });
    chosen = new Set(fresh.map((f) => f.outline.id));
    phase = 'choose';
  }, 'start');
  const fetchAll = () => attempt(async () => {
    const list = fresh.filter((f) => chosen.has(f.outline.id));
    let n = 0;
    for (const f of list) {
      if (closed) return;
      progress = `Hole Training ${++n} von ${list.length} …`;
      await app.addWorkout({ ...(await loadSwim(f)), kind });
    }
    if (closed) return;
    app.say(n === 1 ? '1 Schwimmtraining geholt.' : `${n} Schwimmtrainings geholt.`);
    close();
  }, 'choose');
  function toggle(id: string) {
    const next = new Set(chosen);
    if (!next.delete(id)) next.add(id);
    chosen = next;
  }
</script>

<Modal title="Schwimmtrainings von Google" onclose={close}>
  {#if !CLIENT_ID}
    <p>Diese Installation hat noch keine Kennung für Google. Wie du sie einmalig einrichtest, steht in der Datei README.md im Ordner „webapp“.</p>
    <div class="actions"><button onclick={close}>Schließen</button></div>
  {:else if phase === 'start'}
    <p>Holt Puls und Bahnen, die deine Uhr oder dein Band beim Schwimmen aufgezeichnet hat. Die App darf nur lesen. Die Werte bleiben auf diesem Computer.</p>
    {#if error}<p class="bad" role="alert">{error}</p>{/if}
    <div class="actions"><button onclick={close}>Abbrechen</button><button class="primary" onclick={search}>Mit Google verbinden</button></div>
  {:else if phase === 'busy'}
    <p role="status">{progress}</p>
    <div class="actions"><button onclick={close}>Abbrechen</button></div>
  {:else}
    {#if error}<p class="bad" role="alert">{error}</p>{/if}
    {#if fresh.length}
      <p>{fresh.length === 1 ? '1 neues Schwimmtraining' : `${fresh.length} neue Schwimmtrainings`} gefunden{found.length > fresh.length ? `, ${found.length - fresh.length} sind schon da` : ''}.</p>
      <div class="list">
        {#each fresh as { outline: w } (w.id)}
          <label><input type="checkbox" checked={chosen.has(w.id)} onchange={() => toggle(w.id)} />
            <span><b>{fmtDate(new Date(w.start), app.now)}</b><span class="mut">{workoutEntry(w, false).title}, {fmtDuration(w.duration)}, {w.device}</span></span></label>
        {/each}
      </div>
      <button class="small" onclick={() => (chosen = new Set(chosen.size ? [] : fresh.map((f) => f.outline.id)))}>{chosen.size ? 'Keine auswählen' : 'Alle auswählen'}</button>
      <p class="style"><label for="style">Schwimmart, wenn die Uhr sie nicht kennt</label>
        <select id="style" bind:value={kind}>{#each STYLES as k (k)}<option value={k}>{k === 'schwimmen' ? 'keine Angabe' : KIND_NAME[k]}</option>{/each}</select></p>
      <div class="actions"><button onclick={close}>Abbrechen</button><button class="primary" disabled={!chosen.size} onclick={fetchAll}>{chosen.size} holen</button></div>
    {:else}
      <p>{found.length ? 'Alle deine Schwimmtrainings sind schon in der App.' : 'In diesem Google-Konto gibt es keine Schwimmtrainings. Hast du dich mit dem Konto deiner Uhr angemeldet, und ist sie abgeglichen?'}</p>
      <div class="actions"><button class="primary" onclick={close}>Fertig</button></div>
    {/if}
  {/if}
</Modal>

<style>
  .bad { color: var(--bad); margin-top: 12px; }
  .list { max-height: 44vh; overflow-y: auto; margin: 12px -8px; }
  .style { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-top: 14px; }
  .list label { display: flex; gap: 12px; align-items: center; padding: 8px; border-radius: 9px; }
  .list label:hover { background: var(--bg); }
  b, .list .mut { display: block; }
  b { font-weight: 600; }
</style>
