// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import 'fake-indexeddb/auto';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test } from 'vitest';
import { openStore } from '../src/adapters/store';
import { toEntry, trend } from '../src/lib/library';

test('the demo file loads and gives every view something plausible to show', async () => {
  const store = await openStore('demo');
  const json = readFileSync(join(import.meta.dirname, '../demo/swim-pacer-demo.json'), 'utf8');
  expect(await store.importAll(json)).toEqual({ added: 7, restored: 0, filled: 0, kept: 0, skipped: 0 });
  const { target } = await store.settings();
  const entries = (await store.list()).map((r) => toEntry(r, target)).sort((a, b) => a.title.localeCompare(b.title));

  expect(entries.every((e) => e.title.startsWith('Demo '))).toBe(true);
  expect(new Set(entries.map((e) => e.tag))).toEqual(new Set(['25m', 'ow']));
  for (const { title, kpis: k } of entries) {
    expect(k.spm, title).toBeGreaterThan(20);
    expect(k.spm, title).toBeLessThan(45);
  }
  const [, tooFast, , steady] = entries;
  expect(tooFast.lengths).toBe(6);
  expect(tooFast.kpis.drift).toBeGreaterThan(4);
  expect(tooFast.kpis.inTarget).toBeLessThan(0.6);
  expect(Math.abs(steady.kpis.drift!)).toBeLessThan(1.5);
  expect(steady.kpis.inTarget).toBeGreaterThan(0.85);
  expect(trend(entries, 'spm', 'all', new Date('2026-12-31T12:00:00Z')).length).toBeGreaterThanOrEqual(4);
});
