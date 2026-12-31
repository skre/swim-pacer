// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

/**
 * Reads swims from the user's Google account. Nothing is sent but the questions themselves, and
 * Google's sign-in script is loaded only when the user connects. The token stays in memory.
 */
import { isSwimPoint, outline, toWorkout, type DataPoint } from '../lib/googleHealth';
import type { GOOGLE_ERROR } from '../lib/texts';
import type { Workout } from '../lib/watch';

export const CLIENT_ID: string = import.meta.env.VITE_GOOGLE_CLIENT_ID ?? '';
const SCRIPT = 'https://accounts.google.com/gsi/client';
const API = 'https://health.googleapis.com/v4/users/me/dataTypes';
const SCOPE = 'https://www.googleapis.com/auth/googlehealth.';
const SCOPES = [`${SCOPE}health_metrics_and_measurements.readonly`, `${SCOPE}activity_and_fitness.readonly`];
const SINCE = '2015-01-01';

export class GoogleError extends Error {
  constructor(readonly code: keyof typeof GOOGLE_ERROR) {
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

/** Call from a click, or the browser blocks the window. */
export async function connect(): Promise<void> {
  if (connected()) return;
  const signIn = await loadScript();
  await new Promise<void>((resolve, reject) => {
    signIn.initTokenClient({
      client_id: CLIENT_ID, scope: SCOPES.join(' '),
      callback: (r) => {
        if (!r.access_token) return reject(new GoogleError('denied'));
        if (!signIn.hasGrantedAllScopes(r, ...SCOPES)) return reject(new GoogleError('scope'));
        token = r.access_token;
        until = Date.now() + (Number(r.expires_in ?? 3600) - 60) * 1000;
        resolve();
      },
      error_callback: () => reject(new GoogleError('popup')),
    }).requestAccessToken();
  });
}

async function points(type: string, filter: string, pageSize: number, progress?: (n: number) => void): Promise<DataPoint[]> {
  const all: DataPoint[] = [];
  let pageToken = '';
  do {
    const query = new URLSearchParams({ filter, pageSize: String(pageSize), ...(pageToken ? { pageToken } : {}) });
    let answer: Response;
    try {
      answer = await fetch(`${API}/${type}/dataPoints?${query}`, { headers: { Authorization: `Bearer ${token}` } });
    } catch {
      throw new GoogleError('network');
    }
    if (answer.status === 401) until = 0;
    if (!answer.ok) throw new GoogleError(answer.status === 401 ? 'expired' : answer.status === 403 ? 'denied' : 'api');
    const page = (await answer.json()) as { dataPoints?: DataPoint[]; nextPageToken?: string };
    all.push(...(page.dataPoints ?? []));
    progress?.(all.length);
    pageToken = page.nextPageToken ?? '';
  } while (pageToken);
  return all;
}

export interface Found { point: DataPoint; outline: Workout }

/** All swims in the account, newest first, without their details. */
export async function findSwims(progress: (checked: number) => void): Promise<Found[]> {
  const all = await points('exercise', `exercise.interval.civil_start_time >= "${SINCE}"`, 25, progress);
  return all.filter(isSwimPoint).map((point) => ({ point, outline: outline(point) }))
    .sort((a, b) => Date.parse(b.outline.start) - Date.parse(a.outline.start));
}

export async function loadSwim({ point }: Found): Promise<Workout> {
  const { startTime, endTime } = point.exercise!.interval;
  const during = (field: string) => `${field} >= "${startTime}" AND ${field} < "${endTime}"`;
  const beats = await points('heart-rate', during('heart_rate.sample_time.physical_time'), 10000);
  const lengths = await points('swim-lengths-data', during('swim_lengths_data.interval.start_time'), 1000);
  return toWorkout(point, beats, lengths);
}
