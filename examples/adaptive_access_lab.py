"""Gate 15: finite self-maintenance of a diagnostic recording interface.

A single unrolled conservative circuit executes warm-up, one hidden fault,
repair attempts and subsequent operations. All packets, blanks, scratch cells
and execution tokens exist at preparation. The controller receives no correct
label: it reads valid copies of its own action and physical charge transition.
The supplied plant law, task, wiring, record semantics and policy family remain
assumptions. Operational permits and component inventories are abstract tokens,
not a thermodynamic energy model or a theory of phenomenal observers.
"""
from dataclasses import dataclass
from itertools import product
import json

from rid_identity.routing import RailCircuit, RailExchange, RailGate


POLICIES = ("frozen", "alternate", "revision", "preemptive_repair",
            "repair_repeat", "repair_switch")


def _integer(value, low, high, name):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"invalid {name}: {value!r}")
    return value


@dataclass(frozen=True)
class RoundRecord:
    pre: tuple
    post: tuple
    archive_before: tuple
    archive_after: tuple
    valid: int
    action: int
    recorded_action: int
    attempted_operation: int
    coupling: int
    delivered: tuple
    guess_before: int
    guess_after: int
    repair_request: int
    repair_performed: int
    spare_snapshot: int
    health_snapshot: int
    repair_attempted_snapshot: int
    loss: int
    inferred: int
    source_packet: tuple
    operation_spent: int
    repair_spent: int


@dataclass(frozen=True)
class AdaptiveExperiment:
    capacity: int
    circuit: RailCircuit
    default_bits: tuple
    environment: int
    apparatus: int
    fault_controls: tuple
    repair_effective: int
    policy_flags: tuple
    reserve: tuple
    source_packets: tuple
    operation_spent: tuple
    repair_spent: tuple
    health: int
    spare: int
    component_discards: tuple
    guess: int
    oscillator: int
    repair_attempted: int
    warmup: RoundRecord
    rounds: tuple
    phase_ranges: tuple

    @property
    def permit_cells(self):
        return (self.reserve + tuple(c for packet in self.source_packets for c in packet)
                + self.operation_spent + self.repair_spent)

    @property
    def component_cells(self):
        return (self.health, self.spare) + self.component_discards

    def prepare(self, *, environment_flip=0, apparatus_flip=0,
                recorder_damage=0, policy="revision", repair_effective=True):
        """Prepare faults and policy switches; learned states are never loaded."""
        for value in (environment_flip, apparatus_flip, recorder_damage):
            _integer(value, 0, 1, "fault bit")
        if policy not in POLICIES or type(repair_effective) is not bool:
            raise ValueError("invalid policy or repair-effectiveness flag")
        bits = list(self.default_bits)
        for index, value in zip(self.fault_controls,
                                (environment_flip, apparatus_flip, recorder_damage)):
            bits[index] = value
        bits[self.repair_effective] = int(repair_effective)
        flags = (policy == "alternate", policy not in ("frozen", "alternate"),
                 policy == "preemptive_repair", policy in ("repair_repeat", "repair_switch"),
                 policy == "repair_switch")
        for index, value in zip(self.policy_flags, flags):
            bits[index] = int(value)
        return tuple(bits)

    def run(self, *, budget=None, **preparation):
        return self.circuit.run(self.prepare(**preparation), budget=budget)


