"""Run: python -m examples.critical_observer (no external dependencies)."""
from rid_identity import Identity
from rid_identity.calibration import normalized, change_bounds


def main():
    with Identity(":memory:", "observer") as agent:
        me = agent.science
        me.configure({"health": 0.8})
        hypotheses = {"cold": .5, "warm": .5}
        ex = {"routine": {"cost": {"checks": 1}, "likelihoods": {
            "cold": {"yes": .5, "no": .5}, "warm": {"yes": .5, "no": .5}}},
              "reference": {"cost": {"checks": 1}, "likelihoods": {
            "cold": {"yes": 1, "no": 0}, "warm": {"yes": 0, "no": 1}}}}
        me.define_study("calibration", hypotheses, ex, {"checks": 2})
        print("Without a reference:", me.equivalent_models("calibration", ["routine"]))
        print("Supported temperature direction:", me.claim_bounds("calibration", {"cold": 0, "warm": 1}))
        decision = me.recommend_experiment("calibration", list(ex), objective="identify", horizon=2)
        print("Next experiment:", decision["experiment"])
        # Simulated outcome; a real host executes only an approved intervention.
        me.record_experiment(decision["event_id"], "yes")
        print("After trusted reference:", me.claim_bounds("calibration", {"cold": 0, "warm": 1}))
    b, a = normalized(.59, .2, .8), normalized(.566, .2, .8)
    print("Drifting references:", change_bounds(b, a, reference_error=.05, reference_drift=.05))
    print("Stable references:", change_bounds(b, a, reference_error=.05, reference_drift=0))


if __name__ == "__main__":
    main()
