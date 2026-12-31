// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import 'fake-indexeddb/auto';
import { beforeEach, describe, expect, test } from 'vitest';
import { openStore, type Store } from '../src/adapters/store';
import { update } from '../src/lib/sections';
import type { Workout } from '../src/lib/watch';

const HEAD = 't_ms,ax,ay,az,gx,gy,gz,temp_c';
const log = (x: number, eol = '\n') => `# tag=25m${eol}${HEAD}${eol}` + Array.from({ length: 600 }, (_, i) => `${i * 20},0,0,1,${x},0,0,20`).join(eol);
const opts = { date: '2026-12-29T10:00:00.000Z', dateEstimated: true, transferId: 't1' };

let store: Store;
let n = 0;
beforeEach(async () => { store = await openStore(`test-${n++}`); });

describe('store', () => {
  test('keeps the raw text exactly, with Windows line ends and no final newline', async () => {
    const raw = log(30, '\r\n');
    const { recording, isNew } = await store.add(raw, 'swim_001_25m.csv', opts);
    expect(isNew).toBe(true);
    expect((await store.get(recording.id))!.raw).toBe(raw);
    expect(recording.labels).toMatchObject({ poolLength: 25, sections: [{ kind: 'schwimmen', lengths: 1 }] });
  });

  test('recognises the same recording and keeps its labels', async () => {
    const { recording: r } = await store.add(log(30), 'swim_001_25m.csv', opts);
    await store.saveLabels(r.id, update(r.labels, 's1', { kind: 'brust' }));
    const again = await store.add(log(30), 'other.csv', { ...opts, transferId: 't2' });
    expect(again.isNew).toBe(false);
    expect(again.recording.labels.sections[0].kind).toBe('brust');
    expect((await store.list()).length).toBe(1);
  });

  test('keeps two different recordings of the same name', async () => {
    await store.add(log(30), 'swim_001_25m.csv', opts);
    await store.add(log(40), 'swim_001_25m.csv', opts);
    expect((await store.list()).length).toBe(2);
  });

  test('refuses text that is not a recording', async () => {
    await expect(store.add('hello', 'x.csv', opts)).rejects.toMatchObject({ code: 'columns' });
    expect(await store.list()).toEqual([]);
  });

  test('sets the date of several recordings', async () => {
    const a = (await store.add(log(30), 'a.csv', opts)).recording.id;
    const b = (await store.add(log(40), 'b.csv', opts)).recording.id;
    await store.setDate([a, b], '2026-12-01T09:00:00.000Z');
    expect((await store.list()).map((r) => [r.date, r.dateEstimated])).toEqual(Array(2).fill(['2026-12-01T09:00:00.000Z', false]));
  });

  test('removes a recording', async () => {
    const { recording } = await store.add(log(30), 'a.csv', opts);
    await store.remove(recording.id);
    expect(await store.list()).toEqual([]);
  });

  test('settings have defaults and are kept', async () => {
    expect((await store.settings()).target).toBeNull();
    await store.saveSettings({ ...(await store.settings()), target: { spm: 38, tolerance: 2 } });
    expect((await store.settings()).target).toEqual({ spm: 38, tolerance: 2 });
  });
});

describe('backup', () => {
  test('restores everything into an empty store', async () => {
    const { recording: r } = await store.add(log(30), 'a.csv', opts);
    await store.saveLabels(r.id, update(r.labels, 's1', { note: 'ruhig; "locker"' }));
    const other = await openStore(`copy-${n}`);
    expect(await other.importAll(await store.exportAll())).toEqual({ added: 1, restored: 0, filled: 0, kept: 0, skipped: 0 });
    expect(await other.list()).toEqual(await store.list());
  });
  test('never overwrites labels that are already there', async () => {
    const { recording: r } = await store.add(log(30), 'a.csv', opts);
    const backup = await store.exportAll();
    await store.saveLabels(r.id, update(r.labels, 's1', { kind: 'delfin' }));
    expect(await store.importAll(backup)).toEqual({ added: 0, restored: 0, filled: 0, kept: 1, skipped: 0 });
    expect((await store.get(r.id))!.labels.sections[0].kind).toBe('delfin');
  });
  test('a damaged backup is refused as a whole', async () => {
    await store.add(log(30), 'a.csv', opts);
    const good = JSON.parse(await store.exportAll());
    const second = structuredClone(good.recordings[0]);
    second.raw = log(50);
    second.labels.sections[0].start = 'x';
    const empty = await openStore(`empty-${n}`);
    for (const bad of ['{', '{}', JSON.stringify({ ...good, version: 9 }), JSON.stringify({ ...good, recordings: [good.recordings[0], second] })])
      await expect(empty.importAll(bad)).rejects.toThrow();
    expect(await empty.list()).toEqual([]);
  });
});

test('the same recording from the stick and from an exported file is one', async () => {
  const fromStick = log(30).replace(`${HEAD}\n`, `${HEAD}\r\n`) + '\n';
  const { recording } = await store.add(fromStick, 'swim_001_25m.csv', opts);
  expect((await store.add(log(30) + '\n', 'swim_001_25m.csv', opts)).isNew).toBe(false);
  expect((await store.get(recording.id))!.raw).toBe(fromStick);
});

