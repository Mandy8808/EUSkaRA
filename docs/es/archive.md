# Datos de simulación y vídeos

[English](../archive.md) · **Español**

Descarga una campaña para analizarla con los [cuadernos de análisis](analysis.md).
También puedes [ver los nueve vídeos](#videos) sin descargar las simulaciones.
La [comunidad de EUSkaRA en Zenodo](https://zenodo.org/communities/euskara/) reúne los materiales de investigación.

| Material de la revisión `4edda47` | DOI de la versión | Licencia |
| --- | --- | --- |
| Diez campañas | [10.5281/zenodo.25796655](https://doi.org/10.5281/zenodo.25796655) | CC BY 4.0 |
| Nueve vídeos originales | [10.5281/zenodo.25803911](https://doi.org/10.5281/zenodo.25803911) | CC BY 4.0 |
| 93 cuadernos con sus salidas | [10.5281/zenodo.25804041](https://doi.org/10.5281/zenodo.25804041) | MIT y aviso BSD-3-Clause para las partes derivadas |

Cita el registro que utilices. Cada DOI identifica material histórico, independiente del software.

Los [17 vídeos de *Beyond the ground state*](https://doi.org/10.5281/zenodo.25808881)
forman una colección independiente bajo CC BY 4.0. En la galería, elige
**Por artículo** para buscar una figura o copiar la cita de los vídeos.

<a id="upgrade"></a>

## Actualizar un clon anterior

Antes de actualizar, guarda fuera del clon cualquier campaña, vídeo o cuaderno antiguo
que quieras conservar. Git puede retirar los archivos que deja de seguir al cambiar de revisión.
Los datos restaurados quedan fuera del control de versiones. Conserva tus propias copias.

Desde la raíz, recupera los 12 cuadernos antiguos en sus carpetas `legacy/`.
El comando verifica el ZIP de 184 MiB y cada cuaderno antes de instalarlo.
Para trabajar sin conexión, añade `--from-dir downloads` con `historical-notebooks.zip` en esa carpeta.
El segundo ZIP, `research-notebooks.zip`, contiene los otros 81 cuadernos de aquella revisión.
Descomprímelo en una carpeta vacía para conservar los ejemplos actuales.

```bash
python scripts/fetch_data.py archive
python scripts/fetch_data.py archive --check
```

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

El primer comando descarga de Zenodo únicamente la campaña seleccionada.
Si ya tienes el ZIP, guárdalo en `downloads/` y usa el segundo comando.
Las dos opciones funcionan desde la raíz del proyecto sin Git.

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

5:34 · 1920 × 840 · 9,18 MiB · [MP4 original](https://zenodo.org/records/25803911/files/collition_proca.mp4?download=1)

<a id="ell-boson-1"></a>

### Estrella de bosones ℓ

<!-- preview:ell_boson_1 -->

2:14 · 1920 × 840 · 1,82 MiB · [MP4 original](https://zenodo.org/records/25803911/files/ell_boson_1.mp4?download=1)

<a id="front-coll-proca-solit"></a>

### Colisión frontal

<!-- preview:front_coll_proca_solit -->

0:34 · 1920 × 840 · 0,34 MiB · [MP4 original](https://zenodo.org/records/25803911/files/front_coll_proca_solit.mp4?download=1)

<a id="gaussiana-central"></a>

### Paquetes de ondas gaussianos

<!-- preview:gaussiana_central -->

0:04 · 1920 × 840 · 0,05 MiB · [MP4 original](https://zenodo.org/records/25803911/files/gaussiana_central.mp4?download=1)

<a id="halo-boson"></a>

### Formación de un halo

<!-- preview:halo_boson -->

2:14 · 1920 × 840 · 6,44 MiB · [MP4 original](https://zenodo.org/records/25803911/files/halo_boson.mp4?download=1)

<a id="proca-circularp-0"></a>

### Polarización circular

<!-- preview:proca_circularP_0 -->

2:14 · 1920 × 840 · 3,73 MiB · [MP4 original](https://zenodo.org/records/25803911/files/proca_circularP_0.mp4?download=1)

<a id="proca-linearp-0"></a>

### Polarización lineal

<!-- preview:proca_linearP_0 -->

2:14 · 1920 × 840 · 1,67 MiB · [MP4 original](https://zenodo.org/records/25803911/files/proca_linearP_0.mp4?download=1)

<a id="proca-solit-0"></a>

### Solitón de Proca

<!-- preview:proca_solit_0 -->

3:20 · 1920 × 840 · 12,19 MiB · [MP4 original](https://zenodo.org/records/25803911/files/proca_solit_0.mp4?download=1)

<a id="proca-solit-0-root-export"></a>

### Solitón de Proca · exportación alternativa

<!-- preview:proca_solit_0_root_export -->

3:20 · 800 × 350 · 4,09 MiB · [MP4 original](https://zenodo.org/records/25803911/files/proca_solit_0_root_export.mp4?download=1)
