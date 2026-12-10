"""Independent Boolean and resource audits for the physical rail interpreter."""
from dataclasses import FrozenInstanceError
from itertools import combinations, permutations, product
import unittest

from rid_identity.routing import RailCircuit, RailExchange, RailGate


def logical_run(bits, gates):
    """Reference Boolean semantics, without physical rails or execution tokens."""
    state = list(bits)
    for gate in gates:
        condition = 1
        for cell, value in gate.controls:
            condition *= int(state[cell] == value)
        if isinstance(gate, RailExchange):
            if condition:
                state[gate.left], state[gate.right] = state[gate.right], state[gate.left]
        else:
            state[gate.target] ^= condition
    return tuple(state)


def three_cell_gates():
    for target in range(3):
        others = tuple(i for i in range(3) if i != target)
        for size in range(3):
            for controls in combinations(others, size):
                for values in product((0, 1), repeat=size):
                    yield RailGate(target, tuple(zip(controls, values)))


class RoutingTests(unittest.TestCase):
    def test_all_three_cell_exchanges(self):
        checks = 0
        for left, right in permutations(range(3), 2):
            control = next(c for c in range(3) if c not in (left, right))
            for conditions in ((), ((control, 0),), ((control, 1),)):
                exchange = RailExchange(left, right, conditions)
                for bits in product((0, 1), repeat=3):
                    run = RailCircuit(3, (exchange,)).run(bits)
                    self.assertEqual(run.bits, logical_run(bits, (exchange,)))
                    self.assertEqual(sum(run.bits), sum(bits))
                    self.assertEqual(run.total_occupation, 4)
                    self.assertEqual(run.fuel, ((0, 1),))
                    self.assertEqual(RailCircuit(3, (exchange, exchange)).run(bits).bits, bits)
                    checks += 1
        self.assertEqual(checks, 144)

    def test_mixed_primitive_program_prefixes(self):
        events = (RailExchange(0, 1, ((2, 1),)), RailGate(2, ((0, 0),)),
                  RailExchange(1, 2), RailGate(0, ((1, 1), (2, 0))),
                  RailExchange(0, 2, ((1, 0),)))
        circuit = RailCircuit(3, events)
        for bits in product((0, 1), repeat=3):
            for budget in range(len(events)+1):
                run = circuit.run(bits, budget=budget)
                self.assertEqual(run.bits, logical_run(bits, events[:budget]))
                self.assertEqual(run.steps, budget)
                self.assertEqual(run.total_occupation, circuit.allocated_cells)
            final = circuit.run(bits).bits
            self.assertEqual(RailCircuit(3, events[::-1]).run(final).bits, bits)

    def test_all_three_cell_gates(self):
        checks = 0
        for gate in three_cell_gates():
            for bits in product((0, 1), repeat=3):
                run = RailCircuit(3, (gate,)).run(bits)
                expected = logical_run(bits, (gate,))
                self.assertEqual(run.bits, expected)
                self.assertEqual(run.rails, tuple((b, 1-b) for b in expected))
                self.assertEqual(run.total_occupation, 4)
                self.assertEqual(run.allocated_cells, 4)
                self.assertEqual(RailCircuit(3, (gate, gate)).run(bits).bits, bits)
                checks += 1
        self.assertEqual(checks, 216)

    def test_all_two_event_programs_and_reverse(self):
        gates = tuple(three_cell_gates())
        checks = 0
        for pair in product(gates, repeat=2):
            circuit = RailCircuit(3, pair)
            reverse = RailCircuit(3, pair[::-1])
            for bits in product((0, 1), repeat=3):
                run = circuit.run(bits)
                self.assertEqual(run.bits, logical_run(bits, pair))
                self.assertEqual(reverse.run(run.bits).bits, bits)
                self.assertEqual(run.total_occupation, 5)
                checks += 1
        self.assertEqual(checks, 5832)

    def test_every_resource_prefix(self):
        gates = (RailGate(0), RailGate(1, ((0, 1),)),
                 RailGate(2, ((0, 0), (1, 1))), RailGate(0, ((2, 0),)))
        circuit = RailCircuit(3, gates)
        for bits in product((0, 1), repeat=3):
            for budget in range(len(gates)+1):
                run = circuit.run(bits, budget=budget)
                self.assertEqual(run.bits, logical_run(bits, gates[:budget]))
                self.assertEqual(run.steps, budget)
                self.assertEqual(run.complete, budget == len(gates))
                self.assertEqual(run.fuel, ((0, 1),)*len(gates))
                self.assertEqual(run.total_occupation, circuit.allocated_cells)
                self.assertEqual(run.allocated_cells, 7)

    def test_false_controls_spend_the_same_resources(self):
        circuit = RailCircuit(2, (RailGate(1, ((0, 1),)),)*3)
        inactive, active = circuit.run((0, 0)), circuit.run((1, 0))
        self.assertEqual(inactive.bits, (0, 0))
        self.assertEqual(active.bits, (1, 1))
        self.assertEqual(inactive.fuel, active.fuel)
        self.assertEqual((inactive.steps, active.steps), (3, 3))
        self.assertEqual(inactive.allocated_cells, active.allocated_cells)

    def test_cell_relabelling(self):
        gates = (RailGate(2, ((0, 1), (1, 0))), RailGate(1, ((2, 1),)),
                 RailGate(0), RailGate(2, ((1, 0),)))
        original = RailCircuit(3, gates)
        for p in permutations(range(3)):
            renamed = RailCircuit(3, tuple(RailGate(p[g.target],
                tuple((p[c], v) for c, v in g.controls)) for g in gates))
            def rename(bits):
                result = [None]*3
                for i, value in enumerate(bits):
                    result[p[i]] = value
                return tuple(result)
            for bits in product((0, 1), repeat=3):
                self.assertEqual(renamed.run(rename(bits)).bits,
                                 rename(original.run(bits).bits))

    def test_snapshots_and_compilation_are_immutable(self):
        controls = [[0, 1]]
        gate = RailGate(1, controls)
        source = [gate]
        circuit = RailCircuit(2, source)
        controls[0][1] = 0
        source.clear()
        initial = [1, 0]
        run = circuit.run(initial)
        initial[0] = 0
        self.assertEqual(run.bits, (1, 1))
        self.assertEqual(gate.controls, ((0, 1),))
        self.assertEqual(circuit.gates, (gate,))
        with self.assertRaises(FrozenInstanceError):
            circuit.cells = 3
        with self.assertRaises(FrozenInstanceError):
            run.steps = 9
        with self.assertRaises(TypeError):
            run.rails[0][0] = 0

    def test_validation(self):
        invalid = (
            lambda: RailGate(-1), lambda: RailGate(True),
            lambda: RailGate(0, ((0, 1),)),
            lambda: RailGate(0, ((1, 1), (1, 0))),
            lambda: RailGate(0, ((1, 2),)),
            lambda: RailGate(0, ((1, 1), (2, 1), (3, 1))),
            lambda: RailExchange(0, 0), lambda: RailExchange(-1, 0),
            lambda: RailExchange(0, True),
            lambda: RailExchange(0, 1, ((0, 1),)),
            lambda: RailExchange(0, 1, ((2, 1), (3, 1))),
            lambda: RailExchange(0, 1, ((2, 2),)),
            lambda: RailCircuit(2, (RailExchange(0, 2),)),
            lambda: RailCircuit(0, ()),
            lambda: RailCircuit(2, (RailGate(2),)),
            lambda: RailCircuit(2, (lambda x: x,)),
            lambda: RailCircuit(2, ()).run((1,)),
            lambda: RailCircuit(1, ()).run((True,)),
            lambda: RailCircuit(1, ()).run((2,)),
            lambda: RailCircuit(1, (RailGate(0),)).run((0,), budget=-1),
            lambda: RailCircuit(1, (RailGate(0),)).run((0,), budget=2),
            lambda: RailCircuit(1, (RailGate(0),)).run((0,), budget=True),
        )
        for call in invalid:
            with self.assertRaises(ValueError):
                call()

    def test_empty_program_is_complete_without_tokens(self):
        run = RailCircuit(2, ()).run((0, 1), budget=0)
        self.assertEqual(run.bits, (0, 1))
        self.assertEqual(run.fuel, ())
        self.assertEqual(run.steps, 0)
        self.assertTrue(run.complete)
        self.assertEqual(run.total_occupation, 2)


if __name__ == "__main__":
    unittest.main()
