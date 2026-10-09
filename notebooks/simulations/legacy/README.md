# Archived simulation notebooks

These are the ten original simulation notebooks, moved without changing their
bytes, cells or saved outputs. `manifest.json` records their original paths,
byte counts and SHA-256 hashes. The scalar/vector/multicomponent layout is kept.

Use the [current simulation notebooks](../README.md) for new work. Archived
notebooks preserve mixed legacy/typed configuration and earlier analysis code;
their saved results do not demonstrate that they execute with current defaults.
Relative links from their former locations may no longer resolve. Repository
root detection still searches parent directories.

Archive contents are scientific provenance. Do not clear outputs or rewrite
these notebooks as part of routine formatting or migration.

The root/tools `massVal` now integrates density directly. Before executing an
archived cell that passes an amplitude `sd`, change its local working copy to
`massVal(rE, np.abs(sd)**2, ...)`. The archive itself retains the original code
and results. See the [mass migration](../../../docs/migration.md#radial-mass-one-density-contract).
