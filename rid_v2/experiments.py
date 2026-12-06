"""Matched, closed-loop experiments on the contribution of self-prediction."""

from dataclasses import asdict
from hashlib import sha256
import json
from statistics import fmean, median

from .controls import DirectionController
from .environment import World, make_schedule
from .model import Agent


# Conditions within a scenario share a warm-up and external disturbances.
# Their own actions are free to generate different states after the intervention.
CONDITIONS = {
    "stable": ("learned", "fixed_prior", "trial_and_error", "commitment_gated"),
    "reversal": ("learned", "fixed_prior", "trial_and_error", "commitment_gated"),
    "memory": ("intact", "corrupted"),
    "coupled": ("predict_peers", "ignore_peers"),
}
BAND = 0.25
RECOVERY_WINDOW = 3


def _measure(rows, targets):
    band_counts = [sum(row.in_band) for row in rows]
    joint = [count == len(targets) for count in band_counts]
    recovery = next(
        (i + 1 for i in range(len(joint) - RECOVERY_WINDOW + 1)
         if all(joint[i:i + RECOVERY_WINDOW])),
        None,
    )
    return {
        "mean_abs_state_error": fmean(row.mean_abs_error for row in rows),
        "fraction_in_band": sum(band_counts) / (len(rows) * len(targets)),
        "fraction_jointly_in_band": fmean(joint),
        "recovery_turns": recovery,
        "forecast_mae": fmean(
            abs(prediction - position)
            for row in rows for prediction, position in zip(row.predictions, row.after)
        ),
        "self_commitment_fraction": fmean(
            obs.committed for row in rows for obs in row.observations
        ),
    }


def _run_arm(scenario, condition, schedule, include_trace):
    paired = scenario == "coupled"
    targets = (0.0, 0.0) if paired else (0.0,)
    initial_states = (0.9, -0.7) if paired else (0.9,)
    world = World(
        gains=(0.5,) * len(targets), initial_states=initial_states,
        coupling=0.3 if paired else 0.0, target_band=BAND,
        model_peers=True,
    )
    agents = [Agent(target=target, prior_gain=0.5) for target in targets]
    split = len(schedule) // 2
    rows = []
    controllers = None
    for i, forcing in enumerate(schedule):
        if i == split:
            world.displace((1.5, -1.5) if paired else (1.5,))
            if condition == "trial_and_error":
                controllers = [DirectionController(target=t, prior_gain=0.5) for t in targets]
            if condition == "ignore_peers":
                world.model_peers = False
            if scenario == "reversal":
                world.set_gains((-0.5,))
            if condition == "corrupted":
                agents[0].perturb_memory(-agents[0].gain)

        # A fixed-prior arm still learns and records its predictions. Only
        # use of the updated own-action estimate for control is interrupted.
        use_self_feedback = i < split or condition != "fixed_prior"
        if i >= split and condition == "commitment_gated":
            # This intervention turns the diagnostic into an actual policy
            # gate. Only the preceding turn's evidence is available to act.
            use_self_feedback = agents[0].invariant == Agent.SELF
        rows.append(world.step(
            agents, forcing, feedback=use_self_feedback, controllers=controllers
        ))

    result = {
        "post_event": _measure(rows[split:], targets),
        "final_learned_gains": [agent.gain for agent in agents],
        "final_invariants": [agent.invariant for agent in agents],
    }
    if include_trace:
        result["trace"] = [asdict(row) for row in rows]
    return result


def run_scenario(scenario, seed, steps=240, *, include_trace=False):
    """Simulate all conditions on the same immutable disturbance schedule."""
    if scenario not in CONDITIONS:
        raise ValueError(f"unknown scenario: {scenario}")
    if type(steps) is not int or steps < 2 * RECOVERY_WINDOW:
        raise ValueError(f"steps must be an integer >= {2 * RECOVERY_WINDOW}")
    if type(seed) is not int:
        raise ValueError("seed must be an integer")

    schedule = make_schedule(seed, steps, 2 if scenario == "coupled" else 1)
    payload = json.dumps(schedule, allow_nan=False, separators=(",", ":")).encode()
    return {
        "scenario": scenario,
        "seed": seed,
        "event_turn": steps // 2 + 1,
        "forcing_sha256": sha256(payload).hexdigest(),
        "arms": {
            condition: _run_arm(scenario, condition, schedule, include_trace)
            for condition in CONDITIONS[scenario]
        },
    }


def run_suite(seeds, steps=240, scenarios=None, *, include_trace=False):
    """Report per-seed results as well as equally weighted paired summaries."""
    seeds = tuple(seeds)
    scenarios = tuple(CONDITIONS if scenarios is None else scenarios)
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("provide one or more distinct seeds")
    if not scenarios or len(set(scenarios)) != len(scenarios):
        raise ValueError("provide one or more distinct scenarios")
    runs = [
        run_scenario(scenario, seed, steps, include_trace=include_trace)
        for scenario in scenarios for seed in seeds
    ]
    summary = {}
    for scenario in scenarios:
        arms = CONDITIONS[scenario]
        rows = [run for run in runs if run["scenario"] == scenario]
        comparison = {}
        for arm in arms:
            observed = [row["arms"][arm]["post_event"] for row in rows]
            recovered = [row["recovery_turns"] for row in observed
                         if row["recovery_turns"] is not None]
            comparison[arm] = {
                key: fmean(row[key] for row in observed)
                for key in observed[0] if key != "recovery_turns"
            }
            comparison[arm]["recovered_seeds"] = len(recovered)
            comparison[arm]["median_turns_among_recoveries"] = (
                median(recovered) if recovered else None
            )
        reference = arms[0]
        deltas_by_arm = {}
        for arm in arms[1:]:
            deltas = [
                row["arms"][arm]["post_event"]["mean_abs_state_error"]
                - row["arms"][reference]["post_event"]["mean_abs_state_error"]
                for row in rows
            ]
            deltas_by_arm[arm] = {
                "mean": fmean(deltas), "min": min(deltas), "max": max(deltas),
            }
        comparison["paired_error_deltas"] = {
            "reference": reference, "arm_minus_reference": deltas_by_arm,
        }
        summary[scenario] = comparison
    return {
        "protocol": "rid-v2.0-experiment-1",
        "steps": steps, "seeds": list(seeds), "target_band": BAND,
        "recovery_window": RECOVERY_WINDOW, "summary": summary, "runs": runs,
    }
