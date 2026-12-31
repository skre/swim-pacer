<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import { app } from './state.svelte';

  let { main = false, small = false, label = 'Datei öffnen' }: { main?: boolean; small?: boolean; label?: string } = $props();
  let input: HTMLInputElement;

  async function onchange() {
    const files = [...input.files!];
    input.value = ''; // so that the same file can be chosen again
    await app.openFiles(files);
  }
</script>

<button class={{ small }} onclick={() => input.click()}>{label}</button>
<input bind:this={input} type="file" multiple accept=".csv,.txt,.log,.json,.gpx" hidden data-testid={main ? 'file-input' : undefined} {onchange} />
