// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { fmtDuration, fmtNumber } from './format';
import type { PulseStats } from './watch';
import type { KpiResult, Kpis, Reason, Target } from './metrics';

const REASON: Record<Reason, string> = {
  'no-lengths': 'keine ganze Bahn', 'no-pool': 'Beckenlänge fehlt', 'no-target': 'kein Ziel',
  'too-few-lengths': 'ab 3 Bahnen', 'no-strokes': 'keine Züge',
};

/** From this share of the swim time on, a route counts as complete. */
export const WHOLE = 0.95;

export interface Tile { key: string; label: string; value: string; unit: string; help: string }

/** The ten tiles of a recording. */
export function tilesOf({ values: v, reasons, gps, coverage }: KpiResult, target: Target | null, pulse: PulseStats | null): Tile[] {
  const tile = (key: keyof Kpis, label: string, unit: string, help: string, text: (x: number) => string): Tile => {
    const x = v[key];
    const reason = reasons[key];
    return { key, label, help, value: x === null ? '–' : text(x), unit: x === null && reason ? REASON[reason] : unit };
  };
  const n = (digits: number) => (x: number) => fmtNumber(x, digits);
  const above = v.aboveTarget ? `, ${fmtNumber(v.aboveTarget * 100)} % darüber` : '';
  const rough = ' Hier aus der GPS-Route geschätzt, also nur ungefähr.';
  const by = gps ? ' (GPS)' : '';
  return [
    tile('swimTime', 'Schwimmzeit', '', 'Alle Schwimmabschnitte zusammen, ohne Pausen.', fmtDuration),
    tile('distance', 'Strecke', !gps ? 'm' : coverage < WHOLE ? `m (GPS, ${fmtNumber(coverage * 100)} % der Zeit)` : 'm (GPS)', gps ? `Weg in den Schwimmabschnitten.${rough}` : 'Anzahl der ganzen Bahnen mal Beckenlänge. Teilstücke zählen nicht mit.', n(0)),
    tile('spm', 'Zugfrequenz', 'pro min', 'Züge pro Minute Schwimmzeit. Ein Zug ist ein voller Zyklus, also beide Arme.', n(0)),
    tile('strokesPerLength', 'Züge pro Bahn', '', 'Durchschnitt über alle ganzen Bahnen.', n(1)),
    tile('distancePerStroke', 'Weg pro Zug', `m${by}`, gps ? `Strecke geteilt durch Züge.${rough}` : 'Beckenlänge geteilt durch Züge pro Bahn. Abstoß und Gleiten sind enthalten, der echte Weg ist also etwas kürzer.', n(2)),
    tile('pace100', 'Tempo', `pro 100 m${by}`, `Zeit für 100 Meter, ohne Pausen.${gps ? rough : ''}`, fmtDuration),
    tile('swolf', 'SWOLF', '', 'Sekunden plus Züge für eine Bahn. Weniger heißt meist: effizienter. Nur mit derselben Beckenlänge vergleichbar.', n(0)),
    tile('inTarget', 'Im Zielbereich', `%${above}`,
      target ? `Anteil der Zeit mit höchstens ${target.spm + target.tolerance} Zügen pro Minute (Ziel ${target.spm}, Toleranz ${target.tolerance}).`
        : 'Anteil der Zeit, in der deine Zugfrequenz höchstens beim Ziel plus Toleranz lag.', (x) => fmtNumber(x * 100)),
    tile('drift', 'Ermüdung', 'pro min', 'Zugfrequenz im letzten Drittel der Bahnen minus erstes Drittel. Plus heißt: am Ende schneller gezogen.', (x) => (x >= 0.5 ? '+' : '') + fmtNumber(x)),
    { key: 'pulse', label: 'Puls', value: fmtNumber(pulse?.mean ?? null), unit: pulse ? `Ø, max. ${fmtNumber(pulse.max)}` : 'ohne Uhr',
      help: 'Durchschnitt und höchster Wert in den Schwimmabschnitten, gemessen von deiner Uhr oder deinem Band am Handgelenk. „Uhr oder Route hinzufügen“ holt ihn dazu.' },
  ];
}

export const GOOGLE_ERROR = {
  script: 'Die Anmeldung von Google ließ sich nicht laden. Bist du online? Ein Werbeblocker kann sie auch aufhalten.',
  popup: 'Das Anmeldefenster wurde geschlossen oder vom Browser blockiert. Versuche es noch einmal.',
  denied: 'Google hat den Zugriff nicht erlaubt. Ist dein Konto im Google-Projekt als Testnutzer eingetragen?',
  scope: 'Es fehlt eine Erlaubnis. Setze im Fenster von Google alle Häkchen.',
  refused: 'Google hat die Route abgelehnt. Google meldet dazu:',
  route: 'Google hat zu diesem Training keine Route geliefert. Wahrscheinlich wurde kein GPS aufgezeichnet.',
  expired: 'Die Anmeldung ist abgelaufen. Verbinde dich noch einmal.',
  network: 'Google ist gerade nicht erreichbar. Bist du online?',
  api: 'Google hat die Anfrage nicht beantwortet. Versuche es später noch einmal.',
} as const;

export const LOG_ERROR = {
  empty: 'enthält keine Messwerte', columns: 'ist keine Aufnahme vom Stick', number: 'enthält unlesbare Werte',
} as const;

export const STICK_ERROR = {
  silent: 'Keine Aufnahmen gefunden, oder der Stick antwortet nicht. Ist er eingeschaltet und das Kabel ein Datenkabel?',
  recording: 'Auf dem Stick läuft gerade eine Aufnahme. Halte die große Taste 2 Sekunden, um sie zu beenden, und versuche es noch einmal.',
  interrupted: 'Die Übertragung wurde abgebrochen. Es wurde nichts gespeichert, auf dem Stick ist noch alles da. Stecke das Kabel neu ein und versuche es noch einmal.',
  mismatch: 'Bei der Übertragung gingen Daten verloren. Es wurde nichts gespeichert, auf dem Stick ist noch alles da. Versuche es noch einmal.',
  'plan-silent': 'Der Stick hat nicht geantwortet. Ist er eingeschaltet, das Kabel ein Datenkabel und die aktuelle Pacer-Firmware darauf?',
  refused: 'Der Stick konnte das Programm nicht lesen. Passt seine Firmware zu dieser App?',
  changed: 'Auf dem Stick sind andere Aufnahmen als eben. Er wurde nicht geleert. Lade zuerst noch einmal.',
} as const;

export const PLAN_ERROR = {
  ...STICK_ERROR,
  interrupted: 'Die Verbindung wurde unterbrochen. Stecke das Kabel neu ein und lade das Programm noch einmal.',
} as const;

export const CLEAR_ERROR = {
  ...STICK_ERROR,
  interrupted: 'Der Stick hat das Leeren nicht bestätigt. Deine Aufnahmen sind in der App gespeichert. Lade noch einmal, um zu sehen, was noch auf dem Stick ist.',
} as const;
