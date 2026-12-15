"""Exact reversible binary observation synthesis on finite supplied maps."""
from collections import Counter, deque
from dataclasses import dataclass
from math import prod


class SynthesisLimit(ValueError):
    """A supplied computation bound was exceeded; not an impossibility proof."""


def _insert(v, code, basis):
    while v:
        i = v.bit_length() - 1
        if i not in basis:
            basis[i] = (v, code)
            return True
        row, c = basis[i]
        v ^= row
        code ^= c
    return False


def _solve(v, basis):
    code = 0
    while v:
        item = basis.get(v.bit_length() - 1)
        if item is None:
            return None
        row, c = item
        v ^= row
        code ^= c
    return code


def _pack(values):
    return sum(1 << i for i, v in enumerate(values) if v)


@dataclass(frozen=True)
class ConstructiveSpace:
    """Independent projected readout vectors with physically executable words."""
    width: int
    vectors: tuple
    words: tuple
    full_rank: int | None

    @property
    def rank(self):
        return len(self.vectors)

    def synthesize(self, ones, *, known=None):
        """Return witness words for a total or partial bit mask; None if impossible.

        Unspecified positions are unconstrained. This is exact for this span,
        not a minimum gate-cost search.
        """
        if known is None:
            known = (1 << self.width) - 1
        if (type(ones) is not int or type(known) is not int or
                not 0 <= known < (1 << self.width) or ones < 0 or ones & ~known):
            raise ValueError('invalid partial observation specification')
        basis = {}
        if not ones:
            return ()
        for i, vector in enumerate(self.vectors):
            if _insert(vector & known, 1 << i, basis):
                code = _solve(ones, basis)
                if code is not None:
                    return tuple(w for k, w in enumerate(self.words) if code >> k & 1)
        return None


