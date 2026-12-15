import unittest
from itertools import product, permutations
from collections import Counter

from examples.relational_continuity_lab import (
    CUTS, spatial_signature, mixed_signature, history_signature, recode,
    normal_form, relabel, role_orbits,
)


class RelationalContinuityTests(unittest.TestCase):
    def test_spatial_switching_complete(self):
        for a, b in product(range(64), repeat=2):
            self.assertEqual(spatial_signature(a) == spatial_signature(b),
                             (a ^ b) in CUTS)

    def test_history_classification(self):
        signatures = {}
        counts = Counter()
        for a, b, h in product(range(64), range(64), range(16)):
            sig = history_signature(a, b, h)
            nf = normal_form(a, b, h)
            self.assertEqual(signatures.setdefault(sig, nf), nf)
            counts[sig] += 1
        self.assertEqual(len(signatures), 512)
        self.assertEqual(len(set(signatures.values())), 512)
        self.assertEqual(set(counts.values()), {128})
        for sig, nf in signatures.items():
            for f, g in product(range(16), repeat=2):
                self.assertEqual(history_signature(*recode(*nf, f, g)), sig)

    def test_temporal_transport_and_snapshot_false_matches(self):
        counts = Counter()
        for a, b in product(range(64), repeat=2):
            preserving = [h for h in range(16) if mixed_signature(a, b, h) == 0]
            match = spatial_signature(a) == spatial_signature(b)
            self.assertEqual(len(preserving), 2 if match else 0)
            if match:
                self.assertEqual(preserving[0] ^ preserving[1], 15)
                counts['preserving'] += 2
                counts['nonpreserving'] += 14
        self.assertEqual(counts, {'preserving': 1024, 'nonpreserving': 7168})

    def test_identical_snapshots_and_distinct_temporal_maps(self):
        for a in range(64):
            self.assertEqual(mixed_signature(a,a,0), 0)
            self.assertEqual(mixed_signature(a,a,1).bit_count(), 3)
            # A global code inversion at the later time is a gauge change.
            self.assertEqual(history_signature(a,a,0), history_signature(a,a,15))

    def test_no_canonical_vertex_under_switching_automorphisms(self):
        for a in range(64):
            orbits = role_orbits(a)
            self.assertTrue(all(len(o) > 1 for o in orbits))
            for p in permutations(range(4)):
                new = role_orbits(relabel(a,p))
                self.assertEqual(tuple({p[j] for j in o} for o in new),
                                 tuple(set(orbits[p[i]]) for i in range(4)))


if __name__ == '__main__':
    unittest.main()
