# Research workspace

This directory is reserved for reproducible theoretical and computational research artifacts beyond the existing SDK and regression suite. It does not currently contain the external exploratory physics experiments or their output data.

Start with the [research agenda](../RESEARCH.md). Existing implemented experiments are in [rid_v2](../rid_v2/), [examples](../examples/) and [tests](../tests/).

## Reproducibility protocol

Each new study should include:

- A question, explicit assumptions and a pre-specified failure criterion.
- Equations or a precise computational model, including the observable and intervention classes.
- A runnable entry point, dependency specification, configurations and deterministic seeds where applicable.
- Relevant baselines, ablations, adversarial cases and independent validation.
- Raw or machine-readable outputs, uncertainty estimates and the exact commit used to generate them.
- A concise interpretation separating demonstrated results, counterexamples, conjectures and limitations.
- A focused prior-art audit before asserting novelty.

For physical-symmetry studies, state whether the property is imposed, tuned, emergent, exact, approximate or protected under a specified class of perturbations. Report inaccessible modes, relevant interaction effects and cross-sector tests. For geometry studies, distinguish local prediction from global reconstruction and test multiple scales and probes.

Store each study in a dedicated subdirectory when its artifacts are available. Do not create placeholders that suggest an experiment has been run.

The current SDK can be exercised using the commands in the [software guide](../docs/software-4.2.md).
