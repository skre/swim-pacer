// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** Recordings, labels and settings in the browser's own database. */
import { detect } from '../lib/detect';
import { parseLog, poolLength } from '../lib/log';
import { canonical, DEFAULT_SETTINGS, readRecording, readSettings, type Settings, type StoredRecording } from '../lib/model';
import { propose, type Labels } from '../lib/sections';
import { readWorkout, type Watch, type Workout } from '../lib/watch';

export interface AddOptions { date: string; dateEstimated: boolean; transferId: string; labels?: Labels }

/** added: new recordings and swims of the watch; restored: untouched ones that got their labels or their heart rate back; kept: ones whose own, different labels stay */
export interface Imported { added: number; restored: number; kept: number }

export interface Store {
  add(raw: string, name: string, options: AddOptions): Promise<{ recording: StoredRecording; isNew: boolean }>;
  list(): Promise<StoredRecording[]>;
  get(id: string): Promise<StoredRecording | undefined>;
  saveLabels(id: string, labels: Labels): Promise<void>;
  setDate(ids: string[], date: string): Promise<void>;
  /** Attaches a swim of the watch, which also dates the recording, or takes it off. */
  setWatch(id: string, watch: Watch | undefined, date?: string): Promise<void>;
  remove(id: string): Promise<void>;
  workouts(): Promise<Workout[]>;
  putWorkout(w: Workout): Promise<void>;
  removeWorkout(id: string): Promise<void>;
  settings(): Promise<Settings>;
  saveSettings(s: Settings): Promise<void>;
  exportAll(): Promise<string>;
  importAll(json: string): Promise<Imported>;
}

const REC = 'recordings';
const SET = 'settings';
const SWIMS = 'workouts';
const BACKUP = 'swim-pacer-backup';

