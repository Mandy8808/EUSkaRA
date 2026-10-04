# Scripts

## Package map

Run `python scripts/generate_package_map.py` to regenerate the navigable module
and public-symbol map. Use `--check` to verify it without writing files. Review
`docs/package-map.md` after adding or removing public modules or symbols.

## Notebook execution checks

Run `python scripts/run_notebook_smoke.py --collection all` for both workflows
and didactic notebooks, or select `workflows` (the default) or `didactics`.
Each notebook runs in a fresh kernel with temporary outputs. Use `--output-dir`
to retain results. The reduced didactic runs check execution, not orbital periods
or scientific convergence.

## Distribution validation

After `python -m build`, run `python scripts/check_distribution.py dist` to
verify both archives include the package and required license notices, without
bundling research data. CI also installs and tests the wheel and source archive
outside the checkout. See [release preparation](../docs/releasing.md).
