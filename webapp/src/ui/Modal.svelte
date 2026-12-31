<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import { tick, type Snippet } from 'svelte';

  let { title, onclose, children }: { title: string; onclose: () => void; children: Snippet } = $props();
  /** Chrome closes a dialog on repeated Escape whatever the page says; then the owner decides, or it opens again. */
  function show(d: HTMLDialogElement) {
    d.showModal();
    const closed = async () => {
      onclose();
      await tick();
      if (d.isConnected && !d.open) d.showModal();
    };
    d.addEventListener('close', closed);
    return () => d.removeEventListener('close', closed);
  }
</script>

<dialog {@attach show} aria-label={title} oncancel={(e) => { e.preventDefault(); onclose(); }}>
  <h3>{title}</h3>
  {@render children()}
</dialog>
