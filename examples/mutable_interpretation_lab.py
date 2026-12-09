"""Exact finite mutable-interpreter benchmark (Python 3.10+, stdlib only).

Four input symbols. Their current codebook assigns two data operations and
two codebook-changing operations. A fixed outer update law is supplied.
"""
from collections import Counter, deque
from itertools import permutations, product

P = tuple(permutations(range(4)))
INDEX = {p: i for i, p in enumerate(P)}
ID = tuple(range(4))
SWAP = (1, 0, 2, 3)
CYCLE = (1, 2, 3, 0)
META_SWAP = (0, 1, 3, 2)


def mutable(x, code, token, rules):
    op = code[token]
    if op < 2:
        return x ^ (1 << op), code
    return x, tuple(rules[op - 2][e] for e in code)


def fixed_table(rules):
    # Independently use inverse codes: which token currently performs each op?
    inverse = tuple(tuple(p.index(i) for i in range(4)) for p in P)
    rows = []
    for j, loc in enumerate(inverse):
        for x in range(4):
            row = [None] * 4
            row[loc[0]], row[loc[1]] = 4*j + (x ^ 1), 4*j + (x ^ 2)
            for m in (2, 3):
                inv = tuple(loc[rules[m-2].index(e)] for e in range(4))
                new = tuple(inv.index(t) for t in range(4))
                row[loc[m]] = 4*INDEX[new] + x
            rows.append(tuple(row))
    return tuple(rows)


def refine(rows, starts):
    """Exact Moore-machine refinement; outputs are payload (state index mod 4)."""
    old = tuple(i % 4 for i in range(len(rows)))
    history = [(len(set(old)), len({old[s] for s in starts}))]
    while True:
        ids = {}
        new = tuple(ids.setdefault((old[i], *(old[j] for j in row)), len(ids))
                    for i, row in enumerate(rows))
        history.append((len(ids), len({new[s] for s in starts})))
        if len(ids) == history[-2][0]:
            return new, tuple(history)
        old = new


def reached(rows, start):
    seen, q = {start}, deque([start])
    while q:
        for t in rows[q.popleft()]:
            if t not in seen:
                seen.add(t)
                q.append(t)
    return seen


def mutable_word(code, x, word, rules):
    for token in word:
        x, code = mutable(x, code, token, rules)
    return x, code


def flat_word(table, state, word):
    for token in word:
        state = table[state][token]
    return state


def conjugate(g, h):
    return tuple(h[g[h.index(i)]] for i in range(4))


def run():
    rules = (SWAP, CYCLE)
    rows = fixed_table(rules)
    checks = 0
    for j, code in enumerate(P):
        for x, token in product(range(4), repeat=2):
            y, new = mutable(x, code, token, rules)
            assert rows[4*j+x][token] == 4*INDEX[new]+y
            checks += 1
    # The fixed transition table is valid indefinitely by induction on word length.
    reachable = reached(rows, 4*INDEX[ID])
    labels, hist = refine(rows, tuple(range(96)))
    assert len(reachable) == 96 and len(set(labels)) == 96
    print('Rich interpreter: reachable', len(reachable), 'minimal', len(set(labels)))
    print('Distinguishable states by observation depth:', hist)
    print('Exact matched state/input transitions:', checks)
    nwords = equal = frozen_correct = 0
    frozen = fixed_table((ID, ID))
    for length in range(1, 9):
        score = total = 0
        for word in product(range(4), repeat=length):
            y, code = mutable_word(ID, 0, word, rules)
            actual = flat_word(rows, 0, word)
            assert actual == 4*INDEX[code]+y
            score += (flat_word(frozen, 0, word) % 4 == y)
            total += 1
        nwords += total; equal += total; frozen_correct += score
        print('Length', length, 'matched fixed', total, '/', total,
              'frozen', score, '/', total)
    print('Total words:', nwords, 'fixed exact:', equal, 'frozen exact:', frozen_correct)
    # Pool all 576 pairs of rewrite permutations, each with all 24 initial
    # decoder permutations. All start with output zero. Refine the disjoint union
    # of their transition systems to compute equivalence for ALL finite words.
    families = tuple(product(P, repeat=2))
    F = {pair:i for i,pair in enumerate(families)}
    pooled = []
    full_checks = 0
    for i, pair in enumerate(families):
        table = fixed_table(pair)
        for j, code in enumerate(P):
            for x, token in product(range(4), repeat=2):
                y, new = mutable(x, code, token, pair)
                assert table[4*j+x][token] == 4*INDEX[new]+y
                full_checks += 1
        pooled.extend(tuple(96*i+t for t in row) for row in table)
    print('Full-family independent transition checks:', full_checks)
    starts = tuple(96*i+4*j for i in range(len(families)) for j in range(24))
    classes, depths = refine(pooled, starts)
    print('Pooled system states:', len(pooled), 'candidate initial models:', len(starts))
    print('Refinement (all-state classes, initial-model classes):', depths)
    sizes = Counter(classes[s] for s in starts)
    print('Final initial-model equivalence class sizes:', sorted(Counter(sizes.values()).items()))
    # Exchange the names of the two silent meta-operation types. This recodes
    # the decoder and conjugates and exchanges the corresponding rewrite maps.
    for i, (g, h) in enumerate(families):
        mapped = F[conjugate(h, META_SWAP), conjugate(g, META_SWAP)]
        for j, code in enumerate(P):
            new = INDEX[tuple(META_SWAP[e] for e in code)]
            assert classes[96*i+4*j] == classes[96*mapped+4*new]
    print('Meta-label symmetry checks:', len(starts))
    # How many observational classes contain exactly a relabelled pair, and how
    # many candidates are ambiguous beyond that naming symmetry?
    print('Models identifiable up to meta-label exchange:', sum(n==2 for n in sizes.values())*2)
    print('Models ambiguous beyond meta-label exchange:', sum(n for n in sizes.values() if n>2))
    rich = classes[96*F[rules]+4*INDEX[ID]]
    print('Rich interpreter compatible initial models, unlimited exact histories:', sizes[rich])
    frozen_classes = {classes[96*F[ID,ID]+4*j] for j in range(24)}
    silent = sum(n for c,n in sizes.items() if c in frozen_classes)
    for i, pair in enumerate(families):
        expected_silent = all(g[:2] == ID[:2] for g in pair)
        assert all((classes[96*i+4*j] in frozen_classes) == expected_silent
                   for j in range(24))
    print('Frozen-equivalent classes:', len(frozen_classes), 'models:', silent)
    assert silent == 96
    print('All 96 have fixed codes or mutations restricted to the silent meta roles.')
    print('One silent rewrite:', mutable(0, ID, 2, (META_SWAP, ID)))
    print('One frozen transition:', mutable(0, ID, 2, (ID, ID)))
    assert Counter(sizes.values()) == {2: 6336, 8: 144}
    assert len(sizes) == 6480 and sizes[rich] == 2
    print('No necessity of recursion, intrinsic meaning or selfhood established.')


if __name__ == '__main__':
    run()
