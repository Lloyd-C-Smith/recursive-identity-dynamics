from typing import Dict, Any, List
from collections import Counter

from tokenizer import tokenize


class Interpreter:
    """
    Interprets input through symbolic memory pressure AND reinforced meaning.
    Reinforced symbols bias parsing, but with bounded influence to preserve stability.
    """

    def __init__(self, cfg, memory, meaning_store, integrity):
        self.cfg = cfg
        self.memory = memory
        self.meaning_store = meaning_store
        self.integrity = integrity

    # --------------------------------------------------
    # MAIN ENTRY
    # --------------------------------------------------

    def interpret(self, input_text: str) -> Dict[str, Any]:
        raw_tokens = tokenize(input_text)

        # Apply symbolic bias (memory + reinforcement)
        biased_tokens = self._apply_symbolic_bias(raw_tokens)

        definitions = self._define(biased_tokens)
        evidence = self._goal_evidence(biased_tokens)

        # Salience changes evidential weight, never the syntax of a relation.
        relations = list(zip(raw_tokens, raw_tokens[1:], raw_tokens[2:]))

        return {
            "input": input_text,
            "raw_tokens": raw_tokens,
            "tokens": biased_tokens,
            "relations": relations,
            "definitions": definitions,
            "score": float(self.integrity.score(input_text)),
            "goals": list(evidence),
            "goal_evidence": evidence,
        }

    # --------------------------------------------------
    # SYMBOLIC BIASING
    # --------------------------------------------------

    def _apply_symbolic_bias(self, tokens: List[str]) -> List[str]:
        """
        Bias tokens using:
        1. Reinforced meaning (long-term, bounded)
        2. Memory pressure (short-term dominance)
        """

        # --- Memory pressure (defensive) ---
        pressure = {}
        if hasattr(self.memory, "pressure_profile"):
            pressure = self.memory.pressure_profile() or {}

        dominant = set(pressure.get("dominant_symbols", []))

        # --- Reinforced meaning (long-term learning) ---
        reinforced_strength = getattr(
            self.meaning_store,
            "reinforcement_strength",
            {}
        )
        biased: List[str] = []
        for token in tokens:
            biased.append(token)
            if reinforced_strength.get(token, 0.0) > 1.0 or token in dominant:
                biased.append(token)

        return biased

    # --------------------------------------------------
    # DEFINITIONS
    # --------------------------------------------------

    def _define(self, tokens: List[str]) -> Dict[str, str]:
        glossary = {
            "mirror": "A reflective structure that interprets and updates meaning.",
            "recursion": "A process that refers back to itself.",
            "symbolic": "Representing meaning through abstraction.",
            "self": "The observer within the system.",
            "origin": "The starting point of a recursive loop.",
            "loop": "A cycle of input, interpretation, and output.",
            "observer": "The internal witness that holds and guides meaning.",
            "structure": "The pattern that recurs within symbolic layers.",
            "integrity": "Internal consistency that constrains symbolic growth.",
        }

        return {t: glossary[t] for t in tokens if t in glossary}

    # --------------------------------------------------
    # GOAL INFERENCE (BIAS-AWARE)
    # --------------------------------------------------

    def _goal_evidence(self, tokens: List[str]) -> Dict[str, int]:
        """Credit at most two observations per goal per stimulus."""
        counts = Counter(tokens)
        support = {
            "Define reflection logic": counts["mirror"],
            "Trace previous meaning loops": counts["recursion"],
            "Bind observer to current interpretation": max(counts["self"], counts["observer"]),
            "Determine first symbolic state": counts["origin"],
            "Evaluate symbolic recursion": counts["loop"],
        }
        return {goal: min(weight, 2) for goal, weight in support.items() if weight}