def build_adaptive_experiment(capacity=3, rounds=8):
    """Compile one lifetime; no resource or memory is reset between rounds."""
    _integer(capacity, 1, 16, "capacity")
    _integer(rounds, 0, 32, "round count")
    initial, gates, phases = [], [], []

    def cell(value=0):
        initial.append(value)
        return len(initial) - 1

    def register(n, value=0):
        return tuple(cell(value) for _ in range(n))

    def gate(target, *controls):
        gates.append(RailGate(target, controls))

    def xor(*sources, constant=0):
        result = cell()
        if constant:
            gate(result)
        for source in sources:
            gate(result, (source, 1))
        return result

    def conjunction(*conditions):
        if not conditions:
            return cell(1)
        result = cell()
        gate(result, *conditions[:2])
        for condition in conditions[2:]:
            successor = cell()
            gate(successor, (result, 1), condition)
            result = successor
        return result

    def either(left, right):
        result = xor(left, right)
        gate(result, (left, 1), (right, 1))
        return result

    def swap(flag, left, right):
        gates.append(RailExchange(left, right, ((flag, 1),)))

    def snapshot(cells):
        return tuple(xor(c) for c in cells)

    def phase(name, start):
        phases.append((name, start, len(gates)))

    environment, apparatus = cell(), cell()
    fault_controls = register(3)
    repair_effective = cell(1)
    policy_flags = register(5)
    alternate, revision, preemptive, reactive, switch = policy_flags
    reserve = register(capacity, 1)
    health, spare, guess = cell(1), cell(1), cell(1)
    oscillator, repair_attempted = cell(), cell()
    fault_discard = cell()
    discards, packets, op_spent, repair_spent = [fault_discard], [], [], []

    def consume(enabled, sink):
        # Freeze selectors before transfers: exactly the last ready unary cell.
        selectors = []
        for i, source in enumerate(reserve):
            conditions = [(enabled, 1), (source, 1)]
            if i + 1 < capacity:
                conditions.append((reserve[i + 1], 0))
            selectors.append(conjunction(*conditions))
        for selected, source in zip(selectors, reserve):
            swap(selected, source, sink)

    def replenish(coupling, source):
        # Each fresh packet token can fill at most the first empty unary slot.
        selectors = []
        for i, target in enumerate(reserve):
            conditions = [(coupling, 1), (source, 1), (target, 0)]
            if i:
                conditions.append((reserve[i - 1], 1))
            selectors.append(conjunction(*conditions))
        for selected, target in zip(selectors, reserve):
            swap(selected, source, target)
        return xor(source, constant=1)

    def operation(name, *, warmup=False, previous_valid=None, first=False):
        start = len(gates)
        guess_before = xor(guess)
        if warmup:
            requested = cell()
        else:
            proactive = conjunction((preemptive, 1)) if first else cell()
            responsive = conjunction((reactive, 1), (previous_valid, 0))
            reason = either(proactive, responsive)
            requested = conjunction((reason, 1), (repair_attempted, 0))
            gate(repair_attempted, (requested, 1))
            toggle = conjunction((requested, 1), (switch, 1))
            gate(guess, (toggle, 1))
        phase(name + "_policy", start)
        start = len(gates)
        repair_sink = cell()
        repair_spent.append(repair_sink)
        performed = conjunction((requested, 1), (reserve[0], 1), (spare, 1))
        consume(performed, repair_sink)
        old_component, new_component = cell(), cell()
        discards.extend((old_component, new_component))
        effective = conjunction((performed, 1), (repair_effective, 1))
        swap(performed, spare, new_component)
        swap(effective, health, old_component)
        swap(effective, health, new_component)
        phase(name + "_repair", start)
        start = len(gates)
        action = cell()
        if not warmup:
            gate(action, (guess, 1))
            difference = xor(guess, oscillator)
            gate(action, (alternate, 1), (difference, 1))
        phase(name + "_action", start)
        start = len(gates)
        pre = snapshot(reserve)
        attempted = xor(reserve[0])
        matches = xor(action, environment, apparatus, constant=1)
        coupling = conjunction((attempted, 1), (matches, 1))
        sink = cell()
        op_spent.append(sink)
        consume(attempted, sink)
        packet = register(2, 1)
        packets.append(packet)
        delivered = tuple(replenish(coupling, source) for source in packet)
        post = snapshot(reserve)
        health_snapshot, spare_snapshot = snapshot((health, spare))
        attempted_snapshot = xor(repair_attempted)
        phase(name + "_plant", start)
        start = len(gates)
        valid = conjunction((health, 1), (reserve[0], 1))
        archived_before = tuple(conjunction((valid, 1), (source, 1)) for source in pre)
        archived_after = tuple(conjunction((valid, 1), (source, 1)) for source in post)
        recorded_action = conjunction((valid, 1), (action, 1))
        phase(name + "_recording", start)
        start = len(gates)
        loss = cell()
        for before, after in zip(archived_before, archived_after):
            lost = conjunction((before, 1), (after, 0))
            loss = either(loss, lost)
        inferred = xor(recorded_action, loss)
        update = xor(valid) if warmup else conjunction((valid, 1), (revision, 1))
        difference = xor(guess, inferred)
        gate(guess, (update, 1), (difference, 1))
        guess_after = xor(guess)
        if not warmup:
            gate(oscillator)
        phase(name + "_revision", start)
        return RoundRecord(pre, post, archived_before, archived_after, valid, action,
                           recorded_action, attempted, coupling, delivered, guess_before,
                           guess_after, requested, performed, spare_snapshot,
                           health_snapshot, attempted_snapshot, loss, inferred, packet,
                           sink, repair_sink)

    warmup = operation("warmup", warmup=True)
    start = len(gates)
    gate(environment, (fault_controls[0], 1))
    gate(apparatus, (fault_controls[1], 1))
    swap(fault_controls[2], health, fault_discard)
    phase("fault", start)
    records = []
    previous_valid = warmup.valid
    for index in range(rounds):
        record = operation(f"round_{index}", previous_valid=previous_valid, first=index == 0)
        records.append(record)
        previous_valid = record.valid
    return AdaptiveExperiment(capacity, RailCircuit(len(initial), tuple(gates)),
                              tuple(initial), environment, apparatus, fault_controls,
                              repair_effective, policy_flags, reserve, tuple(packets),
                              tuple(op_spent), tuple(repair_spent), health, spare,
                              tuple(discards), guess, oscillator, repair_attempted,
                              warmup, tuple(records), tuple(phases))


