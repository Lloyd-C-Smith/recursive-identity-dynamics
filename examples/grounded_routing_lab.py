"""Gate 14: archived action/outcome binding changes later physical access.

All runtime learning, switching, recording and maintenance uses RailGate events.
The independently implemented ordinary learner below is an audit, not the
controller. Tasks, wiring, clock, prepared blanks and the affine law family
are supplied. Auditor interventions are not actions available to the agent.
"""
from dataclasses import dataclass
from itertools import product
import json

from rid_identity.abstraction import canonical
from rid_identity.interpretation import affine_candidates
from rid_identity.routing import RailCircuit, RailGate


def _number(value, limit, name):
    if type(value) is not int or not 0 <= value < limit:
        raise ValueError(f"invalid {name}: {value!r}")
    return value


def _four_bits(value, name):
    values = (value,) * 4 if type(value) is int else tuple(value)
    if len(values) != 4:
        raise ValueError(f"{name} requires one bit or four bits")
    return tuple(_number(v, 2, name) for v in values)


@dataclass(frozen=True)
class RoutingProbe:
    context: tuple
    payload: int
    nuisance: int
    next_payload: int
    flip: int
    possible: tuple
    ready: int
    route: int
    physical_key: int
    paths: tuple
    output: int
    reserve: int
    next_ready: int
    next_output: int


@dataclass(frozen=True)
class RoutingExperiment:
    circuit: RailCircuit
    default_bits: tuple
    law: tuple
    contexts: tuple
    action_seeds: tuple
    archive: tuple
    candidates: tuple
    bank: tuple
    scramble_controls: tuple
    rescue_controls: tuple
    post_controls: tuple
    clamp_control: int
    transplant_control: int
    donor: tuple
    probes: tuple
    phase_ranges: tuple

    def prepare(self, key, *, action_order=0, training=(0, 1, 2, 4),
                scramble=0, rescue=0, post_scramble=0, clamp=False,
                transplant=None, payload=0, nuisance=0, next_payload=0,
                test_flip=0):
        """Prepare external inputs and auditor switches, never learned cells."""
        _number(key, 16, "affine key")
        _number(action_order, 16, "action order")
        training = tuple(training)
        if len(training) != 4:
            raise ValueError("four training contexts are required")
        for x in training:
            _number(x, 8, "training context")
        for value in (scramble, rescue, post_scramble, test_flip):
            _number(value, 16, "audit mask")
        if type(clamp) is not bool:
            raise ValueError("clamp must be Boolean")
        if transplant is not None:
            _number(transplant, 16, "donor key")
        payload = _four_bits(payload, "payload")
        nuisance = _four_bits(nuisance, "nuisance")
        following = _four_bits(next_payload, "next payload")
        state = list(self.default_bits)
        for i, cell in enumerate(self.law):
            state[cell] = (key >> i) & 1
        for group, context in enumerate(self.contexts):
            for i, cell in enumerate(context):
                state[cell] = (training[group] >> i) & 1
            state[self.action_seeds[group]] = (action_order >> group) & 1
        for controls, mask in ((self.scramble_controls, scramble),
                               (self.rescue_controls, rescue),
                               (self.post_controls, post_scramble)):
            for i, cell in enumerate(controls):
                state[cell] = (mask >> i) & 1
        state[self.clamp_control] = int(clamp)
        state[self.transplant_control] = int(transplant is not None)
        for k, cell in enumerate(self.donor):
            state[cell] = int(k == (0 if transplant is None else transplant))
        for i, probe in enumerate(self.probes):
            state[probe.payload] = payload[i]
            state[probe.nuisance] = nuisance[i]
            state[probe.next_payload] = following[i]
            state[probe.flip] = (test_flip >> i) & 1
        return tuple(state)

    def run(self, key, *, budget=None, **preparation):
        return self.circuit.run(self.prepare(key, **preparation), budget=budget)


