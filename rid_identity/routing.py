"""Finite conservative circuits with explicit recording and execution resources.

A logical cell is a pair of physical rails: 0=(0,1), 1=(1,0). A computational
event either swaps one pair conditional on at most two other cells, or
exchanges two complete pairs conditional on at most one other cell. These
are supplied bounded-support reversible gates, not an emergent lattice.
Occupation is conserved; it is not a thermodynamic energy account. Pair
exchanges also conserve the number of logical ready bits at every event.

The supplied clock advances through an immutable gate list. One separate
dual-rail execution token is spent at every event, including an event whose
controls are false. Prepared blanks, wiring and clock are explicit modelling
inputs. Returned states belong to the external audit, not an internal observer.
"""
from dataclasses import dataclass


def _integer(value, name, minimum=0, maximum=None):
    if (type(value) is not int or value < minimum or
            (maximum is not None and value > maximum)):
        raise ValueError(f"invalid {name}: {value!r}")
    return value


@dataclass(frozen=True)
class RailGate:
    """An involution on dual-rail data; controls are (cell, required_bit).

    Target and control cells must be distinct. The gate reads no cell outside
    its support. No predicate or other live callable is retained.
    """
    target: int
    controls: tuple = ()

    def __post_init__(self):
        _integer(self.target, "target cell")
        controls = tuple(tuple(control) for control in self.controls)
        if len(controls) > 2 or any(len(c) != 2 for c in controls):
            raise ValueError("at most two (cell, bit) controls are supported")
        for cell, bit in controls:
            _integer(cell, "control cell")
            _integer(bit, "required bit", maximum=1)
        cells = tuple(cell for cell, _ in controls)
        if self.target in cells or len(set(cells)) != len(cells):
            raise ValueError("target and controls must be distinct cells")
        object.__setattr__(self, "controls", controls)

    @property
    def support(self):
        return tuple(sorted((self.target,) + tuple(c for c, _ in self.controls)))


@dataclass(frozen=True)
class RailExchange:
    """Exchange two complete rail pairs, with at most one separate control.

    This supplied simultaneous-exchange primitive is an involution. Unlike a
    three-CNOT decomposition of a logical swap, it never duplicates a logical
    ready bit between events. A closed inventory using only such exchanges
    preserves its ready-bit count at every primitive event. The primitive is
    not a thermodynamic implementation or a claim about microscopic timing.
    """
    left: int
    right: int
    controls: tuple = ()

    def __post_init__(self):
        _integer(self.left, "left exchange cell")
        _integer(self.right, "right exchange cell")
        if self.left == self.right:
            raise ValueError("exchange cells must be distinct")
        controls = tuple(tuple(control) for control in self.controls)
        if len(controls) > 1 or any(len(c) != 2 for c in controls):
            raise ValueError("at most one (cell, bit) exchange control is supported")
        for control, bit in controls:
            _integer(control, "control cell")
            _integer(bit, "required bit", maximum=1)
            if control in (self.left, self.right):
                raise ValueError("exchange target and control cells must be distinct")
        object.__setattr__(self, "controls", controls)

    @property
    def support(self):
        return tuple(sorted((self.left, self.right) + tuple(c for c, _ in self.controls)))


@dataclass(frozen=True)
class RailRun:
    """Final physical data and token pairs after a supplied clock prefix."""
    rails: tuple
    fuel: tuple
    steps: int
    complete: bool

    @property
    def bits(self):
        """Decoded audit view; not an extra circuit operation or readout."""
        return tuple(pair[0] for pair in self.rails)

    @property
    def total_occupation(self):
        return sum(sum(pair) for pair in self.rails + self.fuel)

    @property
    def allocated_cells(self):
        return len(self.rails) + len(self.fuel)


@dataclass(frozen=True)
class RailCircuit:
    """Fixed program with at most three data cells in each event's support.

    The token and supplied clock are additional execution machinery. A
    circuit can be audited under a smaller token budget without reallocating
    either its data cells or its one-token-per-event storage.
    """
    cells: int
    gates: tuple

    def __post_init__(self):
        _integer(self.cells, "data cell count", minimum=1, maximum=1_000_000)
        gates = tuple(self.gates)
        if len(gates) > 1_000_000:
            raise ValueError("circuit exceeds one million events")
        if any(not isinstance(gate, (RailGate, RailExchange)) for gate in gates):
            raise ValueError("expected RailGate or RailExchange events")
        if any(cell >= self.cells for gate in gates for cell in gate.support):
            raise ValueError("gate support exceeds the allocated data cells")
        object.__setattr__(self, "gates", gates)

    @property
    def allocated_cells(self):
        return self.cells + len(self.gates)

    def run(self, bits, *, budget=None):
        """Prepare initial rails, then execute physical pair swaps only.

        ``bits`` specifies the complete initial data preparation. Later
        computation uses only the compiled events. ``budget`` is the number
        of initially ready execution tokens, between zero and the number of
        events. Remaining tokens are prepared spent. Their storage and total
        occupation are identical for all budgets. Exhaustion stops the clock
        before the next gate's controls are examined.

        The data gates are involutions. Token expenditure and the clock are
        an explicit directed execution convention, not a claim that this
        complete halted machine is an autonomous reversible physical law.
        """
        bits = tuple(bits)
        if len(bits) != self.cells:
            raise ValueError("one initial bit per data cell is required")
        for bit in bits:
            _integer(bit, "initial bit", maximum=1)
        if budget is None:
            budget = len(self.gates)
        _integer(budget, "execution budget", maximum=len(self.gates))
        rails = [[bit, 1 - bit] for bit in bits]
        fuel = [[1, 0] if i < budget else [0, 1]
                for i in range(len(self.gates))]
        steps = 0
        for index, gate in enumerate(self.gates):
            token = fuel[index]
            if token[0] != 1:
                break
            token[0], token[1] = token[1], token[0]
            if all(rails[cell][0] == required for cell, required in gate.controls):
                if isinstance(gate, RailExchange):
                    rails[gate.left], rails[gate.right] = rails[gate.right], rails[gate.left]
                else:
                    target = rails[gate.target]
                    target[0], target[1] = target[1], target[0]
            steps += 1
        return RailRun(tuple(tuple(pair) for pair in rails),
                       tuple(tuple(pair) for pair in fuel), steps,
                       steps == len(self.gates))
