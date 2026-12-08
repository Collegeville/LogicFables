"""LogicFables puzzle templates.

Each template draws a few values from a seeded random stream and returns one multiple-choice
puzzle: the right answer, worked out the usual way, and three wrong choices, each the exact
result of a named, common mistake. Nothing here is trusted on its own: tools/check.py works out
every right answer again by truth tables or brute-force enumeration, and rejects a draw if the two
disagree, if a wrong choice is secretly right, or if two choices coincide.

A template returns a dict:
  title, prompt          what the player reads
  right                  (label, value)
  reason                 why the right answer is right (the start of the explanation)
  wrongs                 three (label, value, mistake)
  moral                  one line
  params                 the drawn values, which check.py uses to work out the answer itself
  steps, size            difficulty inputs: reasoning steps, and how big the objects are

Values are whatever check.py compares: whole numbers, text, frozensets (of numbers, rows of a
truth table, or starting towns), tuples of numbers, or short codes for statements, which
check.py turns into truth tables itself.
"""
from fractions import Fraction as F
from math import comb, perm, factorial

WORDS = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten', 11: 'eleven', 12: 'twelve'}
SUPS = str.maketrans('0123456789-', '⁰¹²³⁴⁵⁶⁷⁸⁹⁻')


class Skip(Exception):
    """This draw can't make a clear puzzle; draw again."""


def need(cond, why):
    if not cond:
        raise Skip(why)


def w(n):
    return WORDS.get(n, str(n))


def cap(s):
    return s[0].upper() + s[1:]


def sup(n):
    return str(n).translate(SUPS)


def num(n):
    return f'{n:,}'


def pick_wrongs(right, candidates):
    """The first three candidates (label, value, mistake) that differ from the right value and each other."""
    out, seen = [], {right}
    for c in candidates:
        if c[1] not in seen:
            out.append(c)
            seen.add(c[1])
    need(len(out) >= 3, 'too few distinct mistakes')
    return out[:3]


def setlabel(s):
    return '{' + ', '.join(map(str, sorted(s))) + '}' if s else '∅ (empty)'


# ---------------------------------------------------------------- logic

ALL_CONTEXTS = [
    ('tests', 'passed', 'failed', 'test'),
    ('students', 'handed in the homework', 'didn\'t hand in the homework', 'student'),
    ('lights', 'are on', 'are off', 'light'),
    ('emails', 'got a reply', 'got no reply', 'email'),
    ('servers', 'are running', 'are down', 'server'),
    ('players', 'scored', 'didn\'t score', 'player'),
    ('doors', 'are locked', 'are unlocked', 'door'),
    ('trains', 'left on time', 'left late', 'train'),
    ('plants', 'were watered', 'weren\'t watered', 'plant'),
    ('files', 'were saved', 'weren\'t saved', 'file'),
]


def one(verb):
    """'passed' -> 'passed'; 'are on' -> 'is on' (for a single thing)."""
    return verb.replace('are ', 'is ', 1) if verb.startswith('are ') else verb


def negate_all(r):
    things, yes, no, single = r.choice(ALL_CONTEXTS)
    return {
        'title': 'Not all',
        'prompt': f'What is the negation of "All the {things} {yes}"?',
        'right': (f'At least one {single} {one(no)}', 'notall'),
        'reason': f'"All {yes}" is false as soon as one {single} {one(no)}.',
        'wrongs': [
            (f'All the {things} {no}', 'none', 'too strong: one exception is enough.'),
            (f'Exactly one {single} {one(no)}', 'one-fails', 'too narrow: more than one could be the exception.'),
            (f'Some {things} {yes}', 'some', 'that can be true at the same time as the original.'),
        ],
        'moral': 'The opposite of "all" is "not all": at least one exception.',
        'params': {'statement': 'all'}, 'steps': 1, 'size': 1,
    }


def negate_some(r):
    things, yes, no, single = r.choice(ALL_CONTEXTS)
    return {
        'title': 'Not some',
        'prompt': f'What is the negation of "Some of the {things} {yes}"? ("Some" means at least one.)',
        'right': (f'None of the {things} {yes}', 'none'),
        'reason': f'"Some {yes}" is false only when not a single {single} {one(yes)}: none of them.',
        'wrongs': [
            (f'Some of the {things} {no}', 'notall', 'that can be true at the same time as the original.'),
            (f'All the {things} {yes}', 'all', 'that makes the original true, not false.'),
            (f'Exactly one {single} {one(yes)}', 'exactly-one', 'that still has one, so the original would be true.'),
        ],
        'moral': 'The opposite of "some" is "none".',
        'params': {'statement': 'some'}, 'steps': 2, 'size': 1,
    }


PQ = [
    ('the file is open', 'the file is closed', 'the server is up', 'the server is down'),
    ('it is raining', 'it isn\'t raining', 'the game is on', 'the game is off'),
    ('the light is green', 'the light isn\'t green', 'the road is clear', 'the road isn\'t clear'),
    ('the test passed', 'the test failed', 'the code was merged', 'the code wasn\'t merged'),
    ('the store is open', 'the store is closed', 'the shelf is full', 'the shelf isn\'t full'),
    ('the battery is charged', 'the battery is flat', 'the phone is on', 'the phone is off'),
    ('the door is locked', 'the door is unlocked', 'the alarm is set', 'the alarm isn\'t set'),
    ('the train is on time', 'the train is late', 'the platform is open', 'the platform is closed'),
]


def demorgan(r):
    p, np, q, nq = r.choice(PQ)
    op = r.choice(['and', 'or'])
    other = 'or' if op == 'and' else 'and'
    return {
        'title': 'Not both, not either',
        'prompt': f'What is the negation of "{cap(p)} {op} {q}"?',
        'right': (f'{cap(np)} {other} {nq}', f'(not p) {other} (not q)'),
        'reason': f'To negate an "{op}", negate each part and switch to "{other}" (De Morgan\'s law). Checked on all four rows of the truth table.',
        'wrongs': [
            (f'{cap(np)} {op} {nq}', f'(not p) {op} (not q)', f'negated both parts but kept "{op}".'),
            (f'{cap(np)} {op} {q}', f'(not p) {op} q', 'negated only the first part.'),
            (f'{cap(p)} {other} {q}', f'p {other} q', f'switched to "{other}" but didn\'t negate the parts.'),
        ],
        'moral': '"Not (A and B)" is "not A or not B"; "not (A or B)" is "not A and not B".',
        'params': {'statement': f'not (p {op} q)'}, 'steps': 1, 'size': 2,
    }


IF_THEN = [
    ('it rains', 'it doesn\'t rain', 'the game is cancelled', 'the game isn\'t cancelled', 'the game was cancelled', 'the game wasn\'t cancelled', 'it rained', 'it didn\'t rain'),
    ('you score over 90', 'you don\'t score over 90', 'you get an A', 'you don\'t get an A', 'you got an A', 'you didn\'t get an A', 'you scored over 90', 'you didn\'t score over 90'),
    ('the alarm sounds', 'the alarm doesn\'t sound', 'everyone leaves', 'not everyone leaves', 'everyone left', 'not everyone left', 'the alarm sounded', 'the alarm didn\'t sound'),
    ('the number is divisible by 4', 'the number isn\'t divisible by 4', 'the number is even', 'the number isn\'t even', None, None, None, None),
    ('the build passes', 'the build doesn\'t pass', 'we release', 'we don\'t release', 'we released', 'we didn\'t release', 'the build passed', 'the build didn\'t pass'),
    ('you water the plant', 'you don\'t water the plant', 'it grows', 'it doesn\'t grow', 'it grew', 'it didn\'t grow', 'you watered the plant', 'you didn\'t water the plant'),
    ('the price drops', 'the price doesn\'t drop', 'I buy it', 'I don\'t buy it', 'I bought it', 'I didn\'t buy it', 'the price dropped', 'the price didn\'t drop'),
    ('the bus is late', 'the bus isn\'t late', 'I take a taxi', 'I don\'t take a taxi', 'I took a taxi', 'I didn\'t take a taxi', 'the bus was late', 'the bus wasn\'t late'),
]


