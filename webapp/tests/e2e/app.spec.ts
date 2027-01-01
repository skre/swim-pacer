// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test, type Page } from '@playwright/test';

const FIX = join(import.meta.dirname, '../fixtures');
const file = (name: string) => join(FIX, name);
const LAPS = file('swim_001_25m.csv');
const FIFTY = file('swim_002_50m.csv');

const load = (page: Page, ...paths: string[]) => page.getByTestId('file-input').setInputFiles(paths);
const tile = (page: Page, name: string) => page.locator('.tile').filter({ has: page.getByText(name, { exact: true }) }).locator('strong');
const list = (page: Page) => page.getByRole('navigation', { name: 'Aufnahmen' });
const sections = (page: Page) => page.getByRole('list', { name: 'Abschnitte' }).getByRole('button');

async function openLaps(page: Page) {
  await page.goto('/');
  await load(page, LAPS);
  await list(page).getByRole('button', { name: /Aufnahme 1/ }).click();
  await expect(page.getByRole('heading', { name: 'Aufnahme 1' })).toBeVisible();
}

test.beforeEach(({ page }) => {
  page.on('pageerror', (e) => { throw e; });
  page.on('request', (r) => { if (!/^(http:\/\/localhost:4174|blob:|data:)/.test(r.url())) throw new Error(`Anfrage nach außen: ${r.url()}`); });
});

test('an empty app offers both ways to load', async ({ page }) => {
  await page.goto('/');
  const main = page.getByRole('main');
  await expect(main.getByRole('button', { name: 'Vom Stick laden' })).toBeVisible();
  await expect(main.getByRole('button', { name: 'Datei öffnen' })).toBeVisible();
});

test('files are listed by day, counted on the start page and kept', async ({ page }) => {
  await page.goto('/');
  await load(page, LAPS, FIFTY);
  await expect(list(page).getByText('Heute')).toBeVisible();
  await expect(list(page).getByRole('button', { name: /Aufnahme/ })).toHaveCount(2);
  await expect(list(page).getByText('Datum geschätzt').first()).toBeVisible();
  await expect(tile(page, 'Trainings')).toHaveText('1 Tag');
  await expect(tile(page, 'Strecke')).toContainText('150');
  await page.reload();
  await expect(list(page).getByRole('button', { name: /Aufnahme/ })).toHaveCount(2);
  await load(page, LAPS);
  await expect(page.getByRole('status')).toContainText('schon vorhanden');
  await expect(list(page).getByRole('button', { name: /Aufnahme/ })).toHaveCount(2);
});

test('a broken file is named and does not stop the others', async ({ page }) => {
  await page.goto('/');
  await page.getByTestId('file-input').setInputFiles([
    { name: 'urlaub.csv', mimeType: 'text/csv', buffer: Buffer.from('hallo\nwelt') }, { name: 'swim_001_25m.csv', mimeType: 'text/csv', buffer: readFileSync(LAPS) }]);
  await expect(page.getByRole('status')).toContainText('urlaub.csv');
  await expect(list(page).getByRole('button', { name: /Aufnahme 1/ })).toBeVisible();
});

