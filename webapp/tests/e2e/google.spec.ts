// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test, type Page } from '@playwright/test';

const LAPS = join(import.meta.dirname, '../fixtures/swim_001_25m.csv'); // swims at 3-23, 28-48, 53-73, 78-98 s
const START = Date.parse('2026-08-26T16:00:00Z');
const at = (s: number) => new Date(START + s * 1000).toISOString();
const list = (page: Page) => page.getByRole('navigation', { name: 'Aufnahmen' });
const tile = (page: Page, name: string) => page.locator('.tile').filter({ has: page.getByText(name, { exact: true }) }).locator('strong');

/** Google's sign-in script and Health API with one swim of 10 minutes and a bike ride. */
async function google(page: Page, { denied = false, status = 200, tcx = '', routeError = '', gps = false } = {}) {
  await page.route('https://accounts.google.com/gsi/client', (r) => r.fulfill({ contentType: 'text/javascript', body: `
    window.google = { accounts: { oauth2: {
      initTokenClient: (o) => ({ requestAccessToken: () => setTimeout(() => {
        (window.scopes ??= []).push(o.scope);
        if (o.client_id !== 'test-client') throw new Error('client id');
        o.callback(${denied ? "{ error: 'access_denied' }" : "{ access_token: 'secret-token', expires_in: 3599 }"});
      }) }),
      hasGrantedAllScopes: () => true } } };` }));
  const dataSource = { platform: 'FITBIT', device: { displayName: 'Fitbit Air' } };
  await page.route('https://health.googleapis.com/**', (r) => {
    const url = r.request().url();
    if (url.includes('exportExerciseTcx') && routeError) return r.fulfill({ status: 400, json: { error: { message: routeError } }, headers: { 'access-control-allow-origin': '*' } });
    if (url.includes('exportExerciseTcx')) {
      // Like the real one: the download variant may not be read by a page.
      return url.includes('alt=media') ? r.abort() : r.fulfill({ json: { tcxData: tcx }, headers: { 'access-control-allow-origin': '*' } });
    }
    if (status !== 200) return r.fulfill({ status, json: {}, headers: { 'access-control-allow-origin': '*' } });
    const exercise = (exerciseType: string, id: string) => ({ name: `users/1/dataTypes/exercise/dataPoints/${id}`, dataSource,
      exercise: { exerciseType, interval: { startTime: at(0), endTime: at(600) }, metricsSummary: {}, ...(gps ? { exerciseMetadata: { hasGps: true } } : {}) } });
    // Resting 100, swimming 150
    const lengths = [[40, 75], [120, 160], [203, 223], [228, 248], [253, 273], [278, 298], [400, 450]];
    const dataPoints = url.includes('/exercise/') ? [exercise('SWIMMING_OPEN_WATER', 'a1'), exercise('BIKING', 'b2')]
      : url.includes('/heart-rate/') ? Array.from({ length: 600 }, (_, s) => ({ dataSource, heartRate: { beatsPerMinute: lengths.some(([a, b]) => s >= a && s < b) ? '150' : '100', sampleTime: { physicalTime: at(s) } } }))
        : lengths.map(([a, b]) => ({ dataSource, swimLengthsData: { interval: { startTime: at(a), endTime: at(b) }, strokeCount: '12' } }));
    return r.fulfill({ json: { dataPoints }, headers: { 'access-control-allow-origin': '*' } });
  });
}
async function fetchSwims(page: Page) {
  await page.getByRole('button', { name: 'Von Google holen' }).first().click();
  const dialog = page.getByRole('dialog', { name: 'Schwimmtrainings von Google' });
  await dialog.getByRole('button', { name: 'Mit Google verbinden' }).click();
  await expect(dialog).toContainText('1 Schwimmtraining gefunden');
  await dialog.getByLabel('Schwimmart').selectOption('Brust');
  await dialog.getByRole('button', { name: '1 holen' }).click();
  await expect(dialog).toHaveCount(0);
}
async function attach(page: Page, csv = LAPS, name = /Aufnahme 1/, swim = /Freiwasser um 18:00/) {
  await page.getByTestId('file-input').setInputFiles(csv);
  await list(page).getByRole('button', { name }).click();
  await page.getByRole('button', { name: 'Uhr oder Route hinzufügen' }).click();
  await page.getByRole('dialog').getByRole('button', { name: swim }).click();
}

