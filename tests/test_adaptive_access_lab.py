"""Independent resource recurrence and causal audits of adaptive access."""
from itertools import product
import unittest

from examples.adaptive_access_lab import POLICIES, build_adaptive_experiment
from rid_identity.routing import RailCircuit


def reference_lifetime(capacity, length, key, damaged, policy, effective=True):
    """Integer account of the stated plant and observation-based policies."""
    charge, guess, health, spare = capacity, 0, not damaged, True
    previous_record, repair_requested = True, False
    transcript = []
    for time in range(length):
        request = (not repair_requested and
                   ((policy == "preemptive_repair" and time == 0) or
                    (policy in ("repair_repeat", "repair_switch") and not previous_record)))
        if request:
            repair_requested = True
            if policy == "repair_switch":
                guess = 1-guess
        repaired = bool(request and charge > 0 and spare)
        if repaired:
            charge -= 1
            spare = False
            health = health or effective
        action = time % 2 if policy == "alternate" else guess
        before = charge
        coupling = charge > 0 and action == key
        if charge:
            charge -= 1
            if coupling:
                charge = min(capacity, charge+2)
        previous_record = bool(health and charge > 0)
        if previous_record and policy not in ("frozen", "alternate"):
            guess = action if charge >= before else 1-action
        transcript.append((action, before, charge, int(previous_record),
                           int(coupling), guess, int(request), int(repaired)))
    return tuple(transcript)


