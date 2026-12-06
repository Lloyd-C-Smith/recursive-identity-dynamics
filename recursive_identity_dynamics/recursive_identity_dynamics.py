from __future__ import annotations

import argparse
import json
import random
from itertools import islice
from typing import Dict, Any

import yaml

from memory import Memory
from observer import Observer
from meaning_store import MeaningStore
from integrity import Integrity
from interpreter import Interpreter
from goal_loop import GoalLoop
from self_model import SelfModel
from integrity_filter import IntegrityFilter

from symbol_graph import SymbolGraph
from contradiction_engine import ContradictionEngine


TOKENS = [
    "self",
    "mirror",
    "loop",
    "origin",
    "integrity",
    "observer",
    "recursion",
    "structure",
    "symbolic",
]

COMPETITOR_SYMBOLS = ("self", "mirror", "loop", "observer", "origin")


def auto_stimulus(turn: int, rng=random) -> str:
    """
    Generate a more competitive symbolic field.
    """

    patterns = [
        ["mirror", "reflects", "loop"],
        ["loop", "returns", "origin"],
        ["observer", "tracks", "structure"],
        ["recursion", "builds", "symbolic", "structure"],
        ["integrity", "stabilizes", "loop"],
        ["symbolic", "structure", "emerges"],
        ["observer", "reflects", "mirror"],
        ["origin", "anchors", "loop"],
        ["mirror", "contains", "observer"],
        ["loop", "organizes", "structure"],
        ["origin", "precedes", "mirror"],
        ["observer", "interprets", "symbolic", "structure"],
        ["self", "reflects", "mirror"],
        ["self", "binds", "observer"],
        ["origin", "defines", "self"],
    ]

    if turn < 1000:
        weighted_pool = patterns[:12] + patterns[:12] + patterns[12:15]
    else:
        weighted_pool = patterns

    noise = rng.sample(TOKENS, k=rng.randint(2, 4))

    if rng.random() < 0.8:
        chosen = rng.choice(weighted_pool)
    else:
        chosen = noise

    return " ".join(chosen)


