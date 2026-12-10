"""RID: finite relational evidence, predictive structure and reflexive inference."""
from .relational import Engine, operation_roles, reflexive_predictions
from .grammar import Grammar, GrammarLimit, discover_grammar
from .memory import MemoryDiscovery, MemoryLimit, PredictiveMachine, discover_memory
from .boundaries import BoundaryLimit, discover_boundaries
from .revision import Diagnosis, RevisionRun, RevisionStep, diagnose, learn_reset
from .publication import PublicationAudit, PublicationRow, audit_publication, investigate_publication
from .epistemic import AccessAudit, AccessLimit, infer_access

from .dynamics import LocalLaw, World, Trace, Probe, matched_probe, response_graph
from .routing import RailGate, RailExchange, RailCircuit, RailRun

from .capacity import compare_channels, capacity_quotient
from .interpretation import affine_candidates, bind_history, sensor_accuracy, diagnose_tests, provenance_candidates, local_effect
from .constitution import history_feedback_roles, internally_repairable, repair_chain, survival_kernel
from .inheritance import preserves_profile, recoverable, recovery_supports, communication_bits, causal_dependencies
from .perspective import sensorimotor_profile, shared_roles, temporal_access, historical_transport
from .abstraction import CausalQuotient, causal_quotient, minimal_abstractions, world_abstraction

from .constructive import ReversibleObservation, ConstructiveSpace, SynthesisLimit, space_from_words, parity_error, path_reliability
from .prospective import prospective_profiles, preserves_equivalence, historical_conflicts, minimum_reference
from .diagnostics import Diagnostic, DiagnosticTree, support_components, build_diagnostic_tree, compile_diagnostic

__all__ = [
    "ReversibleObservation", "ConstructiveSpace", "SynthesisLimit", "space_from_words", "parity_error", "path_reliability",
    "prospective_profiles", "preserves_equivalence", "historical_conflicts", "minimum_reference",
    "Diagnostic", "DiagnosticTree", "support_components", "build_diagnostic_tree", "compile_diagnostic",
    "RailGate", "RailExchange", "RailCircuit", "RailRun",
    "compare_channels",
    "capacity_quotient",
    "affine_candidates",
    "bind_history",
    "sensor_accuracy",
    "diagnose_tests",
    "provenance_candidates",
    "local_effect",
    "history_feedback_roles",
    "internally_repairable",
    "repair_chain",
    "survival_kernel",
    "preserves_profile",
    "recoverable",
    "recovery_supports",
    "communication_bits",
    "causal_dependencies",
    "sensorimotor_profile",
    "shared_roles",
    "temporal_access",
    "historical_transport",
    "CausalQuotient",
    "causal_quotient",
    "minimal_abstractions",
    "world_abstraction",
    "LocalLaw", "World", "Trace", "Probe", "matched_probe", "response_graph",
    "Engine", "operation_roles", "reflexive_predictions",
    "Grammar", "GrammarLimit", "discover_grammar",
    "MemoryDiscovery", "MemoryLimit", "PredictiveMachine", "discover_memory",
    "BoundaryLimit", "discover_boundaries",
    "Diagnosis", "RevisionRun", "RevisionStep", "diagnose", "learn_reset",
    "PublicationAudit", "PublicationRow", "audit_publication", "investigate_publication",
    "AccessAudit", "AccessLimit", "infer_access",
]
