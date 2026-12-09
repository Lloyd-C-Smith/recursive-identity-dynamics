"""Run: python -m examples.causal_lab"""
import json
from rid_identity.protocols import repair_experiment, reliability_experiment, geometry_experiment, law_family_experiment

if __name__ == "__main__":
    print(json.dumps({"gated_repair": repair_experiment(),
                      "prospective_reliability": reliability_experiment(),
                      "operational_geometry": geometry_experiment(),
                      "local_law_family": law_family_experiment()}, indent=2))
