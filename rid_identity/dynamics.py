"""Finite, anonymous, local causal dynamics with explicit observation capacity.

Indices and time steps belong to the simulator. The common compiled local law
receives only a process's current finite state and an unordered inbox.
"""
from collections import deque
from dataclasses import dataclass, field
from math import comb
from types import MappingProxyType


def _int(x, name, low, high=None):
    if type(x) is not int or x < low or (high is not None and x > high):
        raise ValueError(f"invalid {name}: {x!r}")
    return x


def _dimensions(states, messages, degree):
    _int(states, "state count", 1)
    _int(messages, "message count", 1, 64)
    _int(degree, "degree bound", 0, 64)
    count = comb(degree + messages, messages)
    if states * count > 1_000_000:
        raise ValueError("local transition table exceeds one million entries")
    return count


def _histograms(messages, degree):
    if messages == 0:
        yield ()
    else:
        for n in range(degree + 1):
            for suffix in _histograms(messages - 1, degree - n):
                yield (n,) + suffix


@dataclass(frozen=True)
class LocalLaw:
    """An immutable finite law; all functions are evaluated at compilation."""
    states: int
    messages: int
    max_degree: int
    emissions: tuple
    offers: tuple
    transitions: tuple
    _inboxes: object = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        count = _dimensions(self.states, self.messages, self.max_degree)
        emissions = tuple(self.emissions)
        offers = tuple(self.offers)
        rows = tuple(tuple(row) for row in self.transitions)
        if len(emissions) != self.states or len(offers) != self.states or len(rows) != self.states:
            raise ValueError("one emission, offer and transition row per state required")
        for x in emissions:
            _int(x, "emission", 0, self.messages - 1)
        for x in offers:
            _int(x, "channel offer", 0)
        for row in rows:
            if len(row) != count:
                raise ValueError("incomplete transition row")
            for x in row:
                _int(x, "next state", 0, self.states - 1)
        object.__setattr__(self, "emissions", emissions)
        object.__setattr__(self, "offers", offers)
        object.__setattr__(self, "transitions", rows)
        object.__setattr__(self, "_inboxes", MappingProxyType({
            h: i for i, h in enumerate(_histograms(self.messages, self.max_degree))
        }))

    @classmethod
    def compile(cls, *, states, messages, max_degree, emit, offer, update):
        """Compile a total law from local functions; no callable retained at runtime."""
        _dimensions(states, messages, max_degree)
        histograms = tuple(_histograms(messages, max_degree))
        return cls(states, messages, max_degree,
                   tuple(emit(s) for s in range(states)),
                   tuple(offer(s) for s in range(states)),
                   tuple(tuple(update(s, h) for h in histograms) for s in range(states)))

    @property
    def state_bits(self):
        return (self.states - 1).bit_length()

    @property
    def message_bits(self):
        return (self.messages - 1).bit_length()

    @property
    def inbox_bits(self):
        return (len(self._inboxes) - 1).bit_length()

    def next_state(self, state, inbox):
        _int(state, "state", 0, self.states - 1)
        h = tuple(inbox)
        if len(h) != self.messages or any(type(x) is not int or x < 0 for x in h):
            raise ValueError("invalid inbox histogram")
        if h not in self._inboxes:
            raise ValueError("inbox exceeds degree bound")
        return self.transitions[state][self._inboxes[h]]


