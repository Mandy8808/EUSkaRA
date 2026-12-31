<a id="development-and-validation"></a>

# Desarrollo y validación

[English](../development.md) · **Español**

<a id="pull-requests"></a>

## Solicitudes de cambios

Usa una rama distinta para cada cambio del paquete, los notebooks, la
documentación o la galería. Empieza sin cambios locales pendientes y sustituye
el nombre de la rama del ejemplo por el que vayas a utilizar.

```bash
git switch main
git pull --ff-only origin main
git switch -c docs/update-examples
```

1. Edita y prueba los cambios. Selecciona los archivos con `git add`, revisa
   `git diff --cached`, crea el commit y ejecuta `git push -u origin HEAD`.
2. Abre una [solicitud de cambios](https://github.com/Mandy8808/EUSkaRA/pulls)
   (pull request o PR) con destino a `main`. Explica qué cambió y cómo lo probaste.
3. Mantén la rama al día con `main`. Si GitHub muestra **Update branch**,
   actualízala y espera a que pase `ci-gate` en la última revisión. Corrige
   los fallos en la misma rama. La PR genera una vista previa y la web pública
   conserva su versión anterior.
4. **Los colaboradores** necesitan la aprobación de otra persona con permiso
   de escritura. Si un nuevo commit cambia el contenido de la PR, solicita
   una nueva revisión. **El propietario** (`Mandy8808`) puede integrar una PR
   sin otra aprobación mediante la excepción de revisión. La excepción se aplica
   a quien integra la PR. Sigue siendo obligatorio pasar `ci-gate` y se mantienen
   bloqueados los envíos directos y forzados a `main`.
5. Tras la integración, GitHub Actions repite las pruebas en `main`. Comprueba
   [el despliegue](website.md#publication) y actualiza tu copia local con
   `git switch main` y `git pull --ff-only origin main`.

Para un artículo nuevo, sigue la [guía de la galería](gallery-publications.md)
para preparar el registro de Zenodo, los metadatos, las miniaturas y la vista previa.

<a id="local-validation"></a>

## Validación local

Lee la [guía de código](code-guide/index.md) antes de cambiar pipelines. Sus tres ejemplos de pipelines y cuatro tutoriales de extensión se ejecutan directamente desde Markdown:

```bash
python scripts/run_code_guide.py
```

Para probar la alternativa de NumPy, usa un entorno sin pyFFTW.
Casos pequeños prueban contratos, no convergencia. Regenera mapa después de cambios:

```bash
python scripts/generate_package_map.py
python scripts/generate_package_map.py --check
```

La prueba comprueba que el mapa esté actualizado. Sigue la [política de la API](api-policy.md)
y recupera los 12 cuadernos antiguos antes de regenerar el inventario, que también
cuenta las celdas históricas.

```bash
python scripts/fetch_data.py archive
python scripts/audit_api_surface.py
python scripts/audit_api_surface.py --check
```

Analiza fuentes/celdas estáticamente sin importar ni ejecutar. Clasificaciones no
retiran exports. Consulta matriz antes de eliminar. [Publicación](releasing.md)
recoge validación de distribución. Instala extra de pruebas:

```bash
python -m pip install -e ".[test]"
```

Desde la raíz, las pruebas ordinarias usan los archivos incluidos. Sin conexión
se omiten las comprobaciones de cuadernos históricos ausentes que figuran en el
manifiesto y de punteros antiguos de Git LFS. Otros archivos ausentes o dañados
pueden causar errores. Las pruebas nunca inician descargas.

```bash
python -m pytest
python -m pytest -m scientific
python -m compileall euskara
```

Enlaces Markdown/Mermaid:

```bash
python scripts/check_markdown_links.py
```

Comprueba archivos relativos y URLs de este repositorio `blob/main`/`tree/main`.
Enlaces Mermaid deben ser HTTPS absolutos. No verifica otras URLs externas.
Conserva modelos por diccionario, notebooks en sus rutas y evita salidas generadas.
CI en [.github/workflows/ci.yml](../../.github/workflows/ci.yml).

Las matrices de Python y dependencias mínimas usan el grupo `tests` de la
[descarga selectiva](installation.md#notebook-and-reference-data). El modo
estricto de integración continua (`EUSKARA_REQUIRE_LFS=1`) falla si faltan
archivos necesarios. La variable y la marca `lfs_archive` conservan sus nombres
anteriores. Para las pruebas ordinarias ejecuta los dos primeros comandos.
Para incluir los [cuadernos históricos](archive.md) de Zenodo, ejecuta también los dos últimos.

```bash
python scripts/fetch_data.py tests
EUSKARA_REQUIRE_LFS=1 python -m pytest -q -m "not lfs_archive"
python scripts/fetch_data.py archive
EUSKARA_REQUIRE_LFS=1 python -m pytest -q
```

Las pruebas `lfs_archive` comprueban sumas, configuraciones, signos de las
frecuencias y errores guardados. Leen los notebooks sin repetir las campañas.
El trabajo `notebooks` ejecuta la batería completa con pyFFTW y los ejemplos
automáticos.

<a id="expected-warnings"></a>

## Advertencias esperadas

Las pruebas verifican explícitamente dos contratos de avisos, sin añadir filtros
para ignorarlos ni cambiar el comportamiento durante el uso normal:

- La consolidación incremental emite un `RuntimeWarning` por borrar snapshots
  antes de publicar el archivo final. Las pruebas comprueban el mensaje completo
  y la cantidad en cada publicación/reintento; `after_success` no debe emitir avisos.
- El análisis del halo emite un `UserWarning` cuando el máximo de densidad
  detectado sale de la región fija del núcleo. Las pruebas con datos sintéticos
  guardados comprueban el aviso y un máximo centrado sin aviso. Un campo uniforme
  no tiene máximo único: `argmax` selecciona una esquina y ejercita ese caso.

La [expectativa compartida de almacenamiento](../../tests/conftest.py) registra
cada aviso dentro de la llamada comprobada y falla si falta, sobra o cambia.
Las [pruebas del halo](../../tests/test_absorber_halo_study.py) comprueban también
la lista completa de avisos. Estas comprobaciones no eliminan el riesgo de pérdida
de datos de la limpieza incremental ni validan la interpretación de la masa del
núcleo cuando el máximo queda fuera.

Para que las advertencias no capturadas hagan fallar la suite:

```bash
python -m pytest -W error
```

<a id="scientific-regression-checks"></a>

## Regresiones científicas

`test_scientific_regressions.py` compara energía cinética/momento con ondas planas,
peso externo completo y propio medio, espectro ensamblado y unión de sectores.
Nyquist incluido en energía, evitado en momento por ambigüedad de signo. Empareja
autovalores sin depender de orden. Mallas pequeñas y tolerancias explícitas.
FFT prueba NumPy/pyFFTW instalado; faltar FFTW se reporta skip; CI notebooks lo instala.

<a id="gravity-solver-backends"></a>

### Backends gravitatorios

Activa un entorno con pyFFTW para ejecutar la batería completa.

```bash
python -m pytest -q
```

Pruebas periódicas/VGF:

```bash
python -m pytest tests/test_gravity_solvers.py -q -ra
```

Sin pyFFTW, NumPy y fallback:

```bash
python -m pytest tests/test_gravity_solvers.py -q -ra
```

Los seis casos que requieren pyFFTW se omiten cuando falta esa dependencia.
Los conteos históricos 337 completos y 19 correctos/6 omitidos tienen distinto
alcance: [registro (EN, estudio especializado)](../temporal-evolution/gravity-solvers.md#validation).
VGF verifica kernel/actualizaciones, liberación temporal 4N, planes persistentes
2N y ownership independiente de kernel/potencial.

<a id="run-preparation"></a>

### Preparación de runs

`test_run_preparation.py`: entradas inválidas sin salida, tiempos/contadores,
metadata y perfiles en ambos formatos; no sustituye convergencia física.

<a id="executable-notebook-examples"></a>

## Ejemplos ejecutables de notebooks

La ejecución por defecto incluye trece ejemplos automáticos y comprueba la
frecuencia de Nyquist en `postprocessing.ipynb`. Tras la instalación, elige un
comando. La opción `all` de la integración continua añade tres ejemplos didácticos,
trece notebooks de fondos, dos de espectros por paridad, cuatro [espectros de Proca](spectral-stability/index.md#quick-start) y cinco [ejemplos de momento angular](../../notebooks/angular_momentum_study/README.md).

```bash
python -m pip install -e ".[test,notebooks,fftw]"
python scripts/fetch_data.py notebooks
python scripts/run_notebook_smoke.py
python scripts/run_notebook_smoke.py --output-dir notebook-results
python scripts/run_notebook_smoke.py --collection spectral --output-dir spectral-results
python scripts/run_notebook_smoke.py --collection angular_momentum_study --output-dir angular-results
python scripts/run_notebook_smoke.py --collection all --output-dir all-notebook-results
```

Cada notebook se ejecuta en un kernel nuevo con el intérprete actual y un límite
de 120 segundos por celda, ampliado a 300 para `spectral` y a 900 segundos para los ejemplos 04 y 05 de
momento angular. Estos dos comparten una carpeta nueva para las seis evoluciones
3D completas, incluso cuando `EUSKARA_SMOKE_TEST=1` reduce otros ejemplos.
El programa usa directorios separados, se detiene si falla una celda y conserva
intactos los originales. Con `--output-dir` se guardan los resultados. La
integración continua conserva los de la colección completa como artefactos.

Las pruebas excluyen los estudios de investigación largos. El ejemplo radial
ilustra la integración de un problema de valores iniciales y deja la comprobación
de convergencia para un estudio aparte. La calibración con autogravedad requiere
el perfil incluido en el repositorio. Consulta el [catálogo de ejemplos](../../notebooks/workflows/README.md).

<a id="output-planning-and-reader-regression-checks"></a>

## Recursos y lectores

`test_resource_planning.py` verifica rechazo antes de asignar, disco, preservación,
reserva exclusiva y estimación contra payloads. `test_unified_reading.py` compara
NPZ y HDF5, tiempos, diagnósticos, alias y lectura de videos. Cuatro simulaciones
gaussianas pequeñas prueban la función compartida de `notebooks/simulations/_common.py`
en ambos formatos, con salida clásica y selectiva. Estas pruebas funcionan
independientemente de la descarga de los notebooks históricos.

<a id="manual-absorption-studies"></a>

## Estudios manuales de absorción

Convergencia, avisos e incidencia 3D llevan `metadata.euskara.execution="manual"`.
Runner omite por defecto; `--include-manual` solo para estudio completo o ejecuta
celdas con el kernel de tu entorno de EUSkaRA. Preparación comprobó esquema/sintaxis, no estudios.
Consulta [guía (EN, estudio especializado)](../temporal-evolution/absorbing-boundaries.md#manual-convergence-study).

<a id="evolution-backend-verification"></a>

### Verificación de backends de evolución

En un entorno con pyFFTW, ejecuta la batería completa.

```bash
python -m pytest -q --disable-warnings
```

Para simular ausencia sin desinstalar:

```bash
python - <<'PY'
import sys
sys.modules['pyfftw'] = None
import pytest
raise SystemExit(pytest.main(['-q', '--disable-warnings']))
PY
```

Casos FFTW se omiten. `test_fft_backend.py`: mallas impares, normalización, ejes,
planes y comparación de campos/diagnósticos en periodic/VGF, PKP, ambas absorciones.
Otras pruebas cubren formatos, calendarios y rechazo temprano.
Registro 2026-10-04: 398 correctas con FFTW; 373 y 25 omitidas sin import, 29 avisos.
Incluye pruebas espectrales existentes; commit evolución excluye trabajo espectral
ajeno. Seis comparaciones directas con `rtol=atol=1e-11`.

<a id="static-checks-for-evolution-modules"></a>

### Comprobaciones estáticas de evolución

Con Ruff:

```bash
python -m ruff check euskara/evolution --select F,ARG,B018
```

NumExpr puede leer locales en cadenas: revisa falsos positivos. PKP pasa
multiplicador cinético explícito por `local_dict`; no borres valores usados allí.

<a id="mathematical-documentation"></a>

## Documentación matemática

Recetas/contratos en Markdown; explicación en [fuentes versionadas](../../references/README.es.md).
Con TeX Live/MacTeX:

```bash
python scripts/build_theory.py
```

Revisa todas las páginas renderizadas. Constructor detecta cajas/referencias,
no corrección matemática ni composición. Pruebas de conversión:

```bash
python -m pytest tests/test_theory_conventions.py -q
```

Comprueban transformaciones y masa radial, no convergencia ni toda la teoría.

[Navegación bilingüe y mantenimiento](languages.md). Ejecuta
`python scripts/check_documentation.py` al editar cualquier idioma.
