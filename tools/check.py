#!/usr/bin/env python3
"""The LogicFables checker: python3 -I tools/check.py < jobs.json > puzzles.json

Nothing in a puzzle is trusted until it is checked here. For every draw from tools/templates.py:

1. The right answer is worked out again, independently: statements by truth tables (or by every
   small world, for "all", "some" and "every … some"), counts by listing every case, sums by
   adding the terms, graphs by searching every network or walk. The template's answer must match.
2. Each wrong choice must be wrong: a statement must differ from the right one in some row or
   world, and a number or set must differ from the right one.
3. No two choices may be equal, in words or in meaning.

A draw that fails any check is thrown away and drawn again with the next seed. The counts of
rejected draws, by reason, come back with the puzzles.

Input:  {"seed": "...", "slots": [{"template": "demorgan", "label": "w0-1"}, ...]}
Output: {"puzzles": [...], "rejected": {"demorgan": {"reason": count}}}
Slots are made in order, and no two puzzles anywhere in one run may be alike.
"""
import functools
import itertools
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import templates as T  # noqa: E402

ATTEMPTS = 200
BOOLS = (True, False)


# ---------------------------------------------------------------- statements: truth tables and small worlds

def imp(p, q):
    return (not p) or q


def prop_signature(formula):
    """The truth table of a formula in p and q: its value on all four rows."""
    return tuple(bool(eval(formula, {'__builtins__': {}}, {'p': p, 'q': q, 'imp': imp})) for p, q in itertools.product(BOOLS, repeat=2))


QUANT = {
    'all': lambda w: all(w),
    'none': lambda w: not any(w),
    'some': lambda w: any(w),
    'notall': lambda w: not all(w),
    'exactly-one': lambda w: sum(w) == 1,
    'one-fails': lambda w: sum(w) == len(w) - 1,
}
WORLDS = list(itertools.product(BOOLS, repeat=3))  # three things, each with the property or not


def quant_signature(code):
    return tuple(QUANT[code](w) for w in WORLDS)


def relations():
    """Every relation between a set of 1 to 3 things and a set of 1 to 3 others."""
    for nx, ny in itertools.product(range(1, 4), repeat=2):
        cells = list(itertools.product(range(nx), range(ny)))
        for bits in itertools.product(BOOLS, repeat=len(cells)):
            yield nx, ny, {c for c, b in zip(cells, bits) if b}


REL = {
    'AE': lambda nx, ny, R: all(any((x, y) in R for y in range(ny)) for x in range(nx)),
    'EA': lambda nx, ny, R: any(all((x, y) in R for x in range(nx)) for y in range(ny)),
    'EA-not': lambda nx, ny, R: any(all((x, y) not in R for y in range(ny)) for x in range(nx)),
    'AA-not': lambda nx, ny, R: all((x, y) not in R for x in range(nx) for y in range(ny)),
    'AE-not': lambda nx, ny, R: all(any((x, y) not in R for y in range(ny)) for x in range(nx)),
    'EE': lambda nx, ny, R: any((x, y) in R for x in range(nx) for y in range(ny)),
}
ALL_RELATIONS = list(relations())


def rel_signature(f):
    return tuple(f(*rel) for rel in ALL_RELATIONS)


# ---------------------------------------------------------------- graphs, by search

def edges_of(n):
    return list(itertools.combinations(range(n), 2))


@functools.lru_cache(maxsize=None)
def regular_exists(n, d):
    """Is there a network on n points where every point has exactly d links? Tries every one."""
    for k in range(len(edges_of(n)) + 1):
        if 2 * k != n * d:
            continue
        for chosen in itertools.combinations(edges_of(n), k):
            if all(sum(v in e for e in chosen) == d for v in range(n)):
                return True
    return False


def is_connected(n, edges):
    seen, todo = {0}, [0]
    while todo:
        v = todo.pop()
        for a, b in edges:
            for x, y in ((a, b), (b, a)):
                if x == v and y not in seen:
                    seen.add(y)
                    todo.append(y)
    return len(seen) == n


