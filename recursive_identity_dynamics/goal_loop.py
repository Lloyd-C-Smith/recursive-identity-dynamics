# goal_loop.py
from typing import List, Dict, Any, Optional
from collections import deque


class GoalLoop:

    SELF_GOAL = "Maintain coherent self-model across time"

    def __init__(self, cfg: Optional[Dict[str, Any]] = None):
        self.cfg = cfg or {}
        self.goals: List[Dict[str, Any]] = []

        self.turn = 0
        self._previous_goals: set[str] = set()
        self._agreement = deque(maxlen=10)
        self._events = {
            "achieved": [],
            "abandoned": [],
        }

        self._achieve_after = 3
        self._abandon_after = 6

    # --------------------------------------------------

    def set_goal(self, goal: str, priority: int = 1, source: str = "inferred"):
        existing = next((item for item in self.goals if item["goal"] == goal), None)
        if existing is not None and existing["state"] == "pending":
            return
        record = {
            "goal": goal,
            "priority": priority,
            "state": "pending",
            "source": source,
            "created_at": self.turn,
            "resolved_at": None,
            "attempts": 0,
            "evidence": 0,
            "misses": 0,
        }
        if existing is None:
            self.goals.append(record)
        else:
            existing.update(record)

    def ensure_self_goal(self):
        self.set_goal(
            goal=self.SELF_GOAL,
            priority=10,
            source="self-loop",
        )

    # --------------------------------------------------

    def evaluate(self) -> List[str]:
        active = [g for g in self.goals if g["state"] == "pending"]
        active.sort(key=lambda g: g["priority"], reverse=True)
        return [g["goal"] for g in active]

    # --------------------------------------------------

    def update_from_interpretation(self, interpretation: Dict[str, Any]):
        self.turn += 1
        goals = interpretation.get("goals") or []
        detected = set(goals)
        evidence = interpretation.get("goal_evidence") or {}
        # Measure persistence of observed goal structure over the last ten
        # transitions. Two empty observations provide no evidence of coherence.
        if self.turn > 1:
            union = self._previous_goals | detected
            overlap = self._previous_goals & detected
            self._agreement.append(len(overlap) / len(union) if union else 0.0)
        for goal in goals:
            if goal not in self._previous_goals:
                self.set_goal(goal)

        for g in self.goals:
            if g["state"] != "pending":
                continue
            g["attempts"] += 1
            name = g["goal"]
            if name == self.SELF_GOAL:
                continue
            support = evidence.get(name, int(name in detected))
            if name == "Re-open interpretive space":
                support = int(bool(detected - self._previous_goals))
            if support:
                g["misses"] = 0
                g["evidence"] += support
                if g["evidence"] >= self._achieve_after:
                    self._mark_achieved(g)
            else:
                g["misses"] += 1
                if g["misses"] >= self._abandon_after:
                    self._mark_abandoned(g)
        self._previous_goals = detected

    def coherence_score(self) -> float:
        """Mean Jaccard overlap of adjacent inferred-goal sets."""
        return sum(self._agreement) / len(self._agreement) if self._agreement else 0.0

    def consume_events(self):
        out = {
            "achieved": self._events["achieved"][:],
            "abandoned": self._events["abandoned"][:],
        }
        self._events["achieved"].clear()
        self._events["abandoned"].clear()
        return out

    # --------------------------------------------------

    def _mark_achieved(self, goal_obj):
        goal_obj["state"] = "achieved"
        goal_obj["resolved_at"] = self.turn
        self._events["achieved"].append(goal_obj["goal"])

    def _mark_abandoned(self, goal_obj):
        goal_obj["state"] = "abandoned"
        goal_obj["resolved_at"] = self.turn
        self._events["abandoned"].append(goal_obj["goal"])