def _ordinary(capacity, rounds, key, damaged, policy, effective):
    """Independent integer recurrence; never sets the physical circuit state."""
    reserve, health, spare, guess, attempted, valid = capacity, 1 - damaged, 1, 0, False, True
    records = []
    for index in range(rounds):
        before_guess = guess
        request = (not attempted and ((policy == "preemptive_repair" and index == 0)
                   or (policy in ("repair_repeat", "repair_switch") and not valid)))
        if request:
            attempted = True
            if policy == "repair_switch":
                guess ^= 1
        performed = bool(request and reserve and spare)
        if performed:
            reserve -= 1
            spare = 0
            if effective:
                health = 1
        action = index % 2 if policy == "alternate" else guess
        before = reserve
        operates = reserve > 0
        coupled = bool(operates and action == key)
        delivered = 0
        if operates:
            reserve -= 1
            if coupled:
                delivered = min(2, capacity - reserve)
                reserve += delivered
        valid = bool(health and reserve)
        loss = int(bool(valid) and reserve < before)
        inferred = (action ^ loss) if valid else 0
        if valid and policy not in ("frozen", "alternate"):
            guess = inferred
        records.append((before, reserve, int(valid), action, int(operates), int(coupled),
                        delivered, before_guess, guess, int(request), int(performed),
                        spare, health, int(attempted), loss, inferred))
    return tuple(records)


def verify():
    """Audit every finite policy/fault/resource case against an ordinary model."""
    cases = 0
    summaries, resources = [], []
    for capacity in range(1, 5):
        experiment = build_adaptive_experiment(capacity)
        resources.append(dict(capacity=capacity, data_cells=experiment.circuit.cells,
                              gate_events=len(experiment.circuit.gates),
                              initial_permits=capacity + 18,
                              initial_components=2))
        transcripts = {}
        for e, b, damage, policy, effective in product(range(2), range(2), range(2), POLICIES, (False, True)):
            result = experiment.run(environment_flip=e, apparatus_flip=b,
                                    recorder_damage=damage, policy=policy,
                                    repair_effective=effective)
            bits = result.bits
            expected = _ordinary(capacity, 8, e ^ b, damage, policy, effective)
            assert result.complete and result.steps == len(experiment.circuit.gates)
            assert result.total_occupation == experiment.circuit.allocated_cells
            assert sum(bits[c] for c in experiment.permit_cells) == capacity + 18
            assert sum(bits[c] for c in experiment.component_cells) == 2
            assert bits[experiment.warmup.guess_before] == 1
            assert bits[experiment.warmup.guess_after] == 0
            assert sum(bits[c] for c in experiment.warmup.post) == capacity
            accessible = []
            for record, wanted in zip(experiment.rounds, expected):
                observed = (sum(bits[c] for c in record.pre), sum(bits[c] for c in record.post),
                            bits[record.valid], bits[record.action], bits[record.attempted_operation],
                            bits[record.coupling], sum(bits[c] for c in record.delivered),
                            bits[record.guess_before], bits[record.guess_after],
                            bits[record.repair_request], bits[record.repair_performed],
                            bits[record.spare_snapshot], bits[record.health_snapshot],
                            bits[record.repair_attempted_snapshot], bits[record.loss], bits[record.inferred])
                assert observed == wanted, (capacity, e, b, damage, policy, effective, observed, wanted)
                for snapshot in (record.pre, record.post):
                    values = tuple(bits[c] for c in snapshot)
                    assert values == tuple(sorted(values, reverse=True))
                accessible.append((bits[record.action], bits[record.valid], bits[record.recorded_action],
                                   tuple(bits[c] for c in record.archive_before),
                                   tuple(bits[c] for c in record.archive_after),
                                   bits[record.guess_after], bits[record.repair_request]))
            transcript = tuple(accessible)
            signature = (e ^ b, damage, policy, effective)
            if signature in transcripts:
                assert transcripts[signature] == transcript
            transcripts[signature] = transcript
            summaries.append(dict(capacity=capacity, environment=e, apparatus=b,
                                  damaged=damage, policy=policy, effective=effective,
                                  alive=bool(sum(bits[c] for c in experiment.reserve)),
                                  successful_operations=sum(bits[r.coupling] for r in experiment.rounds),
                                  repairs=sum(bits[r.repair_performed] for r in experiment.rounds),
                                  first_valid=next((i for i, r in enumerate(experiment.rounds)
                                                    if bits[r.valid]), None)))
            cases += 1
    return dict(model="Gate 15: self-maintained diagnostic access", cases=cases,
                post_fault_rounds=8, resources=resources, results=summaries,
                limits=["Finite supplied lifetime, plant, recorder and six-policy family",
                        "Ready permits and component tokens are not thermodynamic energy",
                        "Survival, useful coupling and physical-cause identification differ",
                        "All paired environment/apparatus causes retain identical local transcripts"])


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