def has_cycle(n, edges):
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for a, b in edges:
        ra, rb = find(a), find(b)
        if ra == rb:
            return True
        parent[ra] = rb
    return False


@functools.lru_cache(maxsize=None)
def tree_sizes(n):
    """The edge counts of every connected network on n points with no loop."""
    return frozenset(len(c) for k in range(len(edges_of(n)) + 1) for c in itertools.combinations(edges_of(n), k)
                     if is_connected(n, c) and not has_cycle(n, c))


def trail_starts(names, edges):
    """Every town from which some walk uses each road exactly once."""
    edges = [tuple(e) for e in edges]

    def walk(v, used):
        if len(used) == len(edges):
            return True
        for i, (a, b) in enumerate(edges):
            if i not in used and v in (a, b):
                if walk(b if v == a else a, used | {i}):
                    return True
        return False
    return frozenset(v for v in names if walk(v, frozenset()))


def havel_hakimi_edges(degs):
    """Build a network with these link counts and count its links."""
    d = list(degs)
    count = 0
    while any(d):
        d.sort(reverse=True)
        k, d = d[0], d[1:]
        assert k <= len(d), 'not a network'
        for i in range(k):
            d[i] -= 1
            assert d[i] >= 0, 'not a network'
        count += k
    return count


# ---------------------------------------------------------------- independent answers

def term_sequence(family):
    S = {
        'linear': lambda n: sum(range(1, n + 1)),
        'odd': lambda n: sum(range(1, 2 * n, 2)),
        'squares': lambda n: sum(i * i for i in range(1, n + 1)),
        'powers': lambda n: sum(2 ** i for i in range(n)),
    }[family]
    return tuple(S(n + 1) - S(n) for n in T.SEQ)


def induction_verdict(i, c):
    P = lambda n: T.BASE_CLAIMS[i][1](n, c)  # noqa: E731
    step = all(imp(P(n), P(n + 1)) for n in range(1, 80))
    base = P(1)
    if not step:
        return 'bad-step'
    return 'true' if base else 'no-base'


