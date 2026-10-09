<a id="installation"></a>

# Instalación

[English](../installation.md) · **Español**

Euskera admite Python 3.10 o posterior. Desde una copia del repositorio:

```bash
python -m pip install .
```

Para una instalación editable de desarrollo con pruebas:

```bash
python -m pip install -e ".[test]"
```

Las dependencias se declaran en [pyproject.toml](../../pyproject.toml).
Las FFT de NumPy siempre están disponibles. Instala el extra opcional `pyFFTW`
para acelerar las transformadas:

```bash
python -m pip install ".[fftw]"
```

FFmpeg solo se necesita al exportar animaciones. La salida HDF5 utiliza `h5py`,
instalado con el paquete.

Comprueba la instalación:

```bash
python -c "import euskera; print(euskera.evolve)"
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
