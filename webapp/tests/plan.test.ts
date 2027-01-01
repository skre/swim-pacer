// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { expect, test } from 'vitest';
import { parseLog } from '../src/lib/log';
import { phaseResults, readPlan, spansOf, writePlan, type Phase } from '../src/lib/plan';

const HEAD = 't_ms,ax,ay,az,gx,gy,gz,temp_c';
const log = (notes: string) => parseLog(`# tag=25m\n${notes}${HEAD}\n0,0,0,1,0,0,0,20\n100000,0,0,1,0,0,0,20\n`);

test('a plan is written the way the stick reads it', () => {
  const plan: Phase[] = [{ spm: 26, mode: 'M', seconds: 300 }, { spm: 32, mode: 'D', seconds: 0 }, { spm: 30, mode: 'R', seconds: 90 }];
  expect(writePlan(plan)).toBe('26:M:300;32:D:0;30:R:90');
});

test('stored plans are checked', () => {
  const good = { spm: 26, mode: 'M', seconds: 300 };
  expect(readPlan([good])).toEqual([good]);
  for (const bad of [undefined, {}, [{ ...good, spm: 14 }], [{ ...good, spm: 30.5 }], [{ ...good, mode: 'X' }], [{ ...good, seconds: -1 }], [{ ...good, seconds: 36001 }], Array(13).fill(good)]) {
    expect(readPlan(bad)).toEqual([]);
  }
});

test('phases and cues are read from a recording', () => {
  const r = log('# phase t_ms=0 target_spm=26 mode=M\n# phase t_ms=40000 target_spm=32 mode=D\n# cue t_ms=51000 kind=slow\n# phase t_ms=90000 target_spm=0 mode=R\n');
  expect(r.tag).toBe('25m');
  expect(r.cues).toEqual([{ t: 51, kind: 'slow' }]);
  expect(spansOf(r)).toEqual([{ start: 0, end: 40, spm: 26, mode: 'M' }, { start: 40, end: 90, spm: 32, mode: 'D' }]);
});

test('recordings of the first pacer firmware still show their target', () => {
  const r = log('# target_spm=20\n# cue t_ms=7600\n');
  expect(spansOf(r)).toEqual([{ start: 0, end: 100, spm: 20, mode: 'D' }]);
  expect(r.cues).toEqual([{ t: 7.6, kind: 'fast' }]);
  expect(spansOf(log('# target_spm=0\n'))).toEqual([]);
  expect(spansOf(log(''))).toEqual([]);
});

test('each phase is compared with what was swum', () => {
  const r = log('# phase t_ms=0 target_spm=30 mode=D\n# phase t_ms=50000 target_spm=40 mode=M\n# cue t_ms=20000 kind=fast\n');
  const runs = [[{ t: 10, spm: 30 }, { t: 11.5, spm: 40 }, { t: 60, spm: 20 }]];
  const [first, second] = phaseResults(r, runs);
  expect(first).toMatchObject({ spm: 30, fast: 1, slow: 0 });
  expect(first.measured).toBeCloseTo(120 / 3.5); // two strokes in 2 s and 1.5 s
  expect(first.inTarget).toBeCloseTo(2 / 3.5);
  expect(second).toMatchObject({ measured: 20, inTarget: 0, fast: 0 });
  expect(phaseResults(r, [])[0]).toMatchObject({ measured: null, inTarget: null });
});