test.beforeEach(({ page }) => {
  page.on('pageerror', (e) => { throw e; });
  page.on('console', (m) => { if (/Content Security Policy/.test(m.text())) throw new Error(m.text()); });
});

test('Google is not contacted before the user connects', async ({ page }) => {
  const outside: string[] = [];
  page.on('request', (r) => { if (!/^(http:\/\/localhost:4174|blob:|data:)/.test(r.url())) outside.push(r.url()); });
  await google(page);
  await page.goto('/');
  await page.getByRole('button', { name: 'Von Google holen' }).first().click();
  await expect(page.getByRole('dialog')).toContainText('Die App darf nur lesen');
  expect(outside).toEqual([]);
});

test('swims are fetched once, shown with their heart rate and kept', async ({ page }) => {
  await google(page);
  await page.goto('/');
  await fetchSwims(page);
  await list(page).getByRole('button', { name: /Freiwasser um 18:00/ }).click();
  await expect(tile(page, 'Bahnen laut Uhr')).toHaveText('7');
  await expect(tile(page, 'Puls im Schnitt')).toContainText('150');
  expect(await page.evaluate(() => JSON.stringify({ ...localStorage, ...sessionStorage }))).not.toContain('secret-token');
  await expect(page.getByRole('cell', { name: 'Brust' })).toHaveCount(7);
  await page.getByLabel('Schwimmart').selectOption('Kraul');
  await page.waitForTimeout(200);
  await page.reload();
  await expect(page.getByRole('cell', { name: 'Kraul' })).toHaveCount(7);
  await expect(page.getByRole('heading', { name: 'Freiwasser um 18:00' })).toBeVisible();

  await page.getByRole('button', { name: 'Von Google holen' }).first().click();
  await page.getByRole('button', { name: 'Mit Google verbinden' }).click();
  await expect(page.getByRole('dialog')).toContainText('schon in der App');
  await expect(page.getByRole('button', { name: '0 holen' })).toBeDisabled();
  await page.getByRole('dialog').getByRole('button', { name: 'Schließen', exact: true }).last().click();
  await page.getByRole('button', { name: 'Aus der App löschen' }).click();
  await page.getByRole('dialog').getByRole('button', { name: 'Aus der App löschen' }).click();
  await expect(list(page).getByRole('button', { name: /Freiwasser/ })).toHaveCount(0);
});

test('heart rate is lined up with a recording, can be moved and is kept', async ({ page }) => {
  await google(page);
  await page.goto('/');
  await fetchSwims(page);
  await attach(page);
  const slider = page.getByRole('slider', { name: 'Beginn der Aufnahme im Training' });
  await expect(page.getByRole('status')).toContainText('nach den Pausen ausgerichtet');
  expect(Math.abs(Number(await slider.inputValue()) - 200)).toBeLessThanOrEqual(1);
  await expect(page.getByRole('main')).toContainText('Mittwoch, 26. August');
  await expect(tile(page, 'Puls')).toContainText(/14\d|150/);
  await expect(page.getByRole('list', { name: 'Abschnitte' })).toContainText('Puls');

  const track = page.locator('[data-track=pulse]');
  await track.evaluate((e) => e.scrollIntoView({ block: 'center' }));
  const box = (await track.boundingBox())!;
  await page.mouse.move(box.x + 300, box.y + 40);
  await page.mouse.down();
  await page.mouse.move(box.x + 200, box.y + 40, { steps: 4 });
  await page.mouse.up();
  const moved = 200 + (100 / box.width) * 60; // the visible minute; to the left means later in the training
  expect(Math.abs(Number(await slider.inputValue()) - moved)).toBeLessThanOrEqual(2);
  await expect(page.locator('.cursor')).toHaveCount(0);
  await slider.press('ArrowRight');
  const kept = await slider.inputValue();
  await page.waitForTimeout(200);
  await page.reload();
  expect(await slider.inputValue()).toBe(kept);

  await page.getByRole('button', { name: 'Automatisch anpassen' }).click();
  await expect.poll(async () => Math.abs(Number(await slider.inputValue()) - 200)).toBeLessThanOrEqual(1);
  await page.getByRole('button', { name: 'Entfernen', exact: true }).click();
  await expect(tile(page, 'Puls')).toContainText('ohne Uhr');
  await expect(track).toHaveCount(0);
});