def truth(key, p):
    if key in ('negate-all', 'negate-some'):
        return tuple(not QUANT[p['statement']](w) for w in WORLDS)
    if key in ('demorgan', 'contrapositive', 'cap-negate-implication'):
        return prop_signature(p['statement'])
    if key == 'breaks':
        return frozenset(row for row in itertools.product(BOOLS, repeat=2) if not imp(*row))
    if key == 'vacuous':
        return 'True' if imp(p['p'], p['q']) else 'False'
    if key == 'syllogism':
        # Three things (x and two others); A and B are any subsets. Keep the worlds where the
        # rule and the fact hold, and ask whether the answer is forced.
        x = 0
        outcomes = set()
        for A in itertools.product(BOOLS, repeat=3):
            for B in itertools.product(BOOLS, repeat=3):
                if not all(imp(A[i], B[i]) for i in range(3)):
                    continue
                if p['form'] == 'affirm' and B[x]:
                    outcomes.add(A[x])
                elif p['form'] == 'deny' and not A[x]:
                    outcomes.add(B[x])
                elif p['form'] == 'tollens' and not B[x]:
                    outcomes.add(A[x])
        if not outcomes:
            return 'contradiction'
        return 'undetermined' if len(outcomes) == 2 else ('yes' if outcomes == {True} else 'no')
    if key == 'quantifier-order':
        ae, ea = REL['AE'], REL['EA']
        s1, s2 = (ae, ea) if p['first_ae'] else (ea, ae)
        one_two = all(imp(s1(*rel), s2(*rel)) for rel in ALL_RELATIONS)
        two_one = all(imp(s2(*rel), s1(*rel)) for rel in ALL_RELATIONS)
        return {(True, True): 'same', (True, False): 'first-stronger', (False, True): 'second-stronger', (False, False): 'neither'}[(one_two, two_one)]
    if key == 'cap-negate-quantified':
        return tuple(not REL['AE'](*rel) for rel in ALL_RELATIONS)
    if key == 'subsets':
        return sum(1 for k in range(p['n'] + 1) for _ in itertools.combinations(range(p['n']), k))
    if key == 'product':
        return sum(1 for _ in itertools.product(*(range(s) for s in p['sizes'])))
    if key == 'arrange':
        return sum(1 for _ in itertools.permutations(range(p['n'])))
    if key == 'choose':
        return sum(1 for _ in itertools.combinations(range(p['n']), p['k']))
    if key == 'passwords':
        chars = [('L', i) for i in range(p['L'])] + [('D', i) for i in range(p['D'])]
        return sum(1 for s in itertools.product(chars, repeat=p['k']) if any(c[0] == 'D' for c in s))
    if key == 'stars-bars':
        return sum(1 for s in itertools.product(range(p['n'] + 1), repeat=p['k']) if sum(s) == p['n'])
    if key in ('arith-sum', 'arith-general', 'sum-odd'):
        return sum(p['a'] + i * p['d'] for i in range(p['k']))
    if key == 'geometric':
        return sum(p['r'] ** i for i in range(p['k']))
    if key == 'pigeon-basic':
        can_differ = next(itertools.permutations(range(p['b']), p['n']), None) is not None
        return 'no' if can_differ else 'yes'
    if key == 'pigeon-k':
        # Fill the boxes one at a time, never letting any reach k: the most that can avoid it.
        boxes, placed = [0] * p['b'], 0
        while True:
            i = min(range(p['b']), key=lambda j: boxes[j])
            if boxes[i] + 1 >= p['k']:
                break
            boxes[i] += 1
            placed += 1
        return placed + 1
    if key == 'pigeon-socks':
        socks = [c for c, n in enumerate(p['counts']) for _ in range(n)]
        good = (lambda h: len(set(h)) < len(h)) if p['ask'] == 'pair' else (lambda h: h.count(p['target']) >= 2)
        return next(m for m in range(1, len(socks) + 1) if all(good(h) for h in itertools.combinations(socks, m)))
    if key in ('union', 'neither'):
        a, b, c = p['a'], p['b'], p['c']
        A = set(range(a))
        B = set(range(a - c, a - c + b))
        assert len(A & B) == c
        return len(A | B) if key == 'union' else p['N'] - len(A | B)
    if key == 'set-ops':
        A, B = set(p['A']), set(p['B'])
        return frozenset({'minus': [x for x in A if x not in B], 'cap': [x for x in A if x in B], 'cup': list(A) + list(B)}[p['op']])
    if key == 'three-sets':
        people = [region for region, n in p['regions'].items() for _ in range(n)]
        return sum(1 for x in people if x)
    if key == 'divisible':
        return sum(1 for x in range(1, p['N'] + 1) if x % p['a'] == 0 or x % p['b'] == 0)
    if key == 'induction-step':
        return term_sequence(p['family'])
    if key == 'induction-base':
        return induction_verdict(p['i'], p['c'])
    if key == 'handshake-edges':
        n, d = p['n'], p['d']
        # Build one such network (each point linked to its nearest d around a circle) and count.
        links = set()
        for v in range(n):
            for s in range(1, d // 2 + 1):
                links.add(frozenset({v, (v + s) % n}))
            if d % 2:
                links.add(frozenset({v, (v + n // 2) % n}))
        assert all(sum(v in e for e in links) == d for v in range(n))
        return len(links)
    if key == 'handshake-odd':
        return 'yes' if regular_exists(p['n'], p['d']) else 'no'
    if key == 'degree-list':
        return havel_hakimi_edges(p['degs'])
    if key == 'tree-edges':
        sizes = tree_sizes(p['n'])
        assert len(sizes) == 1
        return next(iter(sizes))
    if key == 'euler':
        return trail_starts(p['names'], p['edges'])
    if key == 'cap-pigeon-sums':
        top, target = 2 * p['n'], 2 * p['n'] + 1
        return next(m for m in range(1, top + 1) if all(any(a + b == target for a, b in itertools.combinations(h, 2))
                                                         for h in itertools.combinations(range(1, top + 1), m)))
    if key == 'cap-handshakes':
        return sum(1 for _ in itertools.combinations(range(p['n']), 2))
    if key == 'cap-strings':
        letters = 'ABCDE'[:p['m']]
        return sum(1 for s in itertools.product(letters, repeat=p['k']) if 'A' in s and 'B' in s)
    raise KeyError(f'no independent check for {key}')


def meaning(key, value):
    """What a choice means, in a form the truth can be compared with."""
    if key in ('negate-all', 'negate-some'):
        return quant_signature(value)
    if key in ('demorgan', 'contrapositive', 'cap-negate-implication'):
        return prop_signature(value)
    if key == 'cap-negate-quantified':
        return rel_signature(REL[value])
    return value


def same(a, b):
    if type(a) is not type(b):
        if isinstance(a, int) and isinstance(b, int):
            return a == b
        return False
    return a == b


def problems(key, d):
    """Every reason this draw can't be used, or none."""
    out = []
    t = truth(key, d['params'])
    label, value = d['right']
    values = [meaning(key, value)] + [meaning(key, x[1]) for x in d['wrongs']]
    if not same(values[0], t):
        out.append('right answer disagrees with the check')
    if len(d['wrongs']) != 3:
        out.append('needs three wrong choices')
    for (wl, wv, why), m in zip(d['wrongs'], values[1:]):
        if same(m, t):
            out.append('a wrong choice is actually right')
        if not why:
            out.append('a wrong choice names no mistake')
    labels = [label] + [x[0] for x in d['wrongs']]
    if len(set(labels)) != 4:
        out.append('two choices read the same')
    for i, j in itertools.combinations(range(4), 2):
        if same(values[i], values[j]):
            out.append('two choices mean the same')
    return sorted(set(out))


# ---------------------------------------------------------------- making puzzles

def make(seed, slot, seen, rejected):
    key = slot['template']
    concept, level, maker = T.TEMPLATES[key]
    for attempt in range(ATTEMPTS):
        r = random.Random(f'{seed}:{slot["label"]}:{attempt}')
        try:
            d = maker(r)
        except T.Skip as e:
            reason = f'no clear puzzle ({e})'
        else:
            bad = problems(key, d)
            if not bad:
                order = r.sample(range(4), 4)
                options = [d['right'][0]] + [x[0] for x in d['wrongs']]
                choices = [options[i] for i in order]
                fingerprint = json.dumps([d['prompt'], sorted(choices)])
                if fingerprint not in seen:
                    seen.add(fingerprint)
                    why = {wl: m for wl, _, m in d['wrongs']}
                    notes = ' '.join(f'{"“" + c + "”" if ":" in c else c}: {why[c]}' for c in choices if c != d['right'][0])
                    return {
                        'template': key, 'concept': concept, 'level': level,
                        'title': d['title'], 'prompt': d['prompt'], 'choices': choices, 'answer': choices.index(d['right'][0]),
                        'explanation': f'{d["reason"]} {notes}', 'moral': d['moral'],
                        'steps': d['steps'], 'size': d['size'], 'seed': f'{seed}:{slot["label"]}:{attempt}',
                    }
                reason = 'the same as an earlier puzzle'
            else:
                reason = '; '.join(bad)
        rejected.setdefault(key, {})
        rejected[key][reason] = rejected[key].get(reason, 0) + 1
    raise SystemExit(f'{key} ({slot["label"]}): no puzzle passed the checks in {ATTEMPTS} draws: {rejected.get(key)}')


def main():
    req = json.load(sys.stdin)
    seen, rejected = set(), {}
    puzzles = [make(req['seed'], s, seen, rejected) for s in req['slots']]
    json.dump({'puzzles': puzzles, 'rejected': rejected}, sys.stdout, ensure_ascii=False)


if __name__ == '__main__':
    main()
