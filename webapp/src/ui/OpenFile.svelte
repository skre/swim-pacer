<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import { app } from './state.svelte';

  let { main = false }: { main?: boolean } = $props();
  let input: HTMLInputElement;

  async function onchange() {
    const files = [...input.files!];
    input.value = ''; // so that the same file can be chosen again
    await app.openFiles(files);
  }
</script>

<button onclick={() => input.click()}>Datei öffnen</button>
<input bind:this={input} type="file" multiple accept=".csv,.txt,.log,.json" hidden data-testid={main ? 'file-input' : undefined} {onchange} />
