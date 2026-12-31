// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { describe, expect, test } from 'vitest';
import { LogError, parseLog, poolLength, resolveMode } from '../src/lib/log';

const HEAD = 't_ms,ax,ay,az,gx,gy,gz,temp_c';
const ROW = (t: number) => `${t},0.1,0.2,0.98,12.5,-3,4,29.5`;

function codeOf(text: string): string {
  try {
    parseLog(text);
  } catch (e) {
    if (e instanceof LogError) return e.code;
    throw e;
  }
  return 'no error';
}

describe('parseLog', () => {
  test('reads tag, time in seconds and all columns', () => {
    const r = parseLog(`# tag=50m\n${HEAD}\n${ROW(1500)}\n${ROW(1520)}\n`);
    expect(r.tag).toBe('50m');
    expect([...r.t]).toEqual([1.5, 1.52]);
    expect(r.gx[0]).toBe(12.5);
    expect(r.az[1]).toBe(0.98);
    expect(r.temp[1]).toBe(29.5);
  });

  test('skips dump markers, blank lines and other comments', () => {
    const r = parseLog(`--- FILE swim_001_25m.csv (99 bytes) ---\n# tag=25m\n# note\n\n${HEAD}\n${ROW(0)}\n\n--- END swim_001_25m.csv ---\n`);
    expect(r.t.length).toBe(1);
    expect(r.tag).toBe('25m');
  });

  test('accepts Windows line ends and a byte order mark', () => {
    expect(parseLog(`\uFEFF# tag=ow\r\n${HEAD}\r\n${ROW(0)}\r\n`).tag).toBe('ow');
  });

  test('has no tag when the file has none', () => {
    expect(parseLog(`${HEAD}\n${ROW(0)}`).tag).toBeNull();
  });

  test('drops a truncated last line, also one cut inside the last number', () => {
    expect(parseLog(`${HEAD}\n${ROW(0)}\n20,0.1,0.2`).t.length).toBe(1);
    expect(parseLog(`${HEAD}\n${ROW(0)}\n20,0.1,0.2,1,2,3,4,`).t.length).toBe(1);
  });

  test('names what is wrong', () => {
    expect(codeOf('')).toBe('empty');
    expect(codeOf(`# tag=25m\n${HEAD}\n`)).toBe('empty');
    expect(codeOf(`t_ms,ax,ay,az,gy,gz,temp_c\n0,1,1,1,1,1,1`)).toBe('columns');
    expect(codeOf('hello\nworld')).toBe('columns');
    expect(codeOf(`${HEAD}\n0,0,0,0,abc,0,0,0\n${ROW(20)}`)).toBe('number');
    expect(codeOf(`${HEAD}\n0,0,0\n${ROW(20)}`)).toBe('number');
  });
});

test('pool length and mode follow the tag', () => {
  expect([poolLength('25m'), poolLength('50m'), poolLength('ow'), poolLength(null)]).toEqual([25, 50, null, null]);
  expect(['ow', 'openwater', 'open_water', 'OW'].map(resolveMode)).toEqual(Array(4).fill('openwater'));
  expect([resolveMode('25m'), resolveMode(null), resolveMode('x')]).toEqual(['pool', 'pool', 'pool']);
});

test('a failed temperature reading does not spoil the recording', () => {
  const r = parseLog(`${HEAD}\n0,0,0,1,2,3,4,nan\n${ROW(20)}`);
  expect(r.t.length).toBe(2);
  expect(r.temp[0]).toBeNaN();
  expect(codeOf(`${HEAD}\n0,0,0,1,nan,3,4,20\n${ROW(20)}`)).toBe('number');
});