function ask<T>(request: IDBRequest<T>): Promise<T> {
  return new Promise((resolve, reject) => {
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

async function hash(text: string): Promise<string> {
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(canonical(text)));
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

/** Throws LogError if the text is not a recording. */
function proposal(raw: string): Labels {
  const rec = parseLog(raw);
  return propose(detect(rec), rec.t[0], rec.t[rec.t.length - 1], poolLength(rec.tag));
}

/** Nobody has worked on these labels yet. */
function untouched(r: StoredRecording): boolean {
  const p = proposal(r.raw);
  const l = r.labels;
  return l.poolLength === p.poolLength && l.sections.length === p.sections.length && !l.note &&
    !l.addedStrokes.length && !l.removedStrokes.length && l.sections.every((s) => s.source === 'proposed');
}
/** The ids of the sections mean nothing. */
const content = (l: Labels) => JSON.stringify([l.poolLength, l.note, l.addedStrokes, l.removedStrokes,
  l.sections.map((s) => [s.start, s.end, s.kind, s.lengths, s.note])]);

export async function openStore(name = 'swim-pacer'): Promise<Store> {
  const opening = indexedDB.open(name, 2);
  opening.onupgradeneeded = ({ oldVersion }) => {
    if (oldVersion < 1) {
      opening.result.createObjectStore(REC, { keyPath: 'id' });
      opening.result.createObjectStore(SET);
    }
    opening.result.createObjectStore(SWIMS, { keyPath: 'id' });
  };
  const db = await ask(opening);
  db.onversionchange = () => db.close(); // lets a newer version of the app in another tab go on

  /** Runs steps in one transaction and waits until it is on disk. */
  function write(table: string, steps: (s: IDBObjectStore) => void | Promise<void>): Promise<void> {
    return new Promise((resolve, reject) => {
      const tx = db.transaction(table, 'readwrite', { durability: 'strict' });
      tx.oncomplete = () => resolve();
      tx.onabort = () => reject(tx.error);
      tx.onerror = () => reject(tx.error);
      void Promise.resolve(steps(tx.objectStore(table))).catch(reject);
    });
  }
  const table = (t: string) => db.transaction(t).objectStore(t);
  const get = (id: string) => ask<StoredRecording | undefined>(table(REC).get(id));
  const list = () => ask<StoredRecording[]>(table(REC).getAll());

  async function change(ids: string[], patch: Partial<StoredRecording>): Promise<void> {
    await write(REC, async (s) => {
      for (const id of ids) {
        const old = await ask<StoredRecording | undefined>(s.get(id));
        if (old) s.put({ ...old, ...patch });
      }
    });
  }

  const store: Store = {
    get,
    list,
    async add(raw, fileName, { labels, ...rest }) {
      const id = await hash(raw);
      const known = await get(id);
      if (known) return { recording: known, isNew: false };
      const proposed = proposal(raw);
      const recording: StoredRecording = { id, name: fileName, raw, ...rest, labels: labels ?? proposed };
      await write(REC, (s) => void s.put(recording));
      return { recording, isNew: true };
    },
    saveLabels: (id, labels) => change([id], { labels }),
    setDate: (ids, date) => change(ids, { date, dateEstimated: false }),
    setWatch: (id, watch, date) => change([id], { watch, ...(date ? { date, dateEstimated: false } : {}) }),
    remove: (id) => write(REC, (s) => void s.delete(id)),
    workouts: () => ask<Workout[]>(table(SWIMS).getAll()),
    putWorkout: (w) => write(SWIMS, (s) => void s.put(w)),
    removeWorkout: (id) => write(SWIMS, (s) => void s.delete(id)),
    settings: async () => ({ ...DEFAULT_SETTINGS, ...(await ask(table(SET).get('all'))) }),
    saveSettings: (settings) => write(SET, (s) => void s.put(settings, 'all')),
    exportAll: async () =>
      JSON.stringify({ format: BACKUP, version: 1, recordings: await list(), workouts: await store.workouts(), settings: await store.settings() }),
    async importAll(json) {
      const data = JSON.parse(json);
      if (data?.format !== BACKUP || data.version !== 1 || !Array.isArray(data.recordings)) throw new Error('backup');
      const incoming: StoredRecording[] = [];
      for (const item of data.recordings) {
        const checked = readRecording(item);
        if (!checked) throw new Error('backup');
        parseLog(checked.raw);
        incoming.push({ id: await hash(checked.raw), ...checked });
      }
      const swims = ((data.workouts ?? []) as unknown[]).map(readWorkout);
      if (swims.includes(null)) throw new Error('backup');
      const known = new Map((await list()).map((r) => [r.id, r]));
      const result: Imported = { added: 0, restored: 0, kept: 0 };
      const changed: StoredRecording[] = [];
      for (const r of incoming) {
        const own = known.get(r.id);
        if (!own) {
          result.added++;
          changed.push(r);
          continue;
        }
        const other = content(own.labels) !== content(r.labels);
        const labels = other && untouched(own);
        const watch = !own.watch && !!r.watch;
        if (labels || watch) {
          result.restored++;
          changed.push({
            ...own, ...(labels ? { labels: r.labels } : {}), ...(watch ? { watch: r.watch } : {}),
            ...(own.dateEstimated ? { date: r.date, dateEstimated: r.dateEstimated } : {}),
          });
        } else if (other) result.kept++;
      }
      await write(REC, (s) => changed.forEach((r) => s.put(r)));
      const have = new Set((await store.workouts()).map((w) => w.id));
      const missing = swims.filter((w): w is Workout => !!w && !have.has(w.id));
      await write(SWIMS, (s) => missing.forEach((w) => s.put(w)));
      result.added += missing.length;
      const [own, saved] = [await store.settings(), readSettings(data.settings)];
      await store.saveSettings({ ...own, target: own.target ?? saved.target, tracks: own.tracks.length ? own.tracks : saved.tracks });
      return result;
    },
  };
  return store;
}
