import itertools
import unittest

from rid_identity.dynamics import LocalLaw, World, matched_probe, response_graph
from rid_identity.protocols import repair_experiment, reliability_experiment, geometry_experiment, law_family_experiment


def spreading_law():
    return LocalLaw.compile(states=2, messages=2, max_degree=2,
                            emit=lambda s: s, offer=lambda s: 1,
                            update=lambda s, h: int(bool(s or h[1])))


class DynamicsTests(unittest.TestCase):
    def test_bounded_and_total(self):
        law = spreading_law()
        self.assertEqual((law.state_bits, law.message_bits, law.inbox_bits), (1, 1, 3))
        self.assertEqual(law.next_state(0, (0, 1)), 1)
        with self.assertRaises(ValueError):
            law.next_state(0, (0, 3))
        with self.assertRaises(ValueError):
            World(law, 4, ((0, 1), (0, 2), (0, 3)))
        with self.assertRaises(ValueError):
            World(law, 2, ((0, 1), (1, 0)))
        with self.assertRaises(ValueError):
            LocalLaw.compile(states=2, messages=2, max_degree=2,
                             emit=lambda s: 9, offer=lambda s: 1, update=lambda s, h: 0)

    def test_compiled_law_has_no_live_callable(self):
        flag = [0]
        law = LocalLaw.compile(states=2, messages=1, max_degree=1,
                               emit=lambda s: 0, offer=lambda s: 1,
                               update=lambda s, h: flag[0])
        flag[0] = 1
        self.assertEqual(World(law, 1, ()).step((1,)), (0,))

    def test_matched_cone(self):
        w = World(spreading_law(), 4, ((0, 1), (1, 2), (2, 3)))
        p = matched_probe(w, (0,) * 4, {0: 1}, 3)
        self.assertEqual(p.first_difference, (0, 1, 2, 3))
        self.assertEqual(w.distances(0), (0, 1, 2, 3))
        self.assertIsNone(p.recovery_step)
        self.assertEqual(p.control.activations, p.perturbed.activations)
        a = matched_probe(w, (0,) * 4, {0: 1}, 3, schedule=[(3,), (2,), (1,)])
        self.assertEqual(a.first_difference, (0, 3, None, None))
        self.assertEqual(response_graph(w, (0,) * 4, 3)["reciprocal_groups"], ((0, 1, 2, 3),))
        with self.assertRaises(ValueError):
            response_graph(w, (0,) * 4, 3, max_probes=3)

    def test_relabelling_exhaustively(self):
        edges = ((0, 1), (1, 2), (2, 3))
        law = spreading_law()
        w = World(law, 4, edges)
        for p in itertools.permutations(range(4)):
            v = World(law, 4, tuple((p[i], p[j]) for i, j in edges))
            def permute(state):
                out = [None] * 4
                for i in range(4):
                    out[p[i]] = state[i]
                return tuple(out)
            for s in itertools.product((0, 1), repeat=4):
                self.assertEqual(v.step(permute(s)), permute(w.step(s)))
                for i in range(4):
                    self.assertEqual(v.step(permute(s), active=(p[i],)),
                                     permute(w.step(s, active=(i,))))

    def test_repair(self):
        report = repair_experiment()
        for c in report["cases"]:
            self.assertEqual(c["links"], ((), ((0, 1), (1, 2)), ((0, 1), (1, 2))))
            self.assertTrue(c["recovered"])
            self.assertFalse(c["isolated_recovers"])
            self.assertFalse(c["wrong_message_recovers"])
            self.assertEqual(c["wrong_message_payload"], 1 - c["bit"])
        self.assertEqual(report["cases"][0]["isolated_final_state"],
                         report["cases"][1]["isolated_final_state"])

    def test_reliability(self):
        report = reliability_experiment()
        self.assertEqual(report["correct"], 4)
        self.assertEqual(report["cue_blind_correct"], 2)
        self.assertEqual(report["best_final_token_only"], 2)
        self.assertTrue(report["fixed_transition_controller"])


    def test_geometry(self):
        report = geometry_experiment()
        self.assertEqual(len(report["open_cases"]), 10)
        self.assertTrue(all(c["agrees"] for c in report["open_cases"]))
        self.assertEqual(report["closed_support_distance"], (0, 1, 2))
        self.assertEqual(report["closed_first_difference"], (0, None, None))
        self.assertEqual(report["delayed_first_difference"], (0, 2, 3, 4, 5))


    def test_exhaustive_family(self):
        report = law_family_experiment()
        self.assertEqual(report["laws"], 256)
        self.assertGreater(report["coupling_dependent_cases"], 0)
        self.assertLessEqual(report["coupling_dependent_cases"], report["mutually_repairable_cases"])
        self.assertLessEqual(report["mutually_repairable_cases"], report["fixed_point_cases"])
        self.assertEqual(report["laws_repairing_both_consensus_states"], 0)
        self.assertTrue(report["witnesses"])


if __name__ == "__main__":
    unittest.main()