test('heart rate leaves the app only when ticked', async ({ page }) => {
  await google(page);
  await page.goto('/');
  await fetchSwims(page);
  await attach(page);
  for (const tick of [false, true]) {
    await page.getByRole('button', { name: 'Teilen', exact: true }).click();
    const box = page.getByRole('checkbox', { name: /Auch meinen Puls/ });
    await expect(box).not.toBeChecked();
    if (tick) await box.check();
    const [d] = await Promise.all([page.waitForEvent('download'), page.getByRole('dialog').getByRole('button', { name: 'Datei speichern' }).click()]);
    expect(readFileSync(await d.path(), 'utf8').includes('"bpm"')).toBe(tick);
  }
});

test('a short recording does not shorten the swim it belongs to', async ({ page }) => {
  await google(page);
  await page.goto('/');
  await fetchSwims(page);
  await page.getByRole('button', { name: 'Alle', exact: true }).click();
  await expect(tile(page, 'Schwimmzeit')).toContainText('3:25');
  await attach(page);
  await expect(page.getByRole('status')).toContainText('nach den Pausen ausgerichtet');
  await page.goto('/#');
  await expect(tile(page, 'Schwimmzeit')).toContainText('3:25');
  await expect(tile(page, 'Zugfrequenz')).not.toContainText('–');
});

test('report, picture and table have the heart rate only when ticked', async ({ page }) => {
  await google(page);
  await page.addInitScript(() => {
    const seen = { printed: [] as string[], drawn: [] as string[] };
    Object.assign(window, { seen });
    window.print = () => { seen.printed.push(document.querySelector('[data-testid=report]')!.textContent!); dispatchEvent(new Event('afterprint')); };
    const draw = CanvasRenderingContext2D.prototype.fillText;
    CanvasRenderingContext2D.prototype.fillText = function (text: string, ...at: [number, number, number?]) {
      if (!this.canvas.isConnected) seen.drawn.push(text);
      draw.call(this, text, ...at);
    };
  });
  await page.goto('/');
  await fetchSwims(page);
  await attach(page);
  const seen = () => page.evaluate(() => (window as unknown as { seen: { printed: string[]; drawn: string[] } }).seen);
  const box = page.getByRole('checkbox', { name: 'Mit meinem Puls' });
  const choose = async (name: RegExp, tick: boolean) => {
    await page.getByRole('button', { name: 'Exportieren' }).click();
    await expect(box).not.toBeChecked();
    if (tick) await box.check();
    await page.getByRole('button', { name }).click();
  };
  for (const tick of [false, true]) {
    await choose(/Bericht als PDF/, tick);
    await expect.poll(async () => (await seen()).printed.length).toBe(tick ? 2 : 1);
    expect((await seen()).printed.at(-1)!.includes('Puls')).toBe(tick);
    await expect(page.getByTestId('report')).not.toContainText('Puls'); // printing with the browser's own menu
    await Promise.all([page.waitForEvent('download'), choose(/Bild/, tick)]);
    expect((await seen()).drawn.includes('Puls')).toBe(tick);
    const [csv] = await Promise.all([page.waitForEvent('download'), choose(/Tabelle für Excel/, tick)]);
    expect(readFileSync(await csv.path(), 'utf8').includes('Puls')).toBe(tick);
  }
});

test('failures are explained and nothing is stored', async ({ page }) => {
  await google(page, { denied: true });
  await page.goto('/');
  await page.getByRole('button', { name: 'Von Google holen' }).first().click();
  await page.getByRole('button', { name: 'Mit Google verbinden' }).click();
  await expect(page.getByRole('alert')).toContainText('Testnutzer');
  await page.unrouteAll();
  await google(page, { status: 401 });
  await page.reload();
  await page.getByRole('button', { name: 'Von Google holen' }).first().click();
  await page.getByRole('button', { name: 'Mit Google verbinden' }).click();
  await expect(page.getByRole('alert')).toContainText('abgelaufen');
  await expect(list(page).getByRole('button')).toHaveCount(0);
});

