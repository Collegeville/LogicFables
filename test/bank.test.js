'use strict';
// Every answer is checked by truth tables or by listing every case. These tests rebuild the bank (needs python3), so
// every puzzle is checked again, and confirm the committed file matches; then they check the
// bank's shape, the first-edition pin and the published-site build.
const test = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync, mkdtempSync, rmSync } = require('node:fs');
const { join } = require('node:path');
const { tmpdir } = require('node:os');
const Fables = require('../fables-core/fables.js');
const { build, check, TEMPLATES } = require('../tools/build-bank.js');
const { buildSite, loadBank } = require('../tools/build-site.js');

// A version is metadata, not content: pins of published puzzles leave it out.
const unversioned = (list) => list.map(({ puzzleVersion, ...p }) => p);
const committed = loadBank();
const all = [...committed.daily, ...committed.unlimited];

test('the committed bank is exactly what the builder makes, every answer checked again', () => {
  assert.deepEqual(committed, JSON.parse(JSON.stringify(build().bank)));
});

test('the bank passes the core checks, with 13 weeks, the three days before launch held for later weeks, and at least 100 Unlimited', () => {
  assert.deepEqual(Fables.validateBank(committed), { ok: true, errors: [] });
  assert.equal(committed.daily.length, 91, '13 weeks, the three pre-launch puzzles held');
  assert.equal(committed.daily[0].date, '2026-12-10', 'daily puzzles start on launch day, a Thursday');
  assert.equal(Fables.weekday(committed.daily[4].date), 1, 'the first full week starts on a Monday');
  assert.ok(committed.unlimited.length >= 100);
});

// The first edition is published: players have records, streaks and links against it. Extending
// the bank must leave every one of those puzzles exactly as it was, IDs and serials included.
test('extending the bank never changes a puzzle that already exists', () => {
  const v1 = JSON.parse(readFileSync(join(__dirname, 'fixtures', 'bank-v1.json'), 'utf8'));
  assert.deepEqual(unversioned(committed.daily.slice(0, v1.daily.length)), v1.daily);
  assert.deepEqual(unversioned(committed.unlimited.slice(0, v1.unlimited.length)), v1.unlimited);
});

test('every puzzle has four different choices, an answer, a moral, and an explanation that names each wrong choice', () => {
  for (const p of all) {
    assert.ok(p.title && p.prompt && p.moral && p.explanation, `${p.id} is missing text`);
    assert.equal(p.choices.length, 4, p.id);
    assert.equal(new Set(p.choices).size, 4, `${p.id} has two choices alike`);
    assert.ok(Number.isInteger(p.answer) && p.answer >= 0 && p.answer < 4, `${p.id} answer out of range`);
    p.choices.forEach((c, i) => {
      if (i === p.answer) return;
      const named = c.includes(':') ? `“${c}”: ` : `${c}: `;
      assert.ok(p.explanation.includes(named), `${p.id} doesn't say which mistake gives ${c}`);
    });
  }
});

test('a template comes back in the daily track only after four weeks, no two puzzles are alike, and every concept appears', () => {
  const lastWeek = new Map();
  committed.daily.forEach((p, i) => {
    const week = Math.floor((Fables.dayNumber(p.date) - Fables.dayNumber('2026-12-07')) / 7);
    if (!p.capstone && lastWeek.has(p.template)) assert.ok(week - lastWeek.get(p.template) > 4, `${p.id}: ${p.template} repeats too soon`);
    lastWeek.set(p.template, week);
  });
  const fingerprints = all.map((p) => JSON.stringify([p.prompt, [...p.choices].sort()]));
  assert.equal(new Set(fingerprints).size, fingerprints.length, 'two puzzles are alike');
  const concepts = ['logic', 'counting', 'sums', 'pigeonhole', 'sets', 'induction', 'graphs'];
  for (const c of concepts) {
    assert.ok(committed.daily.some((p) => p.concept === c), `no daily ${c} puzzle`);
    for (const level of [1, 2, 3]) {
      if (TEMPLATES.some((t) => t.concept === c && t.level === level)) assert.ok(committed.unlimited.some((p) => p.concept === c && p.level === level), `no Unlimited ${c} at level ${level}`);
    }
  }
  assert.ok(committed.daily.filter((p) => p.capstone).every((p) => p.concept === 'mixed'), 'Sunday capstones mix ideas');
});

// The checker must catch a template whose answer is wrong: feed it puzzles with planted errors.
test('the checker rejects a wrong answer, a wrong choice that is right, and two choices that mean the same', () => {
  const py = (code) => require('node:child_process').execFileSync('python3', ['-I', '-c', [
    'import sys', `sys.path.insert(0, ${JSON.stringify(join(__dirname, '..', 'tools'))})`, 'import check as C', code,
  ].join('\n')]).toString().trim();
  const base = "d = {'params': {'statement': 'imp(p, q)'}, 'right': ('If not Q, then not P', 'imp(not q, not p)'), 'wrongs': [('If Q, then P', 'imp(q, p)', 'converse.'), ('P and Q', 'p and q', 'too strong.'), ('If not P, then Q', 'imp(not p, q)', 'half negated.')]}";
  assert.equal(py(`${base}\nprint(C.problems('contrapositive', d))`), '[]');
  assert.match(py(`${base}\nd['right'] = ('If Q, then P', 'imp(q, p)'); d['wrongs'][0] = ('If not Q, then not P', 'imp(not q, not p)', 'x.')\nprint(C.problems('contrapositive', d))`), /right answer disagrees with the check/);
  assert.match(py(`${base}\nd['wrongs'][2] = ('Not P, or Q', '(not p) or q', 'x.')\nprint(C.problems('contrapositive', d))`), /a wrong choice is actually right/);
  assert.match(py(`${base}\nd['wrongs'][2] = ('If not P, then not Q', 'imp(not p, not q)', 'x.')\nprint(C.problems('contrapositive', d))`), /two choices mean the same/);
  assert.match(py("print(C.problems('subsets', {'params': {'n': 4}, 'right': ('15', 15), 'wrongs': [('16', 16, 'x.'), ('8', 8, 'x.'), ('4', 4, 'x.')]}))"), /right answer disagrees/);
  assert.equal(typeof check, 'function');
});

test('the published site holds only daily puzzles through today', () => {
  const out = mkdtempSync(join(tmpdir(), 'logicfables-'));
  try {
    const tenth = Fables.addDays(committed.firstDay, 9);
    const r = buildSite(tenth, out);
    assert.equal(r.daily, 10);
    const sandbox = {};
    new Function('window', readFileSync(join(out, 'puzzles', 'bank.js'), 'utf8'))(sandbox);
    assert.equal(sandbox.LOGICFABLES_BANK.daily.at(-1).date, tenth);
    assert.equal(sandbox.LOGICFABLES_BANK.unlimited.length, committed.unlimited.length);
    assert.ok(readFileSync(join(out, 'index.html'), 'utf8').includes('LogicFables'));
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

test('the vendored core matches its VERSION', () => {
  assert.equal(Fables.VERSION, readFileSync(join(__dirname, '..', 'fables-core', 'VERSION'), 'utf8').trim());
});
