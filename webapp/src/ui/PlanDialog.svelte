<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import { choosePort, hasSerial, openStick } from '../adapters/serial';
  import { fmtDuration, MODE_NAME } from '../lib/format';
  import { isPhase, MAX_PHASES, MAX_SECONDS, MODES, SPM_MAX, SPM_MIN, writePlan, type Mode, type Phase } from '../lib/plan';
  import { sendPlan, StickError, type StickPort } from '../lib/stickProtocol';
  import { PLAN_ERROR } from '../lib/texts';
  import Modal from './Modal.svelte';
  import { app } from './state.svelte';

  interface Row { spm: number | null; mode: Mode; minutes: number | null }
  const EXAMPLE: Row[] = [{ spm: 26, mode: 'M', minutes: 5 }, { spm: 32, mode: 'D', minutes: 10 }, { spm: 24, mode: 'M', minutes: 5 }];
  const saved = app.settings.plan.map((p): Row => ({ spm: p.spm, mode: p.mode, minutes: p.seconds ? p.seconds / 60 : null }));

  let rows = $state<Row[]>(saved.length ? saved : EXAMPLE);
  let busy = $state(false);
  let error = $state('');
  let done = $state(false);

  const phases = $derived(rows.map((r): Phase => ({ spm: r.spm ?? 0, mode: r.mode, seconds: Math.round((r.minutes ?? 0) * 60) })));
  /** Half a second would become 0, which means "until the button". */
  const good = $derived(phases.map((p, i) => isPhase(p) && (rows[i].minutes === null || p.seconds > 0)));
  const valid = $derived(good.every(Boolean));
  const open = $derived(phases.findIndex((p) => !p.seconds));
  const total = $derived(phases.reduce((n, p) => n + p.seconds, 0));

  const close = () => { if (!busy) app.planOpen = false; };
  function add() {
    const last = rows[rows.length - 1];
    rows.push({ spm: last.spm, mode: last.mode, minutes: 5 });
  }
  const store = () => app.trySaving(() => app.saveSettings({ plan: phases }));
  async function saveOnly() {
    if (await store()) close();
  }
  async function send() {
    done = false;
    error = '';
    if (!(await store())) return;
    const device = await choosePort();
    if (!device) return;
    busy = true;
    let port: StickPort | null = null;
    try {
      port = await openStick(device);
      await sendPlan(port, writePlan(phases));
      done = true;
    } catch (e) {
      error = e instanceof StickError ? PLAN_ERROR[e.code]
        : 'Der Anschluss lässt sich nicht öffnen. Schließe andere Programme, die den Stick benutzen, und stecke ihn neu ein.';
    } finally {
      await port?.close();
      busy = false;
    }
  }
</script>

<Modal title="Schwimmprogramm" onclose={close}>
  <p class="mut">Ein Zug ist ein voller Zyklus, also beide Arme. Lass die Dauer leer, wenn du die Phase am Stick mit der kleinen Taste beenden willst.</p>
  <fieldset disabled={busy} oninput={() => (done = false)}>
    <ol aria-label="Phasen">
      {#each rows as r, i (r)}
        <li>
          <b>{i + 1}</b>
          <label><span class="mut">Züge/min</span><input type="number" min={SPM_MIN} max={SPM_MAX} aria-label="Züge pro Minute, Phase {i + 1}" aria-invalid={!good[i]} bind:value={r.spm} /></label>
          <label><span class="mut">Signal</span><select aria-label="Signal, Phase {i + 1}" bind:value={r.mode}>{#each MODES as m (m)}<option value={m}>{MODE_NAME[m]}</option>{/each}</select></label>
          <label><span class="mut">Minuten</span><input type="number" min="0.5" max={MAX_SECONDS / 60} step="0.5" placeholder="Taste" aria-label="Minuten, Phase {i + 1}" aria-invalid={!good[i]} bind:value={r.minutes} /></label>
          <button type="button" class="small" disabled={rows.length === 1} aria-label="Phase {i + 1} entfernen" onclick={() => { rows.splice(i, 1); done = false; }}>×</button>
        </li>
      {/each}
    </ol>
    <div class="row spread">
      <button type="button" class="small" disabled={rows.length === MAX_PHASES} onclick={() => { add(); done = false; }}>Phase hinzufügen</button>
      {#if valid}<span class="mut">{total ? `Zusammen ${fmtDuration(total)} Min.` : ''}{open >= 0 ? `${total ? ' plus' : ''} Phasen bis zum Tastendruck` : ''}</span>{/if}
    </div>
  </fieldset>
  {#if !valid}<p class="bad">Möglich sind {SPM_MIN} bis {SPM_MAX} Züge pro Minute und bis zu {MAX_SECONDS / 60} Minuten.</p>{/if}
  {#if busy}<p role="status">Verbunden. Bitte das Kabel nicht abziehen.</p>{/if}
  {#if done}<p role="status"><b>Das Programm ist auf dem Stick.</b> Auf seinem Bildschirm steht jetzt „Pace: plan“. Die große Taste startet.</p>{/if}
  {#if error}<p class="bad" role="alert">{error}</p>{/if}
  {#if !hasSerial()}<p class="mut">Auf den Stick laden geht nur mit Chrome oder Edge an einem Computer.</p>{/if}
  <div class="actions">
    <button disabled={busy} onclick={close}>Schließen</button>
    <button disabled={busy || !valid} onclick={saveOnly}>Speichern</button>
    {#if hasSerial()}<button class="primary" disabled={busy || !valid} onclick={send}>Auf den Stick laden</button>{/if}
  </div>
</Modal>

<style>
  fieldset { border: 0; padding: 0; margin: 14px 0 0; min-width: 0; }
  ol { list-style: none; padding: 0; margin: 0 0 12px; display: grid; gap: 10px; }
  li { display: grid; grid-template-columns: 16px 76px minmax(0, 1fr) 76px auto; gap: 10px; align-items: end; }
  li > b { padding-bottom: 7px; }
  label span { display: block; }
  input, select { width: 100%; }
  [aria-invalid='true'] { border-color: var(--bad); }
  p { margin-top: 10px; }
  .bad { color: var(--bad); }
</style>
