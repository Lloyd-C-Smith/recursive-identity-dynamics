# Research agenda

[Project overview](README.md) · [Implemented software](docs/software-4.2.md) · [Reproducibility protocol](research/README.md) · [Manuscript roadmap](papers/README.md)

## Central problem

What makes an invariant persist, acquire causal significance and become identifiable to an observer under transformation?

The research uses **identity as a motivating problem**, not as a presupposed explanation of physics. A representation, its stability, its causal role and the underlying physical structure are different objects of inquiry.

The working distinctions are:

- **Persistence:** continuity of a specified property, process or organisation across a stated class of changes.
- **Causal significance:** an intervention on that organisation changes a specified outcome under appropriate controls.
- **Invariance:** a quantity or relation is preserved under a specified transformation class, exactly or within a quantified tolerance.
- **Identifiability:** the available evidence rules out relevant alternatives under explicit assumptions.

## Research strands and decision criteria

### 1. Identity and the viable self

**Question:** when does self-representation improve the persistence of the organisation it represents?

The legacy symbolic experiments deliberately privilege a self-token. Later implementations study adaptive, causal and survival-relevant abstractions. Neither architectural privilege nor persistence alone establishes an emergent self.

The present engine can fit finite controlled survival abstractions and audit their defects under independent holdout assumptions. It does not discover the physical state space or failure criterion by itself.

**Next tests:** compare against memory-only, generic predictive and non-self-specific controls; intervene on the purported self-model while matching resources and information; measure held-out survival and recovery; determine when a representation is necessary, redundant or harmful.

### 2. Endogenous observerhood and operational objectivity

**Question:** what can a system establish about its environment and its own role in it?

The implemented scientific observer distinguishes observationally equivalent supplied hypotheses, designs bounded tests and computes claim bounds and instrument uncertainty. These are conditional results, not guarantees that the supplied hypothesis family is complete.

**Next tests:** construct observationally indistinguishable causal models; vary intervention access and instrument assumptions; quantify which claims become identifiable; compare against established inference and experiment-design baselines.

A system's internal consistency, inter-observer agreement and external accuracy must be evaluated separately.

### 3. Coordinate-free causal geometry

**Question:** when do signals and interactions support an operational geometry without assuming a spatial embedding?

Exploratory work has considered hidden network structure, bounded varying edge delays, arrival-order prediction, evolving graphs and multiple operational probes. Local observational equivalence and finite-size effects constrain what can be inferred about global topology or dimension.

**Next tests:** use hidden wiring, matched controls and independent holdout schedules; report prediction, abstention and error rates; test volume growth, diffusion and wave propagation over multiple scales. An apparent scaling exponent at one radius is insufficient to identify dimension.

**Status:** an active theoretical and computational track. No general dimensionality selection theorem or verified emergence of 3+1 spacetime is claimed here.

### 4. Relativistic behaviour and the protection of invariance

**Question:** what selects and protects shared relativistic kinematics, rather than merely reproducing a linear dispersion relation in a special model?

Candidate investigations include long-wavelength dispersion, operational clocks and rulers, calibration and conformal ambiguities, inaccessible modes, symmetry-protected kinetic terms and the effect of interactions on effective propagation. A shared limiting speed in a restricted model is not the same as universal Lorentz invariance.

An important distinction is between:

1. protection of degeneracy within a sector;
2. alignment of limiting speeds across sectors;
3. a common effective causal structure;
4. stability under interactions, coarse-graining and admissible perturbations;
5. the selection of spatial dimension and signature.

Exploratory analyses of lattice and perturbative models motivate explicit checks for higher-order anisotropy and radiative leakage. Protection under restricted external derivative couplings or imposed symmetries must not be generalised without proof.

**Next tests:** state the allowed microscopic dynamics and symmetries; derive the effective theory and specify error orders; compare sectors and interaction corrections; challenge proposed protection with alternative operators, thresholds and symmetry-allowed perturbations; distinguish assumptions from emergent consequences.

**Status:** conditional candidate mechanisms and obstructions, not a completed derivation of special relativity, photons, a universal limiting speed or physical spacetime.

### 5. Recovery, active protection and error

**Question:** can one distinguish a genuinely protected organisation from one whose apparent recovery is supplied by its environment?

Identical recovery observations may be compatible with different mechanisms, including internal correction and passive environmental clearing. The research should establish distinguishing interventions, not infer a repair mechanism from recovery alone.

**Next tests:** independently perturb the process and its environment; compare active and passive recovery models; derive observable discriminants and quantify when available interventions remain insufficient.

## Evidence and publication gates

| Classification | Required evidence |
| --- | --- |
| Working hypothesis | Clear statement and falsification conditions. |
| Conditional mathematical result | Explicit assumptions, complete derivation and scope of the conclusion. |
| Computational result | Versioned code, configurations, controls, seeds, metrics and reproducible outputs. |
| Empirical physical claim | Independent measurements with suitable calibration and uncertainty analysis. |

Software capabilities already documented and tested in this repository are not evidence for all theoretical research strands. Exploratory results outside the repository are leads for reproducible work; they are not presented as independently verified findings.

Before submitting a manuscript, complete a focused prior-art audit, state the incremental contribution relative to established methods, archive the exact evidence and retain negative controls. Where an established method is used, distinguish the application from a claim of novelty.

See the [legacy research foundations](docs/research.md) for the historical motivation and the [software guide](docs/software-4.2.md) for implemented capabilities.
