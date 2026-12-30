# Simulation results

## Historical campaigns

The [catalogue](catalog.csv) lists the ten original directories, physical
labels, box lengths, resolutions, configured durations and couplings.
Keep these directories and [SHA256SUMS](SHA256SUMS) together. No directory
renames are required. See [archive restoration](../docs/archive.md) and [pinned ZIP digests](archives.json). [Zenodo](https://doi.org/10.5281/zenodo.25796655) hosts one verified ZIP per campaign.

| Original directory | Experiment | Case | Box $L$ | Grid | Duration |
| --- | --- | --- | ---: | ---: | ---: |
| `gaussiana_central_pot` | `gaussian` | `central_mass` | 20 | 160³ | 5 |
| `halo_0` | `soliton_halo` | `n0` | 60 | 190³ | 200 |
| `profile_collition_radial_linear_n_0` | `collision_proca_radial_linear` | `n0_n0` | 80 | 180³ | 500 |
| `profile_ell_n_1` | `ell_boson` | `ell1_n1` | 80 | 160³ | 200 |
| `profile_multifrequency_0` | `multifrequency` | `two_frequencies` | 120 | 180³ | 1000 |
| `profile_proca_circular_0` | `proca_circular` | `n0` | 80 | 160³ | 200 |
| `profile_proca_linear_0` | `proca_linear` | `n0` | 80 | 160³ | 200 |
| `profile_proca_radial_n_1` | `proca_radial` | `n1` | 80 | 180³ | 300 |
| `profile_soliton_gaussiana_0` | `soliton_gaussian` | `n0` | 40 | 160³ | 200 |
| `profile_soliton_n_1` | `soliton_lambda_0` | `n1` | 80 | 160³ | 200 |

The catalogue describes the initial states recorded in the parameter files
and [archived notebooks](../notebooks/simulations/legacy/). A blank node field
means unknown or inapplicable. The historical multifrequency data have two
nonzero energies and a zero third entry. The original external profiles are
unavailable, so the node counts remain unknown. The [current template](../notebooks/simulations/vector/multifrequency.ipynb)
uses a different equilibrium with three occupied fields and nodes `[0, 1, 2]`.

`discover_runs` matches a historical directory by name and the digest of
`parameters.txt` in the adjacent manifest. This checks catalogue identity.
Verify downloaded arrays separately using the [checksums](#checksums).

## New simulations

[Simulation notebooks](../notebooks/simulations/README.md) write to
`runs/simulations/<family>/<experiment>/<case>/`. A variant adds an optional
subdirectory such as `L80_R180`. The override `EUSKARA_SIMULATION_OUTPUT`
replaces the family directory. Custom code chooses `OutputConfig.address`
freely. Small workflows use `runs/workflows/<notebook>/`.

For the scalar ground state, run [the soliton example](../notebooks/simulations/scalar/soliton_lambda_0.ipynb)
and set `RUN_PATH = "runs/simulations/scalar/soliton_lambda_0/n0"` in the
[frequency notebook](../notebooks/analysis/03_frequency_analysis.ipynb).
Existing runs under `runs/local/` or `default/` remain selectable by path.
A 3D angular average needs saved volumes. Lines and planes alone cannot
supply the radial average.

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
the same revision. From the repository root, choose the directory name in
[catalog.csv](catalog.csv). Append `--check` to verify local copies without downloading. Then fetch and verify one campaign.

```bash
python scripts/fetch_data.py --campaign profile_multifrequency_0
grep '  runs/profile_multifrequency_0/' runs/SHA256SUMS | shasum -a 256 -c -
```

For the full set, restore all ten campaigns and put the [original MP4 files](https://doi.org/10.5281/zenodo.25803911)
in `galleries/Videos/` under their recorded names. Then run
`shasum -a 256 -c runs/SHA256SUMS`. Use a manifest from a source you trust.
Older object-based NPZ diagnostics require [explicit trust](../docs/migration.md#numeric-diagnostics).
