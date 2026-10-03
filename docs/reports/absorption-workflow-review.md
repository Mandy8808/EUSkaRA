[Temporal evolution](../temporal-evolution/index.md) · [Workflow notebooks](../../notebooks/workflows/README.md)

# Review of the saved absorption experiments

This review uses the user's existing CSVs and executed notebook outputs under
`runs/workflows`. No evolution was rerun for this review. The numbers below
refer to those particular parameters and are not universal calibration values.

## Completed studies

The reflection calibration, self-gravity calibration and convergence study have
saved results. The warning analysis wrote its report but its plotting cell
failed because `linthresh` was passed to `Axes.set` instead of `set_yscale`.
That plotting call is corrected. Both the displayed plot and its PNG are now
produced from the saved report.

### Temporal versus spatial convergence

At t <= 24, the undamped N=32 central-density differences from the dt=0.03125
reference are 0.006323 for dt=0.125 and 0.001269 for dt=0.0625. Their ratio is
approximately five, consistent with second-order error when both differences
are measured against the same h/4 reference:

`(h² - (h/4)²) / ((h/2)² - (h/4)²) = 5`.

This is different from the ratio of consecutive differences, which tends to
four. It is supporting evidence of temporal convergence for this observable,
not proof that every error is controlled.

Spatial central-density differences from N=64 are much larger: about 20.9% at
N=32 and 6.33% at N=48. The diagnostic averages nearest central cells whose
positions change with N. Already at the initial time the respective densities
are 0.130757, 0.150522 and 0.158398. A substantial part of this comparison is
therefore spatial sampling error, not an absorbing-boundary effect. A converged
central-density claim requires further refinement or a consistently defined
physical central-region average, with its own convergence study.

For the polynomial absorber used in the convergence study, on/off comparisons
at t <= 24 differ by at most 2.76e-5 in normalized core mass, 3.15e-4 in
normalized central density and 8.63e-5 radians in aligned core phase. These
changes are small relative to the numerical differences above. They do not
establish low reflection for every outgoing wavelength. The largest reported
mass-balance residual in the convergence table is approximately 2.12e-13.

### Reflection and interior damping

For the refined velocity-2 candidates, the final interior field errors are
approximately 0.00721 (polynomial, width 6, strength 2) and 0.00428 (tanh, width 4,
strength 2). The values change little under the tested timestep and grid
refinements. These are residual interior-field errors relative to the analytical
solution, including layer modelling and possible return; they are not pure
reflection coefficients. In particular, tanh's maximum late-time interior error
is about 0.00835, larger than its final value.

In the separate unperturbed self-gravity study, tanh candidates change core mass
by roughly 6%–88%, depending on width and strength, while their balances remain
near roundoff. This is consistent with interior damping and confirms that mass
accounting cannot certify an undisturbed object. It does not imply that every
tanh parameter choice is unsuitable.

## Completed 3D test

All 12 user-executed cases now have saved results. This supersedes the earlier
empty-directory failure. Both profiles reduce return, but face and oblique cases
remain above the selected screening limits. Only corner tanh meets both the
return and late interior-field-error limits. Mass balance remains near roundoff;
this does not certify physical absorption quality.

See the [3D report and simulation recommendations](absorber-3d-report.md),
including downloadable English and Spanish PDFs and editable LaTeX. Layer
resolution, parameter calibration and independent convergence checks remain
necessary. This review did not rerun evolution.

## Notebook presentation changes

All workflow notebooks now explain the experiment, what their comparisons mean
and how to interpret their plots. Interactive sessions select inline rendering;
script execution keeps the noninteractive backend. Plot cells explicitly display
figures before closing them and retain PNG export. Additional plots show the
introductory mass balance, Gaussian diagnostics and separate convergence errors.
Existing simulation data and the user's numerical settings are retained.

## Analysis migration

The five new [analysis notebooks](../../notebooks/analysis/README.md) now separate
inspection, radial profiles, frequencies, comparison and videos. The earlier
notebooks and their outputs are preserved in `notebooks/analysis/legacy`.
See the [analysis guide](../analysis.md) for input requirements, sampling limits
and the distinction between physical absorption and conservation diagnostics.
