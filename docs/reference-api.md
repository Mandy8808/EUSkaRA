# API reference from source

**English** · [Español](es/reference-api.md)

The website generates a reference page for each of the 23 public entries selected
in the [API inventory](api-inventory.md). Each page includes the source signature,
annotations, defaults, docstrings, available imports and a link to the implementation.
Classes also include public methods and, for dataclasses, constructor fields.

Use the [practical API guide](api.md) to learn how to call Euskera, the
[pipeline guides](code-guide/index.md) to understand the flow, and the
[extension tutorials](code-guide/extensions.md) to add capabilities. The generated
reference complements these explanations. A curated selection of 21 additional scientific functions and extension contracts
also has generated pages. Their Public/Advanced/Internal inventory levels are
preserved; documentation does not make every importable function stable.

The reference is created when [building the website](website.md). Python source
is parsed without importing Euskera or running numerical calculations. Editing a
public signature or docstring updates its page on the next build. Source
docstrings are maintained in English and shared between both language editions;
navigation and introductory explanations are available in English and Spanish.

On GitHub, consult the [API inventory](api-inventory.md) and the linked source
files. The generated symbol pages are available in the web edition.

## Curated advanced reference

These sections connect the numerical pipeline to individual contracts. Each
web reference page links back to its walkthrough and source. Source docstrings describe
shapes, code-unit conventions, results, side effects and limitations; their
English text is shared by both editions. The 124 Advanced inventory entries
are not all included, and internal extension contracts remain labeled Internal.

<a id="advanced-backgrounds"></a>

### Radial backgrounds

<!-- api-reference:backgrounds -->

`MultFreq_solveG2`, `fitting` and `profilesFromSolut` connect shooting, boundary
fitting and sampling. Read the [background walkthrough](code-guide/backgrounds.md).
**R1 and R2 remain unresolved:** shooting events can fail for three fields and
fitting can accept an incomplete integration. Sampling also does not reject
premature termination. See the [audit](reports/repository-package-audit-2026-10-10.md).

<a id="advanced-spectral"></a>

### Spectral analysis

<!-- api-reference:spectral -->

`spectrum` builds one angular sector; `LamJval` repeats sectors. Read the
[spectral walkthrough](code-guide/spectral.md) for background interpolation,
eigenvalue conventions and residuals. Discrete residuals do not replace
resolution/radius convergence checks.

<a id="advanced-models"></a>

### Initial-model contract

<!-- api-reference:models -->

`ModelDefinition` describes constructors, schemas and validation. The registry
`MODEL_DEFINITIONS` is a mapping, not an additional function; its role and a
complete example are in the [model tutorial](code-guide/tutorials/new-model.md).
Adding initial conditions does not add an evolution equation.

<a id="advanced-gravity"></a>

### Gravitational boundaries

<!-- api-reference:gravity -->

`GravityGrid`, `PotentialSolver.solve` and `build_potential_solver` describe
geometry, density-to-potential ownership and selection. The
[boundary tutorial](code-guide/tutorials/new-gravity-boundary.md) explains the
`SOLVERS` mapping and validation changes. A gravitational boundary choice does
not change the periodic kinetic FFT.

<a id="advanced-integrators"></a>

### Time integration

<!-- api-reference:integrators -->

`run_evolution`, `PKP`, absorbing `evolve` and `absorbing_step` describe dispatch
and stepping. `EvolutionState`, `EvolutionGrids`, `IntegratorParameters` and
`TimePlan` describe their inputs. Read the
[integrator tutorial](code-guide/tutorials/new-integrator.md),
[evolution walkthrough](code-guide/evolution.md) and
[absorber tutorial](code-guide/tutorials/new-absorber-profile.md).
There is no general integrator selector; the returned `(rho, phi)` is not the
high-level `evolve` result, and `EvolutionState` is not a final-state container.

<a id="advanced-functionals"></a>

### Radial energy functionals

<!-- api-reference:functionals -->

`energEng`, `Tf`, `Ff` and `EnFuncion` distinguish the background eigenvalue,
kinetic/quartic functionals and stationary energy identity. See
[background theory](theory/background-solutions.md) and the
[normalization guide](theory/conventions.md). They do not automatically convert
to evolution energy or physical units.