/** 1 m per second to the north, at a made-up place in the open sea. */
const TCX = `<Track>${Array.from({ length: 600 }, (_, s) => `<Trackpoint><Time>${at(s)}</Time><Position><LatitudeDegrees>${10 + s / 111195}</LatitudeDegrees><LongitudeDegrees>-30</LongitudeDegrees></Position></Trackpoint>`).join('')}</Track>`;

test('the route is fetched on request only, gives a distance and stays private', async ({ page }) => {
  await google(page, { gps: true, tcx: TCX });
  await page.goto('/');
  await fetchSwims(page);
  expect(await page.evaluate(() => (window as any).scopes.join())).not.toContain('location');
  await list(page).getByRole('button', { name: /Freiwasser um 18:00/ }).click();
  await expect(tile(page, 'Strecke laut GPS')).toHaveCount(0);
  await page.getByRole('button', { name: 'Route von Google holen' }).click();
  await expect(tile(page, 'Strecke laut GPS')).toContainText(/5[89]\d/);
  expect(await page.evaluate(() => (window as any).scopes.at(-1))).toContain('location');

  await attach(page, join(import.meta.dirname, '../fixtures/swim_003_ow.csv'), /Aufnahme 3/);
  await expect(tile(page, 'Strecke')).toContainText(/(5[5-9]|6[0-5]) m \(GPS\)/); // about 60 s at 1 m/s
  await expect(page.getByTestId('route')).toContainText('der Teil mit dem Stick');
  await page.getByRole('button', { name: 'Teilen', exact: true }).click();
  await expect(page.getByRole('checkbox', { name: /wo ich geschwommen bin/ })).not.toBeChecked();
  await page.getByRole('checkbox', { name: /Auch meinen Puls/ }).check();
  const [d] = await Promise.all([page.waitForEvent('download'), page.getByRole('dialog').getByRole('button', { name: 'Datei speichern' }).click()]);
  expect(readFileSync(await d.path(), 'utf8')).not.toMatch(/"lat"|"route"/);

  await page.getByRole('button', { name: 'Route löschen' }).click();
  await page.getByRole('dialog').getByRole('button', { name: 'Route löschen' }).click();
  await expect(tile(page, 'Strecke')).toContainText('–');
  await list(page).getByRole('button', { name: /Freiwasser um 18:00/ }).click();
  await expect(page.getByRole('button', { name: 'Route von Google holen' })).toBeVisible(); // gone everywhere
});

test('a swim without GPS says so', async ({ page }) => {
  await google(page, { gps: true, tcx: '<Track></Track>' });
  await page.goto('/');
  await fetchSwims(page);
  await list(page).getByRole('button', { name: /Freiwasser um 18:00/ }).click();
  await page.getByRole('button', { name: 'Route von Google holen' }).click();
  await expect(page.getByRole('alert')).toContainText('kein GPS aufgezeichnet');
});

