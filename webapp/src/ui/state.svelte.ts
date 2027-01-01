// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/** What the app currently shows, and every action that changes stored data. */
import { readText } from '../adapters/files';
import { openStore, type Store } from '../adapters/store';
import type { Win } from '../draw/scale';
import { detect, type Detection } from '../lib/detect';
import { basisOf, titleOf, toEntry, workoutEntry, type Basis, type Entry, type Period, type SortBy } from '../lib/library';
import { LogError, parseLog, type Recording } from '../lib/log';
import type { Target } from '../lib/metrics';
import { canonical, DEFAULT_SETTINGS, type Settings, type StoredRecording } from '../lib/model';
import { countedTwice, GPX_PREFIX, joinGpx, parseGpx, withGpx, type Gpx } from '../lib/gpx';
import { History, isSwim, propose, strokesOf, type Kind, type Labels } from '../lib/sections';
import { readShare, ShareError } from '../lib/shareFile';
import { splitDump } from '../lib/stickProtocol';
import { LOG_ERROR } from '../lib/texts';
import { align, dateBy, dateWithout, ID_PREFIX, pulseOf, wayOf, type Watch, type Workout } from '../lib/watch';

export interface Open { rec: StoredRecording; title: string; log: Recording; det: Detection; all: Win }
export interface Question { title: string; text: string; yes: string; answer: (ok: boolean) => void }

export const NOT_STORED = 'konnte nicht gespeichert werden';
const FULL = 'Die Änderung konnte nicht gespeichert werden. Ist der Speicher voll?';
const SAVE_TYPING_AFTER_MS = 300;
const LOCK_WAIT_MS = 1000;
let store: Store;

/** Files without a single measurement hold nothing to lose. */
export interface Loaded { added: number; known: number; empty: string[]; bad: { name: string; raw: string; why: string }[] }

class AppState {
  ready = $state(false);
  failed = $state(false);
  /** An older version of the app in another tab keeps the database. */
  blocked = $state(false);
  /** Another tab is in charge; this one shows nothing it could overwrite. */
  elsewhere = $state(false);
  entries = $state.raw<Entry[]>([]);
  settings = $state.raw<Settings>(DEFAULT_SETTINGS);
  sort = $state<SortBy>('date');
  period = $state<Period>(30);
  now = $state.raw(new Date());
  notice = $state('');
  question = $state.raw<Question | null>(null);
  stickOpen = $state(false);
  googleOpen = $state(false);
  planOpen = $state(false);
  /** The report shows the heart rate; only while it is printed, and only if ticked. */
  reportPulse = $state(false);
  /** Swims of the watch. */
  workouts = $state.raw<Workout[]>([]);

  open = $state.raw<Open | null>(null);
  /** Shown instead of a recording. */
  swim = $state.raw<Workout | null>(null);
  current = $derived(this.open?.rec.id ?? this.swim?.id ?? null);
  labels = $state.raw<Labels>(propose({ strokes: [], turns: [], filtered: new Float64Array(), dt: 0.02 }, 0, 0, null));
  canUndo = $state(false);
  canRedo = $state(false);
  selected = $state<string | null>(null);
  cursor = $state<number | null>(null);
  win = $state.raw<Win>({ from: 0, to: 1 });
  strokes = $derived(this.open ? strokesOf(this.labels, this.open.det) : []);
  /** By GPS, without a pool. */
  way = $derived(wayOf(this.open?.rec.watch));
  pulse = $derived(pulseOf(this.open?.rec.watch, this.labels.sections.filter((s) => isSwim(s.kind))));

  private history = new History(this.labels);
  private unsaved = false;
  private basis = new Map<string, Basis>();
  private saveTimer: ReturnType<typeof setTimeout> | undefined;
  private noticeTimer: ReturnType<typeof setTimeout> | undefined;

  /** Two tabs would overwrite each other's labels, so only the holder of this lock works. */
  private lock(steal = false): Promise<boolean> {
    return new Promise((resolve) => {
      let mine = false;
      const options = steal ? { steal } : { signal: AbortSignal.timeout(LOCK_WAIT_MS) }; // a reload frees it with a delay
      navigator.locks.request('swim-pacer', options, () => {
        mine = true;
        resolve(true);
        return new Promise<never>(() => {});
      }).catch(() => {
        this.elsewhere = true;
        const old = store; // what still runs here must not overwrite the other tab's changes
        if (mine) void this.flush().finally(() => old?.close());
        resolve(false);
      });
    });
  }

