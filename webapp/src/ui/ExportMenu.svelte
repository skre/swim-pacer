<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import { tick } from 'svelte';
  import { canShare, save } from '../adapters/files';
  import { renderPicture } from '../draw/report';
  import { sectionsCsv } from '../lib/exportCsv';
  import { makeShare } from '../lib/shareFile';
  import { pulseOf } from '../lib/watch';
  import Modal from './Modal.svelte';
  import { reportData } from './reportData';
  import { app, type Open } from './state.svelte';

  let { open }: { open: Open } = $props();
  let menu = $state(false);
  let sharing = $state(false);
  let withPulse = $state(false);
  let withRoute = $state(false);
  let pulseOut = $state(false);
  const hasPulse = $derived(!!open.rec.watch?.workout.pulse.t.length);
  let root: HTMLElement;

  async function pdf() {
    menu = false;
    app.reportPulse = pulseOut;
    await tick();
    addEventListener('afterprint', () => { app.reportPulse = false; }, { once: true });
    const old = document.title;
    document.title = `Swim Pacer ${open.title}`; // becomes the name of the PDF
    print();
    document.title = old;
  }
  function picture() {
    menu = false;
    renderPicture(reportData(open, pulseOut)).toBlob((b) => b && save(b, `${open.title}.png`), 'image/png');
  }
  function table() {
    menu = false;
    save(sectionsCsv(app.labels.sections, app.strokes, app.labels.poolLength, pulseOut ? (s) => pulseOf(open.rec.watch, [s]) : undefined, app.way), `${open.title}.csv`, 'text/csv;charset=utf-8');
  }
  const shareFile = () => new File([makeShare(app.snapshot, { pulse: withPulse, route: withRoute })], `${open.title}.swimpacer.json`, { type: 'application/json' });
  async function send() {
    try {
      await navigator.share({ files: [shareFile()], title: open.title });
      sharing = false;
    } catch (e) {
      if ((e as Error).name !== 'AbortError') app.say('Das Teilen hat nicht geklappt. Speichere die Datei und verschicke sie selbst.');
    }
  }
  function keep() {
    save(shareFile(), `${open.title}.swimpacer.json`);
    sharing = false;
  }
</script>

<svelte:window onclick={(e) => { if (menu && !root.contains(e.target as Node)) menu = false; }} onkeydown={(e) => { if (e.key === 'Escape') menu = false; }} />
<div class="root" bind:this={root}>
  <button aria-expanded={menu} onclick={() => { pulseOut = false; menu = !menu; }}>Exportieren</button>
  {#if menu}
    <div class="menu">
      <button class="plain" onclick={pdf}><b>Bericht als PDF</b><span class="mut">Im Druckfenster „Als PDF speichern“ wählen</span></button>
      <button class="plain" onclick={picture}><b>Bild</b><span class="mut">Kennzahlen und Kurve als PNG</span></button>
      <button class="plain" onclick={table}><b>Tabelle für Excel</b><span class="mut">Alle Abschnitte als CSV</span></button>
      {#if hasPulse}<label><input type="checkbox" bind:checked={pulseOut} /> Mit meinem Puls</label>{/if}
    </div>
  {/if}
</div>
<button class="primary" onclick={() => { withPulse = withRoute = false; sharing = true; }}>Teilen</button>
{#if sharing}
  <Modal title="{open.title} teilen" onclose={() => (sharing = false)}>
    <p>Die Datei enthält die Messwerte, das Datum, deine Abschnitte und Notizen dieser einen Aufnahme. Wer sie bekommt, öffnet sie in der App mit „Datei öffnen“.</p>
    {#if open.rec.watch}<label><input type="checkbox" bind:checked={withPulse} /> Auch meinen Puls mitgeben</label>{/if}
    {#if open.rec.watch?.workout.route}<label><input type="checkbox" bind:checked={withRoute} /> Auch mitgeben, wo ich geschwommen bin</label>{/if}
    <div class="actions">
      <button onclick={() => (sharing = false)}>Abbrechen</button>
      <button class={{ primary: !canShare(shareFile()) }} onclick={keep}>Datei speichern</button>
      {#if canShare(shareFile())}<button class="primary" onclick={send}>Senden an …</button>{/if}
    </div>
  </Modal>
{/if}

<style>
  label { display: flex; gap: 10px; align-items: center; margin-top: 14px; }
  .root { position: relative; }
  .menu { position: absolute; right: 0; top: calc(100% + 8px); z-index: 5; width: 290px; background: var(--card); border-radius: 14px; padding: 6px; box-shadow: 0 0 0 1px var(--line), 0 16px 40px rgb(10 15 25 / 20%); }
  .menu label { margin: 4px 0 0; padding: 12px; border-top: 1px solid var(--line); }
  .menu button { display: block; width: 100%; padding: 10px 12px; border-radius: 9px; }
  .menu button:hover { background: var(--soft); }
  .menu b, .menu span { display: block; font-weight: 600; }
  .menu span { font-weight: 400; }
</style>
