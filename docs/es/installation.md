<a id="installation"></a>

# Instalación

[English](../installation.md) · **Español**

EUSkaRA admite Python 3.10 o posterior. Instala el paquete desde la raíz del
repositorio y comprueba que Python puede importar `euskara`.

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
python -m pytest -q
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

FFmpeg solo se necesita al exportar animaciones. La salida HDF5 utiliza `h5py`,
instalado con el paquete.

Comprueba la instalación:

```bash
python -c "import euskara; print(euskara.evolve)"
```

<a id="notebook-and-reference-data"></a>

## Notebooks y datos de referencia

El paquete Python se puede instalar sin descargar datos de investigación.
Para los notebooks que cargan perfiles de referencia, instala Git LFS y obtén
las rutas necesarias desde la raíz del repositorio:

```bash
git lfs install
git lfs pull --include="profiles/*,notebooks/*" --exclude=""
python -m pip install -e ".[notebooks]"
```

Los notebooks ejecutados pueden contener videos grandes. Descarga rutas más
específicas si solo necesitas un estudio. Los videos históricos de `galleries/`
y los datos de `runs/` están separados del paquete instalable.

Continúa con [inicio rápido](quickstart.md), o instala el extra de pruebas y
consulta [desarrollo](development.md).