test('the user chooses period, swims and what to fetch', async ({ page }) => {
  await google(page, { gps: true, tcx: TCX });
  const asked: string[] = [];
  page.on('request', (r) => { if (r.url().includes('health.googleapis.com')) asked.push(decodeURIComponent(r.url()).replaceAll('+', ' ')); });
  await page.goto('/');
  await page.getByRole('button', { name: 'Von Google holen' }).first().click();
  const dialog = page.getByRole('dialog', { name: 'Schwimmtrainings von Google' });
  await dialog.getByLabel('Zeitraum').selectOption('Von … bis …');
  await dialog.getByLabel('Von', { exact: true }).fill('2026-08-31');
  await dialog.getByLabel('Bis', { exact: true }).fill('2026-06-01');
  await expect(dialog.getByRole('button', { name: 'Mit Google verbinden' })).toBeDisabled();
  await dialog.getByLabel('Von', { exact: true }).fill('2026-06-01');
  await dialog.getByLabel('Bis', { exact: true }).fill('2026-08-31');
  await dialog.getByRole('button', { name: 'Mit Google verbinden' }).click();
  await expect(dialog.getByRole('button', { name: '1 holen' })).toBeEnabled();
  expect(asked[0]).toContain('>= "2026-06-01" AND exercise.interval.civil_start_time < "2026-09-01"');

  await dialog.getByLabel(/^Wo/).selectOption('Becken');
  await expect(dialog).toContainText('Kein Training passt');
  await expect(dialog.getByRole('button', { name: '0 holen' })).toBeDisabled();
  await dialog.getByLabel(/^Wo/).selectOption('Freiwasser');
  await dialog.getByRole('checkbox', { name: 'Puls' }).uncheck();
  await dialog.getByRole('checkbox', { name: /Route/ }).check();
  await dialog.getByRole('button', { name: '1 holen' }).click();
  await expect(dialog).toHaveCount(0);
  expect(asked.some((u) => u.includes('/heart-rate/'))).toBe(false);
  await list(page).getByRole('button', { name: /Freiwasser um 18:00/ }).click();
  await expect(tile(page, 'Strecke laut GPS')).toContainText(/5[89]\d/);
  await expect(tile(page, 'Bahnen laut Uhr')).toHaveText('7');
  await page.getByLabel('Schwimmart').selectOption('Brust');

  // Once more for the heart rate: the rest stays
  await page.getByRole('button', { name: 'Von Google holen' }).first().click();
  await dialog.getByRole('button', { name: 'Suchen' }).click();
  await dialog.getByRole('checkbox', { name: /schon in der App/ }).check();
  await dialog.getByRole('button', { name: 'Alle auswählen' }).click();
  await dialog.getByRole('button', { name: '1 holen' }).click();
  await expect(tile(page, 'Puls im Schnitt')).toContainText('150');
  await expect(tile(page, 'Strecke laut GPS')).toContainText(/5[89]\d/);
  await expect(page.getByLabel('Schwimmart')).toHaveValue('brust');
});

test('a refused route is not taken for missing GPS', async ({ page }) => {
  await google(page, { gps: true, routeError: 'Made-up reason.' });
  await page.goto('/');
  await fetchSwims(page);
  await list(page).getByRole('button', { name: /Freiwasser um 18:00/ }).click();
  await page.getByRole('button', { name: 'Route von Google holen' }).click();
  await expect(page.getByRole('alert')).toContainText('abgelehnt');
  await expect(page.getByRole('alert')).toContainText('400: Made-up reason.');
});

/** The same way as TCX, recorded by a phone from a minute before to a minute after the swim. */
const GPX = { name: 'boje.gpx', mimeType: 'application/gpx+xml', buffer: Buffer.from(`<?xml version="1.0"?><gpx><trk><trkseg>${Array.from({ length: 721 }, (_, i) => `<trkpt lat="${10 + (i - 60) / 111195}" lon="-30"><time>${at(i - 60)}</time></trkpt>`).join('')}</trkseg></trk></gpx>`) };

test('a GPX file joins the swim of the same time', async ({ page }) => {
  await google(page);
  await page.goto('/');
  await fetchSwims(page);
  await list(page).getByRole('button', { name: /Freiwasser um 18:00/ }).click();
  await expect(page.getByRole('button', { name: 'Route von Google holen' })).toHaveCount(0); // Google knows of no GPS
  const [chooser] = await Promise.all([page.waitForEvent('filechooser'), page.getByRole('button', { name: 'GPX-Datei öffnen' }).click()]);
  await chooser.setFiles(GPX);
  await expect(page.getByRole('status')).toContainText('Route zum Training');
  await expect(tile(page, 'Strecke laut GPS')).toContainText(/5[89]\d/);
  await expect(list(page).getByRole('button', { name: /Freiwasser/ })).toHaveCount(1);
});

test('a GPX file works without any watch, also for a recording of the stick', async ({ page }) => {
  await page.goto('/');
  await page.getByTestId('file-input').setInputFiles(GPX);
  await expect(page.getByRole('status')).toContainText('als neues Training geladen');
  await attach(page, join(import.meta.dirname, '../fixtures/swim_003_ow.csv'), /Aufnahme 3/, /Freiwasser um 17:59/);
  await expect(tile(page, 'Strecke')).toContainText('m (GPS)');
  await expect(page.getByTestId('route')).toContainText('der Teil mit dem Stick');
  await expect(page.getByRole('status')).toContainText('Training hinzugefügt');
  await page.getByTestId('file-input').setInputFiles({ ...GPX, name: 'leer.gpx', buffer: Buffer.from('<gpx></gpx>') });
  await expect(page.getByRole('status')).toContainText('leer.gpx enthält keine Route mit Uhrzeiten');
});

