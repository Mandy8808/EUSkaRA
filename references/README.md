# Theory sources and PDF editions

**English** · [Español](README.es.md)

Keep the mathematical sources alongside their generated PDFs. GitHub contains
the practical [code guide](../docs/code-guide/index.md), function contracts and
extension instructions; the PDFs provide a continuous mathematical explanation.

Section 9 (pages 26–27) follows [one Proca equilibrium](../notebooks/workflows/00_complete_scientific_workflow.ipynb)
through the spectral solver, 3D evolution and remnant analysis. Its plots
use the probe saved by the example. Both sources embed the same samples.

| Document | Source | Purpose |
| --- | --- | --- |
| [EUSkaRA manual, English](EUSkaRA_manual_en.pdf) | [euskara_manual_en.tex](euskara_manual_en.tex) | Current conventions, radial equations, conversion between pipelines, spectral operators, time integration, observables and equation-to-function correspondence. |
| [Manual de EUSkaRA, español](EUSkaRA_manual.pdf) | [euskara_manual.tex](euskara_manual.tex) | Paired Spanish edition with the same numbered equations and implementation links. |
| [SP evolution derivation, in English](SP_system.pdf) | [main.tex](main.tex), [bibliography](bibliografía.bib) | Complementary original derivation, with its authorship preserved and mathematical errata corrected in the repository edition. |

## Radial initialization

Section 4.1 (page 9) covers interpolation of signed amplitudes, table extent
and the radial cutoff. The [worked example](../notebooks/backgrounds/08_radial_initialization.ipynb)
compares initial particle numbers for both methods.

## Proca perturbations

Section 5.4 (page 11) connects the equilibrium to the spectrum for linear,
circular and radial polarization. The [circular example](../notebooks/spectral/proca_circular.ipynb)
separates density and spin interactions. Section 5.5 (page 12) explains mode
components, eigenvectors and the unoccupied multifrequency component.

## Free ℓ-boson perturbations

Section 5.6 (page 14) gives the parity selection rule, radial equations and scaling.
Chapter 5 distinguishes absolute and scaled residuals and explains how to compare complete quartets.
Use the [eigenvector example](../notebooks/spectral/01_ell_boson_parity.ipynb)
and [numerical checks](../notebooks/spectral/02_ell_boson_validation.ipynb) to reproduce it.

## Identifying campaigns

Section 8.6 (page 25) shows how to distinguish a physical state from a grid
variant and find it in the [campaign inventory](../docs/analysis.md#campaign-inventory).

## Analysing a saved simulation

Section 8 of both manuals (pages 19–25) explains which outputs to save,
how to compare two core radii and how to interpret spectra and remnant
fits. The [example notebook](../notebooks/workflows/remnant_characterization.ipynb)
generates its own data. Page 23 compares radial Proca and an $\ell=1$ scalar multiplet with the same initial density. For an existing run, see the
[analysis guide](../docs/analysis.md) and the
[identification notebook](../notebooks/analysis/06_remnant_characterization.ipynb).

Section 8.5 explains [video rendering](../docs/visualization.md#scientific-videos),
the physical clock and the optional phase-dependent arrow overlay.

## Conventions

The manual distinguishes background and evolution normalizations. In the
density-dependent sector used by the notebooks, `r_E = r_B/sqrt(2)`,
`psi_E = r_B**gamma*f_B/sqrt(2*pi)` and `lambda_E = 4*pi*LambT`.
These factors do not authorize identifying every vector-theory coupling with
`lambda_value`. See the [conventions and verification guide](../docs/theory/conventions.md).

## Rebuild the PDFs

Install TeX Live/MacTeX with `latexmk`, pdfLaTeX, PGFPlots 1.18 or later and BibTeX, then run from the
repository root using an installed Python interpreter:

```bash
conda run -n ciencia python scripts/build_theory.py
```

The script builds both language editions and the original SP derivation. It writes auxiliary files and diagnostic logs under ignored
`build/theory/`, and copies each successful PDF to this directory. It rejects
unresolved references/citations, duplicate labels and overfull boxes. The
manual is standalone; the original text also needs its bibliography. No
Python scientific dependencies are needed by the builder itself.

The build fixes PDF metadata dates to 2026-12-29 for the manuals and
2026-10-08 for the original SP derivation.
Byte-identical output across machines additionally requires the same TeX
distribution, fonts and packages. After changing the edition, update the
document dates and the builder's `SOURCE_DATE_EPOCH` together. Rebuilding does
not replace visual inspection of all pages or numerical checks of equations.

## Maintenance

Edit LaTeX sources, rebuild, and review the resulting PDFs together. Keep
installation, API contracts and extension recipes in Markdown to avoid two
independent copies. Add equations or derivations to the manual when they explain
the implemented method, and link the functions and relevant scientific papers.
Record mathematical corrections and their validation in the
[audit report](../docs/reports/documentation-code-audit-2026-10-07.md).

Language coverage and paired-edition maintenance are described in the
[language guide](../docs/languages.md).