def build_routing_experiment():
    """Compile one fixed circuit shared by every comparison and control."""
    initial, gates, phases = [], [], []

    def cell(bit=0):
        initial.append(bit)
        return len(initial) - 1

    def register(n):
        return tuple(cell() for _ in range(n))

    def gate(target, *controls):
        gates.append(RailGate(target, controls))

    def copy(source, target):
        gate(target, (source, 1))

    def swap(flag, left, right):
        gate(left, (flag, 1), (right, 1))
        gate(right, (flag, 1), (left, 1))
        gate(left, (flag, 1), (right, 1))

    def parity(key, context):
        result = cell()
        if key & 8:
            gate(result)
        for i, source in enumerate(context):
            if key & (1 << i):
                copy(source, result)
        return result

    def physical_parity(law, context):
        result = cell()
        copy(law[3], result)
        for coefficient, source in zip(law[:3], context):
            gate(result, (coefficient, 1), (source, 1))
        return result

    def logical_or(left, right):
        result = cell()
        copy(left, result)
        copy(right, result)
        gate(result, (left, 1), (right, 1))
        return result

    def end_phase(name, start):
        phases.append((name, start, len(gates)))

    law, seeds = register(4), register(4)
    contexts = tuple(register(3) for _ in range(4))
    for context, value in zip(contexts, (0, 1, 2, 4)):
        for i, target in enumerate(context):
            initial[target] = (value >> i) & 1
    before, rescue, after = register(4), register(4), register(4)
    clamp, transplant = cell(), cell()
    prior, donor = register(16), register(16)
    initial[prior[0]] = initial[donor[0]] = 1
    archive = []
    start = len(gates)
    for group, context in enumerate(contexts):
        for second in range(2):
            action = cell()
            copy(seeds[group], action)
            if second:
                gate(action)
            outcome = physical_parity(law, context)
            copy(action, outcome)
            gate(outcome)
            row = register(5)
            for source, target in zip(context + (action, outcome), row):
                copy(source, target)
            archive.append(row)
    end_phase("training", start)
    for name, controls in (("scramble", before), ("rescue", rescue)):
        start = len(gates)
        for group, control in enumerate(controls):
            swap(control, archive[2 * group][4], archive[2 * group + 1][4])
        end_phase(name, start)
    start = len(gates)
    bound = []
    for row in archive:
        value = cell()
        gate(value)
        copy(row[3], value)
        copy(row[4], value)
        bound.append(value)
    candidates = []
    for key in range(16):
        consistent = cell(1)
        for row, value in zip(archive, bound):
            predicted = parity(key, row[:3])
            agreement = cell()
            gate(agreement)
            copy(predicted, agreement)
            copy(value, agreement)
            successor = cell()
            gate(successor, (consistent, 1), (agreement, 1))
            consistent = successor
        candidates.append(consistent)
    end_phase("inference", start)
    bank = register(16)
    start = len(gates)
    for source, target in zip(candidates, bank):
        copy(source, target)
    end_phase("installation", start)
    start = len(gates)
    for group, control in enumerate(after):
        swap(control, archive[2 * group][4], archive[2 * group + 1][4])
    end_phase("post_scramble", start)
    for name, flag, other in (("clamp", clamp, prior),
                              ("transplant", transplant, donor)):
        start = len(gates)
        for left, right in zip(bank, other):
            swap(flag, left, right)
        end_phase(name, start)
    probes = []
    start = len(gates)
    for x in (3, 5, 6, 7):
        context = tuple(cell((x >> i) & 1) for i in range(3))
        payload, nuisance, following, flip = cell(), cell(), cell(), cell()
        possible = [cell(), cell()]
        for key, candidate in enumerate(bank):
            predicted = parity(key, context)
            for value in (0, 1):
                included = cell()
                gate(included, (candidate, 1), (predicted, value))
                possible[value] = logical_or(possible[value], included)
        ready, route = cell(), cell()
        copy(possible[0], ready)
        copy(possible[1], ready)
        gate(route, (possible[1], 1), (possible[0], 0))
        physical_key = physical_parity(law, context)
        copy(flip, physical_key)
        paths = register(2)
        copy(payload, paths[0])
        copy(nuisance, paths[1])
        swap(physical_key, *paths)
        swap(route, *paths)
        output = cell()
        gate(output, (ready, 1), (paths[0], 1))
        mismatch = cell()
        copy(output, mismatch)
        copy(payload, mismatch)
        reserve = cell(1)
        gate(reserve, (ready, 1), (mismatch, 1))
        next_ready, next_output = cell(), cell()
        gate(next_ready, (ready, 1), (reserve, 1))
        gate(next_output, (next_ready, 1), (following, 1))
        probes.append(RoutingProbe(context, payload, nuisance, following, flip,
                                   tuple(possible), ready, route, physical_key,
                                   paths, output, reserve, next_ready, next_output))
    end_phase("future_access", start)
    return RoutingExperiment(RailCircuit(len(initial), tuple(gates)),
                             tuple(initial), law, contexts, seeds, tuple(archive),
                             tuple(candidates), bank, before, rescue, after,
                             clamp, transplant, donor, tuple(probes), tuple(phases))