// Found by the review before merging

const gpxFrom = (from: number, name: string, seconds = 600) => ({ ...GPX, name, buffer: Buffer.from(`<gpx>${Array.from({ length: seconds + 1 }, (_, i) => `<trkpt lat="${10 + i / 111195}" lon="-30"><time>${at(from + i)}</time></trkpt>`).join('')}</gpx>`) });
const DAY = 86_400;
/** What the database holds. */
const stored = (page: Page) => page.evaluate(() => new Promise<any>((resolve) => {
  const open = indexedDB.open('swim-pacer');
  open.onsuccess = () => {
    const tx = open.result.transaction(['workouts', 'recordings']);
    const [w, r] = [tx.objectStore('workouts').getAll(), tx.objectStore('recordings').getAll()];
    tx.oncomplete = () => {
      open.result.close();
      resolve({ swims: Object.fromEntries(w.result.map((x: any) => [x.id, { kind: x.kind, route: x.route?.t.length ?? 0 }])),
        recordings: r.result.map((x: any) => ({ date: x.date, estimated: x.dateEstimated, pulse: x.watch?.workout.pulse.t.length })) });
    };
  };
}));
async function searchAgain(page: Page) {
  await page.getByRole('button', { name: 'Von Google holen' }).first().click();
  const dialog = page.getByRole('dialog', { name: 'Schwimmtrainings von Google' });
  await dialog.getByRole('button', { name: /^(Suchen|Mit Google verbinden)$/ }).click();
  return dialog;
}

test('deleting a route after the back button hits the swim that was asked about', async ({ page }) => {
  await page.goto('/');
  await page.getByTestId('file-input').setInputFiles([gpxFrom(0, 'a.gpx'), gpxFrom(DAY, 'b.gpx')]);
  const items = list(page).getByRole('button', { name: /Freiwasser/ });
  await items.nth(0).click();
  await expect(page.getByTestId('route')).toBeVisible();
  const other = page.url().split('#')[1];
  await items.nth(1).click();
  await expect.poll(() => page.url()).not.toContain(other);
  const asked = page.url().split('#')[1];
  await page.getByRole('button', { name: 'Route löschen' }).click();
  await page.goBack();
  await expect.poll(() => page.url()).toContain(other);
  await page.getByRole('dialog').getByRole('button', { name: 'Route löschen' }).click();
  await expect.poll(async () => (await stored(page)).swims[asked].route).toBe(0);
  expect((await stored(page)).swims[other].route).toBe(601);
});

test('taking a swim off gives the recording its old date back', async ({ page }) => {
  await google(page);
  await page.goto('/');
  await fetchSwims(page);
  await page.getByTestId('file-input').setInputFiles(LAPS);
  await expect(list(page).getByRole('button', { name: /Aufnahme 1/ })).toBeVisible();
  const [before] = (await stored(page)).recordings;
  await attach(page);
  await expect.poll(async () => (await stored(page)).recordings[0].estimated).toBe(false);
  await page.getByRole('button', { name: 'Entfernen', exact: true }).click();
  await expect.poll(async () => (await stored(page)).recordings[0]).toEqual(before);
});

