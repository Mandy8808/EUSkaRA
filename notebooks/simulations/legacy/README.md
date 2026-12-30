# Archived simulation notebooks

From the project root, run `python scripts/fetch_data.py archive` to restore
the 12 legacy notebooks from [Zenodo](https://doi.org/10.5281/zenodo.25804041) and check their SHA-256 digests.
Local edits are preserved. Extract the separate research ZIP only into an empty
directory to avoid overwriting current examples.

Use the [current simulation notebooks](../README.md) for new work. Nine archived
examples retain their historical source and outputs. The
`vector/multifrequency.ipynb` example has been migrated to
EUSkaRA and now analyses each active component with the
[signed spectrum](../../../docs/analysis.md#frequency-probes).

The migrated example uses `three_frequencies_012.npz` for new runs. The
three Cartesian channels are declared with `field_representation="vector"`
even when angular momentum diagnostics are disabled. To measure polarization
after a new evolution, enable `USE_SELECTIVE_OUTPUT`, set `VOLUME_VARIABLES = ["psi"]`
and save at least two volumes. Check the storage estimate before running.

The original external profile is unavailable. Preserved historical plots and
videos came from the earlier experiment. The new profile is independent.
Set `EUSKARA_ANALYSIS_OUTPUT` to read a saved run and skip evolution.

`manifest.json` records the byte count and SHA-256 of each file. The
`original` entry for the migrated notebook points to the original Git LFS
object at commit `93e8912`. Preserve these records when updating the archive.

For other historical notebooks, check the package imports, paths and
[mass convention](../../../docs/migration.md#radial-mass-one-density-contract)
before running a copy. Pass density `np.abs(sd)**2` to `massVal`.