test('a backup brings labels back when the recordings were loaded again first', async () => {
  const { recording: r } = await store.add(log(30), 'a.csv', opts);
  await store.saveLabels(r.id, update(r.labels, 's1', { kind: 'brust' }));
  await store.setDate([r.id], '2026-11-05T09:00:00.000Z');
  await store.saveSettings({ ...(await store.settings()), target: { spm: 38, tolerance: 2 } });
  const backup = await store.exportAll();
  const fresh = await openStore(`fresh-${n}`);
  await fresh.add(log(30), 'a.csv', opts);
  expect(await fresh.importAll(backup)).toEqual({ added: 0, restored: 1, filled: 0, kept: 0, skipped: 0 });
  expect((await fresh.get(r.id))!.labels.sections[0].kind).toBe('brust');
  expect((await fresh.get(r.id))!.date).toBe('2026-11-05T09:00:00.000Z');
  expect((await fresh.settings()).target).toEqual({ spm: 38, tolerance: 2 });
  expect(await fresh.importAll(backup)).toEqual({ added: 0, restored: 0, filled: 0, kept: 0, skipped: 0 });
});

test('a deleted section counts as an own label', async () => {
  const { recording: r } = await store.add(log(30), 'a.csv', opts);
  const backup = await store.exportAll();
  await store.saveLabels(r.id, { ...r.labels, sections: [] });
  await store.importAll(backup);
  expect((await store.get(r.id))!.labels.sections).toEqual([]);
});

const swim: Workout = {
  id: 'uhr-1', start: '2026-08-26T16:00:00.000Z', duration: 600, place: 'open', kind: 'brust', device: 'Fitbit Air', distance: null,
  pulse: { t: [0, 5], bpm: [100, 120] }, lengths: [],
};

test('swims of the watch are kept, saved in a backup and restored', async () => {
  await store.putWorkout(swim);
  const { recording: r } = await store.add(log(30), 'a.csv', opts);
  await store.setWatch(r.id, { workout: swim, offset: 12 }, { date: '2026-08-26T16:00:12.000Z', dateEstimated: false });
  expect(await store.get(r.id)).toMatchObject({ watch: { offset: 12 }, date: '2026-08-26T16:00:12.000Z', dateEstimated: false });
  const backup = await store.exportAll();

  const fresh = await openStore(`fresh-${n}`);
  await fresh.add(log(30), 'a.csv', opts); // loaded again before the backup
  expect(await fresh.importAll(backup)).toEqual({ added: 1, restored: 0, filled: 1, kept: 0, skipped: 0 });
  expect(await fresh.workouts()).toEqual([swim]);
  expect((await fresh.get(r.id))!.watch).toEqual({ workout: swim, offset: 12 });
  expect(await fresh.importAll(backup)).toEqual({ added: 0, restored: 0, filled: 0, kept: 0, skipped: 0 });

  await store.setWatch(r.id, undefined);
  expect((await store.get(r.id))!.watch).toBeUndefined();
  await store.removeWorkout(swim.id);
  expect(await store.workouts()).toEqual([]);
});

test('a database of the first version keeps its recordings', async () => {
  const old = indexedDB.open('old', 1);
  await new Promise<void>((resolve) => {
    old.onupgradeneeded = () => { old.result.createObjectStore('recordings', { keyPath: 'id' }).put({ id: 'x', name: 'a' }); old.result.createObjectStore('settings'); };
    old.onsuccess = () => { old.result.close(); resolve(); };
  });
  const s = await openStore('old');
  expect((await s.list()).map((r) => r.id)).toEqual(['x']);
  expect(await s.workouts()).toEqual([]);
});

test('one damaged swim does not keep the recordings from coming back', async () => {
  const { recording: r } = await store.add(log(30), 'a.csv', opts);
  await store.setWatch(r.id, { workout: { ...swim, duration: 0 }, offset: 0 });
  await store.putWorkout({ ...swim, id: 'uhr-2', duration: 0 });
  await store.putWorkout(swim);
  const fresh = await openStore(`fresh-${n}`);
  expect(await fresh.importAll(await store.exportAll())).toEqual({ added: 2, restored: 0, filled: 0, kept: 0, skipped: 2 });
  expect((await fresh.get(r.id))!.watch).toBeUndefined();
  expect(await fresh.workouts()).toEqual([swim]);
});

test('a backup completes swims and tells labels apart from heart rate', async () => {
  const route = { t: [0, 5], lat: [10, 10.1], lon: [-30, -30] };
  const { recording: r } = await store.add(log(30), 'a.csv', opts);
  await store.setWatch(r.id, { workout: { ...swim, route }, offset: 12 });
  await store.putWorkout({ ...swim, route });
  const backup = await store.exportAll();

  await store.putWorkout({ ...swim, kind: 'kraul', pulse: { t: [], bpm: [] } });
  await store.setWatch(r.id, undefined);
  await store.saveLabels(r.id, update(r.labels, 's1', { kind: 'kraul' }));
  expect(await store.importAll(backup)).toEqual({ added: 0, restored: 0, filled: 2, kept: 1, skipped: 0 });
  expect(await store.workouts()).toEqual([{ ...swim, kind: 'kraul', route }]);
  expect(await store.get(r.id)).toMatchObject({ labels: { sections: [{ kind: 'kraul' }] }, watch: { offset: 12, workout: { route } } });
  expect(await store.importAll(backup)).toEqual({ added: 0, restored: 0, filled: 0, kept: 1, skipped: 0 });
});

test('says when an older version in another tab is in the way', async () => {
  const old = indexedDB.open('blocked', 1);
  await new Promise((resolve) => { old.onsuccess = resolve; });
  let told = 0;
  const opening = openStore('blocked', () => { told++; old.result.close(); });
  await expect(opening).resolves.toBeDefined();
  expect(told).toBe(1);
});

test('a closed store refuses to write', async () => {
  store.close();
  await expect(store.putWorkout(swim)).rejects.toBeDefined();
});
