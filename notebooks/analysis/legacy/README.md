# Legacy analysis notebooks

[Current analysis notebooks](../README.md)

- [Original simulation visualization](visualize_simulation_data.ipynb).
- [Original soliton frequency analysis](soliton_frequency.ipynb).

These files were moved without modifying their bytes, cells or saved outputs.
They preserve the earlier scalar/Proca examples and frequency workflow. They
contain old default paths, state-dependent cells and relative documentation links
from their previous directory. Use the current notebooks for new analyses.
The repository-root bootstrap still searches parent directories, but historical
results are not evidence that these notebooks run on every new simulation.

The root/tools `massVal` now integrates density directly. Before executing an
archived cell that passes an amplitude `sd`, change its local working copy to
`massVal(rE, np.abs(sd)**2, ...)`. The archive itself retains the original code
and results. See the [mass migration](../../../docs/migration.md#radial-mass-one-density-contract).
