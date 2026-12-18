<a id="development-and-validation"></a>

# Desarrollo y validación

[English](../development.md) · **Español**

Lee la [guía de código](code-guide/index.md) antes de cambiar pipelines. Sus tres ejemplos de pipelines y cuatro tutoriales de extensión se ejecutan directamente desde Markdown:

```bash
conda run -n ciencia python scripts/run_code_guide.py
```

`.venv/bin/python scripts/run_code_guide.py` comprueba fallback NumPy local.
Casos pequeños prueban contratos, no convergencia. Regenera mapa después de cambios:

```bash
python scripts/generate_package_map.py
python scripts/generate_package_map.py --check
```

La prueba verifica frescura, no reescribe entrada. Sigue [política API](api-policy.md)
y regenera inventario:

```bash
python scripts/audit_api_surface.py
python scripts/audit_api_surface.py --check
```

Analiza fuentes/celdas estáticamente sin importar ni ejecutar. Clasificaciones no
retiran exports. Consulta matriz antes de eliminar. [Publicación](releasing.md)
recoge validación de distribución. Instala extra de pruebas:

```bash
python -m pip install -e ".[test]"
```

Pruebas generales/científicas y compilación:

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

CI descarga explícitamente los notebooks de colisiones y momento desde Git LFS
para comprobar fuentes y errores guardados. Conserva sus resultados de investigación
y no vuelve a ejecutar los estudios completos.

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

Suite en `ciencia` con pyFFTW:

```bash
conda run -n ciencia python -m pytest -q
```

Pruebas periódicas/VGF:

```bash
conda run -n ciencia python -m pytest tests/test_gravity_solvers.py -q -ra
```

Sin pyFFTW, NumPy y fallback:

```bash
.venv/bin/python -m pytest tests/test_gravity_solvers.py -q -ra
```

Seis casos específicos FFTW solo se omiten donde no existe, sí corren en ciencia.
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

Instala extra y ejecuta siete workflows automáticos:

```bash
python -m pip install -e ".[test,notebooks]"
python scripts/run_notebook_smoke.py
# Retain executed notebooks and generated outputs for inspection:
python scripts/run_notebook_smoke.py --output-dir notebook-results
```

Cada notebook corre completo en kernel nuevo, intérprete actual, timeout 120s por
celda. `EUSKARA_SMOKE_TEST=1` reduce solo parámetros. Directorio temporal separado;
falla con errores y no modifica salidas de fuentes. `--output-dir` conserva resultados;
CI los retiene como artefactos. No afirma ejecutar notebooks grandes. Ejemplo
radial integra IVP, no fondo convergido. Sin codificador de video. Calibración
autogravitante requiere perfil LFS: [catálogo (original)](../../notebooks/workflows/README.md).

<a id="output-planning-and-reader-regression-checks"></a>

## Recursos y lectores

`test_resource_planning.py` verifica rechazo antes de asignar, disco, preservación,
reserva exclusiva y estimación contra payloads. `test_unified_reading.py` compara
NPZ/HDF5 clásicos/selectivos, tiempos, diagnósticos, aliases/videos y celdas reales
Gaussianas en caso pequeño. Cuatro casos omiten si solo hay pointer LFS; CI
notebooks descarga y ejecuta explícitamente.

<a id="manual-absorption-studies"></a>

## Estudios manuales de absorción

Convergencia, avisos e incidencia 3D llevan `metadata.euskara.execution="manual"`.
Runner omite por defecto; `--include-manual` solo para estudio completo o ejecuta
celdas con kernel ciencia. Preparación comprobó esquema/sintaxis, no estudios.
Consulta [guía (EN, estudio especializado)](../temporal-evolution/absorbing-boundaries.md#manual-convergence-study).

<a id="evolution-backend-verification"></a>

### Verificación de backends de evolución

En ciencia con pyFFTW:

```bash
MPLCONFIGDIR=/private/tmp/euskara-mpl python -m pytest -q --disable-warnings
```

Para simular ausencia sin desinstalar:

```bash
MPLCONFIGDIR=/private/tmp/euskara-mpl python - <<'PY'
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
conda run -n ciencia python scripts/build_theory.py
```

Revisa todas las páginas renderizadas. Constructor detecta cajas/referencias,
no corrección matemática ni composición. Pruebas de conversión:

```bash
conda run -n ciencia python -m pytest tests/test_theory_conventions.py -q
```

Comprueban transformaciones y masa radial, no convergencia ni toda la teoría.

[Navegación bilingüe y mantenimiento](languages.md). Ejecuta
`python scripts/check_documentation.py` al editar cualquier idioma.
