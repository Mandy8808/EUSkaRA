<a id="installation"></a>

# Instalación

[English](../installation.md) · **Español**

Descarga el archivo `.whl` de la [versión 2.0.0](https://github.com/Mandy8808/EUSkaRA/releases/tag/v2.0.0)
para instalar el paquete en un entorno con Python 3.10 o posterior.
Desde la carpeta de descarga, ejecuta

```bash
python -m pip install ./euskara-2.0.0-py3-none-any.whl
```

Para incluir los perfiles, notebooks y pruebas, descarga el [ZIP completo](https://doi.org/10.5281/zenodo.25809677).
Descomprímelo y ejecuta estos comandos desde su directorio raíz.

```bash
python -m pip install .
python -c "import euskara; print(euskara.__version__)"
```

Para una instalación editable de desarrollo con pruebas:

```bash
python -m pip install -e ".[test]"
```

Las dependencias se declaran en [pyproject.toml](../../pyproject.toml).
Los mínimos numéricos son NumPy 1.26.1 y SciPy 1.15.0. SciPy 1.15
incorporó `sph_harm_y`, importado por el modelo ell-boson; sus
[notas de versión](https://docs.scipy.org/doc/scipy-1.15.1/release/1.15.0-notes.html)
exigen NumPy >=1.23.5. EUSkaRA requiere NumPy >=1.26.1 porque los perfiles
de referencia mantenidos contienen arrays serializados con NumPy 2; los módulos
de compatibilidad necesarios se añadieron en
[NumPy 1.26.1](https://numpy.org/doc/stable/release/1.26.1-notes.html).
Las demás dependencias conservan versiones
sin restricción: no se ha establecido que necesiten una API más reciente.
Esto no significa que se haya probado cada versión histórica de esas bibliotecas.

CI prueba por separado estos mínimos exactos en Python 3.10, con y sin
pyFFTW, usando las [restricciones numéricas](../../requirements/minimum-numerical.txt).
Para repetir la comprobación, utiliza un entorno limpio de Python 3.10:

```bash
python -m pip install ".[test]" -c requirements/minimum-numerical.txt
python -m pip check
python scripts/fetch_data.py tests
EUSKARA_REQUIRE_LFS=1 python -m pytest -q -m "not lfs_archive"
```

Para repetir con pyFFTW, instala `".[test,fftw]"` con las mismas restricciones.
Estas restricciones comprueban compatibilidad numérica; no fijan todos los
paquetes para reproducir estudios. Consulta [preparación de publicaciones](releasing.md).
La prueba local de mínimos en macOS utiliza binarios de conda-forge: el wheel
de SciPy 1.15.0 de PyPI no pudo cargar un módulo compilado en este equipo.
CI utiliza PyPI en Ubuntu para comprobar por separado esa instalación.

Las FFT de NumPy siempre están disponibles. Instala el extra opcional `pyFFTW`
para acelerar las transformadas:

```bash
python -m pip install ".[fftw]"
```

En macOS con Apple Silicon, algunas instalaciones con pip de Numba y pyFFTW
cargan dos copias de OpenMP. Si aparece `OMP: Error #15` al iniciar los hilos,
prueba el siguiente comando en un proceso nuevo. Selecciona la capa
`workqueue` de Numba solo para esa ejecución. Para Jupyter, establece la
variable antes de arrancar el kernel. Usa esta opción para una simulación
a la vez. La capa `workqueue` no admite llamadas paralelas simultáneas desde
varios hilos de Python. La instalación básica con NumPy también permite
ejecutar el ejemplo.

```bash
NUMBA_THREADING_LAYER=workqueue python -m euskara.quickstart runs/example-workqueue
```

FFmpeg solo se necesita al exportar animaciones. La salida HDF5 utiliza `h5py`,
instalado con el paquete.

Comprueba la instalación:

```bash
python -c "import euskara; print(euskara.evolve)"
```

<a id="notebook-and-reference-data"></a>

## Notebooks y datos de referencia

Para descargar la revisión actual, usa un clon superficial. El
[ejemplo instalado](quickstart.md) funciona sin Git LFS.

```bash
git clone --depth 1 https://github.com/Mandy8808/EUSkaRA.git
cd EUSkaRA
```

El ZIP de GitHub y un clon superficial incluyen los cuadernos activos y los seis perfiles.
Consulta [las sumas de comprobación](../../runs/README.md#checksums) para las campañas históricas.

```bash
python -m pip install -e ".[notebooks]"
```

El extra `notebooks` instala el kernel y las herramientas de ejecución.
Selecciona ese entorno en VS Code o instala JupyterLab con
`python -m pip install jupyterlab` y ejecuta `jupyter lab`.

Para recuperar una campaña o los cuadernos históricos, consulta la
[guía del archivo](archive.md). Ambas descargas también funcionan en un ZIP del código.
En un clon de Git, [fetch_data.py](../../scripts/fetch_data.py) puede comprobar varios
grupos a la vez. La revisión actual incluye los grupos ordinarios.

| Grupo | Contenido |
| --- | --- |
| `workflow` | [Un ejemplo de Proca](../../notebooks/workflows/00_complete_scientific_workflow.ipynb) desde el equilibrio hasta el remanente. Genera sus propios datos. |
| `soliton` | Un notebook y su perfil de referencia. |
| `profiles` | Los seis perfiles de referencia. |
| `analysis` | Los seis notebooks de análisis de simulaciones guardadas. |
| `tests` | Entradas incluidas para las pruebas ordinarias. |
| `archive` | 12 cuadernos históricos de Zenodo (184 MiB). |
| `notebooks` | Colecciones de ejemplos automatizados y sus perfiles. |

Con `--check` se muestra el tamaño de los datos pendientes sin descargar nada.
El código de salida es 0 si están todos los archivos, 1 si quedan pendientes y 2
si ocurre un error. El último comando descarga también una campaña concreta
del [catálogo](../../runs/catalog.csv). Es independiente de las pruebas.

```bash
python scripts/fetch_data.py tests --check
python scripts/fetch_data.py tests
python scripts/fetch_data.py analysis --campaign profile_multifrequency_0
```

Ningún grupo incluye vídeos ni campañas. Las campañas requieren
`--campaign` y el nombre exacto de la carpeta. Usa `--campaign NOMBRE --check` para verificar las sumas SHA-256 antes del análisis. Consulta las [pruebas locales y completas](development.md).