def _affine(key, context):
    return (key & (context | 8)).bit_count() % 2


def _ordinary_candidates(key, training, mask=0):
    observations = tuple((x, _affine(key, x) ^ ((mask >> i) & 1))
                         for i, x in enumerate(training))
    return affine_candidates(3, observations)


def verify():
    """Exhaustive finite controls; no empirical or observer-selection claim."""
    experiment = build_routing_experiment()
    runs = 0
    channel_checks = 0
    feedback_checks = 0

    def check(key, **options):
        nonlocal runs, feedback_checks
        result = experiment.run(key, **options)
        runs += 1
        bits = result.bits
        training = options.get("training", (0, 1, 2, 4))
        mask = options.get("scramble", 0) ^ options.get("rescue", 0)
        expected = _ordinary_candidates(key, training, mask)
        assert tuple(k for k, c in enumerate(experiment.candidates) if bits[c]) == expected
        installed = ((options["transplant"],) if options.get("transplant") is not None
                     else (0,) if options.get("clamp", False) else expected)
        assert tuple(k for k, c in enumerate(experiment.bank) if bits[c]) == installed
        assert result.complete and result.steps == len(experiment.circuit.gates)
        assert result.total_occupation == result.allocated_cells == experiment.circuit.allocated_cells
        p = _four_bits(options.get("payload", 0), "payload")
        n = _four_bits(options.get("nuisance", 0), "nuisance")
        q = _four_bits(options.get("next_payload", 0), "next payload")
        flip = options.get("test_flip", 0)
        for i, (x, probe) in enumerate(zip((3, 5, 6, 7), experiment.probes)):
            predictions = {_affine(k, x) for k in installed}
            ready = len(predictions) == 1
            route = int(predictions == {1})
            true_route = _affine(key, x) ^ ((flip >> i) & 1)
            value = (p[i] if route == true_route else n[i]) if ready else 0
            reserve = int(not (ready and value != p[i]))
            assert (bits[probe.ready], bits[probe.route], bits[probe.output],
                    bits[probe.reserve], bits[probe.next_ready], bits[probe.next_output]) == (
                        int(ready), route, value, reserve,
                        int(ready and reserve), int(ready and reserve) * q[i])
            if ready:
                # Success feedback is extra information: do not describe the
                # first-readout partition as the complete transcript channel.
                assert bits[probe.output] ^ (1 - bits[probe.reserve]) == p[i]
                feedback_checks += 1
        return bits

    def channels(key, **options):
        nonlocal channel_checks
        outputs = [[] for _ in range(4)]
        correct = active = second = 0
        for p, n in product(range(2), repeat=2):
            bits = check(key, payload=p, nuisance=n, next_payload=1, **options)
            for i, probe in enumerate(experiment.probes):
                outputs[i].append((bits[probe.ready], bits[probe.output]))
                active += bits[probe.ready]
                correct += int(bool(bits[probe.ready]) and bits[probe.output] == p)
                second += bits[probe.next_ready]
        channel_checks += 4
        return tuple(canonical(values) for values in outputs), correct, active, second

    for key, order in product(range(16), repeat=2):
        check(key, action_order=order, payload=0, nuisance=1, next_payload=1)
    target, nuisance = (0, 0, 1, 1), (0, 1, 0, 1)
    for key in range(16):
        partitions, correct, active, second = channels(key)
        assert partitions == (target,) * 4 and correct == active == second == 16
    counts = {name: dict(target=0, nuisance=0, constant=0,
                         correct=0, active=0, second=0)
              for name in ("scrambled", "rescued", "post_installation", "clamped")}
    for key, mask in product(range(16), repeat=2):
        options = {"scrambled": dict(scramble=mask),
                   "rescued": dict(scramble=mask, rescue=mask),
                   "post_installation": dict(post_scramble=mask),
                   "clamped": dict(scramble=mask, clamp=True)}
        for name, preparation in options.items():
            partitions, correct, active, second = channels(key, **preparation)
            item = counts[name]
            item["correct"] += correct
            item["active"] += active
            item["second"] += second
            for partition in partitions:
                assert partition in (target, nuisance, (0, 0, 0, 0))
                label = "target" if partition == target else "nuisance" if partition == nuisance else "constant"
                item[label] += 1
    assert counts["scrambled"]["target"] == counts["scrambled"]["nuisance"] == 512
    assert counts["rescued"]["target"] == counts["post_installation"]["target"] == 1024
    assert counts["clamped"]["target"] == counts["clamped"]["nuisance"] == 512
    for key, donor in product(range(16), repeat=2):
        check(key, transplant=donor, payload=0, nuisance=1, next_payload=1)
    rank_deficient = dict(ready_contexts=0, abstained_contexts=0)
    outside_family = dict(correct=0, active=0, second=0)
    for key in range(16):
        partitions, correct, active, second = channels(key, training=(0, 0, 1, 2))
        assert partitions == (target,) + ((0, 0, 0, 0),) * 3
        assert correct == active == second == 4
        rank_deficient["ready_contexts"] += 1
        rank_deficient["abstained_contexts"] += 3
        partitions, correct, active, second = channels(key, test_flip=8)
        assert partitions == (target,) * 3 + (nuisance,)
        assert (correct, active, second) == (14, 16, 14)
        for field, value in (("correct", correct), ("active", active), ("second", second)):
            outside_family[field] += value
    return {"model": "Gate 14: grounded physical routing", "runs": runs,
            "channel_checks": channel_checks,
            "active_feedback_reconstruction_checks": feedback_checks,
            "data_cells": experiment.circuit.cells,
            "gate_events": len(experiment.circuit.gates),
            "execution_token_cells": len(experiment.circuit.gates),
            "total_dual_rail_cells": experiment.circuit.allocated_cells,
            "physical_rails": 2 * experiment.circuit.allocated_cells,
            "archive_bits": 40, "candidate_bank_bits": 16,
            "training_episodes": 8, "held_out_contexts": [3, 5, 6, 7],
            "baseline_key_order_checks": 256, "transplant_key_pairs": 256,
            "controls": counts, "rank_deficient": rank_deficient,
            "outside_family": outside_family,
            "phase_ranges": experiment.phase_ranges,
            "limits": ["Supplied task, affine hypothesis family, wiring, clock and blanks",
                       "Conserved occupation and event tokens are not thermodynamic energy",
                       "Record perturbations, clamps and transplants are external audits",
                       "Ordinary finite adaptive control reproduces all reported behaviour",
                       "No unique observer, consciousness or geometry is derived"]}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
