// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** What the app currently shows, and every action that changes stored data. */
import { readText } from '../adapters/files';
import { openStore, type Store } from '../adapters/store';
import type { Win } from '../draw/scale';
import { detect, type Detection } from '../lib/detect';
import { titleOf, toEntry, type Entry, type Period, type SortBy } from '../lib/library';
import { LogError, parseLog, type Recording } from '../lib/log';
import type { Target } from '../lib/metrics';
import { DEFAULT_SETTINGS, type Settings, type StoredRecording } from '../lib/model';
import { History, propose, strokesOf, type Labels } from '../lib/sections';
import { readShare, ShareError } from '../lib/shareFile';
import { splitDump } from '../lib/stickProtocol';
import { LOG_ERROR } from '../lib/texts';

export interface Open { rec: StoredRecording; title: string; log: Recording; det: Detection; all: Win }
export interface Question { title: string; text: string; yes: string; answer: (ok: boolean) => void }

const SAVE_AFTER_MS = 300;
let store: Store;

class AppState {
  ready = $state(false);
  failed = $state(false);
  entries = $state.raw<Entry[]>([]);
  settings = $state.raw<Settings>(DEFAULT_SETTINGS);
  sort = $state<SortBy>('date');
  period = $state<Period>(30);
  now = $state.raw(new Date());
  notice = $state('');
  question = $state.raw<Question | null>(null);
  stickOpen = $state(false);

  open = $state.raw<Open | null>(null);
  labels = $state.raw<Labels>(propose({ strokes: [], turns: [], filtered: new Float64Array(), dt: 0.02 }, 0, 0, null));
  canUndo = $state(false);
  canRedo = $state(false);
  selected = $state<string | null>(null);
  cursor = $state<number | null>(null);
  win = $state.raw<Win>({ from: 0, to: 1 });
  strokes = $derived(this.open ? strokesOf(this.labels, this.open.det) : []);

  private history = new History(this.labels);
  private saveTimer: ReturnType<typeof setTimeout> | undefined;
  private noticeTimer: ReturnType<typeof setTimeout> | undefined;

  async start() {
    try {
      store = await openStore();
      this.settings = await store.settings();
      await this.refresh();
      await this.show(location.hash.slice(1) || null);
    } catch {
      this.failed = true;
    }
    this.ready = true;
    addEventListener('hashchange', () => void this.show(location.hash.slice(1) || null));
    document.addEventListener('visibilitychange', () => {
      this.now = new Date();
      void this.flush();
    });
    addEventListener('pagehide', () => void this.flush());
  }

  private async refresh() {
    this.now = new Date();
    this.entries = (await store.list()).map((r) => toEntry(r, this.settings.target));
  }

  say(text: string) {
    this.notice = text;
    clearTimeout(this.noticeTimer);
    this.noticeTimer = setTimeout(() => { this.notice = ''; }, 9000);
  }

  ask(title: string, text: string, yes: string): Promise<boolean> {
    return new Promise((resolve) => {
      this.question = { title, text, yes, answer: (ok) => { this.question = null; resolve(ok); } };
    });
  }

  go(id: string | null) {
    location.hash = id ?? '';
  }

  private async show(id: string | null) {
    await this.flush();
    if (id === (this.open?.rec.id ?? null)) return;
    const rec = id ? await store.get(id) : undefined;
    this.selected = null;
    this.cursor = null;
    if (!rec) {
      this.open = null;
      return;
    }
    const log = parseLog(rec.raw);
    const all = { from: log.t[0], to: Math.max(log.t[log.t.length - 1], log.t[0] + 0.1) };
    this.history = new History(rec.labels);
    this.sync();
    this.win = { from: all.from, to: Math.min(all.to, all.from + 60) };
    this.open = { rec, title: titleOf(rec.name), log, det: detect(log), all };
    scrollTo(0, 0);
  }

  // Editing

  private sync() {
    this.labels = this.history.current;
    this.canUndo = this.history.canUndo;
    this.canRedo = this.history.canRedo;
  }

  private saveSoon() {
    clearTimeout(this.saveTimer);
    this.saveTimer = setTimeout(() => void this.flush(), SAVE_AFTER_MS);
  }

  /** Shown but neither saved nor undoable: for the time of a drag. */
  preview(l: Labels) { this.labels = l; }

  /** Edits in a row with the same key, such as typing, are undone together. */
  edit(l: Labels, key?: string) {
    this.history.push(l, key);
    this.sync();
    this.saveSoon();
  }

  undo() { this.history.undo(); this.sync(); this.saveSoon(); }
  redo() { this.history.redo(); this.sync(); this.saveSoon(); }