class ReversibleObservation:
    """Total permutations, fixed binary readout and an independent XOR recorder.

    State indices and move names are analyst-supplied. The recorder never
    controls a physical move. Program tokens are move names or the reserved C.
    """
    def __init__(self, readout, transitions, inverses, costs=None):
        self.readout = tuple(readout)
        n = len(self.readout)
        if not n or any(v not in (0, 1) for v in self.readout):
            raise ValueError('nonempty binary readout required')
        self.maps = {a: tuple(t) for a, t in transitions.items()}
        self.inverses = dict(inverses)
        if any(not isinstance(a, str) or not a or a == 'C' for a in self.maps):
            raise ValueError('invalid move name')
        if set(self.maps) != set(self.inverses):
            raise ValueError('each move needs an inverse')
        for a, t in self.maps.items():
            b = self.inverses[a]
            if (len(t) != n or set(t) != set(range(n)) or b not in self.maps or
                    self.inverses[b] != a or len(self.maps[b]) != n or
                    any(self.maps[b][t[i]] != i for i in range(n))):
                raise ValueError('moves must be mutual inverse permutations')
        self.costs = {a: 1 for a in (*self.maps, 'C')}
        if costs is not None:
            if set(costs) - self.costs.keys():
                raise ValueError('unknown move cost')
            self.costs.update(costs)
        if any(type(v) is not int or v < 1 for v in self.costs.values()):
            raise ValueError('positive integer operation costs required')

    def quotient(self):
        """All-word operational quotient, using RID's existing minimiser."""
        from .abstraction import causal_quotient
        q = causal_quotient(self.readout, self.maps.values())
        reps = [q.partition.index(i) for i in range(len(set(q.partition)))]
        model = ReversibleObservation(tuple(self.readout[i] for i in reps),
            dict(zip(self.maps, q.transitions)), self.inverses, self.costs)
        return model, q.partition

    def inverse_word(self, word):
        return tuple(self.inverses[a] for a in reversed(tuple(word)))

    def compile(self, words, *, shared=True):
        """Compute/copy/uncompute or a shared-prefix closed traversal.

        Duplicate words cancel mod 2. Shared compilation is tree-walk optimal
        for these fixed words with symmetric move costs, not globally optimal.
        """
        targets = sorted(w for w, k in Counter(tuple(w) for w in words).items() if k % 2)
        if any(a not in self.maps for w in targets for a in w):
            raise ValueError('unknown move')
        if not shared:
            return tuple(a for w in targets for a in (*w, 'C', *self.inverse_word(w)))
        marked = set(targets)
        children = {}
        for w in targets:
            for i, a in enumerate(w):
                children.setdefault(w[:i], set()).add(a)
        program = []
        # Iterative depth-first traversal also permits long selected words.
        stack = [((), None)]
        while stack:
            w, token = stack.pop()
            if token is not None:
                program.append(token)
                continue
            if w in marked:
                program.append('C')
            for a in sorted(children.get(w, ()), reverse=True):
                stack.extend([((), self.inverses[a]), (w + (a,), None), ((), a)])
        return tuple(program)

    def cost(self, program):
        return sum(self.costs[a] for a in program)

    def execute(self, program, state, recorder=0):
        if type(state) is not int or not 0 <= state < len(self.readout) or recorder not in (0, 1):
            raise ValueError('invalid preparation or recorder')
        for a in program:
            if a == 'C':
                recorder ^= self.readout[state]
            else:
                state = self.maps[a][state]
        return state, recorder

    def span(self, preparations=None, *, max_rank=10000):
        """Exact pullback closure and its projection onto supplied preparations.

        Expanding only independent full-domain vectors is sufficient by
        linearity. Every retained basis vector has an actual physical word.
        """
        n = len(self.readout)
        points = tuple(range(n) if preparations is None else preparations)
        if not points or any(type(i) is not int or not 0 <= i < n for i in points):
            raise ValueError('invalid preparation indices')
        if type(max_rank) is not int or max_rank < 1:
            raise ValueError('positive rank budget required')
        full, projected = {}, {}
        queue = deque()
        def retain(v, w):
            if _insert(v, 0, full):
                if len(full) > max_rank:
                    raise SynthesisLimit('constructive rank budget exceeded')
                queue.append((v, w))
        retain(_pack(self.readout), ())
        vectors, words = [], []
        # A permutation pullback transports each set bit via the inverse.
        routes = {a: tuple(1 << i for i in self.maps[self.inverses[a]]) for a in self.maps}
        while queue:
            v, w = queue.popleft()
            z = _pack((v >> i) & 1 for i in points)
            if _insert(z, 0, projected):
                vectors.append(z)
                words.append(w)
            for a, route in routes.items():
                bits, u = v, 0
                while bits:
                    low = bits & -bits
                    u |= route[low.bit_length() - 1]
                    bits ^= low
                retain(u, (a,) + w)
        return ConstructiveSpace(len(points), tuple(vectors), tuple(words), len(full))


def parity_error(probability, recordings):
    """Independent recorder flips only; all physical moves otherwise perfect."""
    if not 0 <= probability <= 1 or type(recordings) is not int or recordings < 0:
        raise ValueError('invalid recorder error model')
    return (1 - (1 - 2 * probability) ** recordings) / 2


def path_reliability(probability, programs):
    """Probability of following the true path under independent recording flips."""
    return prod(1 - parity_error(probability, tuple(p).count('C')) for p in programs)


def space_from_words(model, preparations, words, *, stop_rank=None):
    """Project supplied words in order; optionally stop at a certified target rank.

    Without a saturation/closure certificate this is only a lower bound on the
    full constructive space. full_rank is None because it is not computed.
    """
    points = tuple(preparations)
    if not points or any(type(i) is not int or not 0 <= i < len(model.readout) for i in points):
        raise ValueError('invalid preparation indices')
    if stop_rank is not None and (type(stop_rank) is not int or not 0 <= stop_rank <= len(points)):
        raise ValueError('invalid stopping rank')
    basis, vectors, selected = {}, [], []
    if stop_rank == 0:
        return ConstructiveSpace(len(points), (), (), None)
    for word in words:
        word = tuple(word); states = points
        for a in word:
            t = model.maps[a]; states = tuple(t[i] for i in states)
        v = _pack(model.readout[i] for i in states)
        if _insert(v, 0, basis):
            vectors.append(v); selected.append(word)
            if len(vectors) == stop_rank:
                break
    if stop_rank is not None and len(vectors) != stop_rank:
        raise SynthesisLimit('specified word library did not reach stopping rank')
    return ConstructiveSpace(len(points), tuple(vectors), tuple(selected), None)
