<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  import type { Snippet } from 'svelte';

  let { title, onclose, children }: { title: string; onclose: () => void; children: Snippet } = $props();
  const show = (d: HTMLDialogElement) => d.showModal();
</script>

<dialog {@attach show} aria-label={title} oncancel={(e) => { e.preventDefault(); onclose(); }}>
  <h3>{title}</h3>
  {@render children()}
</dialog>
