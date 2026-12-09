"""Constructed controls for gated repair and prospective interpretation."""
from itertools import product
from .dynamics import LocalLaw, World, matched_probe


def repair_state(phase, bit=0):
    return 2 * phase + bit


def repair_law():
    """Closed -> listening -> active on an unambiguous incoming bit.

    Phase and payload are encoded in one finite state. The potential graph and
    the transition family are supplied; active links depend on local states.
    """
    def update(s, h):
        phase, bit = divmod(s, 2)
        if phase == 0:
            return repair_state(1)
        if phase == 1:
            if bool(h[0]) != bool(h[1]):
                return repair_state(2, int(bool(h[1])))
        return s
    return LocalLaw.compile(states=6, messages=3, max_degree=2,
                            emit=lambda s: s % 2 if s // 2 == 2 else 2,
                            offer=lambda s: int(s // 2 != 0), update=update)


def repair_experiment():
    law = repair_law()
    world = World(law, 3, ((0, 1), (1, 2)))
    isolated = World(law, 3, ())
    rows = []
    for bit in (0, 1):
        good = repair_state(2, bit)
        opposite = repair_state(2, 1 - bit)
        probe = matched_probe(world, (good,) * 3, {1: repair_state(0)}, 2)
        initial = (good, repair_state(0), good)
        muted = isolated.run(initial, 2)
        wrong = world.run((opposite, repair_state(0), opposite), 2)
        rows.append({"bit": bit, "links": probe.perturbed.links,
                     "recovered": probe.recovery_step == 2,
                     "isolated_recovers": muted.frames[-1][1] == good,
                     "wrong_message_recovers": wrong.frames[-1][1] == good,
                     "wrong_message_payload": wrong.frames[-1][1] % 2,
                     "isolated_final_state": muted.frames[-1][1]})
    return {"state_bits": law.state_bits, "message_bits": law.message_bits, "cases": rows}


# Local states: 0 waiting for cue; 1/2 retain cue; 3/4 output bit.
# 5..8 encode a source (world bit, flip); 9..10 emit coded data; 11 quiet.
# The same law applies to every process; these are supplied state roles.
def reliability_law(*, cue_blind=False):
    def emit(s):
        if 5 <= s <= 8:
            return (s - 5) % 2
        if 9 <= s <= 10:
            return s - 9
        return 2

    def update(s, h):
        signal = 0 if h[0] and not h[1] else 1 if h[1] and not h[0] else None
        if s == 0 and signal is not None:
            return 1 if cue_blind else 1 + signal
        if s in (1, 2) and signal is not None:
            return 3 + (signal ^ (s - 1))
        if 5 <= s <= 8:
            bit, flip = divmod(s - 5, 2)
            return 9 + (bit ^ flip)
        if s in (9, 10):
            return 11
        return s

    return LocalLaw.compile(states=12, messages=3, max_degree=1,
                            emit=emit, offer=lambda s: 1, update=update)


def reliability_experiment():
    adaptive = World(reliability_law(), 2, ((0, 1),))
    blind = World(reliability_law(cue_blind=True), 2, ((0, 1),))
    cases = []
    for bit, flip in product((0, 1), repeat=2):
        initial = (0, 5 + 2 * bit + flip)
        trace = adaptive.run(initial, 2)
        baseline = blind.run(initial, 2)
        cases.append({"world_bit": bit, "flip": flip,
                      "observations": (flip, bit ^ flip),
                      "output": trace.frames[-1][0] - 3,
                      "blind_output": baseline.frames[-1][0] - 3})
    # Exhaust all binary functions of the final token alone; no cue retained.
    scores = tuple(sum(table[c["observations"][1]] == c["world_bit"] for c in cases)
                   for table in product((0, 1), repeat=2))
    return {"state_bits": adaptive.law.state_bits, "cases": cases,
            "correct": sum(c["output"] == c["world_bit"] for c in cases),
            "cue_blind_correct": sum(c["blind_output"] == c["world_bit"] for c in cases),
            "best_final_token_only": max(scores),
            "fixed_transition_controller": True}

def geometry_experiment():
    """Calibrate operational latency against supplied interaction support."""
    law = LocalLaw.compile(states=2, messages=2, max_degree=2,
                            emit=lambda s: s, offer=lambda s: 1,
                            update=lambda s, h: int(bool(s or h[1])))
    path = World(law, 5, ((0, 1), (1, 2), (2, 3), (3, 4)))
    ring = World(law, 5, path.edges + ((0, 4),))
    cases = []
    for name, world in (("path", path), ("ring", ring)):
        for i in range(world.size):
            p = matched_probe(world, (0,) * world.size, {i: 1}, world.size - 1)
            cases.append({"graph": name, "source": i, "support_distance": world.distances(i),
                          "first_difference": p.first_difference,
                          "agrees": p.first_difference == world.distances(i)})
    gated = World(LocalLaw.compile(states=3, messages=2, max_degree=2,
                                   emit=lambda s: int(s == 1),
                                   offer=lambda s: int(s != 2),
                                   update=lambda s, h: s if s == 2 else int(bool(s or h[1]))),
                  3, ((0, 1), (1, 2)))
    closed = matched_probe(gated, (0, 2, 0), {0: 1}, 3)
    delayed = matched_probe(path, (0,) * 5, {0: 1}, 5,
                            schedule=[(4,), (1,), (2,), (3,), (4,)])
    return {"open_cases": cases, "closed_support_distance": gated.distances(0),
            "closed_first_difference": closed.first_difference,
            "delayed_first_difference": delayed.first_difference}


def law_family_experiment():
    """Exhaust a two-process binary family without selecting a repair rule.

    All 2^6 transition tables, four binary channel-offer assignments,
    all initial states and both single-bit disturbances are considered.
    """
    histograms = ((0, 0), (0, 1), (1, 0))
    fixed_points = repaired = dependent = both_consensus = 0
    witnesses = []
    for bits in product((0, 1), repeat=6):
        for offers in product((0, 1), repeat=2):
            rows = (bits[:3], bits[3:])
            table = {(s, h): rows[s][k] for s in (0, 1)
                     for k, h in enumerate(histograms)}
            law = LocalLaw.compile(states=2, messages=2, max_degree=1,
                                   emit=lambda s: s, offer=lambda s: offers[s],
                                   update=lambda s, h: table[s, h])
            linked = World(law, 2, ((0, 1),))
            isolated = World(law, 2, ())
            consensus_repaired = []
            for initial in product((0, 1), repeat=2):
                if linked.step(initial) != initial:
                    continue
                fixed_points += 1
                probes = tuple(matched_probe(linked, initial, {i: 1-initial[i]}, 3)
                               for i in range(2))
                if not all(p.recovery_step is not None for p in probes):
                    continue
                repaired += 1
                if initial[0] == initial[1]:
                    consensus_repaired.append(initial)
                independent = tuple(isolated.run(
                    isolated.intervene(initial, {i: 1-initial[i]}), 3).frames
                    for i in range(2))
                if all(initial not in frames for frames in independent):
                    dependent += 1
                    if len(witnesses) < 3:
                        witnesses.append({"table": rows, "offers": offers, "target": initial,
                                          "recovery_steps": tuple(p.recovery_step for p in probes)})
            both_consensus += len(consensus_repaired) == 2
    return {"laws": 256, "fixed_point_cases": fixed_points,
            "mutually_repairable_cases": repaired, "coupling_dependent_cases": dependent,
            "laws_repairing_both_consensus_states": both_consensus,
            "horizon": 3, "witnesses": witnesses}
