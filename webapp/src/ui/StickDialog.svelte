<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import { choosePort, hasSerial, openStick } from '../adapters/serial';
  import { clear, StickError, transfer, type Listed, type StickPort } from '../lib/stickProtocol';
  import { STICK_ERROR } from '../lib/texts';
  import Modal from './Modal.svelte';
  import { app } from './state.svelte';

  const CAPACITY = 1_572_864; // LittleFS partition in default_8MB.csv
  const bytesOf = (s: string) => new TextEncoder().encode(s).length;

  let step = $state<'start' | 'busy' | 'loaded' | 'emptied'>('start');
  let progress = $state(0);
  let error = $state('');
  let result = $state.raw({ added: 0, known: 0, bad: [] as string[] });
  let saved = $state.raw<Listed[]>([]);
  let device: Awaited<ReturnType<typeof choosePort>> = null;

  const close = () => { if (step !== 'busy') app.stickOpen = false; };
  const percent = (bytes: number) => Math.min(100, Math.round((bytes / CAPACITY) * 100));

  /** Opens the port only for the time of the work. */
  async function withStick(work: (port: StickPort) => Promise<void>, back: typeof step) {
    step = 'busy';
    error = '';
    let port: StickPort | null = null;
    try {
      port = await openStick(device!);
      await work(port);
    } catch (e) {
      step = back;
      error = e instanceof StickError ? STICK_ERROR[e.code]
        : port ? 'Unerwarteter Fehler. Auf dem Stick ist noch alles da.'
        : 'Der Anschluss lässt sich nicht öffnen. Schließe andere Programme, die den Stick benutzen, zum Beispiel ein Terminal, und stecke ihn neu ein.';
    } finally {
      await port?.close();
    }
  }
  async function load() {
    device = await choosePort();
    if (!device) return;
    progress = 0;
    await withStick(async (port) => {
      const files = await transfer(port, (p) => (progress = p));
      result = await app.addRecordings(files);
      saved = files.map((f) => ({ name: f.name, bytes: bytesOf(f.raw) }));
      await app.saveSettings({ lastStick: { bytes: saved.reduce((n, f) => n + f.bytes, 0), at: new Date().toISOString() } });
      step = 'loaded';
    }, 'start');
  }
  async function empty() {
    if (!(await app.ask('Stick leeren?', `Alle ${saved.length} Aufnahmen werden vom Stick gelöscht. In der App bleiben sie erhalten.`, 'Endgültig vom Stick löschen'))) return;
    await withStick(async (port) => {
      await clear(port, saved);
      await app.saveSettings({ lastStick: { bytes: 0, at: new Date().toISOString() } });
      step = 'emptied';
    }, 'loaded');
  }
</script>

<Modal title="Vom Stick laden" onclose={close}>
  {#if !hasSerial()}
    <p>Das geht nur mit Chrome oder Edge an einem Computer. Aufnahmen als Datei kannst du auch hier öffnen.</p>
  {:else if step === 'start'}
    <ol>
      <li>Beende die Aufnahme: große Taste 2 Sekunden halten.</li>
      <li>Verbinde den Stick mit dem USB-Kabel.</li>
      <li>Klicke auf „Stick auswählen“ und nimm in der Liste den Eintrag mit „USB“ im Namen.</li>
    </ol>
    <p class="mut">Auf den Stick passen insgesamt etwa 10 Minuten.{#if app.settings.lastStick} Zuletzt war er zu {percent(app.settings.lastStick.bytes)} % voll.{/if}</p>
  {:else if step === 'busy'}
    <p>Verbunden. Bitte das Kabel nicht abziehen.</p>
    <progress max="1" value={progress || undefined} aria-label="Fortschritt"></progress>
  {:else if step === 'loaded'}
    <p><b>{result.added === 1 ? '1 neue Aufnahme' : `${result.added} neue Aufnahmen`}</b> geladen{result.known ? `, ${result.known} ${result.known === 1 ? 'war' : 'waren'} schon vorhanden` : ''}.</p>
    <p>Der Stick ist zu {percent(app.settings.lastStick?.bytes ?? 0)} % voll. Insgesamt passen etwa 10 Minuten darauf.</p>
    {#if result.bad.length}<p class="bad">Nicht lesbar: {result.bad.join('; ')}. Der Stick kann deshalb hier nicht geleert werden.</p>{/if}
  {:else}
    <p>Der Stick ist jetzt leer und bereit für neue Aufnahmen.</p>
  {/if}
  {#if error}<p class="bad" role="alert">{error}</p>{/if}
  <div class="actions">
    {#if step === 'start'}
      <button onclick={close}>Schließen</button>
      {#if hasSerial()}<button class="primary" onclick={load}>Stick auswählen</button>{/if}
    {:else if step === 'loaded'}
      {#if !result.bad.length}<button onclick={empty}>Stick leeren</button>{/if}
      <button class="primary" onclick={close}>Fertig</button>
    {:else if step === 'emptied'}
      <button class="primary" onclick={close}>Fertig</button>
    {/if}
  </div>
</Modal>

<style>
  ol { padding-left: 20px; margin: 0 0 12px; }
  li { margin-bottom: 6px; }
  p + p { margin-top: 10px; }
  progress { width: 100%; margin-top: 14px; accent-color: var(--acc); }
  .bad { color: var(--bad); margin-top: 12px; }
</style>
