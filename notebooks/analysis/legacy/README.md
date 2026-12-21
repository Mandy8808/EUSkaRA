# Legacy analysis notebooks

[Current analysis notebooks](../README.md)

- [Simulation visualization](visualize_simulation_data.ipynb) retains its historical imports and saved outputs.
- [Soliton frequency](soliton_frequency.ipynb) now reads the complex samples
  stored by `Frequency=True`. It passes their own times to `signal_spectrum`
  with `complex_phase=True` and compares the signed phase estimate with the
  scalar reference. Set `EUSKARA_ANALYSIS_OUTPUT` to a matching run.

The [frequency migration](../../../docs/migration.md#frequency-analysis)
explains the change of convention. The original notebook and outputs remain in
Git LFS at commit `93e8912`. The migrated notebook records the original SHA-256
in its metadata. Its optional potential comparison assumes a stationary profile
and a constant shift. See the [analysis guide](../../../docs/analysis.md).
