# Legacy analysis notebooks

From the project root, run `python scripts/fetch_data.py archive` to restore
the 12 legacy notebooks from [Zenodo](https://doi.org/10.5281/zenodo.25804041) and check their SHA-256 digests.
Local edits are preserved. Extract the separate research ZIP only into an empty
directory to avoid overwriting current examples.

[Current analysis notebooks](../README.md)

- `visualize_simulation_data.ipynb` retains its historical imports and saved outputs.
- `soliton_frequency.ipynb` now reads the complex samples
  stored by `Frequency=True`. It passes their own times to `signal_spectrum`
  with `complex_phase=True` and compares the signed phase estimate with the
  scalar reference. Set `EUSKARA_ANALYSIS_OUTPUT` to a matching run.

The [frequency migration](../../../docs/migration.md#frequency-analysis)
explains the change of convention. The original notebook and outputs remain in
Git LFS at commit `93e8912`. The migrated notebook records the original SHA-256
in its metadata. Its optional potential comparison assumes a stationary profile
and a constant shift. See the [analysis guide](../../../docs/analysis.md).
