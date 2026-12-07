"""A small host-driven demonstration of the scientific self; no hardware access."""
from rid_identity import Identity


def main():
    with Identity(":memory:", "experimenter") as agent:
        me = agent.science
        me.configure({"health": 0.8})
        # Simulated observations from two state-dependent interventions.
        for purity in [0.0, 0.25, 0.75, 1.0] * 4:
            before = {"health": 0.4, "purity": purity}
            me.learn("reservoir", "swap", before, {"health": 0.1 + 0.8 * purity, "purity": 0.3})
            me.learn("reservoir", "idle", before, {"health": 0.45, "purity": purity})
        for purity in (0.15, 0.9):
            before = {"health": 0.4, "purity": purity}
            choice = me.choose("reservoir", before, {"swap": {"cost": {"fuel": 1}}, "idle": {}}, budget={"fuel": 1})
            print(f"Purity {purity:.2f}: {choice['action']}; predicted {choice['prediction']}")

        # Single losses are harmless; matched pair loss reveals the dependence.
        for i in range(3):
            for parts, health in [(["A"], 1), (["B"], 1), (["A", "B"], 0.2)]:
                me.probe("protected memory", parts, str(i), {"health": 1}, {"health": health})
        print("Collective dependency:", me.dependencies("protected memory"))

        # The host supplies candidate mechanisms and their predicted outcomes.
        me.define_study("recovery", {"preserve": 0.5, "rebuild": 0.5}, {
            "shape": {"cost": {"fuel": 1}, "likelihoods": {
                "preserve": {"yes": 1, "no": 0}, "rebuild": {"yes": 1, "no": 0}}},
            "coherence": {"cost": {"fuel": 2}, "likelihoods": {
                "preserve": {"yes": 1, "no": 0}, "rebuild": {"yes": 0, "no": 1}}},
        }, {"fuel": 2})
        decision = me.recommend_experiment("recovery", ["shape", "coherence"])
        print("Chosen experiment:", decision["experiment"], decision["ranking"])
        # The simulated apparatus reports a successful coherence measurement.
        # In a real application this must be actual evidence, not a prediction.
        result = me.record_experiment(decision["event_id"], "yes")
        print("Posterior:", result["posterior"], "remaining resources:", result["remaining"])


if __name__ == "__main__":
    main()