def contrapositive(r):
    p, np, q, nq, *_ = r.choice(IF_THEN)
    return {
        'title': 'Same meaning',
        'prompt': f'Which statement always has the same truth value as "If {p}, then {q}"?',
        'right': (f'If {nq}, then {np}', 'imp(not q, not p)'),
        'reason': 'The contrapositive, flipped and with both sides negated, is equivalent: checked on all four rows of the truth table.',
        'wrongs': [
            (f'If {q}, then {p}', 'imp(q, p)', 'the converse can be false when the original is true.'),
            (f'If {np}, then {q}', 'imp(not p, q)', 'negated the "if" part but not the "then" part, and didn\'t flip them.'),
            (f'{cap(p)}, and {q}', 'p and q', 'too strong: the original says nothing happens unless the "if" part does.'),
        ],
        'moral': 'Flip and negate both sides (the contrapositive) to keep the meaning.',
        'params': {'statement': 'imp(p, q)'}, 'steps': 2, 'size': 2,
    }


def breaks(r):
    p, np, q, nq, did_q, didnt_q, did_p, didnt_p = r.choice([c for c in IF_THEN if c[4]])
    rows = {
        (True, False): f'{cap(did_p)} and {didnt_q}',
        (False, True): f'{cap(didnt_p)} and {did_q}',
        (False, False): f'{cap(didnt_p)} and {didnt_q}',
        (True, True): f'{cap(did_p)} and {did_q}',
    }
    return {
        'title': 'Breaking a promise',
        'prompt': f'"If {p}, then {q}." In which situation is this statement false?',
        'right': (rows[(True, False)], frozenset({(True, False)})),
        'reason': 'An if-then is false only when the "if" part happens and the "then" part doesn\'t.',
        'wrongs': [
            (rows[(False, True)], frozenset({(False, True)}), 'a false "if" part can\'t break the promise.'),
            (rows[(False, False)], frozenset({(False, False)}), 'nothing was promised for this case.'),
            (rows[(True, True)], frozenset({(True, True)}), 'that is the promise kept.'),
        ],
        'moral': '"If P then Q" only breaks when P happens and Q doesn\'t.',
        'params': {'statement': 'imp(p, q)'}, 'steps': 1, 'size': 2,
    }


def vacuous(r):
    p, np, q, nq, did_q, didnt_q, did_p, didnt_p = r.choice([c for c in IF_THEN if c[4]])
    row = r.choice([(False, False), (False, True), (True, False)])
    happened = {(False, False): f'{cap(didnt_p)} and {didnt_q}', (False, True): f'{cap(didnt_p)} and {did_q}', (True, False): f'{cap(did_p)} and {didnt_q}'}[row]
    if row[0]:
        right, reason = ('No, it was false', 'False'), 'The "if" part happened and the "then" part didn\'t: that is the one case that makes an if-then false.'
        wrongs = [
            ('Yes, it was true', 'True', 'the promise was broken: the "if" part happened and the "then" part didn\'t.'),
            ('It can\'t be judged', 'unknown', 'it can: the truth table covers every case.'),
            (f'It depends on whether {q} later', 'depends', 'the statement is about what happened this time.'),
        ]
    else:
        right, reason = ('Yes, it was true', 'True'), 'An if-then is false only when the "if" part is true and the "then" part is false. Here the "if" part is false, so the statement holds, whatever the "then" part did.'
        wrongs = [
            ('No, it was false', 'False', 'a false "if" part can\'t break the promise.'),
            ('It can\'t be judged', 'unknown', 'it can: the truth table covers every case.'),
            (f'Only if {q} anyway' if not row[1] else f'Only because {q} anyway', 'depends', 'with a false "if" part, the "then" part doesn\'t matter.'),
        ]
    return {
        'title': 'An empty promise?',
        'prompt': f'"If {p}, then {q}." {happened}. Was the statement true?',
        'right': right, 'reason': reason, 'wrongs': wrongs,
        'moral': '"If P then Q" only breaks when P happens and Q doesn\'t.',
        'params': {'p': row[0], 'q': row[1]}, 'steps': 2, 'size': 2,
    }


SYLL = [
    ('member of the chess club', 'members of the chess club', 'student', 'students', 'Ana'),
    ('square', 'squares', 'rectangle', 'rectangles', 'shape X'),
    ('manager', 'managers', 'employee', 'employees', 'Sam'),
    ('prime number bigger than 2', 'prime numbers bigger than 2', 'odd number', 'odd numbers', 'the number n'),
    ('tested function', 'tested functions', 'documented function', 'documented functions', 'function f'),
    ('nurse on this ward', 'nurses on this ward', 'trained in first aid', 'trained in first aid', 'Lee'),
]


def syllogism(r):
    a, As, b, Bs, x = r.choice(SYLL)
    form = r.choice(['affirm', 'deny', 'tollens'])
    is_b = b if b.startswith('trained') else f'a {b}' if b[0] not in 'aeiou' else f'an {b}'
    is_a = f'a {a}' if a[0] not in 'aeiou' else f'an {a}'
    premise = f'Every {a} is {"" if b.startswith("trained") else "a "}{b}.'.replace('a odd', 'an odd').replace('a employee', 'an employee')
    if form == 'affirm':
        fact, ask = f'{cap(x)} is {is_b}.', f'Is {x} {is_a}?'
        right = ('Nothing follows: maybe, maybe not', 'undetermined')
        reason = f'Every {a} is {b}, but {b if b.startswith("trained") else Bs} can be other things too, so {x} may or may not be {is_a}.'
        wrongs = [
            (f'Yes, {x} is {is_a}', 'yes', 'reversed the rule: "every A is B" doesn\'t make every B an A.'),
            (f'No, {x} isn\'t {is_a}', 'no', 'nothing rules it out either.'),
            ('The statements contradict each other', 'contradiction', 'they can both be true.'),
        ]
    elif form == 'deny':
        fact, ask = f'{cap(x)} is not {is_a}.', f'Is {x} {is_b}?'
        right = ('Nothing follows: maybe, maybe not', 'undetermined')
        reason = f'The rule only talks about {As}. {cap(x)} isn\'t one, so the rule says nothing about {x}.'
        wrongs = [
            (f'No, {x} isn\'t {is_b}', 'no', 'denied the "if" part: the rule doesn\'t say only {As} are {b if b.startswith("trained") else Bs}.'.replace('only ', 'that only ')),
            (f'Yes, {x} is {is_b}', 'yes', 'nothing forces it either.'),
            ('The statements contradict each other', 'contradiction', 'they can both be true.'),
        ]
    else:
        fact, ask = f'{cap(x)} is not {is_b}.', f'Is {x} {is_a}?'
        right = (f'No, {x} isn\'t {is_a}', 'no')
        reason = f'If {x} were {is_a}, {x} would be {is_b}. {cap(x)} isn\'t, so {x} can\'t be {is_a}.'
        wrongs = [
            ('Nothing follows: maybe, maybe not', 'undetermined', 'this one does follow: it is the contrapositive of the rule.'),
            (f'Yes, {x} is {is_a}', 'yes', 'that would break the rule.'),
            ('The statements contradict each other', 'contradiction', 'they can both be true.'),
        ]
    return {
        'title': 'What follows?',
        'prompt': f'{premise} {fact} {ask}',
        'right': right, 'reason': reason, 'wrongs': wrongs,
        'moral': '"Every A is B" doesn\'t make every B an A.',
        'params': {'form': form}, 'steps': 2, 'size': 2,
    }


QO = [
    ('student', 'students', 'book', 'likes'),
    ('city', 'cities', 'airport', 'can fly to'),
    ('key', 'keys', 'lock', 'opens'),
    ('player', 'players', 'teammate', 'trusts'),
    ('worker', 'workers', 'shift', 'can cover'),
    ('town', 'towns', 'hospital', 'is near'),
    ('app', 'apps', 'server', 'runs on'),
    ('child', 'children', 'snack', 'eats'),
]


