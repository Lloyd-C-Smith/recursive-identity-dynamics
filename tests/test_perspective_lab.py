import unittest
from collections import Counter
from itertools import product

from examples.perspective_lab import (
    A, CHANNELS, check_renamings, learn_world, measure, perspective, representatives, state,
)
from rid_identity.boundaries import from_memory


class PerspectiveLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_result = learn_world()
        cls.paths = representatives(cls.run_result.model)

    def test_integrated_learning_and_grammar(self):
        r = self.run_result
        self.assertEqual((r.spent, r.model.minimum_states, len(r.model.models)), (20, 4, 1))
        self.assertEqual(len(r.model.grammar().words), 4)
        cuts = from_memory(r.model)[0]['cuts']
        self.assertEqual((len(cuts), sum(c['primitive_selective'] for c in cuts)), (3, 1))
        held = [(w,str(int(state(w)==3))) for n in range(6,10) for w in product(A,repeat=n)]
        self.assertEqual(r.model.validate(held), dict(exact=960,ambiguous=0,failures=()))

    def audit(self, data):
        return perspective(self.paths, CHANNELS, data)

    def test_all_pairs_and_all_forecasts(self):
        for masks, command, expected in [
            ((1, 2, 1), ('a',), (('p', 'r'),)),
            ((1, 1, 1), ('a',), (('p', 'q'), ('p', 'r'), ('q', 'r'))),
            ((1, 2, 1), ('b',), ()),
            ((1, 2, 3), ('a',), ()),
            ((1, 2, 2), ('b',), (('q', 'r'),)),
            ((1, 1, 2), ('a',), (('p', 'q'),)),
        ]:
            with self.subTest(masks=masks, command=command):
                result = self.audit(measure(self.paths, masks, command))
                self.assertEqual(result['candidates'], expected)
                for p in CHANNELS:
                    degree = sum(p in pair for pair in expected)
                    self.assertEqual(result['status'][p], ('unmatched', 'unique', 'ambiguous')[degree])
        r = self.audit(measure(self.paths, (1, 2, 1), ('a',)))
        for p in ('p', 'r'):
            self.assertEqual(sorted(r['forecasts'][p].values()),
                             ['impossible', 'impossible', 'multiple', 'multiple'])
        self.assertEqual(list(r['forecasts']['q'].values()), ['unique'] * 4)

    def test_arbitrary_channel_names_order_and_permutations(self):
        data = measure(self.paths, (1, 1, 2), ('a',))
        result = self.audit(data)
        self.assertEqual(check_renamings(self.paths, data, result), 144)
        names = dict(zip(CHANNELS, ('zinc', 'amber', 'blue')))
        renamed = perspective(reversed(self.paths), tuple(reversed(names.values())),
                              [(c, q, names[p], y) for c, q, p, y in reversed(data)])
        self.assertEqual(renamed['candidates'], (('amber', 'zinc'),))
        self.assertEqual(renamed['status'], {names[p]: result['status'][p] for p in CHANNELS})

    def test_matches_per_channel_across_all_wirings(self):
        cases = Counter()
        per_channel = {p: Counter() for p in CHANNELS}
        for masks in product((1, 2, 3), repeat=3):
            for command in (('a',), ('b',), ('a', 'b')):
                result = self.audit(measure(self.paths, masks, command))
                cases[len(result['candidates'])] += 1
                for p in CHANNELS:
                    per_channel[p][result['status'][p]] += 1
        self.assertEqual(cases, {0: 39, 1: 36, 3: 6})
        for counts in per_channel.values():
            self.assertEqual(counts, dict(unique=24, ambiguous=6, unmatched=51))

    def test_false_alignment_and_recoding(self):
        data = measure(self.paths, (1, 2, 1), ('a',))
        altered = [(c, q, p, '1' if p == 'p' and q == '1' and state(self.paths[c]) & 1 else y)
                   for c, q, p, y in data]
        r = self.audit(altered)
        self.assertEqual(r['read_matches'], (('p', 'r'),))
        self.assertEqual(r['affected'], ('p', 'r'))
        self.assertEqual(r['candidates'], ())
        inverted = [(c, q, p, str(1 - int(y)) if p == 'p' else y) for c, q, p, y in data]
        self.assertEqual(self.audit(inverted)['candidates'], (('p', 'r'),))

    def test_incomplete_and_conflicting_receipts(self):
        data = measure(self.paths, (1, 2, 1), ('a',))
        with self.assertRaises(ValueError):
            self.audit(data[:-1])
        c, q, p, y = data[0]
        with self.assertRaises(ValueError):
            self.audit(data + [(c, q, p, str(1 - int(y)))])
        with self.assertRaises(ValueError):
            perspective(self.paths, ('p', 'q', 'p'), data)
        with self.assertRaises(ValueError):
            perspective(self.paths, ('p',), data)


if __name__ == '__main__':
    unittest.main()
