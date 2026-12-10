"""Support-separating adaptive binary experiments with explicit saturation checks."""
from collections import defaultdict
from dataclasses import dataclass
from .prospective import _transforms
from .constructive import SynthesisLimit


@dataclass(frozen=True)
class Diagnostic:
    reordering: int
    zero: tuple
    one: tuple


@dataclass(frozen=True)
class DiagnosticTree:
    # Node references are either an integer or a tuple of terminal candidates.
    root: object
    nodes: tuple
    branches: tuple
    depths: tuple

    def identify(self, observe):
        """observe(Diagnostic) returns one bit; return terminal candidate set."""
        ref = self.root
        while isinstance(ref, int):
            b = observe(self.nodes[ref])
            if b not in (0, 1):
                raise ValueError('diagnostic must yield a binary result')
            ref = self.branches[ref][int(b)]
        return ref


def support_components(candidates, supports, *, targets=None):
    """Connected components of overlapping supports (and equal targets, if supplied)."""
    candidates = tuple(sorted(candidates))
    if len(set(candidates)) != len(candidates) or any(not 0 <= i < len(supports) for i in candidates):
        raise ValueError('invalid candidates')
    parent = {i: i for i in candidates}; seen = {}
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i in candidates:
        keys = [(0, c) for c in supports[i]]
        if not keys:
            raise ValueError('each candidate needs a nonempty support')
        if targets is not None:
            keys.append((1, targets[i]))
        for key in keys:
            if key in seen:
                parent[find(i)] = find(seen[key])
            else:
                seen[key] = i
    groups = defaultdict(list)
    for i in candidates:
        groups[find(i)].append(i)
    return tuple(sorted(tuple(g) for g in groups.values()))


def build_diagnostic_tree(supports, reorderings, *, targets=None):
    """Construct a balanced support-separating tree, retaining target classes.

    A sufficient heuristic under saturated binary recording; it is not a
    complete search or a physical cost optimiser. Compile each diagnostic
    with compile_diagnostic to check actual constructive accessibility.
    """
    supports = tuple(frozenset(s) for s in supports); n = len(supports)
    targets = tuple(range(n) if targets is None else targets)
    if not n or len(targets) != n or any(not s for s in supports):
        raise ValueError('nonempty supports and one target per source required')
    maps = _transforms(n, reorderings)
    views = [tuple(supports[j] for j in t) for t in maps]
    nodes, branches, depths = [], [], [None] * n
    def visit(g, depth):
        if len({targets[i] for i in g}) == 1:
            for i in g:
                depths[i] = depth
            return g
        if depth >= 900:
            raise SynthesisLimit('diagnostic depth bound exceeded')
        opts = []
        for k, view in enumerate(views):
            cs = support_components(g, view, targets=targets)
            if len(cs) < 2:
                continue
            weights = [len({targets[i] for i in c}) for c in cs]
            dp = {0: 0}
            for i, w in enumerate(weights):
                for a, mask in list(dp.items()):
                    dp.setdefault(a+w, mask | (1 << i))
            total = sum(weights)
            a = min((a for a in dp if 0 < a < total), key=lambda a: (max(a, total-a), a))
            left = tuple(sorted(i for j, c in enumerate(cs) if dp[a] >> j & 1 for i in c))
            right = tuple(sorted(set(g) - set(left)))
            opts.append((max(a,total-a), max(len(left),len(right)), k, left, right))
        if not opts:
            raise SynthesisLimit('no split found by target-preserving heuristic')
        _, _, k, left, right = min(opts)
        ref = len(nodes); nodes.append(Diagnostic(k,left,right)); branches.append(None)
        branches[ref] = (visit(left, depth+1), visit(right, depth+1))
        return ref
    root = visit(tuple(range(n)), 0)
    return DiagnosticTree(root, tuple(nodes), tuple(branches), tuple(depths))


def compile_diagnostic(space, diagnostic, supports, reorderings):
    """Synthesize the diagnostic on a space indexed by response-class IDs.

    Support components alone suffice only when the projected span is saturated.
    Return None when a disjoint classification is outside the actual span.
    """
    t = reorderings[diagnostic.reordering]
    left = set().union(*(supports[t[i]] for i in diagnostic.zero))
    right = set().union(*(supports[t[i]] for i in diagnostic.one))
    if left & right:
        return None
    if any(type(i) is not int or not 0 <= i < space.width for i in left | right):
        raise ValueError('response class outside the constructive space')
    ones = sum(1 << i for i in right)
    known = sum(1 << i for i in left | right)
    return space.synthesize(ones, known=known)
