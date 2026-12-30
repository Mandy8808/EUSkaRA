# Simulation thumbnails

These are reduced frames extracted from existing historical videos, with no
change to the plotted values, axes or annotations. They illustrate the gallery;
they are not new simulations or validation results.

| Image | Original video | Zero-based frame | Video rate |
| --- | --- | --- | --- |
| `collision.webp` | `galleries/Videos/front_coll_proca_solit.mp4` | 20 | 3 fps |
| `halo.webp` | `galleries/Videos/halo_boson.mp4` | 160 | 3 fps |
| `proca.webp` | `galleries/Videos/proca_circularP_0.mp4` | 160 | 3 fps |

Frames retain their full composition and are resampled to 1600 pixels wide,
encoded as WebP (quality 88) for a lightweight website. The documentation index
retains the `galleries/encabezado.png` montage. The [original videos](https://doi.org/10.5281/zenodo.25803911) are on Zenodo. The website build uses local previews.

## Gallery cards

The gallery uses seven new scientific renderings and the original head-on
collision, with a second Proca export on the radial card. The six-soliton
card uses the full square poster. Only navigation thumbnails and silent
hover previews crop the density panel. The catalogue records zero-based
poster frames in `frame`. The historical collision crop is 640 × 384 at
(268, 232) on a 1920 × 840 canvas. The new renderings crop 508 × 304 at
(83, 208) on a 1280 × 720 canvas. Open a movie for the full profile.
See [rendering and attribution](../../website.md#replotting-historical-data).

## Six solitons

The bilingual home page uses a separate animation from the same
[periodic run](../../../notebooks/gravity_boundary_study/01_periodic.ipynb)
as the README banner below. It uses 61 saved volumes at integer simulation
times from 0 to 60 on a $160^3$ grid with box length 80. The file's `time`
array gives physical times in code units. The dataset suffix comes from
`snapshot_index` (0, 4, …, 240).

The renderer linearly interpolates the density $|\psi|^2$ before volume
rendering. At 24 frames per second, one second represents four simulation
time units. The camera rotates and the central viewing cube shrinks from
32 to 23 code units by time 44. Colour and opacity use a fixed logarithmic
density transfer function with a glow for display. The displayed grid marks
the viewing cube. Use the original snapshots for quantitative measurements.

To regenerate the MP4 and WebP poster from the local run, use an environment
with EUSkaRA, OpenCV and FFmpeg with libx264. From the repository root, run

```bash
python -m docs.site.render_solitons runs/gravity_boundary_study/six_solitons_v1/periodic/end_volume_psi.hdf5
```

The website build needs only the rendered assets in `docs/site/landing/`.
The original HDF5 output stays outside Git.

## README banner

The left panel of [euskara-logo.png](../euskara-logo.png) shows the density
$\rho = |\psi|^2$ of six interacting solitons at $t=43$ in code units.
The [periodic simulation](../../../notebooks/gravity_boundary_study/01_periodic.ipynb)
uses a $160^3$ grid without an absorbing layer. The source is dataset
`volume_psi_172` in the local output file
`runs/gravity_boundary_study/six_solitons_v1/periodic/end_volume_psi.hdf5`.

The cube shows the central $48^3$ cells, spanning 24 code units per side.
The volume rendering uses a logarithmic density scale, with dense regions in
yellow and less dense material in violet. The potential and density plots
on the right are schematic illustrations.