@dataclass(frozen=True)
class World:
    """A supplied potential interaction graph and one shared finite local law."""
    law: LocalLaw
    size: int
    edges: tuple
    _neighbors: tuple = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        _int(self.size, "world size", 1)
        if not isinstance(self.law, LocalLaw):
            raise ValueError("expected a LocalLaw")
        edges = set()
        neighbors = [set() for _ in range(self.size)]
        for pair in self.edges:
            a, b = pair
            _int(a, "endpoint", 0, self.size - 1)
            _int(b, "endpoint", 0, self.size - 1)
            if a == b:
                raise ValueError("self loops are not supported")
            edge = (min(a, b), max(a, b))
            if edge in edges:
                raise ValueError("duplicate potential edge")
            edges.add(edge)
            neighbors[a].add(b)
            neighbors[b].add(a)
        if any(len(ns) > self.law.max_degree for ns in neighbors):
            raise ValueError("potential graph exceeds local degree bound")
        object.__setattr__(self, "edges", tuple(sorted(edges)))
        object.__setattr__(self, "_neighbors", tuple(tuple(sorted(ns)) for ns in neighbors))

    def validate(self, state):
        state = tuple(state)
        if len(state) != self.size:
            raise ValueError("one state per process required")
        for s in state:
            _int(s, "state", 0, self.law.states - 1)
        return state

    def active_edges(self, state):
        state = self.validate(state)
        offers = self.law.offers
        return tuple((a, b) for a, b in self.edges
                     if offers[state[a]] != 0 and offers[state[a]] == offers[state[b]])

    def inboxes(self, state):
        state = self.validate(state)
        hist = [[0] * self.law.messages for _ in range(self.size)]
        for a, b in self.active_edges(state):
            hist[a][self.law.emissions[state[b]]] += 1
            hist[b][self.law.emissions[state[a]]] += 1
        return tuple(tuple(row) for row in hist)

    def activation(self, selected):
        if selected is None:
            return tuple(range(self.size))
        indices = tuple(selected)
        for i in indices:
            _int(i, "activation index", 0, self.size - 1)
        if len(set(indices)) != len(indices):
            raise ValueError("duplicate activation index")
        return tuple(sorted(indices))

    def step(self, state, *, active=None):
        """Snapshot update; active=None updates all, active=(i,) is a local event."""
        state = self.validate(state)
        selected = self.activation(active)
        hist = self.inboxes(state)
        result = list(state)
        for i in selected:
            result[i] = self.law.next_state(state[i], hist[i])
        return tuple(result)

    def run(self, initial, steps, *, schedule=None):
        """Replay a supplied activation schedule, defaulting to parallel updates."""
        _int(steps, "steps", 0)
        state = self.validate(initial)
        if schedule is None:
            activations = (tuple(range(self.size)),) * steps
        else:
            activations = tuple(self.activation(a) for a in schedule)
            if len(activations) != steps:
                raise ValueError("schedule length must equal steps")
        frames = [state]
        links = [self.active_edges(state)]
        for a in activations:
            state = self.step(state, active=a)
            frames.append(state)
            links.append(self.active_edges(state))
        return Trace(tuple(frames), tuple(links), activations)

    def intervene(self, state, replacements):
        result = list(self.validate(state))
        for i, s in replacements.items():
            _int(i, "intervention index", 0, self.size - 1)
            result[i] = _int(s, "intervention state", 0, self.law.states - 1)
        return tuple(result)

    def distances(self, source):
        """Shortest path in the supplied potential graph, not inferred geometry."""
        _int(source, "source", 0, self.size - 1)
        dist = [None] * self.size
        dist[source] = 0
        todo = deque([source])
        while todo:
            a = todo.popleft()
            for b in self._neighbors[a]:
                if dist[b] is None:
                    dist[b] = dist[a] + 1
                    todo.append(b)
        return tuple(dist)


@dataclass(frozen=True)
class Trace:
    frames: tuple
    links: tuple
    activations: tuple

    def link_events(self):
        """Appearances/disappearances between consecutive stored frames."""
        return tuple((tuple(sorted(set(b) - set(a))), tuple(sorted(set(a) - set(b))))
                     for a, b in zip(self.links, self.links[1:]))


@dataclass(frozen=True)
class Probe:
    control: Trace
    perturbed: Trace
    first_difference: tuple
    affected: tuple
    recovery_step: object


def matched_probe(world, initial, replacements, steps, *, schedule=None):
    """Change initial state only; replay identical schedules and immutable law."""
    initial = world.validate(initial)
    changed = world.intervene(initial, replacements)
    if initial == changed:
        raise ValueError("intervention must change at least one state")
    control = world.run(initial, steps, schedule=schedule)
    perturbed = world.run(changed, steps, schedule=control.activations)
    differences = tuple(tuple(i for i, (a, b) in enumerate(zip(x, y)) if a != b)
                        for x, y in zip(control.frames, perturbed.frames))
    first = tuple(next((t for t, d in enumerate(differences) if i in d), None)
                  for i in range(world.size))
    recovery = next((t for t, d in enumerate(differences) if not d), None)
    return Probe(control, perturbed, first, differences, recovery)


def response_graph(world, initial, steps, *, schedule=None, max_probes=10000):
    """Exhaustive one-process state interventions at one initial frame.

    A directed edge records a detected state response in at least one probe.
    SCCs are candidate reciprocal groups in this context, not identities.
    """
    _int(steps, "steps", 0)
    _int(max_probes, "probe budget", 0)
    initial = world.validate(initial)
    if world.size * (world.law.states - 1) > max_probes:
        raise ValueError("intervention family exceeds probe budget")
    activation = world.run(initial, steps, schedule=schedule).activations
    latencies = [[None] * world.size for _ in range(world.size)]
    for i in range(world.size):
        for s in range(world.law.states):
            if s == initial[i]:
                continue
            probe = matched_probe(world, initial, {i: s}, steps, schedule=activation)
            for j, t in enumerate(probe.first_difference):
                if i != j and t is not None:
                    old = latencies[i][j]
                    latencies[i][j] = t if old is None else min(old, t)
    reach = [{i} | {j for j, t in enumerate(row) if t is not None}
             for i, row in enumerate(latencies)]
    for k in range(world.size):
        for i in range(world.size):
            if k in reach[i]:
                reach[i].update(reach[k])
    groups = []
    unseen = set(range(world.size))
    while unseen:
        i = min(unseen)
        group = tuple(j for j in sorted(reach[i]) if i in reach[j])
        unseen.difference_update(group)
        if len(group) > 1:
            groups.append(group)
    edges = tuple((i, j) for i, row in enumerate(latencies)
                  for j, t in enumerate(row) if t is not None)
    return {"edges": edges, "latencies": tuple(tuple(row) for row in latencies),
            "reciprocal_groups": tuple(groups),
            "probes": world.size * (world.law.states - 1)}