test('a recording shows its KPIs, tracks and lengths', async ({ page }) => {
  await openLaps(page);
  await expect(page.locator('.tile')).toHaveCount(10);
  await expect(tile(page, 'Strecke')).toContainText('100');
  await expect(tile(page, 'Ermüdung')).toContainText('−');
  await expect(tile(page, 'Im Zielbereich')).toContainText('–');
  for (const name of ['Abschnitte', 'Kopfrollen', 'Zugfrequenz']) await expect(page.getByTestId('tracks').getByText(name, { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Bahnen vergleichen' }).click();
  await expect(page.getByTestId('compare').getByText(/^Abschnitt /)).toHaveCount(4);
  await page.reload();
  await expect(page.getByRole('heading', { name: 'Aufnahme 1' })).toBeVisible();
});

test('a target fills the target tile', async ({ page }) => {
  await openLaps(page);
  await page.getByRole('button', { name: 'Ziel festlegen' }).click();
  await page.getByRole('spinbutton', { name: 'Zugfrequenz' }).fill('38');
  await page.getByRole('button', { name: 'Speichern' }).click();
  await expect(tile(page, 'Im Zielbereich')).toHaveText(/\d+ %/);
});

test('correcting the date moves the whole transfer', async ({ page }) => {
  await page.goto('/');
  await load(page, LAPS, FIFTY);
  await list(page).getByRole('button', { name: /Aufnahme 1/ }).click();
  await page.getByRole('main').getByRole('button', { name: /Datum geschätzt/ }).click();
  await page.getByLabel('Datum', { exact: true }).fill('2026-03-14');
  await expect(page.getByLabel(/alle 2 Aufnahmen/)).toBeChecked();
  await page.getByRole('button', { name: 'Speichern' }).click();
  await expect(list(page).getByText('Samstag, 14. März')).toHaveCount(1);
  await expect(list(page).getByText('Heute')).toHaveCount(0);
  await expect(list(page).getByText('Datum geschätzt')).toHaveCount(0);
});

test('tracks can be shown and hidden, and that is kept', async ({ page }) => {
  await openLaps(page);
  await page.getByRole('button', { name: 'Spuren wählen' }).click();
  await page.getByRole('checkbox', { name: 'Temperatur' }).check();
  await page.getByRole('checkbox', { name: 'Zugfrequenz' }).uncheck();
  await page.waitForTimeout(200); // a reload in the same moment would cancel the write
  await page.reload();
  await expect(page.getByTestId('tracks').getByText('Temperatur', { exact: true })).toBeVisible();
  await expect(page.getByTestId('tracks').getByText('Zugfrequenz', { exact: true })).toHaveCount(0);
});

test('labels are kept after a reload', async ({ page }) => {
  await openLaps(page);
  await sections(page).nth(1).click();
  await page.getByRole('radio', { name: 'Brust' }).click();
  await page.getByLabel('Notiz').fill('locker; "leicht"');
  await expect(sections(page).nth(1)).toContainText('Brust');
  await page.waitForTimeout(600); // typing is saved after a short rest
  await page.reload();
  await expect(sections(page).nth(1)).toContainText('Brust');
  await sections(page).nth(1).click();
  await expect(page.getByLabel('Notiz')).toHaveValue('locker; "leicht"');
});

test('lengths, splitting, merging, undo and back to the proposal', async ({ page }) => {
  await openLaps(page);
  await sections(page).nth(1).click();
  await page.getByRole('button', { name: 'Eine Bahn mehr' }).click();
  await expect(tile(page, 'Strecke')).toContainText('125');
  await page.getByRole('button', { name: 'Hier trennen' }).click();
  await expect(sections(page)).toHaveCount(10);
  await page.keyboard.press('ControlOrMeta+z');
  await expect(sections(page)).toHaveCount(9);
  await page.keyboard.press('ControlOrMeta+Shift+z');
  await expect(sections(page)).toHaveCount(10);
  await page.getByRole('button', { name: 'Mit nächstem verbinden' }).click();
  await expect(sections(page)).toHaveCount(9);
  await page.getByRole('button', { name: 'Zurück zum Vorschlag' }).click();
  await page.getByRole('dialog').getByRole('button', { name: 'Zurücksetzen' }).click();
  await expect(tile(page, 'Strecke')).toContainText('100');
});

test('an edge moves by mouse and by keyboard', async ({ page }) => {
  await openLaps(page);
  await sections(page).nth(1).click();
  const edge = page.getByRole('slider', { name: 'Ende des Abschnitts' });
  const before = Number(await edge.getAttribute('aria-valuenow'));
  await edge.focus();
  await page.keyboard.press('ArrowRight');
  await expect(edge).toHaveAttribute('aria-valuenow', (before + 0.1).toFixed(1));
  const box = (await edge.boundingBox())!;
  await page.mouse.move(box.x + box.width / 2, box.y + 60);
  await page.mouse.down();
  await page.mouse.move(box.x - 60, box.y + 60, { steps: 4 });
  await page.mouse.up();
  expect(Number(await edge.getAttribute('aria-valuenow'))).toBeLessThan(before);
  await page.keyboard.press('ControlOrMeta+z');
  await expect(edge).toHaveAttribute('aria-valuenow', (before + 0.1).toFixed(1));
});

test('strokes can be removed and added', async ({ page }) => {
  await openLaps(page);
  await sections(page).nth(1).click();
  const count = async () => Number(/(\d+) Züge/.exec((await sections(page).nth(1).textContent())!)![1]);
  const before = await count();
  await page.getByRole('button', { name: 'Züge korrigieren' }).click();
  await page.getByRole('button', { name: /^Zug bei .* entfernen/ }).nth(2).click();
  expect(await count()).toBe(before - 1);
  await page.getByRole('button', { name: /^Zug bei .* wiederherstellen/ }).click();
  expect(await count()).toBe(before);
});

/** A stick on the other end of navigator.serial that follows the firmware's protocol. */
async function plugStick(page: Page, files: Record<string, string>, cutAt = 1e9) {
  await page.addInitScript(({ files, cutAt }) => {
    let out: ReadableStreamDefaultController<Uint8Array>;
    const enc = new TextEncoder();
    const say = (s: string) => { for (let i = 0; i < s.length; i += 4000) out.enqueue(enc.encode(s.slice(i, i + 4000))); };
    const names = () => Object.entries(files);
    const port = {
      readable: null as ReadableStream | null, writable: null as WritableStream | null,
      async open() {
        port.readable = new ReadableStream({ start: (c) => { out = c; } });
        port.writable = new WritableStream({
          write(chunk) {
            const cmd = new TextDecoder().decode(chunk).trim();
            if (cmd === 'LS') say(names().map(([n, c]) => `${n}\t${c.length} bytes\n`).join(''));
            if (cmd === 'DUMP') {
              const dump = names().map(([n, c]) => `--- FILE ${n} (${c.length} bytes) ---\n${c}\n--- END ${n} ---\n`).join('');
              say(dump.slice(0, cutAt));
              if (cutAt < dump.length) out.error(new Error('gone'));
            }
            if (cmd.startsWith('PLAN ')) { (window as any).plan = cmd; say(`${cmd}\r\n`); }
            if (cmd === 'CLEAR') { for (const n of Object.keys(files)) delete files[n]; (window as any).cleared = true; say('OK: LittleFS cleared.\r\n'); }
          },
        });
      },
      async setSignals() {}, async close() {}, addEventListener() {}, removeEventListener() {},
    };
    Object.defineProperty(navigator, 'serial', { value: { requestPort: async () => port, getPorts: async () => [] } });
  }, { files, cutAt });
}
/** As the firmware writes it: the header ends with CRLF. */
const text = (p: string) => readFileSync(p, 'utf8').replace('temp_c\n', 'temp_c\r\n');

test('recordings come from the stick, which can then be emptied', async ({ page }) => {
  await plugStick(page, { 'swim_001_25m.csv': text(LAPS), 'swim_002_50m.csv': text(FIFTY) });
  await page.goto('/');
  await page.getByRole('button', { name: 'Vom Stick laden' }).first().click();
  const dialog = page.getByRole('dialog');
  await dialog.getByRole('button', { name: 'Stick auswählen' }).click();
  await expect(dialog).toContainText('2 neue Aufnahmen');
  await expect(dialog).toContainText(/zu \d+ % voll/);
  await dialog.getByRole('button', { name: 'Stick leeren' }).click();
  expect(await page.evaluate(() => (window as any).cleared)).toBeUndefined();
  await page.getByRole('button', { name: 'Endgültig vom Stick löschen' }).click();
  await expect(dialog).toContainText('Der Stick ist jetzt leer');
  await dialog.getByRole('button', { name: 'Fertig' }).click();
  await expect(list(page).getByRole('button', { name: /Aufnahme/ })).toHaveCount(2);
});

test('a pulled cable stores nothing and offers no emptying', async ({ page }) => {
  await plugStick(page, { 'swim_001_25m.csv': text(LAPS), 'swim_002_50m.csv': text(FIFTY) }, text(LAPS).length + 5000);
  await page.goto('/');
  await page.getByRole('button', { name: 'Vom Stick laden' }).first().click();
  const dialog = page.getByRole('dialog');
  await dialog.getByRole('button', { name: 'Stick auswählen' }).click();
  await expect(dialog).toContainText('abgebrochen');
  await expect(dialog.getByRole('button', { name: 'Stick leeren' })).toHaveCount(0);
  await dialog.getByRole('button', { name: 'Schließen' }).click();
  await expect(list(page).getByRole('button', { name: /Aufnahme/ })).toHaveCount(0);
});

async function download(page: Page, act: () => Promise<void>) {
  const [d] = await Promise.all([page.waitForEvent('download'), act()]);
  return { name: d.suggestedFilename(), data: readFileSync(await d.path()) };
}

test('a shared file shows the same in another browser', async ({ page, browser }) => {
  await openLaps(page);
  await sections(page).nth(1).click();
  await page.getByRole('radio', { name: 'Rücken' }).click();
  await page.getByRole('button', { name: 'Teilen', exact: true }).click();
  const shared = await download(page, () => page.getByRole('dialog').getByRole('button', { name: 'Datei speichern' }).click());
  const other = await (await browser.newContext()).newPage();
  await other.goto('http://localhost:4174/');
  await other.getByTestId('file-input').setInputFiles({ name: shared.name, mimeType: 'application/json', buffer: shared.data });
  await list(other).getByRole('button', { name: /Aufnahme 1/ }).click();
  await expect(sections(other).nth(1)).toContainText('Rücken');
  await expect(tile(other, 'Zugfrequenz')).toHaveText((await tile(page, 'Zugfrequenz').textContent())!);
});

test('table, picture and backup are saved', async ({ page }) => {
  await openLaps(page);
  const open = () => page.getByRole('button', { name: 'Exportieren' }).click();
  await open();
  const csv = await download(page, () => page.getByRole('button', { name: /Tabelle für Excel/ }).click());
  expect(csv.name).toBe('Aufnahme 1.csv');
  expect(csv.data.toString('utf8').split('\r\n').length).toBe(11);
  await open();
  const png = await download(page, () => page.getByRole('button', { name: /Bild/ }).click());
  expect(png.data.length).toBeGreaterThan(40_000);
  const backup = await download(page, () => page.getByRole('button', { name: 'Alles sichern' }).click());
  expect(JSON.parse(backup.data.toString()).recordings.length).toBe(1);
});

test('the printed report has everything but buttons', async ({ page }) => {
  await openLaps(page);
  await page.emulateMedia({ media: 'print' });
  const report = page.getByTestId('report');
  await expect(report.getByRole('heading', { name: 'Aufnahme 1' })).toBeVisible();
  await expect(report.locator('canvas')).toBeVisible();
  await expect(report.locator('tbody tr')).toHaveCount(9);
  expect(await page.getByRole('button').count()).toBe(0);
  expect((await page.pdf({ format: 'A4' })).toString('latin1').match(/\/Type \/Page\b/g)!.length).toBe(1);
});

test('a choice is kept even when the page is reloaded right away', async ({ page }) => {
  await openLaps(page);
  await sections(page).nth(1).click();
  await page.getByRole('radio', { name: 'Brust' }).click();
  await page.waitForTimeout(50);
  await page.reload();
  await expect(sections(page).nth(1)).toContainText('Brust');
});

test('only one tab works at a time', async ({ page, context }) => {
  await openLaps(page);
  const second = await context.newPage();
  await second.goto('/');
  await expect(second.getByText('schon in einem anderen Tab')).toBeVisible();
  await sections(page).nth(1).click();
  await page.getByRole('radio', { name: 'Brust' }).click();
  await second.getByRole('button', { name: 'Hier weiterarbeiten' }).click();
  await list(second).getByRole('button', { name: /Aufnahme 1/ }).click();
  await expect(sections(second).nth(1)).toContainText('Brust');
  await expect(page.getByText('schon in einem anderen Tab')).toBeVisible();
  await sections(second).nth(1).click();
  await second.getByRole('radio', { name: 'Delfin' }).click();
  await page.getByRole('button', { name: 'Hier weiterarbeiten' }).click();
  await expect(sections(page).nth(1)).toContainText('Delfin');
});

test('Escape cannot close the stick dialog during a transfer', async ({ page }) => {
  await plugStick(page, { 'swim_001_25m.csv': text(LAPS) });
  await page.goto('/');
  await page.getByRole('button', { name: 'Vom Stick laden' }).first().click();
  const dialog = page.getByRole('dialog');
  await dialog.getByRole('button', { name: 'Stick auswählen' }).click();
  await expect(dialog).toContainText('nicht abziehen');
  for (let i = 0; i < 4; i++) await page.keyboard.press('Escape');
  await expect(dialog).toContainText('1 neue Aufnahme');
  await page.keyboard.press('Escape');
  await expect(dialog).toHaveCount(0);
  await page.getByRole('button', { name: 'Vom Stick laden' }).first().click();
  await expect(dialog).toBeVisible();
});

test('empty and unreadable files do not keep the stick full', async ({ page }) => {
  await plugStick(page, { 'swim_001_25m.csv': text(LAPS), 'swim_002_25m.csv': '# tag=25m\n', 'swim_003_25m.csv': 'kaputt\nx\n' });
  await page.goto('/');
  await page.getByRole('button', { name: 'Vom Stick laden' }).first().click();
  const dialog = page.getByRole('dialog', { name: 'Vom Stick laden' });
  await dialog.getByRole('button', { name: 'Stick auswählen' }).click();
  await expect(dialog).toContainText('1 Datei ohne Messwerte');
  await expect(dialog).toContainText('swim_003_25m.csv');
  await expect(dialog.getByRole('button', { name: 'Stick leeren' })).toHaveCount(0);
  const raw = await download(page, () => dialog.getByRole('button', { name: 'Unlesbare Dateien sichern' }).click());
  expect(raw.data.toString()).toContain('kaputt');
  await dialog.getByRole('button', { name: 'Stick leeren' }).click();
  await page.getByRole('button', { name: 'Endgültig vom Stick löschen' }).click();
  await expect(dialog).toContainText('Der Stick ist jetzt leer');
});

test('a recording without strokes or with one sample opens', async ({ page }) => {
  await page.goto('/');
  const one = 't_ms,ax,ay,az,gx,gy,gz,temp_c\n0,0,0,1,0,0,0,nan\n';
  await page.getByTestId('file-input').setInputFiles([
    { name: 'eins.csv', mimeType: 'text/csv', buffer: Buffer.from(one) }, { name: 'still.csv', mimeType: 'text/csv', buffer: readFileSync(file('no_motion.csv')) }]);
  for (const name of ['eins', 'still']) {
    await list(page).getByRole('button', { name }).click();
    await expect(page.getByRole('heading', { name })).toBeVisible();
    if (name === 'eins') { await page.getByRole('button', { name: 'Spuren wählen' }).click(); await page.getByRole('checkbox', { name: 'Temperatur' }).check(); }
    await expect(tile(page, 'Zugfrequenz')).toContainText('–');
    await page.getByRole('button', { name: 'Bahnen vergleichen' }).click();
  }
});

test('a plan is written, sent to the stick and kept', async ({ page }) => {
  await plugStick(page, {});
  await page.goto('/');
  await page.getByRole('button', { name: 'Programm planen' }).click();
  const dialog = page.getByRole('dialog', { name: 'Schwimmprogramm' });
  await dialog.getByLabel('Züge pro Minute, Phase 2').fill('61');
  await expect(dialog.getByRole('button', { name: 'Auf den Stick laden' })).toBeDisabled();
  await dialog.getByLabel('Züge pro Minute, Phase 2').fill('34');
  await dialog.getByLabel('Minuten, Phase 2').fill('');
  await dialog.getByLabel('Phase 1 entfernen').click();
  await dialog.getByRole('button', { name: 'Phase hinzufügen' }).click();
  await dialog.getByLabel('Signal, Phase 3').selectOption('kein Signal');
  await dialog.getByLabel('Minuten, Phase 3').fill('1.5');
  await dialog.getByRole('button', { name: 'Auf den Stick laden' }).click();
  await expect(dialog).toContainText('Das Programm ist auf dem Stick');
  if (process.env.SHOT_DIR) await page.screenshot({ path: `${process.env.SHOT_DIR}/plan.png` });
  expect(await page.evaluate(() => (window as any).plan)).toBe('PLAN 34:D:0;24:M:300;24:R:90');
  await page.reload();
  await page.getByRole('button', { name: 'Programm planen' }).click();
  await expect(dialog.getByLabel('Minuten, Phase 3')).toHaveValue('1.5');
  await expect(dialog.getByLabel('Minuten, Phase 1')).toHaveValue('');
});

test('a recording of the pacer shows target and swum rate by phase', async ({ page }) => {
  await page.goto('/');
  const notes = '# phase t_ms=0 target_spm=26 mode=M\n# phase t_ms=40000 target_spm=40 mode=D\n# cue t_ms=50000 kind=fast\n';
  await page.getByTestId('file-input').setInputFiles({ name: 'swim_007_25m.csv', mimeType: 'text/csv', buffer: Buffer.from(notes + readFileSync(LAPS, 'utf8')) });
  await list(page).getByRole('button', { name: /Aufnahme 7/ }).click();
  const card = page.getByRole('region', { name: 'Vorgegebener Takt' });
  await expect(card.locator('tbody tr')).toHaveCount(2);
  await expect(card.locator('tbody tr').nth(1)).toContainText('1× zu schnell');
  if (process.env.SHOT_DIR) await page.screenshot({ path: `${process.env.SHOT_DIR}/phases.png`, fullPage: true });
});