class RecursiveIdentityDynamics:

    def __init__(self, cfg: Dict[str, Any]):
        print("Initializing Recursive Identity Dynamics")

        self.cfg = cfg
        self.seed = cfg.get("seed")
        if self.seed is None:
            self.seed = random.getrandbits(64)
        self.rng = random.Random(self.seed)
        self.late_bias = cfg.get("late_bias", True)
        self.reinforcement_blocked_until = 0
        self.memory = Memory(verbose=False)
        self.observer = Observer(
            identity="observer",
            anchor="Recursive Identity Dynamics",
            verbose=False,
        )

        self.meaning_store = MeaningStore()
        self.integrity = Integrity()
        self.goal_loop = GoalLoop(cfg)
        self.goal_loop.ensure_self_goal()
        self.self_model = SelfModel()
        self.integrity_filter = IntegrityFilter(self.self_model.cfg.min_integrity)

        self.interpreter = Interpreter(
            cfg=cfg,
            memory=self.memory,
            meaning_store=self.meaning_store,
            integrity=self.integrity,
        )

        self.symbol_graph = SymbolGraph()
        self.contradiction_engine = ContradictionEngine(self.symbol_graph)

        self.turn = 0
        print("Recursive Identity Dynamics initialized\n")

    def step(self, stimulus: str):
        self.turn += 1
        self.memory.store("input", stimulus)

        interpretation = self.interpreter.interpret(stimulus)
        tokens = interpretation.get("tokens", []) or []
        relations = interpretation.get("relations", []) or []

        self.memory.store("interpretation", interpretation)

        raw_tokens = interpretation["raw_tokens"]
        for index, token in enumerate(raw_tokens):
            self.symbol_graph.add_symbol(token)
            for other in raw_tokens[index + 1:]:
                self.symbol_graph.relate(token, "co_occurs", other)

        for rel in relations:
            if isinstance(rel, (list, tuple)) and len(rel) == 3:
                a, relation, b = rel
                self.symbol_graph.relate(a, relation, b)

        self.goal_loop.update_from_interpretation(interpretation)
        events = self.goal_loop.consume_events()
        self.meaning_store.extract(tokens)
        self.meaning_store.decay()

        can_reinforce = self.turn > self.reinforcement_blocked_until
        if can_reinforce:
            for sym in COMPETITOR_SYMBOLS:
                if sym in tokens:
                    self.meaning_store.reinforce_token(
                        sym, amount=0.06, reason="competitive_field_presence"
                    )
            for goal in events["achieved"]:
                self.meaning_store.reinforce_from_goal(goal, tokens)

        if self.late_bias and self.turn > 2000:
            strengths = self.meaning_store.reinforcement_strength
            for sym in strengths:
                if sym != "self":
                    strengths[sym] *= 0.992
            if can_reinforce and self.turn > 3000 and "self" in strengths:
                strengths["self"] *= 1.001

        dominant = self.meaning_store.dominant_symbols()

        self_alignment = "self" in tokens
        self.self_model.update_binding(self_alignment)

        coherence = self.goal_loop.coherence_score()
        contradictions = self.contradiction_engine.detect()

        integrity_score = self.integrity.reflect(
            stimulus=stimulus,
            coherence=coherence,
            binding_strength=self.self_model.binding_strength,
            contradiction_count=len(contradictions),
        )

        self.self_model.update(
            active_goals=self.goal_loop.evaluate(),
            dominant_symbols=dominant,
            reinforced_symbols=list(self.meaning_store.reinforcement_strength.keys()),
            integrity_score=integrity_score,
        )

        self.integrity_filter.observe(
            integrity_score=integrity_score,
            mode=self.self_model.state.get("mode"),
            active_goals=self.goal_loop.evaluate(),
            dominant_symbols=dominant,
        )

        intervention = self.integrity_filter.evaluate()
        action = intervention["action"]
        if action == "downgrade_mode":
            self.self_model.state["mode"] = intervention["target_mode"]
        elif action == "inject_goal":
            self.goal_loop.set_goal(intervention["goal"], source="intervention")
            self.self_model.state["active_goals"] = self.goal_loop.evaluate()
        elif action == "block_reinforcement":
            # The score evaluates this completed update. The pause covers the
            # next duration updates, independent of CPU speed.
            self.reinforcement_blocked_until = self.turn + intervention["duration"]

        leader, leader_strength = self.meaning_store.leading_symbol(
            candidates=COMPETITOR_SYMBOLS
        )
        runner_up_strength = self.meaning_store.runner_up_strength_among(
            candidates=COMPETITOR_SYMBOLS,
            exclude=leader,
        )
        leader_context_diversity = self.meaning_store.context_diversity(leader)

        candidate = leader if leader == "self" else None

        gate = self.self_model.observe_commit_gate(
            candidate_symbol=candidate,
            integrity_score=integrity_score,
            intervention_action=intervention.get("action", "none"),
            turn=self.turn,
            candidate_strength=leader_strength if leader == "self" else 0.0,
            runner_up_strength=runner_up_strength if leader == "self" else 0.0,
            context_diversity=leader_context_diversity if leader == "self" else 0,
            leader_symbol=leader,
        )

        if gate.get("action") == "lock_invariant":
            symbol = gate.get("symbol")
            self.observer.bind_invariant(symbol, turn=self.turn)
            self.meaning_store.lock_invariant(symbol)
            print(f"Invariant locked: '{symbol}' at turn {self.turn}")
        elif gate["action"] == "release_invariant":
            self.meaning_store.release_invariant()
            self.observer.release_invariant(turn=self.turn)

        self.observer.observe(
            stimulus, tokens, interpretation["definitions"], integrity_score, self.goal_loop.evaluate()
        )

        return {
            "turn": self.turn,
            "coherence": coherence,
            "gate": gate,
            "intervention": intervention,
            "integrity": integrity_score,
            "binding": self.self_model.binding_strength,
            "dominant": dominant,
            "contradictions": contradictions,
            "leader": leader,
            "leader_strength": round(leader_strength, 3),
            "runner_up_strength": round(runner_up_strength, 3),
            "context_diversity": leader_context_diversity,
            "invariant": self.self_model.locked_invariant,
        }

    def run(self, steps: int | None = None, *, stimuli=None, summary_path="summary.json"):
        if steps is not None and steps < 0:
            raise ValueError("steps must be non-negative")
        if stimuli is None:
            count = 5000 if steps is None else steps
            stimuli = (auto_stimulus(self.turn, self.rng) for _ in range(count))
        elif steps is not None:
            stimuli = islice(stimuli, steps)
        for i, stimulus in enumerate(stimuli):
            state = self.step(stimulus.rstrip("\r\n"))

            if i % 100 == 0:
                print(
                    f"[{i:05d}] "
                    f"binding={state['binding']:.3f} | "
                    f"integrity={state['integrity']:.3f} | "
                    f"leader={state['leader']} | "
                    f"leader_strength={state['leader_strength']:.3f} | "
                    f"runner_up={state['runner_up_strength']:.3f} | "
                    f"contexts={state['context_diversity']} | "
                    f"dominant={state['dominant']} | "
                    f"contradictions={len(state['contradictions'])} | "
                    f"invariant={state['invariant']}"
                )

        self.export_summary(summary_path)

    def export_summary(self, path: str = "summary.json"):
        leader, leader_strength = self.meaning_store.leading_symbol(
            candidates=COMPETITOR_SYMBOLS
        )

        summary = {
            "steps": self.turn,
            "seed": self.seed,
            "commitment_events": [
                {"turn": event["turn"], "type": event["type"], "symbol": event["symbol"]}
                for event in self.observer.history
                if event["type"] in {"invariant_locked", "invariant_released"}
            ],
            "late_bias": self.late_bias,
            "coherence": self.goal_loop.coherence_score(),
            "locked_invariant": self.self_model.locked_invariant,
            "final_binding": round(self.self_model.binding_strength, 4),
            "competitive_leader": leader,
            "competitive_leader_strength": round(leader_strength, 4),
            "meaning_summary": self.meaning_store.summary(),
            "graph_summary": self.symbol_graph.summary(),
            "self_model_state": self.self_model.state,
        }

        with open(path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)

        print(f"Summary written to {path}")


