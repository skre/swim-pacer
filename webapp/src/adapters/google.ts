// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/**
 * Reads swims from the user's Google account. Nothing is sent but the questions themselves, and
 * Google's sign-in script is loaded only when the user connects. The token stays in memory.
 */
import { averagePulse, isSwimPoint, outline, toWorkout, type DataPoint } from '../lib/googleHealth';
import type { GOOGLE_ERROR } from '../lib/texts';
import { startFilter, type Parts, type Pick, type Range } from '../lib/pick';
import { parseTcx, type Route } from '../lib/route';
import { ID_PREFIX, readWorkout, type Workout } from '../lib/watch';

export const CLIENT_ID: string = import.meta.env.VITE_GOOGLE_CLIENT_ID ?? '';
const SCRIPT = 'https://accounts.google.com/gsi/client';
const API = 'https://health.googleapis.com/v4/users/me/dataTypes';
const SCOPE = 'https://www.googleapis.com/auth/googlehealth.';
const SCOPES = [`${SCOPE}health_metrics_and_measurements.readonly`, `${SCOPE}activity_and_fitness.readonly`];
const PLACE_SCOPE = `${SCOPE}location.readonly`;

export class GoogleError extends Error {
  /** detail: what Google itself says */
  constructor(readonly code: keyof typeof GOOGLE_ERROR, readonly detail = '') {
    super(code);
    this.name = 'GoogleError';
  }
}

interface TokenAnswer { access_token?: string; expires_in?: number | string; error?: string }
interface SignIn {
  initTokenClient(o: { client_id: string; scope: string; callback(r: TokenAnswer): void; error_callback(e: { type: string }): void }): { requestAccessToken(): void };
  hasGrantedAllScopes(r: TokenAnswer, ...scopes: string[]): boolean;
}
declare global {
  interface Window { google?: { accounts: { oauth2: SignIn } } }
}

let token = '';
let until = 0;
let withPlace = false;
export const connected = () => Date.now() < until;

function loadScript(): Promise<SignIn> {
  if (window.google) return Promise.resolve(window.google.accounts.oauth2);
  return new Promise((resolve, reject) => {
    const s = document.createElement('script');
    s.src = SCRIPT;
    s.onload = () => (window.google ? resolve(window.google.accounts.oauth2) : reject(new GoogleError('script')));
    s.onerror = () => { s.remove(); reject(new GoogleError('script')); };
    document.head.append(s);
  });
}

/** Call from a click, or the browser blocks the window. The place is asked for only where it is needed. */
export async function connect(place = false): Promise<void> {
  if (connected() && (withPlace || !place)) return;
  const scopes = place ? [...SCOPES, PLACE_SCOPE] : SCOPES;
  const signIn = await loadScript();
  await new Promise<void>((resolve, reject) => {
    signIn.initTokenClient({
      client_id: CLIENT_ID, scope: scopes.join(' '),
      callback: (r) => {
        if (!r.access_token) return reject(new GoogleError('denied'));
        if (!signIn.hasGrantedAllScopes(r, ...scopes)) return reject(new GoogleError('scope'));
        token = r.access_token;
        withPlace = place;
        until = Date.now() + (Number(r.expires_in ?? 3600) - 60) * 1000;
        resolve();
      },
      error_callback: () => reject(new GoogleError('popup')),
    }).requestAccessToken();
  });
}

async function ask(path: string): Promise<Response> {
  let answer: Response;
  try {
    answer = await fetch(`${API}/${path}`, { headers: { Authorization: `Bearer ${token}` } });
  } catch {
    throw new GoogleError('network');
  }
  if (answer.status === 401) {
    until = 0;
    throw new GoogleError('expired');
  }
  if (answer.status === 403) throw new GoogleError('denied');
  return answer;
}

async function points(type: string, filter: string, pageSize: number, progress?: (n: number) => void): Promise<DataPoint[]> {
  const all: DataPoint[] = [];
  let pageToken = '';
  do {
    const query = new URLSearchParams({ filter, pageSize: String(pageSize), ...(pageToken ? { pageToken } : {}) });
    const answer = await ask(`${type}/dataPoints?${query}`);
    if (!answer.ok) throw new GoogleError('api');
    const page = (await answer.json().catch(() => { throw new GoogleError('api'); })) as { dataPoints?: DataPoint[]; nextPageToken?: string };
    all.push(...(page.dataPoints ?? []));
    progress?.(all.length);
    pageToken = page.nextPageToken ?? '';
  } while (pageToken);
  return all;
}

export interface Found extends Pick { point: DataPoint }

/** The swims of a period, newest first, without their details. */
export async function findSwims(range: Range, progress: (checked: number) => void): Promise<Found[]> {
  const all = await points('exercise', startFilter(range), 25, progress);
  return all.filter(isSwimPoint).map((point) => ({ point, outline: outline(point), bpm: averagePulse(point) }))
    .filter((f) => readWorkout(f.outline)) // for example one that ends when it starts
    .sort((a, b) => Date.parse(b.outline.start) - Date.parse(a.outline.start));
}

export async function loadSwim({ point }: Found, parts: Parts): Promise<Workout> {
  const { startTime, endTime } = point.exercise!.interval;
  const during = (field: string) => `${field} >= "${startTime}" AND ${field} < "${endTime}"`;
  const beats = !parts.pulse ? [] : await points('heart-rate', during('heart_rate.sample_time.physical_time'), 10000);
  const lengths = !parts.lengths ? [] : await points('swim-lengths-data', during('swim_lengths_data.interval.start_time'), 1000);
  return toWorkout(point, beats, lengths);
}

/** The way of one swim. Needs connect(true). Not with alt=media, as Google recommends: a page may not read that answer. */
export async function loadRoute(w: Workout): Promise<Route> {
  const answer = await ask(`exercise/dataPoints/${encodeURIComponent(w.id.slice(ID_PREFIX.length))}:exportExerciseTcx`);
  if (answer.status >= 500) throw new GoogleError('api');
  const { tcxData = '', error } = (await answer.json().catch(() => ({}))) as { tcxData?: string; error?: { message?: string } };
  if (!answer.ok) throw new GoogleError('refused', `${answer.status}: ${error?.message ?? 'ohne Begründung'}`);
  const route = parseTcx(tcxData, w.start);
  if (!route) throw new GoogleError('route');
  return route;
}
