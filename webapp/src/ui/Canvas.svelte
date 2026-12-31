<!--
SPDX-FileCopyrightText: 2026 Stefan Kremer
SPDX-License-Identifier: GPL-3.0-or-later
-->
<script lang="ts">
  /** A canvas that redraws when its data, its size or the colour theme changes. */
  import { themePalette, type Ctx, type Palette } from '../draw/tracks';

  let { height, label, draw }: { height: number; label: string; draw: (c: Ctx, w: number, h: number, p: Palette) => void } = $props();
  let canvas: HTMLCanvasElement;
  let width = $state(0);
  let theme = $state(0);

  $effect(() => {
    const media = matchMedia('(prefers-color-scheme: dark)');
    const change = () => theme++;
    media.addEventListener('change', change);
    return () => media.removeEventListener('change', change);
  });
  $effect(() => {
    void theme;
    if (!width) return;
    const ratio = devicePixelRatio || 1;
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    const c = canvas.getContext('2d')!;
    c.scale(ratio, ratio);
    draw(c, width, height, themePalette());
  });
</script>

<div bind:clientWidth={width} style:height="{height}px" role="img" aria-label={label}>
  <canvas bind:this={canvas}></canvas>
</div>

<style>
  div { min-width: 0; overflow: hidden; }
  canvas { display: block; width: 100%; height: 100%; }
</style>
