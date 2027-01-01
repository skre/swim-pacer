<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import { fmtDate } from '../lib/format';
  import { setPool } from '../lib/sections';
  import DateDialog from './DateDialog.svelte';
  import ExportMenu from './ExportMenu.svelte';
  import KpiTiles from './KpiTiles.svelte';
  import Overview from './Overview.svelte';
  import PhaseCard from './PhaseCard.svelte';
  import RouteCard from './RouteCard.svelte';
  import SectionEditor from './SectionEditor.svelte';
  import SectionList from './SectionList.svelte';
  import Tracks from './Tracks.svelte';
  import WatchBar from './WatchBar.svelte';
  import { app, type Open } from './state.svelte';

  let { open }: { open: Open } = $props();
  let dating = $state(false);
  const index = $derived(app.labels.sections.findIndex((s) => s.id === app.selected));
</script>

<div class="page">
  <main>
    <header class="row wrap">
      <div>
        <h2>{open.title}</h2>
        <div class="row wrap sub">
          <button class="plain mut link" onclick={() => (dating = true)}>{fmtDate(new Date(open.rec.date), app.now)}{open.rec.dateEstimated ? ' · Datum geschätzt' : ''}</button>
          <select class="small" aria-label="Becken" value={String(app.labels.poolLength)} onchange={(e) => app.edit(setPool(app.labels, Number(e.currentTarget.value) || null))}>
            <option value="25">25-m-Becken</option><option value="50">50-m-Becken</option><option value="null">Freiwasser oder unbekannt</option>
          </select>
        </div>
      </div>
      <ExportMenu {open} />
    </header>
    <KpiTiles />
    <PhaseCard {open} />
    <Overview {open} />
    <Tracks {open} />
    <WatchBar {open} />
    {#if open.rec.watch && !app.labels.poolLength}
      {const { workout, offset } = $derived(open.rec.watch)}
      <RouteCard {workout} part={[open.all.from + offset, open.all.to + offset]} />
    {/if}
  </main>
  <div class="side">
    <SectionList {open} />
    {#if index >= 0}<SectionEditor section={app.labels.sections[index]} nr={index + 1} last={index === app.labels.sections.length - 1} />{/if}
    <button class="small danger" onclick={() => app.removeOpen()}>Aufnahme löschen</button>
  </div>
</div>
{#if dating}<DateDialog {open} onclose={() => (dating = false)} />{/if}

<style>
  .page { display: grid; grid-template-columns: minmax(0, 1fr) 330px; align-items: start; }
  header { margin-bottom: 20px; }
  header > div { flex: 1; }
  .sub { margin-top: 6px; }
  .link { text-decoration: underline; text-underline-offset: 3px; text-decoration-color: var(--field); }
  .side { padding: 24px 22px 24px 0; }
  @media (max-width: 1150px) { .page { grid-template-columns: minmax(0, 1fr); } .side { padding: 0 26px 24px; } }
</style>
