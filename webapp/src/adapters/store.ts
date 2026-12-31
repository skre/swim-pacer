// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** Recordings, labels and settings in the browser's own database. */
import { detect } from '../lib/detect';
import { parseLog, poolLength } from '../lib/log';
import { DEFAULT_SETTINGS, readRecording, type Settings, type StoredRecording } from '../lib/model';
import { propose, type Labels } from '../lib/sections';

export interface AddOptions { date: string; dateEstimated: boolean; transferId: string; labels?: Labels }

export interface Store {
  add(raw: string, name: string, options: AddOptions): Promise<{ recording: StoredRecording; isNew: boolean }>;
  list(): Promise<StoredRecording[]>;
  get(id: string): Promise<StoredRecording | undefined>;
  saveLabels(id: string, labels: Labels): Promise<void>;
  setDate(ids: string[], date: string): Promise<void>;
  remove(id: string): Promise<void>;
  settings(): Promise<Settings>;
  saveSettings(s: Settings): Promise<void>;
  exportAll(): Promise<string>;
  /** Adds what is missing and returns how many recordings that were. */
  importAll(json: string): Promise<number>;
}

const REC = 'recordings';
const SET = 'settings';
const BACKUP = 'swim-pacer-backup';

function ask<T>(request: IDBRequest<T>): Promise<T> {
  return new Promise((resolve, reject) => {
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

async function hash(text: string): Promise<string> {
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

/** Throws LogError if the text is not a recording. */
function proposal(raw: string): Labels {
  const rec = parseLog(raw);
  return propose(detect(rec), rec.t[0], rec.t[rec.t.length - 1], poolLength(rec.tag));
}

export async function openStore(name = 'swim-pacer'): Promise<Store> {
  const opening = indexedDB.open(name, 1);
  opening.onupgradeneeded = () => {
    opening.result.createObjectStore(REC, { keyPath: 'id' });
    opening.result.createObjectStore(SET);
  };
  const db = await ask(opening);

  /** Runs steps in one transaction and waits until it is on disk. */
  function write(table: string, steps: (s: IDBObjectStore) => void | Promise<void>): Promise<void> {
    return new Promise((resolve, reject) => {
      const tx = db.transaction(table, 'readwrite');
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
    remove: (id) => write(REC, (s) => void s.delete(id)),
    settings: async () => ({ ...DEFAULT_SETTINGS, ...(await ask(table(SET).get('all'))) }),
    saveSettings: (settings) => write(SET, (s) => void s.put(settings, 'all')),
    exportAll: async () =>
      JSON.stringify({ format: BACKUP, version: 1, recordings: await list(), settings: await store.settings() }),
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
      const known = new Set((await list()).map((r) => r.id));
      const missing = incoming.filter((r) => !known.has(r.id));
      await write(REC, (s) => missing.forEach((r) => s.put(r)));
      return missing.length;
    },
  };
  return store;
}
