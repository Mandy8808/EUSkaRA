# Simulation results

The reference datasets previously stored in `simulation_data/` now live directly
under `runs/`, with their original names and contents. The old directory is no
longer used. These reference files remain eligible for version control through
explicit exceptions in `.gitignore`; large NPZ files still use Git LFS.

New research simulations write to `runs/local/<experiment>/`. The small
workflow notebooks write to `runs/workflows/<notebook>/`. Both locations are
ignored by Git. Choose a distinct experiment name for each new run.

## Reference datasets

- `gaussiana_central_pot/`
- `halo_0/`
- `profile_collition_radial_linear_n_0/`
- `profile_ell_n_1/`
- `profile_multifrequency_0/`
- `profile_proca_circular_0/`
- `profile_proca_linear_0/`
- `profile_proca_radial_n_1/`
- `profile_soliton_gaussiana_0/`
- `profile_soliton_n_1/`

The old `profile_soliton_n_0/` reference directory contained no files. The recent
local n=0 and n=0 selective runs were deliberately removed to reclaim space.
To use the n=0 frequency analysis, generate a new run with
`notebooks/simulations/scalar/soliton_lambda_0.ipynb`. Its default n=0 output is
`runs/local/profile_soliton_n_0_selective/`. Classic output is also supported:
select `runs/local/profile_soliton_n_0/` with `EUSKARA_ANALYSIS_OUTPUT`.
The visualization notebook starts from the preserved n=1 scalar reference, then
shows the radial Proca reference. Its initial run can be selected with the same
environment variable; the physical configuration must match the intended analysis.

The radial-average section additionally needs full density volumes. Reference
runs contain lines and planes, which do not suffice for a 3D angular average.
Use the small self-contained visualization workflow to try that analysis.

## Data care

Treat the reference directories as read-only inputs. `evolve` now rejects
nonempty output directories and enforces configurable resource budgets;
see [output planning](../docs/output-planning.md). Keep each run's
parameters and metadata with its arrays. Moving these datasets does not remove
old objects from Git history or guarantee that every Git LFS object is backed up
on the remote.

## Checksums

[SHA256SUMS](SHA256SUMS) records the bytes of the ten historical campaigns
(including their parameter files) and the nine archived videos. The entries
refer to the original files, not Git LFS pointers. Keep the manifest from
the same revision. From the repository root, fetch and verify one campaign:

```bash
git lfs pull --include="runs/profile_multifrequency_0/*" --exclude=""
grep '  runs/profile_multifrequency_0/' runs/SHA256SUMS | shasum -a 256 -c -
```

For the full set, fetch `runs/*` and `galleries/Videos/*` and run
`shasum -a 256 -c runs/SHA256SUMS`. Use a manifest from a source you trust.
Older object-based NPZ diagnostics require [explicit trust](../docs/migration.md#numeric-diagnostics).