def main():
    parser = argparse.ArgumentParser(description="Run the symbolic RID model.")
    parser.add_argument("--config", help="YAML configuration (default: config.yaml if present)")
    parser.add_argument("--seed", type=int, help="seed for generated inputs")
    parser.add_argument("--steps", type=int, help="number of updates (default 5000, or entire input file)")
    parser.add_argument("--stimuli", help="replay a text file containing one stimulus per line")
    parser.add_argument("--summary", default="summary.json", help="output JSON path")
    parser.add_argument("--no-late-bias", action="store_true", help="disable scheduled convergence pressure")
    args = parser.parse_args()
    if args.steps is not None and args.steps < 0:
        parser.error("--steps must be non-negative")
    try:
        with open(args.config or "config.yaml", encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}
    except FileNotFoundError:
        if args.config:
            parser.error(f"config file does not exist: {args.config}")
        cfg = {}
    if not isinstance(cfg, dict):
        parser.error("configuration must be a YAML mapping")
    if args.seed is not None:
        cfg["seed"] = args.seed
    if args.no_late_bias:
        cfg["late_bias"] = False
    engine = RecursiveIdentityDynamics(cfg)
    if args.stimuli:
        with open(args.stimuli, encoding="utf-8") as inputs:
            engine.run(args.steps, stimuli=inputs, summary_path=args.summary)
    else:
        engine.run(args.steps, summary_path=args.summary)


if __name__ == "__main__":
    main()