test('a tab that lost control writes nothing more and is up to date when it gets it back', async ({ page, context }) => {
  await google(page);
  await page.goto('/');
  await fetchSwims(page);
  await list(page).getByRole('button', { name: /Freiwasser/ }).click();
  let release = () => {};
  const gate = new Promise<void>((r) => { release = r; });
  await page.route('https://health.googleapis.com/**heart-rate**', async (r) => { await gate; await r.fallback(); });
  const dialog = await searchAgain(page);
  await dialog.getByRole('checkbox', { name: /schon in der App/ }).check();
  await dialog.getByRole('button', { name: 'Alle auswählen' }).click();
  await dialog.getByLabel('Schwimmart').selectOption('Delfin');
  await dialog.getByRole('button', { name: '1 holen' }).click();

  const two = await context.newPage();
  await two.goto(page.url());
  await two.getByRole('button', { name: 'Hier weiterarbeiten' }).click();
  await two.getByLabel('Schwimmart').selectOption('Kraul');
  await expect.poll(async () => (await stored(two)).swims['uhr-a1'].kind).toBe('kraul');
  release();
  await two.waitForTimeout(800);
  expect((await stored(two)).swims['uhr-a1'].kind).toBe('kraul');
  await page.getByRole('button', { name: 'Hier weiterarbeiten' }).click();
  await expect(page.getByLabel('Schwimmart')).toHaveValue('kraul');
});

test('an old version in another tab is named as the reason for waiting', async ({ page, context }) => {
  await context.route('**/old.html', (r) => r.fulfill({ contentType: 'text/html', body: '<p>old</p>' }));
  await page.goto('/old.html');
  await page.evaluate(() => new Promise<void>((resolve) => {
    const open = indexedDB.open('swim-pacer', 1);
    open.onupgradeneeded = () => { open.result.createObjectStore('recordings', { keyPath: 'id' }); open.result.createObjectStore('settings'); };
    open.onsuccess = () => { (window as any).keep = open.result; resolve(); };
  }));
  const two = await context.newPage();
  await two.goto('/');
  await expect(two.getByRole('main')).toContainText('Schließe die anderen Tabs');
  await page.close();
  await expect(two.getByRole('main')).toContainText('Willkommen');
});

test('a GPX file loaded first gives the swim its route and is not counted twice', async ({ page }) => {
  await google(page);
  await page.goto('/');
  await page.getByTestId('file-input').setInputFiles(gpxFrom(0, 'a.gpx'));
  await expect(page.getByRole('status')).toContainText('als neues Training');
  await fetchSwims(page);
  expect((await stored(page)).swims['uhr-a1'].route).toBe(601);
  await page.getByRole('button', { name: 'Alle', exact: true }).click();
  await expect(tile(page, 'Strecke')).toContainText(/ca\. 5[89]\d/);
  await expect(page.getByRole('main')).toContainText('aus GPS-Routen geschätzt');
});

test('heart rate stays with the recording when the swim is fetched again without it', async ({ page }) => {
  await google(page);
  await page.goto('/');
  await fetchSwims(page);
  await attach(page);
  await list(page).getByRole('button', { name: /Freiwasser/ }).click();
  await page.getByRole('button', { name: 'Aus der App löschen' }).click();
  await page.getByRole('dialog').getByRole('button', { name: 'Aus der App löschen' }).click();
  await expect(list(page).getByRole('button', { name: /Freiwasser/ })).toHaveCount(0);
  for (const again of [false, true]) {
    const dialog = await searchAgain(page);
    if (again) {
      await dialog.getByRole('checkbox', { name: /schon in der App/ }).check();
      await dialog.getByRole('button', { name: 'Alle auswählen' }).click();
    }
    await dialog.getByRole('checkbox', { name: 'Puls' }).uncheck();
    await dialog.getByRole('button', { name: '1 holen' }).click();
    await expect(dialog).toHaveCount(0);
    expect((await stored(page)).recordings[0].pulse).toBe(600);
  }
});

test('a broken answer and a full disk are told apart', async ({ page }) => {
  await google(page);
  await page.goto('/');
  await fetchSwims(page);
  await list(page).getByRole('button', { name: /Freiwasser/ }).click();
  await page.evaluate(() => { IDBObjectStore.prototype.put = () => { throw new DOMException('full', 'QuotaExceededError'); }; });
  await page.getByLabel('Schwimmart').selectOption('Kraul');
  await expect(page.getByRole('status')).toContainText('Speicher voll');
  await expect(page.getByLabel('Schwimmart')).toHaveValue('brust');
  await page.route('https://health.googleapis.com/**', (r) => r.fulfill({ body: '{"dataPoints":[', headers: { 'access-control-allow-origin': '*' } }));
  await searchAgain(page);
  await expect(page.getByRole('alert')).toContainText('Google hat die Anfrage nicht beantwortet');
});