def quantifier_order(r):
    x, xs, y, rel = r.choice(QO)
    s_ae = f'Every {x} {rel} some {y}'
    s_ea = f'Some {y} is one that every {x} {rel}' if rel not in ('opens',) else f'Some {y} is opened by every {x}'
    if rel == 'opens':
        s_ae = f'Every {x} opens some {y}'
    first_ae = r.choice([True, False])
    s1, s2 = (s_ae, s_ea) if first_ae else (s_ea, s_ae)
    stronger = 'second' if first_ae else 'first'
    weaker = 'first' if first_ae else 'second'
    return {
        'title': 'The order of "every" and "some"',
        'prompt': f'Statement 1: "{s1}." Statement 2: "{s2}." How are they related?',
        'right': (f'Statement {2 if first_ae else 1} implies statement {1 if first_ae else 2}, but not the other way', f'{stronger}-stronger'),
        'reason': f'"Some {y} works for every {x}" gives every {x} that {y}, so it implies the other. But each {x} could have a different {y}, so "every {x} has some {y}" doesn\'t give one {y} for all. Checked on every small example.',
        'wrongs': [
            ('They mean the same thing', 'same', f'the order of "every" and "some" matters: each {x} may have its own {y}.'),
            (f'Statement {1 if first_ae else 2} implies statement {2 if first_ae else 1}, but not the other way', f'{weaker}-stronger', 'that\'s backwards: one shared {y} gives every {x} a {y}, not the reverse.'.replace('{y}', y).replace('{x}', x)),
            ('Neither implies the other', 'neither', f'one does: a {y} shared by every {x} gives each {x} a {y}.'),
        ],
        'moral': '"Every … some" is weaker than "some … every": order matters.',
        'params': {'first_ae': first_ae}, 'steps': 3, 'size': 3,
    }


# ---------------------------------------------------------------- counting

SUBSET_TEXT = [
    ('How many subsets does a set of {n} items have?', 'items'),
    ('A pizza place offers {n} toppings. How many different pizzas can you order, counting the plain one with no toppings?', 'toppings'),
    ('An app has {n} optional features, each on or off. How many different settings are there?', 'features'),
]


def subsets(r):
    n = r.randint(3, 8)
    text, unit = r.choice(SUBSET_TEXT)
    right = 2 ** n
    return {
        'title': 'In or out',
        'prompt': text.format(n=n),
        'right': (str(right), right),
        'reason': f'Each of the {n} {unit} is in or out: 2{sup(n)} = {right}, counting none and all.',
        'wrongs': pick_wrongs(right, [
            (str(2 ** (n - 1)), 2 ** (n - 1), f'used 2{sup(n - 1)}: one factor of 2 short.'),
            (str(2 ** n - 1), 2 ** n - 1, 'forgot the choice with none of them.'),
            (str(n), n, 'counted only single ones.'),
            (str(n * n), n * n, 'squared the number instead of doubling for each one.'),
        ]),
        'moral': 'n things, each in or out: 2ⁿ choices.',
        'params': {'n': n}, 'steps': 1, 'size': n,
    }


def product(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6), r.randint(2, 5)
    kind = r.choice(['outfit', 'menu', 'code'])
    if kind == 'outfit':
        prompt = f'You have {a} shirts, {b} pairs of pants and {c} pairs of shoes. How many different outfits of one of each can you make?'
    elif kind == 'menu':
        prompt = f'A lunch deal has {a} mains, {b} sides and {c} drinks. How many different lunches of one of each are there?'
    else:
        prompt = f'A lock code is a letter from {a} letters, then a digit from {b} digits, then a symbol from {c} symbols. How many codes are there?'
    right = a * b * c
    return {
        'title': 'One of each',
        'prompt': prompt,
        'right': (str(right), right),
        'reason': f'Every choice of the first goes with every choice of the second and third: {a} × {b} × {c} = {right}.',
        'wrongs': pick_wrongs(right, [
            (str(a + b + c), a + b + c, 'added the choices instead of multiplying.'),
            (str(a * b), a * b, 'left out the last choice.'),
            (str(a * b + c), a * b + c, 'multiplied two and added the third.'),
            (str(max(a, b, c)), max(a, b, c), 'counted only the biggest choice.'),
        ]),
        'moral': 'Choices made one after another multiply.',
        'params': {'sizes': [a, b, c]}, 'steps': 1, 'size': 3,
    }


ARRANGE = [
    ('How many ways can {n} different books be lined up on a shelf?', 'books'),
    ('{N} runners finish a race with no ties. How many different finishing orders are there?', 'runners'),
    ('In how many orders can you visit {n} different cities, each once?', 'cities'),
]


