"""Causal interventions and independent predictions for the routing laboratory."""
from itertools import product
import unittest

from examples.grounded_routing_lab import build_routing_experiment
from rid_identity.routing import RailCircuit


def value(key, context):
    return ((key >> 3) & 1) ^ ((key & context).bit_count() % 2)


def corruption_key(mask):
    """Interpolate the four independently flipped basis labels."""
    intercept = mask & 1
    coefficients = sum((((mask >> (i+1)) & 1) ^ intercept) << i
                       for i in range(3))
    return coefficients | (intercept << 3)


class GroundedRoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.experiment = build_routing_experiment()
        cls.ends = {name: stop for name, _, stop in cls.experiment.phase_ranges}

    def selected(self, bits, cells):
        return tuple(i for i, c in enumerate(cells) if bits[c])

    def segment(self, bits, start, stop):
        e = self.experiment
        return RailCircuit(e.circuit.cells, e.circuit.gates[start:stop]).run(bits).bits

    def test_all_keys_and_action_orders(self):
        e = self.experiment
        for key, order in product(range(16), repeat=2):
            run = e.run(key, action_order=order, payload=0, nuisance=1)
            bits = run.bits
            self.assertEqual(self.selected(bits, e.bank), (key,))
            self.assertTrue(run.complete)
            for group, context in enumerate((0, 1, 2, 4)):
                for second in range(2):
                    row = e.archive[2*group+second]
                    recorded = tuple(bits[c] for c in row)
                    action = ((order >> group) & 1) ^ second
                    expected = tuple((context >> i) & 1 for i in range(3))
                    self.assertEqual(recorded, expected +
                                     (action, int(action == value(key, context))))
            for context, probe in zip((3, 5, 6, 7), e.probes):
                self.assertEqual((bits[probe.ready], bits[probe.route], bits[probe.output]),
                                 (1, value(key, context), 0))

    def test_first_readout_channels_have_equal_width_and_different_partitions(self):
        e = self.experiment
        channels = {}
        for scramble in (0, 15):
            outputs = [[] for _ in e.probes]
            for payload, nuisance in product((0, 1), repeat=2):
                bits = e.run(6, scramble=scramble, payload=payload,
                             nuisance=nuisance).bits
                for i, probe in enumerate(e.probes):
                    self.assertEqual(bits[probe.ready], 1)
                    outputs[i].append(bits[probe.output])
            channels[scramble] = tuple(tuple(c) for c in outputs)
        self.assertEqual(channels[0], ((0, 0, 1, 1),)*4)
        self.assertEqual(channels[15], ((0, 1, 0, 1),)*4)
        # Maintenance feedback is intentionally excluded: combined with the
        # readout it reveals whether that bit matches the target.
        for target, nuisance in zip(channels[0], channels[15]):
            self.assertEqual((len(set(target)), len(set(nuisance))), (2, 2))
            self.assertEqual(target[0], target[1])
            self.assertNotEqual(nuisance[0], nuisance[1])
            self.assertEqual(nuisance[0], nuisance[2])
            self.assertNotEqual(target[0], target[2])

    def test_record_scramble_rescue_and_intervention_timing(self):
        e = self.experiment
        for key, mask in product((0, 5, 10, 15), range(16)):
            common = dict(action_order=9, payload=0, nuisance=1)
            corrupted = e.run(key, scramble=mask, **common)
            rescued = e.run(key, scramble=mask, rescue=mask, **common)
            late = e.run(key, post_scramble=mask, **common)
            self.assertEqual(self.selected(corrupted.bits, e.bank),
                             (key ^ corruption_key(mask),))
            self.assertEqual(self.selected(rescued.bits, e.bank), (key,))
            self.assertEqual(self.selected(late.bits, e.bank), (key,))
            self.assertEqual(tuple(corrupted.bits[c] for row in e.archive for c in row),
                             tuple(late.bits[c] for row in e.archive for c in row))
            self.assertEqual({r.steps for r in (corrupted, rescued, late)},
                             {len(e.circuit.gates)})
            self.assertEqual({r.allocated_cells for r in (corrupted, rescued, late)},
                             {e.circuit.allocated_cells})
            for probe in e.probes:
                self.assertEqual((rescued.bits[probe.output], late.bits[probe.output]),
                                 (0, 0))

    def test_clamp_blocks_and_transplant_transfers_the_effect(self):
        e = self.experiment
        for key in range(16):
            uncluttered = e.run(key, clamp=True, payload=0, nuisance=1).bits
            corrupted = e.run(key, scramble=7, clamp=True, payload=0, nuisance=1).bits
            self.assertEqual(self.selected(corrupted, e.bank), (0,))
            for p in e.probes:
                self.assertEqual(corrupted[p.output], uncluttered[p.output])
            donor = key ^ 8  # Flip the route in every context.
            transferred = e.run(key, transplant=donor, payload=0, nuisance=1).bits
            self.assertEqual(self.selected(transferred, e.bank), (donor,))
            self.assertTrue(all(transferred[p.output] == 1 for p in e.probes))

    def test_rank_deficient_history_preserves_ambiguity(self):
        e = self.experiment
        for key in range(16):
            bits = e.run(key, training=(0, 0, 1, 2), payload=1, nuisance=0,
                         next_payload=1).bits
            self.assertEqual(set(self.selected(bits, e.bank)), {key, key ^ 4})
            self.assertEqual(tuple(bits[p.ready] for p in e.probes), (1, 0, 0, 0))
            self.assertEqual(tuple(bits[p.output] for p in e.probes), (1, 0, 0, 0))
            self.assertEqual(tuple(bits[p.next_ready] for p in e.probes), (1, 0, 0, 0))

    def test_contradictory_record_abstains(self):
        e = self.experiment
        cut = self.ends["rescue"]
        bits = list(self.segment(e.prepare(5, action_order=13, payload=1), 0, cut))
        bits[e.archive[0][4]] ^= 1  # One outcome, not its paired outcome.
        result = self.segment(bits, cut, len(e.circuit.gates))
        self.assertEqual(self.selected(result, e.candidates), ())
        self.assertEqual(self.selected(result, e.bank), ())
        self.assertTrue(all(result[p.ready] == result[p.output] == 0 for p in e.probes))

    def test_changed_unseen_context_has_identical_history_and_installation(self):
        e = self.experiment
        common = dict(payload=0, nuisance=1, next_payload=1)
        baseline = e.run(11, **common).bits
        changed = e.run(11, test_flip=8, **common).bits
        cells = tuple(c for row in e.archive for c in row) + e.bank
        self.assertEqual(tuple(baseline[c] for c in cells), tuple(changed[c] for c in cells))
        self.assertEqual(tuple(changed[p.output] for p in e.probes), (0, 0, 0, 1))
        self.assertEqual(tuple(changed[p.next_ready] for p in e.probes), (1, 1, 1, 0))

    def test_exhaustion_prevents_early_installation(self):
        e = self.experiment
        for budget in (0, self.ends["training"], self.ends["inference"]-1,
                       self.ends["inference"]):
            run = e.run(7, budget=budget, payload=1)
            self.assertFalse(run.complete)
            self.assertEqual(run.steps, budget)
            self.assertEqual(self.selected(run.bits, e.bank), ())
            self.assertTrue(all(run.bits[p.output] == 0 for p in e.probes))
            self.assertEqual(run.allocated_cells, e.circuit.allocated_cells)

    def test_hidden_key_has_no_post_training_path_into_the_learned_bank(self):
        e = self.experiment
        cut = self.ends["training"]
        prefix = self.segment(e.prepare(5, action_order=10, payload=0, nuisance=1), 0, cut)
        for replacement in range(16):
            edited = list(prefix)
            for i, cell in enumerate(e.law):
                edited[cell] = (replacement >> i) & 1
            result = self.segment(edited, cut, len(e.circuit.gates))
            self.assertEqual(self.selected(result, e.bank), (5,))
            for context, p in zip((3, 5, 6, 7), e.probes):
                self.assertEqual(result[p.route], value(5, context))
                self.assertEqual(result[p.physical_key], value(replacement, context))

    def test_feedback_recovers_old_target_but_reserve_gates_fresh_payload(self):
        e = self.experiment
        for mask, payload, nuisance in product((0, 15), (0, 1), (0, 1)):
            second_channels = [[] for _ in e.probes]
            for following in (0, 1):
                bits = e.run(6, scramble=mask, payload=payload, nuisance=nuisance,
                             next_payload=following).bits
                for i, probe in enumerate(e.probes):
                    self.assertEqual(bits[probe.output] ^ (1-bits[probe.reserve]),
                                     payload)
                    second_channels[i].append(bits[probe.next_output])
            expected = [0, 1] if mask == 0 or payload == nuisance else [0, 0]
            self.assertEqual(second_channels, [expected]*4)


if __name__ == "__main__":
    unittest.main()