  private async flush() {
    if (this.saveTimer === undefined || !this.open) return;
    clearTimeout(this.saveTimer);
    this.saveTimer = undefined;
    const rec = { ...this.open.rec, labels: this.history.current };
    try {
      await store.saveLabels(rec.id, rec.labels);
    } catch {
      this.say('Die Änderung konnte nicht gespeichert werden. Ist der Speicher voll?');
      return;
    }
    const entry = toEntry(rec, this.settings.target);
    this.entries = this.entries.map((e) => (e.id === rec.id ? entry : e));
  }

  async reset() {
    const { open } = this;
    if (!open || !(await this.ask('Zurück zum Vorschlag?', 'Deine Abschnitte, Namen und korrigierten Züge werden durch die automatische Erkennung ersetzt. Du kannst das rückgängig machen, solange die Aufnahme geöffnet ist.', 'Zurücksetzen'))) return;
    this.edit(propose(open.det, open.all.from, open.all.to, this.labels.poolLength));
    this.selected = null;
  }

  /** The open recording with its latest labels. */
  get snapshot(): StoredRecording { return { ...this.open!.rec, labels: this.labels }; }

  // Stored data

  async saveSettings(patch: Partial<Settings>) {
    this.settings = { ...this.settings, ...patch };
    await store.saveSettings(this.settings);
  }

  async setTarget(target: Target | null) {
    await this.flush();
    await this.saveSettings({ target });
    await this.refresh();
  }

  async setDate(ids: string[], date: string) {
    await this.flush();
    await store.setDate(ids, date);
    await this.refresh();
    if (this.open && ids.includes(this.open.rec.id)) this.open = { ...this.open, rec: { ...this.open.rec, date, dateEstimated: false } };
  }

  async removeOpen() {
    const { open } = this;
    if (!open || !(await this.ask(`${open.title} löschen?`, 'Die Aufnahme und deine Beschriftung werden aus diesem Browser gelöscht. Das lässt sich nicht rückgängig machen.', 'Endgültig löschen'))) return;
    clearTimeout(this.saveTimer);
    this.saveTimer = undefined;
    await store.remove(open.rec.id);
    this.go(null);
    await this.refresh();
  }

  /** Stores recordings that belong together. Returns how many were new; checks that all can be read back. */
  async addRecordings(files: { name: string; raw: string }[]): Promise<{ added: number; known: number; bad: string[] }> {
    const options = { date: new Date().toISOString(), dateEstimated: true, transferId: crypto.randomUUID() };
    const result = { added: 0, known: 0, bad: [] as string[] };
    for (const { name, raw } of files) {
      try {
        const { recording, isNew } = await store.add(raw, name, options);
        if ((await store.get(recording.id))?.raw !== raw) throw new Error('not stored');
        result[isNew ? 'added' : 'known']++;
      } catch (e) {
        result.bad.push(`${name} ${e instanceof LogError ? LOG_ERROR[e.code] : 'konnte nicht gespeichert werden'}`);
      }
    }
    if (result.added) void navigator.storage?.persist?.();
    await this.refresh();
    return result;
  }

  async openFiles(files: Iterable<File>) {
    const plain: { name: string; raw: string }[] = [];
    const messages: string[] = [];
    for (const file of files) {
      const raw = await readText(file);
      if (raw.trimStart().startsWith('{')) messages.push(await this.openJson(file.name, raw));
      else {
        const parts = splitDump(raw);
        plain.push(...(parts.length ? parts : [{ name: file.name, raw }]));
      }
    }
    if (plain.length) {
      const { added, known, bad } = await this.addRecordings(plain);
      if (added) messages.push(added === 1 ? '1 Aufnahme geladen.' : `${added} Aufnahmen geladen.`);
      if (known) messages.push(known === 1 ? '1 Aufnahme war schon vorhanden.' : `${known} Aufnahmen waren schon vorhanden.`);
      messages.push(...bad.map((b) => `${b}.`));
    }
    this.say(messages.join(' '));
  }

  private async openJson(name: string, json: string): Promise<string> {
    try {
      const { raw, name: recName, ...rest } = readShare(json);
      const { isNew } = await store.add(raw, recName, { ...rest, transferId: crypto.randomUUID() });
      await this.refresh();
      return isNew ? `${titleOf(recName)} mit Beschriftung geladen.` : `${titleOf(recName)} war schon vorhanden. Deine eigene Beschriftung bleibt.`;
    } catch (e) {
      if (e instanceof ShareError && e.code === 'version') return `${name} stammt aus einer neueren Version der App.`;
    }
    try {
      const n = await store.importAll(json);
      await this.refresh();
      return n ? `Sicherung geladen: ${n} ${n === 1 ? 'Aufnahme' : 'Aufnahmen'} ergänzt.` : 'Sicherung geladen: Es war schon alles vorhanden.';
    } catch {
      return `${name} ist keine Datei dieser App oder beschädigt.`;
    }
  }

  async backup(): Promise<string> {
    await this.flush();
    return store.exportAll();
  }
}

export const app = new AppState();
