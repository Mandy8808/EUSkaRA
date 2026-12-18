[Inicio](index.md) · [Evolución](temporal-evolution/index.md)

<a id="analysing-saved-simulations"></a>

# Analizar simulaciones guardadas

[English](../analysis.md) · **Español**

La [colección de análisis (original)](../../notebooks/analysis/README.md) ofrece cinco entradas
independientes a resultados existentes. Admite NPZ/HDF5 clásicos y selectivos
mediante lectores comunes. No inicia evolución.

1. [Inspeccionar (original)](../../notebooks/analysis/01_inspect_run.ipynb): metadata, ruta,
   streams disponibles, masa, energía y momento.
2. [Perfiles radiales (original)](../../notebooks/analysis/02_radial_profiles.ipynb): reducir
   un volumen a la vez, guardar centros/conteos y comparar ventanas tardías.
3. [Frecuencia (original)](../../notebooks/analysis/03_frequency_analysis.ipynb): sonda compleja
   fija, intervalo temporal y distinción entre fase y oscilaciones de densidad.
4. [Comparar runs (original)](../../notebooks/analysis/04_compare_runs.ipynb): curvas nativas
   sobre cobertura física común y medias radiales compatibles opcionales.
5. [Vistas y videos (original)](../../notebooks/analysis/05_visualization_and_videos.ipynb):
   cortes, proyecciones verdaderas y exportación explícita.

<a id="selection-time-and-memory"></a>

## Selección, tiempo y memoria

El inventario de metadata es ligero; la selección es explícita. Rutas relativas
parten de la raíz. Cada stream conserva sus tiempos físicos. Comparar runs no
equipara snapshots con tiempos. Videos comparativos rechazan calendarios o
coordenadas incompatibles sin interpolación silenciosa. Tiempos inválidos dan error.

`euskara.io.analysis.iter_output` selecciona posiciones antes de cargar campos.
Las reducciones radiales usan memoria acotada y guardan NPZ reducidos, sin segunda
historia completa. Los videos cargan cuadros seleccionados con salto. Derivados
van en `runs/analysis`, separados de los datos fuente.

<a id="interpreting-absorption-and-frequencies"></a>

## Absorción y frecuencias

`mass_history` usa el CSV de absorción si existe. Sin historial, el balance
corregido no está disponible. Para salida tardía, el balance es relativo al primer
total restante+masa absorbida guardado. No se afirma conservación corregida de
energía o momento con absorción.

`signal_spectrum` usa ventana Hann y `psi=A exp(-i omega t)`. Rechaza muestreo
FFT irregular, no deduce frecuencia de densidad constante y omite pendientes de
fase cerca de ceros. Separación de bins y Nyquist describen muestreo, no errores
estadísticos. Un desplazamiento constante de potencial afecta fase; el workflow
nuevo no ajusta automáticamente offsets desde mínimos. Comparar con un fondo
requiere modelo, escala y convención de potencial justificados.

<a id="centres-and-averaging"></a>

## Centros y promedios

Consulta [promedios radiales](radial-averages.md). Centro fijo y seguimiento del
máximo son explícitos; el máximo puede saltar entre objetos al fusionar. Se
exportan centros/conteos. Se exigen capas completas, sin recentrado periódico
implícito. Las medias temporales integran por trapecios en tiempo físico y
ventanas elegidas.

<a id="related-workflows-and-validation"></a>

## Workflows relacionados y validación

El [estudio de seis solitones (original)](../../notebooks/absorbing_boundary_study/README.md)
añade corrientes entrantes/salientes, continuidad local y tres vistas sincronizadas.
[Absorción (EN, estudio especializado)](../temporal-evolution/absorbing-boundaries.md) define el historial exacto;
[planificación](output-planning.md) indica qué guardar.

Los notebooks antiguos permanecen en [legacy (original)](../../notebooks/analysis/legacy/README.md).
`tests/test_analysis_workflow.py` comprueba señales analíticas y salidas NPZ/HDF5
sintéticas reales. No ejecuta simulaciones de investigación.
