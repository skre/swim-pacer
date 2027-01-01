<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import { fmtDuration, fmtNumber, MODE_NAME } from '../lib/format';
  import { strokeRate } from '../lib/metrics';
  import { phaseResults, TOLERANCE, type PhaseResult } from '../lib/plan';
  import { app, type Open } from './state.svelte';

  let { open }: { open: Open } = $props();
  const results = $derived(phaseResults(open.log, strokeRate(app.strokes, app.labels.sections)));
  const signals = ({ mode, fast, slow }: PhaseResult) =>
    mode !== 'D' ? '–' : [fast && `${fast}× zu schnell`, slow && `${slow}× zu langsam`].filter(Boolean).join(', ') || 'keine';
</script>

{#if results.length}
  <section class="card" aria-label="Vorgegebener Takt">
    <h3>Vorgegebener Takt</h3>
    <div class="scroll">
      <table>
        <thead><tr><th>Phase</th><th>Beginn</th><th>Dauer</th><th>Signal</th><th>Ziel</th><th>Geschwommen</th><th>Im Ziel</th><th>Meldungen</th></tr></thead>
        <tbody>
          {#each results as r, i (r.start)}
            <tr>
              <td>{i + 1}</td><td>{fmtDuration(r.start)}</td><td>{fmtDuration(r.end - r.start)}</td><td>{MODE_NAME[r.mode]}</td>
              <td>{r.mode === 'R' ? '–' : r.spm}</td><td><b>{fmtNumber(r.measured)}</b></td>
              <td>{r.mode === 'R' || r.inTarget === null ? '–' : `${fmtNumber(r.inTarget * 100)} %`}</td><td>{signals(r)}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
    <p class="mut">Züge pro Minute. „Im Ziel“ heißt: höchstens {TOLERANCE} Züge darüber oder darunter. Unter „Zugfrequenz“ siehst du den Zielbereich und mit Pfeilen die Meldungen.</p>
  </section>
{/if}

<style>
  .scroll { overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; margin: 10px 0; font-variant-numeric: tabular-nums; }
  th, td { text-align: left; padding: 7px 10px 7px 0; border-bottom: 1px solid var(--line); white-space: nowrap; }
  th { color: var(--mut); font-size: 13px; font-weight: 500; }
</style>
