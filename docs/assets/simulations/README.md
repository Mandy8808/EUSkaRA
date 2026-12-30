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
encoded as WebP (quality 88) for a lightweight website. The banner on the home
page uses the existing `galleries/encabezado.png` montage unchanged. The [original videos](https://doi.org/10.5281/zenodo.25803911) are on Zenodo. The website build uses local previews.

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