def arrange(r):
    n = r.randint(3, 7)
    text, unit = r.choice(ARRANGE)
    right = factorial(n)
    return {
        'title': 'Line them up',
        'prompt': text.format(n=w(n), N=cap(w(n))),
        'right': (num(right), right),
        'reason': f'{n} choices for the first place, {n - 1} for the next, and so on: {" × ".join(str(i) for i in range(n, 0, -1))} = {num(right)}.',
        'wrongs': pick_wrongs(right, [
            (num(n ** n), n ** n, 'allowed the same one in several places.'),
            (num(n * (n + 1) // 2), n * (n + 1) // 2, f'added {n} + {n - 1} + … + 1 instead of multiplying.'),
            (num(n * (n - 1)), n * (n - 1), 'stopped after the first two places.'),
            (str(n), n, f'counted the {unit}, not their orders.'),
        ]),
        'moral': 'Orders multiply: n! = n × (n − 1) × … × 1.',
        'params': {'n': n}, 'steps': 1, 'size': n,
    }


CHOOSE = [
    ('How many ways can you choose {k} people from {n} for a committee?', 'people'),
    ('A class reads {k} of {n} novels on a list. How many different sets of {k} novels can it pick?', 'novels'),
    ('A pizza gets {k} different toppings out of {n}. How many different pizzas are there?', 'toppings'),
]


def choose(r):
    n = r.randint(5, 10)
    k = r.randint(2, min(4, n - 2))
    text, unit = r.choice(CHOOSE)
    right = comb(n, k)
    return {
        'title': 'Choose a group',
        'prompt': text.format(n=n, k=k),
        'right': (str(right), right),
        'reason': f'{" × ".join(str(n - i) for i in range(k))} ordered picks, divided by the {factorial(k)} orders of the same {k}, because order doesn\'t matter: {right}.',
        'wrongs': pick_wrongs(right, [
            (str(perm(n, k)), perm(n, k), 'counted ordered picks: the same group in a different order is the same group.'),
            (str(n ** k), n ** k, 'allowed picking the same one twice.'),
            (str(n + k), n + k, f'added {n} + {k}.'),
            (str(n * k), n * k, f'multiplied {n} × {k}.'),
        ]),
        'moral': 'Choosing a group ignores order: divide out the arrangements.',
        'params': {'n': n, 'k': k}, 'steps': 2, 'size': n,
    }


def passwords(r):
    L = r.randint(3, 6)
    D = r.randint(2, 4)
    k = r.choice([3, 4])
    A = L + D
    right = A ** k - L ** k
    letters = 'ABCDEFGH'[:L]
    return {
        'title': 'At least one digit',
        'prompt': f'A code has {w(k)} characters, each one of the {L} letters {", ".join(letters[:-1])} or {letters[-1]}, or one of the {D} digits 0 to {D - 1}. Repeats are allowed. How many codes have at least one digit?',
        'right': (num(right), right),
        'reason': f'Count all codes and subtract those with no digit: {A}{sup(k)} − {L}{sup(k)} = {num(A ** k)} − {num(L ** k)} = {num(right)}.',
        'wrongs': pick_wrongs(right, [
            (num(k * D * A ** (k - 1)), k * D * A ** (k - 1), 'chose a place for "the" digit, then filled the rest freely: codes with two digits are counted twice.'),
            (num(k * D * L ** (k - 1)), k * D * L ** (k - 1), 'that\'s exactly one digit.'),
            (num(A ** k), A ** k, 'that\'s every code, with or without a digit.'),
        ]),
        'moral': '"At least one" is easiest as all minus none.',
        'params': {'L': L, 'D': D, 'k': k}, 'steps': 3, 'size': k,
    }


def stars_bars(r):
    n = r.randint(4, 9)
    k = r.randint(2, 4)
    right = comb(n + k - 1, k - 1)
    return {
        'title': 'Sharing identical things',
        'prompt': f'In how many ways can {n} identical candies be shared among {w(k)} children, if a child may get none?',
        'right': (str(right), right),
        'reason': f'Line up the {n} candies and {k - 1} dividers between children: choose the divider places among {n + k - 1}: {right}.',
        'wrongs': pick_wrongs(right, [
            (num(k ** n), k ** n, 'treated the candies as different, giving each to a child.'),
            (str(comb(n - 1, k - 1)), comb(n - 1, k - 1), 'made every child get at least one.'),
            (str(comb(n, k)), comb(n, k), f'chose {k} of the {n} candies, which isn\'t a sharing.'),
            (num(n ** k), n ** k, f'gave each child any number up to {n}, ignoring the total.'),
        ]),
        'moral': 'Identical things into boxes: stars and bars.',
        'params': {'n': n, 'k': k}, 'steps': 3, 'size': n,
    }


# ---------------------------------------------------------------- sums

def arith_sum(r):
    n = r.choice([10, 12, 15, 20, 25, 30, 40, 50, 60, 75, 80, 100])
    right = n * (n + 1) // 2
    return {
        'title': 'Add them up',
        'prompt': f'What is 1 + 2 + 3 + … + {n}?',
        'right': (num(right), right),
        'reason': f'Pair the ends: (1 + {n}) + (2 + {n - 1}) + … gives {n}/2 pairs of {n + 1}, or n(n + 1)/2 = {num(right)}.',
        'wrongs': pick_wrongs(right, [
            (num(n * n // 2), n * n // 2, 'used n²/2.'),
            (num(n * n), n * n, 'used n².'),
            (num((n - 1) * n // 2), (n - 1) * n // 2, f'stopped at {n - 1}.'),
        ]),
        'moral': '1 + … + n = n(n + 1)/2.',
        'params': {'a': 1, 'd': 1, 'k': n}, 'steps': 1, 'size': 2,
    }


def arith_general(r):
    a = r.randint(2, 12)
    d = r.randint(2, 6)
    k = r.randint(6, 15)
    last = a + (k - 1) * d
    right = k * (a + last) // 2
    need(k * (a + last) % 2 == 0, 'not whole')
    return {
        'title': 'Evenly spaced',
        'prompt': f'What is {a} + {a + d} + {a + 2 * d} + … + {last}? (Each term is {d} more than the one before.)',
        'right': (num(right), right),
        'reason': f'There are ({last} − {a})/{d} + 1 = {k} terms, averaging ({a} + {last})/2, so the sum is {k} × ({a} + {last})/2 = {num(right)}.',
        'wrongs': pick_wrongs(right, [
            (num((k - 1) * (a + last) // 2), (k - 1) * (a + last) // 2, f'counted the {k - 1} gaps, not the {k} terms.'),
            (num(k * last), k * last, 'as if every term were as big as the last.'),
            (num(last * (last + 1) // 2), last * (last + 1) // 2, f'added every number from 1 to {last}.'),
        ]),
        'moral': 'An evenly spaced sum is the number of terms times the average of the ends.',
        'params': {'a': a, 'd': d, 'k': k}, 'steps': 2, 'size': 2,
    }


def geometric(r):
    ratio = r.choice([2, 2, 3])
    k = r.randint(5, 10) if ratio == 2 else r.randint(4, 7)
    terms = [ratio ** i for i in range(k)]
    right = (ratio ** k - 1) // (ratio - 1)
    shown = ' + '.join(num(t) for t in terms) if k <= 5 else ' + '.join(str(t) for t in terms[:4]) + f' + … + {num(terms[-1])}'
    return {
        'title': 'Doubling sums',
        'prompt': f'What is {shown}? (Each term is {ratio} times the one before.)',
        'right': (num(right), right),
        'reason': f'For a geometric sum, 1 + r + … + r{sup(k - 1)} = (r{sup(k)} − 1)/(r − 1) = ({num(ratio ** k)} − 1)/{ratio - 1} = {num(right)}.',
        'wrongs': pick_wrongs(right, [
            (num(ratio ** k), ratio ** k, 'forgot to subtract 1: that\'s the next term.'),
            (num(ratio ** k - 1), ratio ** k - 1, f'forgot to divide by r − 1 = {ratio - 1}.'),
            (num(k * terms[-1]), k * terms[-1], 'as if every term were as big as the last.'),
            (num(terms[-1]), terms[-1], 'gave only the last term.'),
        ]),
        'moral': '1 + r + … + rⁿ⁻¹ = (rⁿ − 1)/(r − 1).',
        'params': {'r': ratio, 'k': k}, 'steps': 2, 'size': k,
    }


def sum_odd(r):
    n = r.randint(6, 30)
    last = 2 * n - 1
    right = n * n
    return {
        'title': 'Odd numbers',
        'prompt': f'What is 1 + 3 + 5 + … + {last}, the sum of the odd numbers up to {last}?',
        'right': (num(right), right),
        'reason': f'There are {n} odd numbers up to {last}, averaging (1 + {last})/2 = {n}, so the sum is {n} × {n} = {n}² = {num(right)}.',
        'wrongs': pick_wrongs(right, [
            (num(last * (last + 1) // 2), last * (last + 1) // 2, f'added every number from 1 to {last}, even ones too.'),
            (num(n * (n + 1) // 2), n * (n + 1) // 2, f'added 1 to {n}: the count of terms, not the terms.'),
            (num((n - 1) ** 2), (n - 1) ** 2, f'counted {n - 1} odd numbers: there are {n} up to {last}.'),
            (num((n + 1) ** 2), (n + 1) ** 2, f'counted {n + 1} odd numbers: there are {n} up to {last}.'),
        ]),
        'moral': 'The first n odd numbers add up to n².',
        'params': {'a': 1, 'd': 2, 'k': n}, 'steps': 3, 'size': 2,
    }


# ---------------------------------------------------------------- pigeonhole

BOXES = [(12, 'birth month', 'months'), (7, 'day of the week they were born on', 'days of the week'), (4, 'suit', 'suits'), (10, 'last digit of their phone number', 'digits')]


def pigeon_basic(r):
    b, thing, things = r.choice(BOXES[:2] + BOXES[3:])
    n = r.choice([b - 1, b, b + 1, b + 2, b + 5])
    forced = n > b
    people = f'{n} people are in a room'
    if forced:
        right = ('Yes, always', 'yes')
        reason = f'There are only {b} {things}. With {n} people, at most {b} can all differ, so some two must share.'
        wrongs = [
            ('No, not necessarily', 'no', f'with more people than {things}, there is no way to avoid a match.'),
            ('Probably, but not for certain', 'likely', 'it is certain, not just likely.'),
            ('Only if two were born the same year', 'other', 'the year doesn\'t matter.'),
        ]
    else:
        right = ('No, not necessarily', 'no')
        reason = f'There are {b} {things}, and {n} people can all have different ones.'
        wrongs = [
            ('Yes, always', 'yes', f'{n} people can still all differ: a match is certain only with more than {b}.'),
            ('Probably, but not for certain', 'likely', 'that\'s a different question: this asks what is certain.'),
            ('Only if two were born the same year', 'other', 'the year doesn\'t matter.'),
        ]
    return {
        'title': 'Must two match?',
        'prompt': f'{people}. Must at least two of them share a {thing}?',
        'right': right, 'reason': reason, 'wrongs': wrongs,
        'moral': 'More pigeons than holes: some hole gets two.',
        'params': {'b': b, 'n': n}, 'steps': 1, 'size': b,
    }


def pigeon_k(r):
    b, thing, things = r.choice(BOXES)
    k = r.randint(3, 5)
    if b == 4:
        prompt = f'How many cards must you draw from a shuffled standard deck to be sure of {w(k)} of the same suit?'
    else:
        prompt = f'How many people must be in a room to be sure at least {w(k)} share a {thing}?'
    right = (k - 1) * b + 1
    return {
        'title': 'Sure of a match',
        'prompt': prompt,
        'right': (str(right), right),
        'reason': f'{(k - 1) * b} could be exactly {k - 1} for each of the {b} {things}; one more makes {w(k)} somewhere.',
        'wrongs': pick_wrongs(right, [
            (str((k - 1) * b), (k - 1) * b, f'{(k - 1) * b} can still be {k - 1} of each.'),
            (str(k * b), k * b, f'{w(k)} of every one is more than needed.'),
            (str(b + 1), b + 1, f'that guarantees two, not {w(k)}.'),
        ]),
        'moral': 'Pigeonhole: fill every box as evenly as possible, then add one.',
        'params': {'b': b, 'k': k}, 'steps': 2, 'size': b,
    }


def pigeon_socks(r):
    colors = r.sample(['red', 'blue', 'black', 'gray', 'green'], r.choice([2, 3]))
    counts = [r.randint(2, 5) for _ in colors]
    target = r.randrange(len(colors))
    ask = r.choice(['pair', 'two-of'])
    total = sum(counts)
    drawer = ', '.join(f'{c} {col}' for c, col in zip(counts, colors[:-1])) + f' and {counts[-1]} {colors[-1]}'
    others = total - counts[target]
    if ask == 'pair':
        prompt = f'A drawer holds {drawer} socks. In the dark, how many must you take to be sure of a matching pair?'
        right = len(colors) + 1
        reason = f'With {len(colors)} colors, {len(colors)} socks can all differ; the next one must match one of them.'
        cands = [
            ('2', 2, 'two socks can be different colors.'),
            (str(others + 2), others + 2, f'that\'s enough for two {colors[target]} socks, more than a pair of any color needs.'),
            (str(total), total, 'you never need the whole drawer.'),
            (str(len(colors)), len(colors), 'those can all be different colors.'),
        ]
    else:
        prompt = f'A drawer holds {drawer} socks. In the dark, how many must you take to be sure of two {colors[target]} socks?'
        right = others + 2
        reason = f'In the worst case you first take all {others} socks of the other colors, then two {colors[target]} ones: {others} + 2.'
        cands = [
            (str(len(colors) + 1), len(colors) + 1, 'that guarantees a pair of some color, not two of this one.'),
            (str(others + 1), others + 1, f'that guarantees one {colors[target]} sock, not two.'),
            ('2', 2, 'that\'s the best case, not a sure thing.'),
            (str(total), total, 'you never need the whole drawer.'),
        ]
    return {
        'title': 'Socks in the dark',
        'prompt': prompt,
        'right': (str(right), right), 'reason': reason, 'wrongs': pick_wrongs(right, cands),
        'moral': 'To be sure, plan for the worst draw, not the best.',
        'params': {'counts': counts, 'target': target, 'ask': ask}, 'steps': 3, 'size': total,
    }


# ---------------------------------------------------------------- sets

CLUBS = [('chess club', 'drama club', 'students'), ('choir', 'band', 'students'), ('Python course', 'statistics course', 'employees'), ('soccer team', 'swim team', 'kids'), ('newsletter', 'podcast', 'subscribers')]


def union(r):
    A, B, who = r.choice(CLUBS)
    a, b = r.randint(8, 40), r.randint(8, 40)
    c = r.randint(2, min(a, b) - 1)
    right = a + b - c
    return {
        'title': 'In either',
        'prompt': f'{a} {who} are in the {A}, {b} are in the {B}, and {c} are in both. How many are in at least one of them?',
        'right': (str(right), right),
        'reason': f'Adding {a} + {b} counts the {c} in both twice, so subtract them once: {a} + {b} − {c} = {right}.',
        'wrongs': pick_wrongs(right, [
            (str(a + b), a + b, f'counted the {c} in both twice.'),
            (str(a + b - 2 * c), a + b - 2 * c, f'left out the {c} in both altogether.'),
            (str(c), c, 'that\'s both, not either.'),
        ]),
        'moral': '|A ∪ B| = |A| + |B| − |A ∩ B|.',
        'params': {'a': a, 'b': b, 'c': c}, 'steps': 1, 'size': 2,
    }


def neither(r):
    A, B, who = r.choice(CLUBS)
    N = r.choice([50, 60, 80, 100, 120])
    a, b = r.randint(10, N // 2), r.randint(10, N // 2)
    c = r.randint(2, min(a, b) - 1)
    right = N - (a + b - c)
    need(right > 0, 'nobody left')
    return {
        'title': 'In neither',
        'prompt': f'Of {N} {who}, {a} are in the {A}, {b} are in the {B}, and {c} are in both. How many are in neither?',
        'right': (str(right), right),
        'reason': f'In at least one: {a} + {b} − {c} = {a + b - c}. The rest, {N} − {a + b - c} = {right}, are in neither.',
        'wrongs': pick_wrongs(right, [
            (str(N - a - b), N - a - b, f'subtracted the {c} in both twice.'),
            (str(a + b - c), a + b - c, 'that\'s the number in at least one.'),
            (str(N - c), N - c, 'that\'s everyone not in both.'),
        ]),
        'moral': 'Count who is in at least one, then subtract from everyone.',
        'params': {'N': N, 'a': a, 'b': b, 'c': c}, 'steps': 2, 'size': 2,
    }


def set_ops(r):
    U = list(range(1, 13))
    A = frozenset(r.sample(U, r.randint(4, 6)))
    B = frozenset(r.sample(U, r.randint(4, 6)))
    need(A & B and A - B and B - A, 'too simple')
    op = r.choice(['minus', 'cap', 'cup'])
    if op == 'minus':
        q, right = 'A ∖ B, the elements of A that are not in B', A - B
        cands = [(setlabel(B - A), B - A, 'that\'s B ∖ A: the order matters.'), (setlabel(A & B), A & B, 'that\'s A ∩ B, what they share.'), (setlabel(A | B), A | B, 'that\'s A ∪ B, everything in either.')]
    elif op == 'cap':
        q, right = 'A ∩ B, the elements in both', A & B
        cands = [(setlabel(A | B), A | B, 'that\'s A ∪ B: "in both" is ∩.'), (setlabel(A - B), A - B, 'that\'s A ∖ B, what only A has.'), (setlabel(A ^ B), A ^ B, 'that\'s what is in exactly one.')]
    else:
        q, right = 'A ∪ B, the elements in either', A | B
        cands = [(setlabel(A & B), A & B, 'that\'s A ∩ B: "in either" is ∪.'), (setlabel(A ^ B), A ^ B, 'left out what they share: it is in either too.'), (setlabel(A - B), A - B, 'that\'s A ∖ B.')]
    return {
        'title': 'Set operations',
        'prompt': f'A = {setlabel(A)} and B = {setlabel(B)}. What is {q}?',
        'right': (setlabel(right), right),
        'reason': f'{q.split(",")[0]} = {setlabel(right)}.',
        'wrongs': pick_wrongs(right, cands),
        'moral': '∪ is "either", ∩ is "both", A ∖ B is "A but not B".',
        'params': {'A': sorted(A), 'B': sorted(B), 'op': op}, 'steps': 2, 'size': len(A | B),
    }


def three_sets(r):
    regions = {k: r.randint(1, 9) for k in ['a', 'b', 'c', 'ab', 'ac', 'bc', 'abc']}
    A = regions['a'] + regions['ab'] + regions['ac'] + regions['abc']
    B = regions['b'] + regions['ab'] + regions['bc'] + regions['abc']
    C = regions['c'] + regions['ac'] + regions['bc'] + regions['abc']
    AB, AC, BC, ABC = regions['ab'] + regions['abc'], regions['ac'] + regions['abc'], regions['bc'] + regions['abc'], regions['abc']
    right = A + B + C - AB - AC - BC + ABC
    langs = r.choice([('French', 'Spanish', 'German'), ('Python', 'Java', 'C'), ('chess', 'go', 'bridge'), ('piano', 'guitar', 'violin')])
    return {
        'title': 'Three overlapping groups',
        'prompt': f'In a group, {A} people know {langs[0]}, {B} know {langs[1]} and {C} know {langs[2]}. {AB} know {langs[0]} and {langs[1]}, {AC} know {langs[0]} and {langs[2]}, {BC} know {langs[1]} and {langs[2]}, and {ABC} know all three. How many know at least one?',
        'right': (str(right), right),
        'reason': f'Add the three ({A + B + C}), subtract the three pairs ({AB + AC + BC}), and add back the {ABC} in all three, who were subtracted once too often: {right}.',
        'wrongs': pick_wrongs(right, [
            (str(A + B + C - AB - AC - BC), A + B + C - AB - AC - BC, f'forgot to add back the {ABC} in all three.'),
            (str(A + B + C), A + B + C, 'added the three without removing any overlap.'),
            (str(A + B + C - AB - AC - BC - ABC), A + B + C - AB - AC - BC - ABC, f'subtracted the {ABC} in all three instead of adding them back.'),
        ]),
        'moral': 'Inclusion–exclusion: add singles, subtract pairs, add back triples.',
        'params': {'regions': regions}, 'steps': 3, 'size': 3,
    }


def divisible(r):
    N = r.choice([60, 100, 120, 150, 200, 300])
    a, b = r.choice([(2, 3), (3, 5), (2, 5), (4, 6), (6, 9), (4, 10), (6, 10), (3, 7)])
    from math import gcd
    l = a * b // gcd(a, b)
    right = N // a + N // b - N // l
    return {
        'title': 'Divisible by either',
        'prompt': f'How many whole numbers from 1 to {N} are divisible by {a} or by {b}?',
        'right': (str(right), right),
        'reason': f'{N // a} are divisible by {a} and {N // b} by {b}. Those divisible by both are the multiples of {l}, {N // l} of them, counted twice: {N // a} + {N // b} − {N // l} = {right}.',
        'wrongs': pick_wrongs(right, [
            (str(N // a + N // b), N // a + N // b, 'counted the numbers divisible by both twice.'),
            (str(N // a + N // b - N // (a * b)), N // a + N // b - N // (a * b), f'took "divisible by both" as multiples of {a * b}, but {a} and {b} share a factor: it is multiples of {l}.'),
            (str(N // l), N // l, 'that\'s divisible by both, not either.'),
            (str(N // a), N // a, f'counted only the multiples of {a}.'),
        ]),
        'moral': 'For "or", subtract the overlap, and find the overlap carefully.',
        'params': {'N': N, 'a': a, 'b': b}, 'steps': 3, 'size': 2,
    }


# ---------------------------------------------------------------- induction

STEP_SUMS = [
    ('1 + 2 + … + n = n(n + 1)/2', 'n + 1', lambda n: n + 1, [('n', lambda n: n, 'that term is already on the left.'), ('(n + 1)(n + 2)/2', lambda n: (n + 1) * (n + 2) // 2, 'that\'s the whole new sum, not the new term.'), ('1', lambda n: 1, 'each step adds the next term, not 1.')], 'linear'),
    ('1 + 3 + … + (2n − 1) = n²', '2n + 1', lambda n: 2 * n + 1, [('2n − 1', lambda n: 2 * n - 1, 'that term is already on the left.'), ('(n + 1)²', lambda n: (n + 1) ** 2, 'that\'s the whole new sum, not the new term.'), ('2', lambda n: 2, 'consecutive odd numbers differ by 2, but the step adds a whole term.')], 'odd'),
    ('1² + 2² + … + n² = n(n + 1)(2n + 1)/6', '(n + 1)²', lambda n: (n + 1) ** 2, [('n²', lambda n: n * n, 'that term is already on the left.'), ('2n + 1', lambda n: 2 * n + 1, 'that\'s the gap between squares, not the next square.'), ('n + 1', lambda n: n + 1, 'forgot to square it.')], 'squares'),
    ('1 + 2 + 4 + … + 2ⁿ⁻¹ = 2ⁿ − 1', '2ⁿ', lambda n: 2 ** n, [('2ⁿ⁻¹', lambda n: 2 ** (n - 1), 'that term is already on the left.'), ('2ⁿ⁺¹ − 1', lambda n: 2 ** (n + 1) - 1, 'that\'s the whole new sum, not the new term.'), ('2', lambda n: 2, 'each step doubles the term, but adds the whole term.')], 'powers'),
    ('1 + 2 + … + n = n(n + 1)/2', 'n + 1', lambda n: n + 1, [('n', lambda n: n, 'that term is already on the left.'), ('n + 2', lambda n: n + 2, 'skipped a term.'), ('(n + 1)(n + 2)/2', lambda n: (n + 1) * (n + 2) // 2, 'that\'s the whole new sum, not the new term.')], 'linear'),
]

SEQ = tuple(range(1, 7))


def induction_step(r):
    claim, label, f, wrong_list, family = r.choice(STEP_SUMS)
    right = tuple(f(n) for n in SEQ)
    form = r.choice(['adds', 'term'])
    q = f'An induction proof of {claim} assumes it for n and proves it for n + 1. What must be added to the left side to go from n to n + 1?' if form == 'adds' else f'To prove {claim} for n + 1 from the case n, which term joins the sum on the left?'
    return {
        'title': 'The induction step',
        'prompt': q,
        'right': (label, right),
        'reason': f'Going from n to n + 1 adds exactly one new term, the (n + 1)th: {label}.',
        'wrongs': [(l, tuple(g(n) for n in SEQ), m) for l, g, m in wrong_list],
        'moral': 'The step adds the next term, and only that.',
        'params': {'family': family}, 'steps': 2, 'size': 2,
    }


BASE_CLAIMS = [
    ('n² + n + {c} is odd', lambda n, c: (n * n + n + c) % 2 == 1, 'adding 2n + 2 to go from n to n + 1 keeps it odd or even'),
    ('3ⁿ + {c} is even', lambda n, c: (3 ** n + c) % 2 == 0, '3ⁿ⁺¹ + {c} = 3(3ⁿ + {c}) − {c2}, which keeps it even or odd'),
    ('5ⁿ + {c} is a multiple of 4', lambda n, c: (5 ** n + c) % 4 == 0, '5ⁿ⁺¹ + {c} = 5(5ⁿ + {c}) − {c4}, a multiple of 4 whenever 5ⁿ + {c} is'),
    ('n³ − n + {c} is a multiple of 3', lambda n, c: (n ** 3 - n + c) % 3 == 0, 'n³ − n is always a multiple of 3, so going from n to n + 1 keeps it'),
]


def induction_base(r):
    i = r.randrange(len(BASE_CLAIMS))
    text, P, stepnote = BASE_CLAIMS[i]
    c = r.choice({0: [2, 4, 6, 8, 10], 1: [2, 4, 6, 8], 2: [1, 2, 5, 6, 9], 3: [1, 2, 4, 5, 7]}[i])
    claim = text.format(c=c)
    note = stepnote.format(c=c, c2=2 * c, c4=4 * c)
    return {
        'title': 'A proof with a gap',
        'prompt': f'A "proof" shows that if {claim} for some n, then it is also true for n + 1. It concludes that {claim} for every n ≥ 1. What is wrong?',
        'right': ('It never checks the start: the claim is false at n = 1', 'no-base'),
        'reason': f'The step is fine ({note}), but at n = 1 the claim is false, so the chain of dominoes never starts. In fact it is false for every n.',
        'wrongs': [
            ('The step is wrong: n doesn\'t lead to n + 1', 'bad-step', f'the step does hold: {note}.'),
            ('Nothing: the claim is true', 'true', 'try n = 1: the claim fails.'),
            ('It needs to check n = 2 as well as the step', 'needs-2', 'one starting case is enough; here even n = 1 fails.'),
        ],
        'moral': 'Induction needs a first domino as well as the step.',
        'params': {'i': i, 'c': c}, 'steps': 3, 'size': 2,
    }


# ---------------------------------------------------------------- graphs

def handshake_edges(r):
    n = r.randint(5, 20)
    d = r.randint(2, min(6, n - 1))
    need(n * d % 2 == 0, 'impossible')
    kind = r.choice(['network', 'party', 'league'])
    if kind == 'network':
        prompt = f'A network has {n} computers, and each is linked directly to exactly {d} others. How many links are there?'
    elif kind == 'party':
        prompt = f'At a party of {n} people, each person shakes hands with exactly {d} others. How many handshakes are there?'
    else:
        prompt = f'In a league of {n} teams, each team plays exactly {d} games, each against a different team. How many games are played?'
    right = n * d // 2
    return {
        'title': 'Count the links',
        'prompt': prompt,
        'right': (str(right), right),
        'reason': f'Counting {d} for each of the {n} gives {n * d}, but every link has two ends, so it was counted twice: {n * d}/2 = {right}.',
        'wrongs': pick_wrongs(right, [
            (str(n * d), n * d, 'counted every link twice, once from each end.'),
            (str(n + d), n + d, 'added instead of multiplying.'),
            (str(n * (n - 1) // 2), n * (n - 1) // 2, 'that\'s if everyone linked to everyone.'),
        ]),
        'moral': 'The degrees add up to twice the number of edges.',
        'params': {'n': n, 'd': d}, 'steps': 1, 'size': n,
    }


def handshake_odd(r):
    n = r.randint(4, 6)
    d = r.randint(1, n - 1)
    kind = r.choice(['party', 'network', 'league'])
    others = 'one other' if d == 1 else f'{d} others'
    who = {'party': ('people', f'shake hands with exactly {others}'), 'network': ('computers', f'be linked to exactly {others}'), 'league': ('teams', f'play exactly {others} once each')}[kind]
    ok = n * d % 2 == 0
    if ok:
        right = ('Yes, it can be done', 'yes')
        reason = f'{n} × {d} = {n * d} is even, so the links can pair up; for example, arrange them in a circle and link each to its nearest {d}.'
        wrongs = [
            ('No: the total count would be odd', 'no', f'{n} × {d} = {n * d} is even, so parity is no obstacle.'),
            ('Only if every pair is linked', 'complete', f'only {d} each are needed, not all {n - 1}.'),
            (f'Only with an even number of {who[0]}', 'even-only', 'what matters is the total, ' + f'{n} × {d}, being even.'),
        ]
    else:
        right = ('No: the total count would be odd', 'no')
        reason = f'Each link has two ends, so the counts must add up to an even number. {n} × {d} = {n * d} is odd, so it\'s impossible.'
        wrongs = [
            ('Yes, it can be done', 'yes', f'adding {d} for each of the {n} gives {n * d}, which must be even: twice the links.'),
            ('Only if every pair is linked', 'complete', 'even that doesn\'t help an odd total.'),
            (f'Only with an even number of {who[0]}', 'even-only', 'that\'s a different situation: here there are {n}.'.replace('{n}', str(n))),
        ]
    return {
        'title': 'Can it be done?',
        'prompt': f'Can {n} {who[0]} each {who[1]}?',
        'right': right, 'reason': reason, 'wrongs': wrongs,
        'moral': 'The degrees always add up to an even number.',
        'params': {'n': n, 'd': d}, 'steps': 2, 'size': n,
    }


def degree_list(r):
    n = r.randint(5, 8)
    while True:
        degs = sorted((r.randint(1, n - 1) for _ in range(n)), reverse=True)
        if sum(degs) % 2 == 0 and graphical(degs):
            break
    right = sum(degs) // 2
    names = 'ABCDEFGH'[:n]
    return {
        'title': 'Edges from degrees',
        'prompt': f'In a network of {n} computers, {", ".join(f"{a} has {d}" for a, d in zip(names[:-1], degs[:-1]))} and {names[-1]} has {degs[-1]} direct links. How many links are there?',
        'right': (str(right), right),
        'reason': f'The link counts add up to {sum(degs)}, and every link is counted at both ends: {sum(degs)}/2 = {right}.',
        'wrongs': pick_wrongs(right, [
            (str(sum(degs)), sum(degs), 'counted every link twice.'),
            (str(n), n, 'counted the computers, not the links.'),
            (str(n - 1), n - 1, 'that\'s the fewest links that could connect them.'),
            (str(max(degs)), max(degs), 'gave the busiest computer\'s links.'),
        ]),
        'moral': 'The degrees add up to twice the number of edges.',
        'params': {'degs': degs}, 'steps': 2, 'size': n,
    }


def graphical(degs):
    """Erdős–Gallai, to draw only degree lists that some simple network has."""
    d = sorted(degs, reverse=True)
    n = len(d)
    for k in range(1, n + 1):
        if sum(d[:k]) > k * (k - 1) + sum(min(x, k) for x in d[k:]):
            return False
    return True


TREE = [
    ('A road network connects {n} towns with no loops: there is exactly one route between any two towns. How many roads are there?', 'towns', 'town', 'road'),
    ('A computer network links {n} computers so that every two are connected by exactly one path. How many links are there?', 'computers', 'computer', 'link'),
    ('A family of {n} people has a phone tree: everyone is reached, with exactly one chain of calls between any two. How many calling links are there?', 'people', 'person', 'link'),
]


def tree_edges(r):
    n = r.randint(4, 6)
    text, nodes, node, edge = r.choice(TREE)
    right = n - 1
    return {
        'title': 'No loops',
        'prompt': text.format(n=w(n)),
        'right': (str(right), right),
        'reason': f'A connected network with no loops is a tree: start with one {node}, and each {edge} adds exactly one more. {n} {nodes} need {n - 1}.',
        'wrongs': pick_wrongs(right, [
            (str(n), n, f'one {edge} per {node} would close a loop.'),
            (str(n * (n - 1) // 2), n * (n - 1) // 2, f'that links every pair, with many loops.'),
            (str(n - 2), n - 2, 'too few to connect them all.'),
        ]),
        'moral': 'A tree on n points has n − 1 edges.',
        'params': {'n': n}, 'steps': 2, 'size': n,
    }


def euler(r):
    n = r.randint(4, 5)
    names = 'ABCDE'[:n]
    pairs = [(a, b) for i, a in enumerate(names) for b in names[i + 1:]]
    m = r.randint(n, min(len(pairs), n + 3))
    edges = sorted(r.sample(pairs, m))
    need(connected(names, edges), 'not connected')
    deg = {v: sum(v in e for e in edges) for v in names}
    odd = [v for v in names if deg[v] % 2]
    busiest = max(names, key=lambda v: (deg[v], v))
    if len(odd) == 0:
        right = ('Yes, from any town, ending where you started', frozenset(names))
        reason = 'Every town has an even number of roads, so a walk can always leave each town it enters, and it returns to its start.'
        x, y = sorted(r.sample(names, 2))
        wrongs = [
            (f'Yes, but only starting at {x} or {y}', frozenset({x, y}), 'with every town even, any town works as a start.'),
            ('No, it can\'t be done', frozenset(), 'a connected map where every town has an even number of roads always has such a walk.'),
            (f'Yes, but only starting at {busiest}, the busiest town', frozenset({busiest}), 'the busiest town is no better a start than any other.'),
        ]
    elif len(odd) == 2:
        x, y = odd
        right = (f'Yes, but only starting at {x} or {y}', frozenset(odd))
        reason = f'{x} and {y} have an odd number of roads; every other town has an even number. The walk must start at one odd town and end at the other.'
        wrongs = [
            ('Yes, from any town, ending where you started', frozenset(names), f'a town with an odd number of roads must be a start or an end, and there are two.'),
            ('No, it can\'t be done', frozenset(), 'two odd towns are allowed: start at one and finish at the other.'),
            (f'Yes, but only starting at {busiest}, the busiest town' if busiest not in odd else f'Yes, but only starting at {[v for v in names if v not in odd][0]}', frozenset({busiest if busiest not in odd else [v for v in names if v not in odd][0]}), 'a town with an even number of roads can\'t be where the walk starts.'),
        ]
    else:
        right = ('No, it can\'t be done', frozenset())
        reason = f'{len(odd)} towns ({", ".join(odd)}) have an odd number of roads. Each must be a start or an end, and a walk has only one of each.'
        wrongs = [
            ('Yes, from any town, ending where you started', frozenset(names), 'towns with an odd number of roads get stuck.'),
            (f'Yes, but only starting at {odd[0]} or {odd[1]}', frozenset(odd[:2]), f'there are {len(odd)} odd towns, not two.'),
            (f'Yes, but only starting at {busiest}, the busiest town', frozenset({busiest}), 'no start works when more than two towns are odd.'),
        ]
    return {
        'title': 'Every road once',
        'prompt': f'Roads join these towns: {", ".join(f"{a}–{b}" for a, b in edges)}. Can you walk along every road exactly once (towns may be visited more than once)? If so, where can you start?',
        'right': right, 'reason': reason, 'wrongs': wrongs,
        'moral': 'Count each town\'s roads: zero or two odd towns, or no such walk.',
        'params': {'names': names, 'edges': edges}, 'steps': 4, 'size': m,
    }


def connected(names, edges):
    seen, todo = {names[0]}, [names[0]]
    while todo:
        v = todo.pop()
        for a, b in edges:
            for x, y in ((a, b), (b, a)):
                if x == v and y not in seen:
                    seen.add(y)
                    todo.append(y)
    return len(seen) == len(names)


# ---------------------------------------------------------------- Sunday capstones

def cap_negate_implication(r):
    p, np, q, nq, *_ = r.choice(IF_THEN)
    return {
        'title': 'Negating a promise',
        'prompt': f'What is the negation of "If {p}, then {q}"?',
        'right': (f'{cap(p)}, and {nq}', 'p and not q'),
        'reason': 'An if-then is false exactly when the "if" part holds and the "then" part fails, so that is its negation. Checked on all four rows.',
        'wrongs': [
            (f'If {p}, then {nq}', 'imp(p, not q)', 'that is another promise, and both can be true when the "if" part doesn\'t happen.'),
            (f'If {np}, then {nq}', 'imp(not p, not q)', 'that\'s the inverse, which can be true alongside the original.'),
            (f'{cap(np)}, and {nq}', '(not p) and (not q)', 'that case keeps the promise: nothing was promised when the "if" part fails.'),
        ],
        'moral': 'The negation of "if P then Q" is "P and not Q".',
        'params': {'statement': 'not imp(p, q)'}, 'steps': 4, 'size': 2,
    }


QN = [
    ('student', 'students', 'a book they like'),
    ('city', 'cities', 'an airport nearby'),
    ('worker', 'workers', 'a shift they can cover'),
    ('child', 'children', 'a snack they eat'),
    ('app', 'apps', 'a server it runs on'),
]


def cap_negate_quantified(r):
    x, xs, y = r.choice(QN)
    noun = y.split(' ')[1]
    return {
        'title': 'Negating "every … some"',
        'prompt': f'What is the negation of "Every {x} has {y}"?',
        'right': (f'Some {x} has no {y.split(" ", 1)[1]}', 'EA-not'),
        'reason': f'The original fails as soon as one {x} has none. "Not every … some" becomes "some … not any". Checked on every small example.',
        'wrongs': [
            (f'No {x} has {y}', 'AA-not', 'too strong: one exception is enough.'),
            (f'Every {x} lacks {y}', 'AE-not', 'that can be true at the same time as the original: each may lack one but have another.'),
            (f'Some {x} has {y}', 'EE', 'that is implied by the original, not its opposite.'),
        ],
        'moral': 'Negating swaps "every" and "some", and negates what\'s inside.',
        'params': {'noun': noun}, 'steps': 4, 'size': 3,
    }


def cap_pigeon_sums(r):
    n = r.randint(4, 7)
    top = 2 * n
    target = top + 1
    right = n + 1
    return {
        'title': 'A pair that adds up',
        'prompt': f'You pick different whole numbers from 1 to {top}. How many must you pick to be sure two of them add up to {target}?',
        'right': (str(right), right),
        'reason': f'Group the numbers into {n} pairs that add up to {target}: 1 + {top}, 2 + {top - 1}, … You can take one from each pair, {n} numbers, with no match; the next number completes a pair.',
        'wrongs': pick_wrongs(right, [
            (str(n), n, f'{n} numbers can take one from each pair and still miss.'),
            (str(n + 2), n + 2, 'one more than needed.'),
            (str(top), top, 'you never need all of them.'),
            ('2', 2, 'that\'s the best case, not a sure thing.'),
        ]),
        'moral': 'Find the boxes first, then apply the pigeonhole principle.',
        'params': {'n': n}, 'steps': 4, 'size': top,
    }


def cap_handshakes(r):
    n = r.randint(6, 40)
    right = n * (n - 1) // 2
    who = r.choice(['people at a meeting each shake hands once with every other person', 'teams in a league each play every other team once', 'computers are each linked directly to every other one'])
    return {
        'title': 'Everyone with everyone',
        'prompt': f'{n} {who}. How many {"handshakes" if "hands" in who else "games" if "league" in who else "links"} is that?',
        'right': (num(right), right),
        'reason': f'The first meets {n - 1} others, the next {n - 2} new ones, and so on: 1 + 2 + … + {n - 1} = {n}·{n - 1}/2 = {num(right)}, the number of pairs.',
        'wrongs': pick_wrongs(right, [
            (num(n * (n + 1) // 2), n * (n + 1) // 2, f'added 1 to {n} instead of 1 to {n - 1}.'),
            (num(n * (n - 1)), n * (n - 1), 'counted each pair twice.'),
            (num(n * n), n * n, 'counted each with itself, and each pair twice.'),
        ]),
        'moral': 'Pairs of n: n(n − 1)/2, a sum and a count at once.',
        'params': {'n': n}, 'steps': 4, 'size': n,
    }


def cap_strings(r):
    m = r.randint(3, 5)
    k = r.choice([3, 4])
    letters = 'ABCDE'[:m]
    total = m ** k
    noA = (m - 1) ** k
    noneAB = (m - 2) ** k
    right = total - 2 * noA + noneAB
    return {
        'title': 'At least one of each',
        'prompt': f'How many {w(k)}-letter strings from the letters {", ".join(letters[:-1])} and {letters[-1]} (repeats allowed) contain at least one A and at least one B?',
        'right': (num(right), right),
        'reason': f'All strings: {total}. Remove those with no A ({noA}) and those with no B ({noA}); those with neither ({noneAB}) were removed twice, so add them back: {total} − {2 * noA} + {noneAB} = {right}.',
        'wrongs': pick_wrongs(right, [
            (num(total - 2 * noA), total - 2 * noA, 'forgot to add back the strings with neither A nor B.'),
            (num(k * (k - 1) * m ** (k - 2)), k * (k - 1) * m ** (k - 2), 'placed "the" A and "the" B first, then filled the rest: strings with two A\'s are counted twice.'),
            (num(total - noA), total - noA, 'that\'s at least one A, ignoring B.'),
        ]),
        'moral': '"At least one of each": all, minus each "none", plus "neither".',
        'params': {'m': m, 'k': k}, 'steps': 4, 'size': k,
    }


# ---------------------------------------------------------------- the catalog

TEMPLATES = {
    # key: (concept, level, make)
    'negate-all': ('logic', 1, negate_all),
    'demorgan': ('logic', 1, demorgan),
    'breaks': ('logic', 1, breaks),
    'subsets': ('counting', 1, subsets),
    'product': ('counting', 1, product),
    'arrange': ('counting', 1, arrange),
    'arith-sum': ('sums', 1, arith_sum),
    'pigeon-basic': ('pigeonhole', 1, pigeon_basic),
    'union': ('sets', 1, union),
    'handshake-edges': ('graphs', 1, handshake_edges),
    'negate-some': ('logic', 2, negate_some),
    'contrapositive': ('logic', 2, contrapositive),
    'syllogism': ('logic', 2, syllogism),
    'choose': ('counting', 2, choose),
    'arith-general': ('sums', 2, arith_general),
    'geometric': ('sums', 2, geometric),
    'pigeon-k': ('pigeonhole', 2, pigeon_k),
    'neither': ('sets', 2, neither),
    'set-ops': ('sets', 2, set_ops),
    'induction-step': ('induction', 2, induction_step),
    'handshake-odd': ('graphs', 2, handshake_odd),
    'degree-list': ('graphs', 2, degree_list),
    'tree-edges': ('graphs', 2, tree_edges),
    'vacuous': ('logic', 3, vacuous),
    'quantifier-order': ('logic', 3, quantifier_order),
    'passwords': ('counting', 3, passwords),
    'stars-bars': ('counting', 3, stars_bars),
    'sum-odd': ('sums', 3, sum_odd),
    'pigeon-socks': ('pigeonhole', 3, pigeon_socks),
    'three-sets': ('sets', 3, three_sets),
    'divisible': ('sets', 3, divisible),
    'induction-base': ('induction', 3, induction_base),
    'euler': ('graphs', 3, euler),
    # Sunday capstones mix several ideas; in Unlimited they are filed as "mixed", level 3.
    'cap-negate-implication': ('mixed', 4, cap_negate_implication),
    'cap-negate-quantified': ('mixed', 4, cap_negate_quantified),
    'cap-pigeon-sums': ('mixed', 4, cap_pigeon_sums),
    'cap-handshakes': ('mixed', 4, cap_handshakes),
    'cap-strings': ('mixed', 4, cap_strings),
}