class AdaptiveAccessTests(unittest.TestCase):
    def run_segment(self, experiment, bits, start, stop):
        return RailCircuit(experiment.circuit.cells,
                           experiment.circuit.gates[start:stop]).run(bits).bits

    def test_independent_integer_recurrence(self):
        for capacity in range(1, 5):
            e = build_adaptive_experiment(capacity, rounds=8)
            for key, damage, policy in product((0, 1), (0, 1), POLICIES):
                result = e.run(environment_flip=key, recorder_damage=damage, policy=policy)
                bits = result.bits
                observed = tuple((bits[r.action], sum(bits[c] for c in r.pre),
                                  sum(bits[c] for c in r.post), bits[r.valid],
                                  bits[r.coupling], bits[r.guess_after],
                                  bits[r.repair_request], bits[r.repair_performed])
                                 for r in e.rounds)
                self.assertEqual(observed, reference_lifetime(capacity, 8, key, damage, policy))
                operations = sum(bits[c] for c in e.operation_spent)
                repairs = sum(bits[c] for c in e.repair_spent)
                delivered = sum(1-bits[c] for p in e.source_packets for c in p)
                self.assertEqual(sum(bits[c] for c in e.reserve),
                                 capacity - operations - repairs + delivered)
                self.assertEqual(sum(bits[c] for c in e.permit_cells), capacity+18)
                self.assertEqual(sum(bits[c] for c in e.component_cells), 2)
                self.assertEqual(result.steps, len(e.circuit.gates))

    def test_resource_inventories_at_every_primitive_prefix(self):
        e = build_adaptive_experiment(3, rounds=2)
        for budget in range(len(e.circuit.gates)+1):
            run = e.run(environment_flip=1, recorder_damage=1,
                        policy="repair_switch", budget=budget)
            self.assertEqual(sum(run.bits[c] for c in e.permit_cells), 9)
            self.assertEqual(sum(run.bits[c] for c in e.component_cells), 2)
            self.assertEqual(run.total_occupation, e.circuit.allocated_cells)
            self.assertEqual(run.steps, budget)

    def test_failed_last_permit_has_no_record_and_no_free_recharge(self):
        e = build_adaptive_experiment(1, rounds=4)
        bits = e.run(environment_flip=1, policy="revision").bits
        first = e.rounds[0]
        self.assertEqual((bits[first.attempted_operation], bits[first.coupling]), (1, 0))
        self.assertEqual(sum(bits[c] for c in first.post), 0)
        for r in e.rounds:
            self.assertEqual(bits[r.valid], 0)
            self.assertEqual(tuple(bits[c] for c in r.archive_before+r.archive_after), (0, 0))
            self.assertEqual((bits[r.recorded_action], bits[r.guess_after]), (0, 0))
            self.assertEqual(tuple(bits[c] for c in r.source_packet), (1, 1))
        self.assertTrue(all(bits[r.attempted_operation] == 0 for r in e.rounds[1:]))

    def test_success_can_recharge_after_spending_the_last_permit(self):
        e = build_adaptive_experiment(1, rounds=3)
        bits = e.run(policy="revision").bits
        for r in (e.warmup,) + e.rounds:
            self.assertEqual(sum(bits[c] for c in r.pre), 1)
            self.assertEqual(sum(bits[c] for c in r.delivered), 1)
            self.assertEqual(sum(bits[c] for c in r.post), 1)
            self.assertEqual((bits[r.valid], bits[r.coupling]), (1, 1))
        consumed = e.run(policy="preemptive_repair").bits
        self.assertEqual(consumed[e.rounds[0].repair_performed], 1)
        self.assertEqual(consumed[e.rounds[0].attempted_operation], 0)
        self.assertEqual(sum(consumed[c] for c in e.reserve), 0)

    def test_blind_policy_and_repair_counterexamples(self):
        for capacity, policy, key in product((2, 3),
                                             ("alternate", "repair_repeat", "repair_switch"),
                                             (0, 1)):
            e = build_adaptive_experiment(capacity)
            bits = e.run(environment_flip=key, recorder_damage=1, policy=policy).bits
            alive = sum(bits[c] for c in e.reserve) > 0
            successes = sum(bits[r.coupling] for r in e.rounds)
            if policy == "alternate":
                self.assertTrue(alive)
                self.assertEqual(successes, 4)
            elif policy == "repair_switch":
                self.assertEqual(alive, capacity == 3)
                if capacity == 3:
                    self.assertEqual(successes, 7)
            elif capacity == 3:
                self.assertEqual(alive, key == 0)

    def test_paid_sham_repair_does_not_restore_diagnostic_access(self):
        e = build_adaptive_experiment(3, rounds=4)
        common = dict(environment_flip=1, recorder_damage=1, policy="preemptive_repair")
        effective = e.run(**common).bits
        sham = e.run(**common, repair_effective=False).bits
        first = e.rounds[0]
        for bits in (effective, sham):
            self.assertEqual((bits[first.repair_performed], bits[first.spare_snapshot]), (1, 0))
            self.assertEqual((sum(bits[c] for c in first.pre), sum(bits[c] for c in first.post)), (2, 1))
        self.assertEqual((effective[first.valid], sham[first.valid]), (1, 0))
        self.assertEqual((effective[first.guess_after], sham[first.guess_after]), (1, 0))
        self.assertGreater(sum(effective[c] for c in e.reserve), 0)
        self.assertEqual(sum(sham[c] for c in e.reserve), 0)

    def test_revision_reads_archives_not_unrecorded_plant_state(self):
        e = build_adaptive_experiment(3, rounds=1)
        ends = {name: stop for name, _, stop in e.phase_ranges}
        cut, stop = ends["round_0_recording"], ends["round_0_revision"]
        r = e.rounds[0]
        for damage in (0, 1):
            initial = e.prepare(environment_flip=1, recorder_damage=damage, policy="revision")
            prefix = self.run_segment(e, initial, 0, cut)
            expected = self.run_segment(e, prefix, cut, stop)[r.guess_after]
            self.assertEqual(expected, 1-damage)
            raw = (e.environment, e.apparatus, e.health, r.coupling,
                   r.attempted_operation) + e.reserve + r.pre + r.post
            for cell in raw:
                changed = list(prefix)
                changed[cell] ^= 1
                result = self.run_segment(e, changed, cut, stop)
                self.assertEqual(result[r.guess_after], expected)
            if not damage:
                changed = list(prefix)
                # Erase the recorded decrease while leaving the real plant alone.
                for before, after in zip(r.archive_before, r.archive_after):
                    changed[before] = changed[after]
                result = self.run_segment(e, changed, cut, stop)
                self.assertEqual(result[r.guess_after], 0)

    def test_distinct_physical_causes_remain_locally_indistinguishable(self):
        e = build_adaptive_experiment(3, rounds=5)
        for policy, damage in product(POLICIES, (0, 1)):
            pairs = []
            for environment, apparatus in ((1, 0), (0, 1)):
                bits = e.run(environment_flip=environment, apparatus_flip=apparatus,
                             recorder_damage=damage, policy=policy).bits
                pairs.append(tuple((bits[r.valid], bits[r.action], bits[r.recorded_action],
                                    tuple(bits[c] for c in r.archive_before),
                                    tuple(bits[c] for c in r.archive_after),
                                    bits[r.guess_after], bits[r.repair_request])
                                   for r in e.rounds))
            self.assertEqual(*pairs)

    def test_policy_comparisons_share_resources_and_actual_warmup_learning(self):
        e = build_adaptive_experiment(3, rounds=2)
        reference = e.prepare(policy="frozen")
        for policy in POLICIES:
            initial = e.prepare(policy=policy)
            self.assertEqual(initial[e.guess], 1)
            self.assertTrue(all(a == b for i, (a, b) in enumerate(zip(initial, reference))
                                if i not in e.policy_flags))
            run = e.circuit.run(initial)
            self.assertEqual((run.bits[e.warmup.guess_before], run.bits[e.warmup.guess_after]), (1, 0))
            self.assertEqual(run.steps, len(e.circuit.gates))
            self.assertEqual(run.allocated_cells, e.circuit.allocated_cells)

    def test_bounds_and_zero_post_fault_rounds(self):
        e = build_adaptive_experiment(1, rounds=0)
        run = e.run(environment_flip=1, recorder_damage=1)
        self.assertTrue(run.complete)
        self.assertEqual(e.rounds, ())
        self.assertEqual(sum(run.bits[c] for c in e.permit_cells), 3)
        for call in (lambda: build_adaptive_experiment(0),
                     lambda: build_adaptive_experiment(17),
                     lambda: build_adaptive_experiment(rounds=-1),
                     lambda: build_adaptive_experiment(rounds=33),
                     lambda: e.prepare(policy="oracle"),
                     lambda: e.prepare(environment_flip=2),
                     lambda: e.prepare(recorder_damage=True)):
            with self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()
