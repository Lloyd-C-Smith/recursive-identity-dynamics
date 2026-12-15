"""Compare all pairs of report channels under matched interventions."""
from collections import Counter, deque
from itertools import combinations, product, permutations

from rid_identity.revision import learn_reset
from rid_identity.boundaries import from_memory
from rid_identity.epistemic import infer_access
from rid_identity.publication import audit_publication

A = ('a', 'b')
O = ('0', '1')
CHANNELS = ('p', 'q', 'r')


def state(word):
    s = 0
    for a in word:
        s ^= 1 << A.index(a)
    return s


def learn_world():
    # The training callback exposes only whether both hidden bits are on.
    run = learn_reset(A, O, lambda w: str(int(state(w) == 3)),
                      budget=20, max_depth=5)
    if run.model is None or len(run.model.models) != 1:
        raise ValueError('no unique bounded predictive model')
    return run


def representatives(discovery):
    if len(discovery.models) != 1:
        raise ValueError('cannot select states from ambiguous models')
    m = discovery.models[0]
    k = len(discovery.actions)
    paths = {0: ()}
    queue = deque([0])
    while queue:
        i = queue.popleft()
        for j, a in enumerate(discovery.actions):
            t = m.transitions[i*k+j]
            if t not in paths:
                paths[t] = paths[i]+(a,)
                queue.append(t)
    return {str(i): paths[i] for i in sorted(paths)}


def perspective(contexts, channels, receipts):
    """Find every matching pair from (context, issued bit, channel, outcome).

    A pair must share a baseline partition, respond to the intervention
    and agree under a single binary recoding across the whole table.
    """
    contexts, channels = tuple(contexts), tuple(channels)
    if len(channels) < 2 or len(set(channels)) != len(channels):
        raise ValueError('at least two distinct channels required')
    table = {}
    for c, q, p, y in receipts:
        key = (c, q, p)
        if c not in contexts or q not in O or p not in channels or y not in O:
            raise ValueError('invalid receipt')
        if key in table and table[key] != y:
            raise ValueError('contradictory receipt')
        table[key] = y
    if set(table) != set(product(contexts, O, channels)):
        raise ValueError('complete matched intervention receipts required')

    access = infer_access(contexts, channels, [
        (p, c, d, table[c, '0', p] != table[d, '0', p])
        for p in channels for c, d in combinations(contexts, 2)
    ])
    assert len(access.models) == 1
    partitions = dict(zip(access.processes, access.models[0]))
    publication = {
        p: audit_publication(contexts, O, [
            (c, q, table[c, q, p]) for c, q in product(contexts, O)
        ])
        for p in access.processes
    }
    forecasts = {
        p: {row.context: row.status for row in audit.rows}
        for p, audit in publication.items()
    }
    affected = tuple(p for p, audit in publication.items()
                     if any(row.influence == 'present' for row in audit.rows))
    # Sorting labels gives reproducible output. Every unordered pair is tested.
    read_matches = tuple((p, r) for p, r in combinations(access.processes, 2)
                         if partitions[p] == partitions[r])
    aligned = tuple((p, r) for p, r in read_matches if len({
        table[c, q, p] == table[c, q, r] for c, q in product(contexts, O)
    }) == 1)
    candidates = tuple((p, r) for p, r in aligned if p in affected and r in affected)
    degrees = Counter(p for pair in candidates for p in pair)
    status = {p: 'unmatched' if degrees[p] == 0 else 'unique' if degrees[p] == 1 else 'ambiguous'
              for p in access.processes}
    return dict(read_matches=read_matches, affected=affected, aligned=aligned,
                candidates=candidates, status=status, forecasts=forecasts)


def measure(paths, masks, command):
    # Only this simulator sees the wiring. Issuing 0 leaves the state unchanged.
    return [
        (c, q, p, str((state(w + (command if q == '1' else ())) & mask).bit_count() % 2))
        for c, w in paths.items() for q in O
        for p, mask in zip(CHANNELS, masks, strict=True)
    ]


def check_renamings(paths, data, result):
    """Transport measurements and results under every state and channel permutation."""
    checked = 0
    for order in permutations(paths):
        ren = dict(zip(paths, order))
        for labels in permutations(CHANNELS):
            names = dict(zip(CHANNELS, labels))
            renamed = perspective(paths, CHANNELS, [
                (ren[c], q, names[p], y) for c, q, p, y in data
            ])
            for key in ('read_matches', 'aligned', 'candidates'):
                expected = {frozenset((names[p], names[r])) for p, r in result[key]}
                assert {frozenset(pair) for pair in renamed[key]} == expected
            assert set(renamed['affected']) == {names[p] for p in result['affected']}
            for p in CHANNELS:
                assert renamed['status'][names[p]] == result['status'][p]
                assert renamed['forecasts'][names[p]] == {
                    ren[c]: status for c, status in result['forecasts'][p].items()
                }
            checked += 1
    return checked


def run():
    run_result = learn_world()
    model = run_result.model
    paths = representatives(model)
    held = [(w, str(int(state(w) == 3))) for n in range(6, 10) for w in product(A, repeat=n)]
    check = model.validate(held)
    assert check == dict(exact=960, ambiguous=0, failures=())
    cuts = from_memory(model)[0]['cuts']
    print(f"{run_result.spent} queries, {model.minimum_states} states, "
          f"{len(model.models)} minimum model, {len(model.grammar().words)} grammar classes, "
          f"{len(cuts)} cuts, {sum(c['primitive_selective'] for c in cuts)} primitive-selective, "
          f"{sum(c['composed_selective'] for c in cuts)} composed-selective, "
          f"{check['exact']} held-out predictions")

    # Agreement at baseline and sensitivity to a command can conceal a mismatch.
    data = measure(paths, (1, 2, 1), ('a',))
    altered = [(c, q, p, '1' if p == 'p' and q == '1' and state(paths[c]) & 1 else y)
               for c, q, p, y in data]
    mismatch = perspective(paths, CHANNELS, altered)
    assert mismatch['read_matches'] == (('p', 'r'),)
    assert mismatch['affected'] == ('p', 'r') and not mismatch['candidates']
    inverted = [(c, q, p, str(1 - int(y)) if p == 'p' else y) for c, q, p, y in data]
    assert perspective(paths, CHANNELS, inverted)['candidates'] == (('p', 'r'),)

    counts, degrees = Counter(), Counter()
    checked = 0
    for masks in product((1, 2, 3), repeat=3):
        wiring = dict(zip(CHANNELS, masks))
        for command in (('a',), ('b',), ('a', 'b')):
            data = measure(paths, masks, command)
            result = perspective(paths, CHANNELS, data)
            expected = tuple((p, r) for p, r in combinations(CHANNELS, 2)
                             if wiring[p] == wiring[r]
                             and (wiring[p] & state(command)).bit_count() % 2)
            assert result['candidates'] == expected
            counts[len(expected)] += 1
            degrees.update(result['status'].values())
            checked += check_renamings(paths, data, result)
    print('Cases by number of matching pairs', dict(sorted(counts.items())))
    print('Channels by number of partners', dict(sorted(degrees.items())))
    print('Relabelling checks', checked)


if __name__ == '__main__':
    run()
