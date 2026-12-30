# Datos de simulación y vídeos

[English](../archive.md) · **Español**

Descarga una campaña para analizarla con los [cuadernos de análisis](analysis.md).
También puedes [ver los nueve vídeos](#videos) sin descargar las simulaciones.
La [comunidad de EUSkaRA en Zenodo](https://zenodo.org/communities/euskara/) reúne los materiales de investigación.

## Diez campañas históricas

Cada ZIP conserva la carpeta original con los parámetros, la malla y los diagnósticos,
líneas o planos disponibles. Las salidas reducidas no contienen el campo tridimensional
completo. En el caso multifrecuencia faltan los perfiles externos originales. La plantilla
actual de tres frecuencias representa otro estado.

| Carpeta | Malla | Tiempo final | ZIP (MiB) |
| --- | ---: | ---: | ---: |
| `gaussiana_central_pot` | 160³ | 5 | 2,84 |
| `halo_0` | 190³ | 200 | 213,84 |
| `profile_collition_radial_linear_n_0` | 180³ | 500 | 1506,64 |
| `profile_ell_n_1` | 160³ | 200 | 123,05 |
| `profile_multifrequency_0` | 180³ | 1000 | 189,40 |
| `profile_proca_circular_0` | 160³ | 200 | 305,81 |
| `profile_proca_linear_0` | 160³ | 200 | 184,69 |
| `profile_proca_radial_n_1` | 180³ | 300 | 812,55 |
| `profile_soliton_gaussiana_0` | 160³ | 200 | 75,95 |
| `profile_soliton_n_1` | 160³ | 200 | 57,55 |

## Recuperar el primer solitón excitado

Desde la raíz del proyecto, elige una de las dos vías. En un clon de Git con Git LFS,
usa la primera. Si ya tienes el ZIP de la campaña, guárdalo en `downloads/` y usa la segunda.
La restauración local también funciona en una copia del código sin Git.

```bash
python scripts/fetch_data.py --campaign profile_soliton_n_1
```

```bash
python scripts/fetch_data.py --campaign profile_soliton_n_1 --from-dir downloads
```

Comprueba la integridad antes de analizar la señal. El código de salida 0 significa
que todos los archivos coinciden, 1 indica que faltan datos y 2 señala un error.
Con `--record ID` puedes indicar el número de una versión publicada en Zenodo.
El ZIP debe coincidir con el manifiesto local. Una copia modificada se conserva.

```bash
python scripts/fetch_data.py --campaign profile_soliton_n_1 --check
```

```python
from euskara.io import read_output
from euskara.postprocessing import signal_spectrum

run = "runs/profile_soliton_n_1"
line = read_output(run, "line_x_psi")
psi = line["data"][:, 0, :]
probe = psi[:, psi.shape[1] // 2]
spectrum = signal_spectrum(line["time"], probe, complex_phase=True)
print(len(probe), spectrum["peak_omega"])
```

La sonda devuelve 401 muestras entre 0 y 200 y un máximo espectral cercano a
−1,473 en frecuencia angular. Es el máximo de la FFT de la señal compleja con
la convención $\psi \propto e^{-i\omega t}$. No determina por sí solo la estabilidad.

[Catálogo](../../runs/catalog.csv) · [SHA-256](../../runs/SHA256SUMS) · [ZIP](../../runs/archives.json)

<a id="videos"></a>

## Galería histórica

Las vistas previas conservan la duración y el número de fotogramas de cada original.
Los vídeos se reproducen bajo demanda. Cada enlace MP4 abre el original de la galería.

<a id="collition-proca"></a>

### Colisión de configuraciones de Proca

<!-- preview:collition_proca -->

5:34 · 1920 × 840 · 9,18 MiB · [MP4 original](../../galleries/Videos/collition_proca.mp4)

<a id="ell-boson-1"></a>

### Estrella de bosones ℓ

<!-- preview:ell_boson_1 -->

2:14 · 1920 × 840 · 1,82 MiB · [MP4 original](../../galleries/Videos/ell_boson_1.mp4)

<a id="front-coll-proca-solit"></a>

### Colisión frontal

<!-- preview:front_coll_proca_solit -->

0:34 · 1920 × 840 · 0,34 MiB · [MP4 original](../../galleries/Videos/front_coll_proca_solit.mp4)

<a id="gaussiana-central"></a>

### Paquetes de ondas gaussianos

<!-- preview:gaussiana_central -->

0:04 · 1920 × 840 · 0,05 MiB · [MP4 original](../../galleries/Videos/gaussiana_central.mp4)

<a id="halo-boson"></a>

### Formación de un halo

<!-- preview:halo_boson -->

2:14 · 1920 × 840 · 6,44 MiB · [MP4 original](../../galleries/Videos/halo_boson.mp4)

<a id="proca-circularp-0"></a>

### Polarización circular

<!-- preview:proca_circularP_0 -->

2:14 · 1920 × 840 · 3,73 MiB · [MP4 original](../../galleries/Videos/proca_circularP_0.mp4)

<a id="proca-linearp-0"></a>

### Polarización lineal

<!-- preview:proca_linearP_0 -->

2:14 · 1920 × 840 · 1,67 MiB · [MP4 original](../../galleries/Videos/proca_linearP_0.mp4)

<a id="proca-solit-0"></a>

### Solitón de Proca

<!-- preview:proca_solit_0 -->

3:20 · 1920 × 840 · 12,19 MiB · [MP4 original](../../galleries/Videos/proca_solit_0.mp4)

<a id="proca-solit-0-root-export"></a>

### Solitón de Proca · exportación alternativa

<!-- preview:proca_solit_0_root_export -->

3:20 · 800 × 350 · 4,09 MiB · [MP4 original](../../galleries/Videos/proca_solit_0_root_export.mp4)