  async takeOver() {
    this.elsewhere = false;
    this.ready = false;
    this.open = this.swim = null; // the other tab may have changed it
    this.unsaved = false;
    await this.lock(true);
    await this.load();
  }

  async start() {
    addEventListener('hashchange', () => void this.show(location.hash.slice(1) || null));
    document.addEventListener('visibilitychange', () => {
      this.now = new Date();
      void this.flush();
    });
    addEventListener('beforeunload', (e) => {
      if (!this.unsaved) return;
      void this.flush();
      e.preventDefault();
    });
    if (await this.lock()) await this.load();
  }

  private async load() {
    try {
      store = await openStore('swim-pacer', () => { this.blocked = true; });
      this.blocked = false;
      this.settings = await store.settings();
      await this.refresh();
      await this.show(location.hash.slice(1) || null);
    } catch {
      this.failed = true;
    }
    this.ready = true;
  }

  private async refresh() {
    this.now = new Date();
    const recordings = await store.list();
    this.workouts = await store.workouts();
    const attached = recordings.flatMap((r) => r.watch?.workout ?? []);
    this.entries = [...recordings.map((r) => this.entry(r)), ...this.workouts.map((w) => workoutEntry(w, countedTwice(w, this.workouts, attached)))];
  }

  private entry(r: StoredRecording): Entry {
    if (!this.basis.has(r.id)) this.basis.set(r.id, basisOf(r.raw));
    return toEntry(r, this.settings.target, this.basis.get(r.id));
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
    const { current } = this;
    if (this.elsewhere || id === current) return;
    if (!(await this.flush()) && !(await this.ask('Trotzdem wechseln?', 'Deine letzten Änderungen konnten nicht gespeichert werden und gehen dabei verloren.', 'Ohne Speichern wechseln'))) {
      history.replaceState(null, '', `#${current ?? ''}`);
      return;
    }
    this.unsaved = false;
    this.swim = (id?.startsWith(ID_PREFIX) && this.workouts.find((w) => w.id === id)) || null;
    const rec = id && !this.swim ? await store.get(id) : undefined;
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

  /** Shows the open recording again after its stored data changed. */
  private async reopen() {
    const id = this.open!.rec.id;
    this.open = null;
    await this.show(id);
  }

  // Editing

  private sync() {
    this.labels = this.history.current;
    this.canUndo = this.history.canUndo;
    this.canRedo = this.history.canRedo;
  }

  private changed(typing = false) {
    this.sync();
    this.unsaved = true;
    clearTimeout(this.saveTimer);
    if (typing) this.saveTimer = setTimeout(() => void this.flush(), SAVE_TYPING_AFTER_MS);
    else void this.flush();
  }

  /** Shown but neither saved nor undoable: for the time of a drag. */
  preview(l: Labels) { this.labels = l; }

  /** Edits in a row with the same key, such as typing, are undone together. */
  edit(l: Labels, key?: string) {
    if (l === this.history.current) return this.sync();
    this.history.push(l, key);
    this.changed(!!key);
  }

  undo() { this.history.undo(); this.changed(); }
  redo() { this.history.redo(); this.changed(); }

  /** Writes what is not saved yet; false if that failed. */
  private async flush(): Promise<boolean> {
    if (!this.unsaved || !this.open) return true;
    clearTimeout(this.saveTimer);
    const rec = { ...this.open.rec, labels: this.history.current };
    try {
      await store.saveLabels(rec.id, rec.labels);
    } catch {
      this.say(FULL);
      return false;
    }
    if (this.open?.rec.id === rec.id && this.history.current === rec.labels) this.unsaved = false;
    const entry = this.entry(rec);
    this.entries = this.entries.map((e) => (e.id === rec.id ? entry : e));
    return true;
  }

  async reset() {
    const { open } = this;
    if (!open || !(await this.ask('Zurück zum Vorschlag?', 'Deine Abschnitte, Namen und korrigierten Züge werden durch die automatische Erkennung ersetzt. Du kannst das rückgängig machen, solange die Aufnahme geöffnet ist.', 'Zurücksetzen'))) return;
    if (this.open?.rec.id !== open.rec.id) return; // left with the back button meanwhile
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

  // The watch

  async addWorkout(w: Workout) {
    await store.putWorkout(withGpx(w, this.workouts));
    void navigator.storage?.persist?.();
    await this.refresh();
  }

  /** Says so if the work fails, as when the disk is full. */
  async trySaving(work: () => Promise<void>): Promise<boolean> {
    try {
      await work();
      return true;
    } catch {
      this.say(FULL);
      return false;
    }
  }

  async setSwimKind(kind: Kind) {
    const { swim } = this;
    if (swim) await this.trySaving(() => this.changeWorkout(swim, { kind }));
  }

  /** Changes a swim in the list and in every recording it is attached to. */
  async changeWorkout({ id }: Workout, patch: Partial<Workout>) {
    const listed = this.workouts.find((w) => w.id === id);
    if (listed) await store.putWorkout({ ...listed, ...patch });
    if (this.swim?.id === id) this.swim = { ...this.swim, ...patch };
    for (const { id: rec, watch } of await store.list()) {
      if (watch?.workout.id === id) await store.setWatch(rec, { ...watch, workout: { ...watch.workout, ...patch } });
    }
    const { open } = this;
    const watch = open?.rec.watch;
    if (watch?.workout.id === id) this.open = { ...open!, rec: { ...open!.rec, watch: { ...watch, workout: { ...watch.workout, ...patch } } } };
    await this.refresh();
  }

  async removeSwim() {
    const { swim } = this;
    if (!swim || !(await this.ask('Training löschen?', swim.id.startsWith(GPX_PREFIX) ? 'Es wird nur aus dieser App gelöscht. Mit der GPX-Datei kannst du es wieder laden.' : 'Es wird nur aus dieser App gelöscht. In deinem Google-Konto bleibt es, und du kannst es wieder holen.', 'Aus der App löschen'))) return;
    if (!(await this.trySaving(() => store.removeWorkout(swim.id)))) return;
    if (this.swim?.id === swim.id) this.go(null);
    await this.refresh();
  }

  private proposeOffset(workout: Workout): number | null {
    const swims = this.labels.sections.filter((s) => isSwim(s.kind)).map((s): [number, number] => [s.start, s.end]);
    return align(swims, this.open!.all.to, workout);
  }

  private async setWatch(watch: Watch | undefined, save = true) {
    const { rec } = this.open!;
    const { date, dateEstimated } = rec;
    const before = rec.watch ? rec.watch.before : { date, dateEstimated };
    const next = watch && { ...watch, ...(before ? { before } : {}) };
    const dated = next ? { date: dateBy(next), dateEstimated: false } : dateWithout(rec);
    this.open = { ...this.open!, rec: { ...rec, watch: next, ...dated } };
    if (save && (await this.trySaving(() => store.setWatch(rec.id, next, dated)))) await this.refresh();
  }

  async attach(workout: Workout) {
    const offset = this.proposeOffset(workout);
    await this.setWatch({ workout, offset: offset ?? 0 });
    this.say(offset === null
      ? 'Training hinzugefügt. Die passende Stelle ließ sich nicht sicher bestimmen. Schiebe den Regler unter den Spuren zurecht.'
      : 'Training hinzugefügt und nach den Pausen ausgerichtet. Prüfe, ob es passt.');
  }

  async alignWatch() {
    const { watch } = this.open!.rec;
    const offset = watch ? this.proposeOffset(watch.workout) : null;
    if (offset === null) this.say('Die passende Stelle ließ sich nicht sicher bestimmen. Schiebe den Regler selbst zurecht.');
    else await this.setWatch({ ...watch!, offset });
  }

  /** Without save it is only shown, for the time of a drag. */
  moveWatch(offset: number, save = true) {
    const { rec: { watch }, all } = this.open!;
    if (watch) void this.setWatch({ ...watch, offset: Math.min(watch.workout.duration, Math.max(-Math.ceil(all.to), offset)) }, save);
  }

  detach() { return this.setWatch(undefined); }

  async removeOpen() {
    const { open } = this;
    if (!open || !(await this.ask(`${open.title} löschen?`, 'Die Aufnahme und deine Beschriftung werden aus diesem Browser gelöscht. Das lässt sich nicht rückgängig machen.', 'Endgültig löschen'))) return;
    clearTimeout(this.saveTimer);
    if (this.open?.rec.id === open.rec.id) {
      this.unsaved = false;
      this.go(null);
    }
    await store.remove(open.rec.id);
    await this.refresh();
  }

  /** Stores recordings that belong together. Returns how many were new; checks that all can be read back. */
  async addRecordings(files: { name: string; raw: string }[]): Promise<Loaded> {
    const options = { date: new Date().toISOString(), dateEstimated: true, transferId: crypto.randomUUID() };
    const result: Loaded = { added: 0, known: 0, empty: [], bad: [] };
    for (const { name, raw } of files) {
      try {
        const { recording, isNew } = await store.add(raw, name, options);
        const kept = (await store.get(recording.id))?.raw ?? '';
        if (canonical(kept) !== canonical(raw)) throw new Error('not stored');
        result[isNew ? 'added' : 'known']++;
      } catch (e) {
        if (e instanceof LogError && e.code === 'empty') result.empty.push(name);
        else result.bad.push({ name, raw, why: e instanceof LogError ? LOG_ERROR[e.code] : NOT_STORED });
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
      let raw: string;
      try {
        raw = await readText(file);
      } catch {
        messages.push(`${file.name} ließ sich nicht lesen.`); // for example a folder
        continue;
      }
      if (raw.trimStart().startsWith('{')) messages.push(await this.openJson(file.name, raw));
      else if (raw.trimStart().startsWith('<')) messages.push(await this.openGpx(file.name, raw));
      else {
        const parts = splitDump(raw);
        plain.push(...(parts.length ? parts : [{ name: file.name, raw }]));
      }
    }
    if (plain.length) {
      const { added, known, empty, bad } = await this.addRecordings(plain);
      if (added) messages.push(added === 1 ? '1 Aufnahme geladen.' : `${added} Aufnahmen geladen.`);
      if (known) messages.push(known === 1 ? '1 Aufnahme war schon vorhanden.' : `${known} Aufnahmen waren schon vorhanden.`);
      messages.push(...empty.map((name) => `${name} ${LOG_ERROR.empty}.`), ...bad.map((b) => `${b.name} ${b.why}.`));
    }
    this.say(messages.join(' '));
  }

  private async openGpx(name: string, xml: string): Promise<string> {
    const messages: string[] = [];
    for (const gpx of parseGpx(xml)) messages.push(await this.addGpx(name, gpx));
    return messages.join(' ') || `${name} enthält keine Route mit Uhrzeiten.`;
  }

  private async addGpx(name: string, gpx: Gpx): Promise<string> {
    const { workout, isNew } = joinGpx(gpx, this.workouts);
    try {
      await (isNew ? this.addWorkout(workout) : this.changeWorkout(workout, { route: workout.route }));
    } catch {
      return `${name} konnte nicht gespeichert werden. Ist der Speicher voll?`;
    }
    const { title, date } = workoutEntry(workout, false);
    const which = `${title}, ${date.toLocaleDateString('de-DE')}`;
    return isNew ? `Route als neues Training geladen: ${which}.` : `Route zum Training hinzugefügt: ${which}.`;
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
      await this.flush();
      const { added, restored, filled, kept, skipped } = await store.importAll(json);
      this.settings = await store.settings();
      await this.refresh();
      if (this.open) await this.reopen();
      const parts = [
        added && `${added} ${added === 1 ? 'Aufnahme' : 'Aufnahmen'} ergänzt`,
        restored && `bei ${restored} die Beschriftung zurückgeholt`,
        filled && `bei ${filled} Puls, Bahnen oder Route ergänzt`,
        kept && `bei ${kept} blieb deine jetzige Beschriftung, weil sie anders ist als in der Sicherung`,
        skipped && `${skipped} ${skipped === 1 ? 'beschädigtes Training' : 'beschädigte Trainings'} ausgelassen`,
      ].filter(Boolean);
      return `Sicherung geladen: ${parts.join(', ') || 'Es war schon alles vorhanden'}.`;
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
