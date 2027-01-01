<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import Recording from './Recording.svelte';
  import Report from './Report.svelte';
  import Sidebar from './Sidebar.svelte';
  import GoogleDialog from './GoogleDialog.svelte';
  import SwimPage from './SwimPage.svelte';
  import PlanDialog from './PlanDialog.svelte';
  import StartPage from './StartPage.svelte';
  import StickDialog from './StickDialog.svelte';
  import Modal from './Modal.svelte';
  import { app } from './state.svelte';

  let dropping = $state(false);

  function onkeydown(e: KeyboardEvent) {
    const typing = (e.target as HTMLElement).closest('input:not([type=checkbox]), textarea, dialog');
    if (!app.open || typing || !(e.metaKey || e.ctrlKey) || e.key.toLowerCase() !== 'z') return;
    e.preventDefault();
    if (e.shiftKey) app.redo();
    else app.undo();
  }
  function ondrop(e: DragEvent) {
    e.preventDefault();
    dropping = false;
    if (!app.elsewhere && e.dataTransfer?.files.length) void app.openFiles([...e.dataTransfer.files]);
  }
</script>

<svelte:window {onkeydown} {ondrop}
  ondragover={(e) => { e.preventDefault(); dropping = true; }}
  ondragleave={(e) => { if (!e.relatedTarget) dropping = false; }} />

<div class={['screen app', { dropping }]}>
  {#if app.ready && !app.elsewhere}<Sidebar />{:else}<div></div>{/if}
  {#if app.elsewhere}
    <main>
      <h2>Swim Pacer ist schon in einem anderen Tab offen</h2>
      <p class="gap">Damit keine Änderung verloren geht, arbeitet immer nur ein Tab.</p>
      <button class="primary" onclick={() => app.takeOver()}>Hier weiterarbeiten</button>
    </main>
  {:else if app.failed}
    <main><h2>Der Speicher des Browsers ist nicht verfügbar</h2><p>Öffne die Seite in einem normalen Fenster von Chrome oder Edge, nicht im privaten Modus.</p></main>
  {:else if app.blocked}
    <main>
      <h2>Swim Pacer ist noch in einer älteren Version offen</h2>
      <p>Schließe die anderen Tabs von Swim Pacer. Dann geht es hier von selbst weiter, deine Aufnahmen bleiben erhalten.</p>
    </main>
  {:else if app.ready}
    {#if app.open}
      {#key app.open.rec.id}<Recording open={app.open} />{/key}
    {:else if app.swim}
      {#key app.swim.id}<SwimPage swim={app.swim} />{/key}
    {:else}
      <StartPage />
    {/if}
  {/if}
</div>
{#if app.open && !app.elsewhere}<Report open={app.open} />{/if}
{#if app.stickOpen && !app.elsewhere}<StickDialog />{/if}
{#if app.googleOpen && !app.elsewhere}<GoogleDialog />{/if}
{#if app.planOpen && !app.elsewhere}<PlanDialog />{/if}
{#if app.question}
  {const q = $derived(app.question)}
  <Modal title={q.title} onclose={() => q.answer(false)}>
    <p>{q.text}</p>
    <div class="actions">
      <button onclick={() => q.answer(false)}>Abbrechen</button>
      <button class="primary" onclick={() => q.answer(true)}>{q.yes}</button>
    </div>
  </Modal>
{/if}
<div class="notice screen" role="status">{#if app.notice}<span>{app.notice}</span>{/if}</div>

<style>
  .gap { margin: 10px 0 18px; }
  .app { display: grid; grid-template-columns: 236px minmax(0, 1fr); min-height: 100vh; }
  .app :global(main) { padding: 24px 26px; min-width: 0; }
  .dropping { outline: 4px solid var(--acc); outline-offset: -4px; }
  .notice { position: fixed; bottom: 24px; left: 50%; translate: -50% 0; z-index: 9; max-width: min(640px, 90vw); }
  .notice span { display: block; background: var(--ink); color: var(--card); border-radius: 12px; padding: 12px 18px; box-shadow: 0 10px 30px rgb(10 15 25 / 25%); }
</style>
