# Revisión del repositorio — 27 de septiembre de 2026

## Seguimiento: primeras mejoras implementadas

Tras esta revisión se implementaron las prioridades de recursos y lectura:

- Estimación previa de almacenamiento, temporales de consolidación y memoria de trabajo.
- Presupuesto de salida predeterminado de 2 GiB, límite de memoria opcional y comprobación de espacio libre.
- Rechazo de directorios no vacíos y reserva exclusiva durante `evolve`.
- Lectura común de salida clásica/selectiva en NPZ/HDF5, incluida animación y tiempos físicos.
- Los notebooks analizan la ruta efectiva; el guardado selectivo por defecto conserva ocho volúmenes de densidad, configurable o desactivable.
- Los análisis volumétricos y gráficos opcionales se omiten cuando faltan sus datos.

Ver [la guía de recursos y lectura](../output-planning.md). Las observaciones
originales que siguen describen el estado de la revisión inicial; la extracción de outputs incrustados y las otras propuestas siguen pendientes.

## Seguimiento: clasificador espectral centralizado

El clasificador se trasladó a `euskera.spectral.classify_modes` y se corrigió
para detectar crecimiento y oscilación independientemente. Los tres notebooks
espectrales usan la función compartida, priorizan crecimiento/decaimiento en las
gráficas y filtran convergencia por magnitud completa. Se retiraron sus salidas
antiguas; los espectros físicos requieren nueva ejecución. Véase
[la guía actual](../spectral-stability/index.md#shared-mode-classification).
El punto 5 original documenta el comportamiento anterior.

## Alcance y cambios realizados

Revisión estática transversal de los 27 notebooks, de la documentación Markdown,
de la estructura de los 51 módulos Python y de configuración, pruebas y scripts.
No es una certificación de todos los resultados físicos: las simulaciones grandes
y los barridos espectrales no se ejecutaron. Los datos binarios se inventariaron;
no se reinterpretaron ni recalcularon. Se preservaron los cambios previos del usuario.

- Eliminadas las dos ejecuciones locales antiguas de `runs/`: **7.949.148.160 bytes
  asignados**, aproximadamente **7,95 GB / 7,40 GiB**.
- Trasladados los 70 archivos de `simulation_data/` a `runs/`, conservando tamaño
  e identidad de archivo (mismo inode). No se regeneraron resultados científicos.
- Actualizadas rutas en 12 notebooks. Los nuevos experimentos usan `runs/local/`,
  separados de los datos de referencia; los workflows conservan `runs/workflows/`.
- Añadido [inventario de datos](../../runs/README.md) y excepciones explícitas de
  Git para los archivos de referencia. Los nuevos resultados siguen ignorados.
- Corregidas rutas antiguas de documentación, firma abreviada de `evolve`,
  referencia al módulo inexistente `backgrounds.multifrequency` y descripción de
  `h5py` como opcional cuando es dependencia obligatoria.
- Corregido README: enlazaba la licencia como GPL, pero LICENSE.txt contiene MIT.
  No se modificó el texto de la licencia ni su atribución.
- Los análisis n=0 indican ahora qué simulación falta y cómo elegir otra ruta.
- Corregidos metadatos de 8 notebooks: algunos incluían IDs de celdas con una
  versión de esquema que no los admitía, y otros carecían de IDs. Se normalizaron
  a nbformat 4.5 con identificadores estables, conservando código y outputs.

## Prioridades

### P1 — espacio, datos y coherencia de los análisis

1. **Estimar disco/RAM antes de simular.** En
   [soliton_lambda_0](../../notebooks/simulations/scalar/soliton_lambda_0.ipynb),
   n=0 activa `USE_SELECTIVE_OUTPUT=True`, `resol=161` y hasta 100 volúmenes de
   rho, psi y phi. Con float64/complex128 y un componente, solo esos tres campos
   sumarían unos **13,35 GB sin compresión** (161³ × 100 × 32 bytes), además de
   planos, líneas y temporales de consolidación. Guardar solo rho y menos muestras
   cuando el objetivo sea un promedio radial; mostrar la estimación antes de ejecutar.
   Esta cifra es una estimación del ejemplo, no el tamaño del resultado eliminado.
2. **Unificar productor y lector.** Los notebooks de simulación construyen
   `name_save` y luego vuelven a fijar `address` con un nombre literal. Cambiar
   `index` o activar `_selective` puede analizar otra ejecución o buscar datos
   inexistentes. Derivar la ruta del OutputConfig efectivo y seleccionar un lector
   que entienda tanto NPZ/HDF5 clásico como el manifiesto selectivo.
3. **Hacer opcionales los análisis volumétricos.**
   [visualize_simulation_data](../../notebooks/analysis/legacy/visualize_simulation_data.ipynb)
   interrumpe la ejecución si falta `end_save_rho.npz`; los datos de referencia
   conservados solo ofrecen líneas/planos. Separar esa sección o comprobar
   capacidades y saltarla, sin exigir generar gigabytes para ver una figura 2D.
4. **Proteger destinos ya existentes.** La separación `runs/local/` protege las
   referencias en los ejemplos, pero el escritor admite reutilizar directorios:
   [StoreSolution](../../euskera/io/save_data.py) crea con `exist_ok=True` y escribe
   con nombres repetidos. Añadir política explícita de nuevo run/reanudación/
   sobrescritura y pruebas que eviten mezclar snapshots. Los cuatro notebooks
   de construcción de perfiles también escriben directamente sobre `profiles/`.
5. **Revisar etiquetas de estabilidad espectral.** En los tres notebooks de
   `spectral/`, `classify_modes` etiqueta como oscilatorio todo modo fiable con
   `abs(Re λ) < abs(Im λ)`, incluso con parte real positiva significativa. Eso
   puede ocultar candidatos oscilatorios crecientes. Documentar la convención
   temporal y separar frecuencia de oscilación y tasa de crecimiento; añadir
   pruebas con espectros sintéticos antes de cambiar conclusiones físicas.
  Reproducido en los tres: λ=0.05+1j, residual=1e-12, tolerancia=1e-8 y
  umbral=1e-2 devuelve oscillatory=True y growing=False.
6. **Asegurar respaldo de LFS antes de más limpieza.** La verificación previa no
   encontró copia remota para los 9.029 objetos candidatos y se conservaron.
   No borrar `.git/lfs` ni reescribir historial para reducir tamaño sin resolver
   qué objetos son recuperables. El traslado actual no elimina objetos históricos.

### P2 — mantenibilidad y reproducibilidad

- Sacar vídeos/imágenes pesadas de las salidas incrustadas; conservar una versión
  ejecutada aparte cuando sea un resultado que deba archivarse. No se borraron
  esas salidas en esta revisión.
- Añadir ejecución de los tres notebooks didácticos a CI y validación de esquema,
  sintaxis y rutas para todos. Mantener pequeños los workflows; no lanzar por
  defecto las simulaciones grandes. El runner actual solo ejecuta cuatro notebooks.
- Extraer lectores y gráficos repetidos de los notebooks hacia funciones probadas.
  Usar `time` y `snapshot_index` guardados; reconstruir tiempo solo para archivos
  antiguos cuyo convenio se conozca.
- Eliminar/deprecar con pruebas las dos definiciones del mismo nombre
  `JoinFilesInOneZip_old` en [save_data.py](../../euskera/io/save_data.py)
  (líneas 296 y 342). La segunda oculta la primera, carga archivos en memoria
  y borra originales; la implementación recuperable moderna ya existe.
- Sustituir cadenas con `eval` por tablas de funciones en
  [diagnósticos](../../euskera/observables/simulation_conserv_quant.py) y
  [guardado](../../euskera/io/save_data.py). Es una mejora de trazabilidad y
  mantenimiento; no se afirma aquí una vulnerabilidad con entrada arbitraria.
- Reducir importaciones globales en [euskera/__init__.py](../../euskera/__init__.py):
  importar la biblioteca arrastra visualización, SciPy y los demás subsistemas.
  Medir y separar dependencias sin romper las exportaciones públicas.
- Corregir [test_package_map_is_current](../../tests/test_package_map.py):
  regenera el documento antes de comprobarlo, por lo que puede esconder un mapa
  desactualizado y modificar el repositorio durante las pruebas. Comparar sin escribir.
- Añadir restricciones/versiones de entorno reproducible para desarrollo científico;
  `pyproject.toml` declara dependencias sin cotas. Verificar la matriz de versiones
  con CI, sin asumir compatibilidad solo por el número de Python declarado.

## Revisión de todos los notebooks

Tamaños en MB decimales. Sin errores de sintaxis detectados en celdas Python
(teniendo en cuenta magias IPython); no equivalen a ejecución completa.

| Notebook | Celdas de código | MB | Mejora concreta |
| --- | ---: | ---: | --- |
| [analysis/legacy/soliton_frequency.ipynb](../../notebooks/analysis/legacy/soliton_frequency.ipynb) | 18 | 0.24 | P1: falta el n=0 eliminado; el aviso y la ruta local ya están corregidos. Migrar lectura de diagnósticos/tiempos al lector común; parametrizar estado n e índice juntos. |
| [analysis/legacy/visualize_simulation_data.ipynb](../../notebooks/analysis/legacy/visualize_simulation_data.ipynb) | 37 | 123.04 | P1: separar análisis escalar, vectorial y promedios volumétricos; no todos requieren los mismos archivos. P2: sacar vídeos incrustados del notebook. |
| [backgrounds/profile.ipynb](../../notebooks/backgrounds/profile.ipynb) | 0 | 0.00 | Índice sin celdas de código: conservarlo como navegación y explicar orden de ejecución y coste de cada perfil. |
| [backgrounds/profile_linear.ipynb](../../notebooks/backgrounds/profile_linear.ipynb) | 8 | 0.10 | P1: impedir sobrescritura implícita de profiles/. P2: registrar tolerancias, convergencia y procedencia del perfil. |
| [backgrounds/profile_multifrequency.ipynb](../../notebooks/backgrounds/profile_multifrequency.ipynb) | 9 | 0.54 | P1: proteger profiles/. P2: añadir ejemplo pequeño de fitting con máscara active y prueba de su residual final. |
| [backgrounds/profile_radial.ipynb](../../notebooks/backgrounds/profile_radial.ipynb) | 8 | 0.10 | P1: proteger profiles/. P2: automatizar comprobación de regularidad en el origen y sensibilidad a la extensión radial. |
| [backgrounds/profile_self_interaction.ipynb](../../notebooks/backgrounds/profile_self_interaction.ipynb) | 7 | 0.10 | P1: proteger profiles/. P2: parametrizar familia, nombre de archivo y parámetros de extensión en una sola celda. |
| [didactics/gaussian_dispersion.ipynb](../../notebooks/didactics/gaussian_dispersion.ipynb) | 2 | 0.00 | Añadirlo a ejecución automática; ya comprueba norma y dispersión analítica cuando el dominio lo permite. |
| [didactics/kepler_orbits.ipynb](../../notebooks/didactics/kepler_orbits.ipynb) | 4 | 0.01 | Añadirlo a ejecución automática; mantener verificaciones de órbitas, áreas y periodos con parámetros pequeños. |
| [didactics/wave_interference.ipynb](../../notebooks/didactics/wave_interference.ipynb) | 3 | 0.00 | Añadirlo a ejecución automática; ya verifica término cruzado e invariancia de fase global. |
| [simulations/multicomponent/ell_boson.ipynb](../../notebooks/simulations/multicomponent/ell_boson.ipynb) | 33 | 50.44 | P1: enlazar análisis con el directorio y formato realmente producido (incluido _selective). P2: extraer el lector repetido y guardar vídeos fuera del notebook; añadir modo de ejecución pequeño. |
| [simulations/scalar/gaussian.ipynb](../../notebooks/simulations/scalar/gaussian.ipynb) | 22 | 3.10 | P1: enlazar análisis con el directorio y formato realmente producido (incluido _selective). P2: extraer el lector repetido y guardar vídeos fuera del notebook; añadir modo de ejecución pequeño. |
| [simulations/scalar/soliton_gaussian.ipynb](../../notebooks/simulations/scalar/soliton_gaussian.ipynb) | 33 | 74.79 | P1: enlazar análisis con el directorio y formato realmente producido (incluido _selective). P2: extraer el lector repetido y guardar vídeos fuera del notebook; añadir modo de ejecución pequeño. |
| [simulations/scalar/soliton_halo.ipynb](../../notebooks/simulations/scalar/soliton_halo.ipynb) | 34 | 25.89 | P1: enlazar análisis con el directorio y formato realmente producido (incluido _selective). P2: extraer el lector repetido y guardar vídeos fuera del notebook; añadir modo de ejecución pequeño. |
| [simulations/scalar/soliton_lambda_0.ipynb](../../notebooks/simulations/scalar/soliton_lambda_0.ipynb) | 20 | 0.45 | P1: el n=0 activa salida selectiva con hasta 100 volúmenes de rho/psi/phi y el n=1 usa modo clásico. Unificar configuración y estimar almacenamiento antes de evolucionar. |
| [simulations/vector/collision_proca_radial_linear.ipynb](../../notebooks/simulations/vector/collision_proca_radial_linear.ipynb) | 36 | 49.88 | P1: enlazar análisis con el directorio y formato realmente producido (incluido _selective). P2: extraer el lector repetido y guardar vídeos fuera del notebook; añadir modo de ejecución pequeño. |
| [simulations/vector/multifrequency.ipynb](../../notebooks/simulations/vector/multifrequency.ipynb) | 41 | 74.27 | P1: enlazar análisis con el directorio y formato realmente producido (incluido _selective). P2: extraer el lector repetido y guardar vídeos fuera del notebook; añadir modo de ejecución pequeño. |
| [simulations/vector/proca_circular.ipynb](../../notebooks/simulations/vector/proca_circular.ipynb) | 32 | 49.75 | P1: enlazar análisis con el directorio y formato realmente producido (incluido _selective). P2: extraer el lector repetido y guardar vídeos fuera del notebook; añadir modo de ejecución pequeño. |
| [simulations/vector/proca_linear.ipynb](../../notebooks/simulations/vector/proca_linear.ipynb) | 33 | 49.81 | P1: enlazar análisis con el directorio y formato realmente producido (incluido _selective). P2: extraer el lector repetido y guardar vídeos fuera del notebook; añadir modo de ejecución pequeño. |
| [simulations/vector/proca_radial.ipynb](../../notebooks/simulations/vector/proca_radial.ipynb) | 32 | 49.06 | P1: enlazar análisis con el directorio y formato realmente producido (incluido _selective). P2: extraer el lector repetido y guardar vídeos fuera del notebook; añadir modo de ejecución pequeño. |
| [spectral/proca.ipynb](../../notebooks/spectral/proca.ipynb) | 22 | 0.37 | P1: revisar clasificación de modos complejos (real positiva pero menor que la imaginaria queda como oscillatory). P2: compartir funciones de seguimiento y validar al menos dos dominios. |
| [spectral/proca_multifrequency.ipynb](../../notebooks/spectral/proca_multifrequency.ipynb) | 23 | 0.41 | P1: revisar clasificación de modos complejos. P2: compartir herramientas espectrales y conservar diagnóstico de límites de cada componente. |
| [spectral/proca_radial.ipynb](../../notebooks/spectral/proca_radial.ipynb) | 23 | 0.39 | P1: revisar clasificación de modos complejos. P2: compartir convergencia/seguimiento con los otros espectros y comprobar longitud de barridos. |
| [workflows/background_profile.ipynb](../../notebooks/workflows/background_profile.ipynb) | 7 | 0.00 | Conservar como ejemplo pequeño; mostrar figura también en uso interactivo, además de guardarla con backend Agg. |
| [workflows/gaussian_simulation.ipynb](../../notebooks/workflows/gaussian_simulation.ipynb) | 6 | 0.00 | Conservar como ejemplo autocontenido; mostrar un resumen de variables guardadas y espacio final. |
| [workflows/selective_output.ipynb](../../notebooks/workflows/selective_output.ipynb) | 7 | 0.01 | Usarlo como referencia para migrar lectores antiguos; añadir estimación de tamaño por regla. |
| [workflows/visualize_generated_data.ipynb](../../notebooks/workflows/visualize_generated_data.ipynb) | 9 | 0.01 | Usarlo como entrada al promedio radial, pues genera sus propios volúmenes; mostrar figuras en uso interactivo. |

El conjunto ocupa **552.77 MB**. Una copia serializada sin outputs ni
contadores ocuparía aproximadamente **0.53 MB**, una reducción potencial
de **552.24 MB** en los archivos de trabajo. No liberaría por sí sola
las versiones anteriores guardadas en Git LFS. Es una medición simulada, no una
limpieza aplicada.

## Documentación

| Documento | Revisión / siguiente mejora |
| --- | --- |
| [CHANGELOG.md](../../CHANGELOG.md) | Registrar en la próxima versión la reorganización de notebooks, salida selectiva, promedios y traslado de datos. |
| [README.md](../../README.md) | Corregidos licencia y ubicación de datos; añadir un recorrido corto con resultado esperado. |
| [docs/README.md](../../docs/README.md) | Mantener como entrada corta para evitar duplicación con index.md. |
| [docs/api.md](../../docs/api.md) | Corregidas firma de evolve, rutas y módulo inexistente. Generar firmas/ejemplos comprobables desde la API. |
| [docs/architecture.md](../../docs/architecture.md) | Añadir esquema del guardado selectivo/consolidación y aclarar h5py obligatorio en la distribución actual. |
| [docs/backgrounds.md](../../docs/backgrounds.md) | Completar con un ejemplo pequeño ejecutable, entradas/salidas esperadas y vínculo a su prueba. |
| [docs/development.md](../../docs/development.md) | Añadir validación estática de todos los notebooks, didácticos en CI y política de outputs incrustados. |
| [docs/index.md](../../docs/index.md) | Corregido enlace a runs; agrupar enlaces de salida selectiva y promedios dentro del índice principal. |
| [docs/installation.md](../../docs/installation.md) | Corregida obligatoriedad de h5py. Añadir Git LFS y resolución de punteros sin descargar todos los resultados. |
| [docs/methods/boundary-value-method.md](../../docs/methods/boundary-value-method.md) | Añadir convenciones, unidades y condiciones de validez ligadas a pruebas numéricas. Las referencias externas no se revalidaron en esta revisión. |
| [docs/migration.md](../../docs/migration.md) | Añadida migración de directorios; diferenciar cambios publicados de cambios aún locales. |
| [docs/package-map.md](../../docs/package-map.md) | Mapa comprobado actualizado; evitar que su test lo reescriba. |
| [docs/quickstart.md](../../docs/quickstart.md) | Añadir listado esperado de archivos y cómo leer el último resultado. |
| [docs/radial-averages.md](../../docs/radial-averages.md) | Explicar coste de leer 100 volúmenes y proponer reducción secuencial por snapshot; enlazar capacidades de datasets. |
| [docs/reports/reconciliation.md](../../docs/reports/reconciliation.md) | Tratarlo como informe histórico fechado; distinguir sus resultados de la validación del estado actual. |
| [docs/reports/selective-output-changes.md](../../docs/reports/selective-output-changes.md) | Tratarlo como informe histórico fechado; distinguir sus resultados de la validación del estado actual. |
| [docs/selective-output.md](../../docs/selective-output.md) | Añadir tabla de coste de líneas/planos/volúmenes y ejemplos mínimos para cada análisis. |
| [docs/simulations.md](../../docs/simulations.md) | Añadir estimación de almacenamiento y política de reutilización del directorio. |
| [docs/theory/background-solutions.md](../../docs/theory/background-solutions.md) | Añadir convenciones, unidades y condiciones de validez ligadas a pruebas numéricas. Las referencias externas no se revalidaron en esta revisión. |
| [docs/theory/spectral-method.md](../../docs/theory/spectral-method.md) | Añadir convenciones, unidades y condiciones de validez ligadas a pruebas numéricas. Las referencias externas no se revalidaron en esta revisión. |
| [docs/visualization.md](../../docs/visualization.md) | Añadidos requisitos de datos y ruta n=0. Separar lectura clásica, selectiva y requisitos para vídeo. |
| [docs/workflows/background-fitting.md](../../docs/workflows/background-fitting.md) | Completar con un ejemplo pequeño ejecutable, entradas/salidas esperadas y vínculo a su prueba. |
| [docs/workflows/background-shooting.md](../../docs/workflows/background-shooting.md) | Completar con un ejemplo pequeño ejecutable, entradas/salidas esperadas y vínculo a su prueba. |
| [docs/workflows/simulation.md](../../docs/workflows/simulation.md) | Completar con un ejemplo pequeño ejecutable, entradas/salidas esperadas y vínculo a su prueba. |
| [docs/workflows.md](../../docs/workflows.md) | Distinguir pruebas equivalentes de API y ejecución real de los cuatro workflows en CI. |
| [notebooks/README.md](../../notebooks/README.md) | Actualizadas rutas y requisitos de n=0; añadir coste aproximado y archivos requeridos por notebook. |
| [notebooks/didactics/README.md](../../notebooks/didactics/README.md) | Incluir tiempo esperado y forma de ejecutar automáticamente los tres ejercicios. |
| [notebooks/workflows/README.md](../../notebooks/workflows/README.md) | Añadir matriz de formatos/diagnósticos que ilustra cada ejemplo. |
| [profiles/README.md](../../profiles/README.md) | Documentar procedencia y protección de perfiles al ejecutar notebooks de construcción. |
| [runs/README.md](../../runs/README.md) | Nuevo inventario de referencias y política de salidas locales. |
| [scripts/README.md](../../scripts/README.md) | Catalogar también comprobador de enlaces y runner de notebooks, con sus límites. |

Los enlaces locales se comprobaron. El comprobador actual omite imágenes y no
valida anclas; ampliarlo antes de considerar esa prueba una validación integral.
La coherencia editorial mejoraría usando un idioma principal y un único lugar
para explicar configuración, guardado y convenciones temporales.

## Resto del repositorio

| Área | Próxima mejora |
| --- | --- |
| backgrounds | Registrar convergencia y residuales junto con cada perfil; conservar independencia del motor 3D. |
| core / evolution | Mantener pruebas de invariantes y convergencia; separar configuración, preparación y ejecución de evolve sin alterar el integrador. |
| models | Centralizar preparación compartida de perfiles y añadir casos equivalentes entre modelos; evitar cambios físicos en una limpieza. |
| observables | Lectura/reducción de volúmenes por bloques para promedios; despacho explícito de diagnósticos. |
| io | Priorizar protección de destinos y un lector común; mantener recuperación de consolidación ya implementada. |
| spectral | Compartir clasificación/seguimiento de los notebooks y verificar casos complejos sintéticos. |
| visualization | Reducir dependencia del formato NPZ clásico en vídeo; separar carga, selección y representación. |
| tools | Reducir mezcla de parámetros, lectura y utilidades; mantener compatibilidad pública durante extracción. |
| tests / CI | Evitar tests que escriban documentación; añadir validación de notebooks y comprobar instalación limpia. |
| pyproject / licencia | README alineado con el archivo MIT; confirmar que atribución y documentación del proyecto reflejen la decisión de sus autores. |
| galleries | Inventariar vídeos y su simulación de origen antes de borrar o mover resultados publicados. |
| references | Mantener fuentes LaTeX/BibTeX; documentar generación del PDF y separar derivados de fuentes. |
| .git / LFS | Resolver respaldo remoto y política de notebooks; no borrar historial como limpieza rutinaria. |
| .venv / cachés | Entorno regenerable; considerar alojarlo fuera de carpetas sincronizadas si las cargas siguen siendo lentas. |

## Validación de esta intervención

- Traslado: 70 archivos preservados por tamaño e inode; nueva carpeta de datos inventariada.
- Rutas: nuevas salidas bajo runs/local; excepciones Git limitadas a las referencias.
- Sintaxis Python: compilación completada con el intérprete del entorno del proyecto.
- Notebooks: esquema validado en los 27 y sintaxis validada en sus 509 celdas de código con transformación IPython; ejecución de grandes simulaciones omitida para no recrear gigabytes.
- Enlaces Markdown y mapa de paquetes: correctos.
- Suite completa en el entorno `ciencia`: **223 passed, 26 warnings**, 41,62 s.
  Los avisos corresponden a pruebas de limpieza incremental de snapshots.
- Cuatro workflows: **4/4** completados en kernels nuevos y directorios temporales.
- Tres didácticos: **3/3** ejecutados en orden con contextos separados y backend Agg;
  sus comprobaciones numéricas pasaron. No se modificaron sus outputs de origen.
- La ejecución inicial con `.venv` se interrumpió por cargas de dependencias muy
  lentas; el primer arranque de Jupyter también agotó 60 s. La validación completa
  se hizo con el entorno `ciencia` existente, no con ese `.venv`.
- Las simulaciones 3D grandes y los barridos espectrales siguen sin ejecutarse en
  esta revisión. La clasificación espectral se comprobó aisladamente con un caso
  sintético; no se reevaluaron los espectros físicos.

## Orden de trabajo propuesto

1. Presupuesto de almacenamiento y protección frente a sobrescritura.
2. Lector común y análisis que funcionen con archivos disponibles.
3. Notebooks livianos con resultados archivados aparte y pruebas de los didácticos.
4. Revisión de etiquetas espectrales con pruebas sintéticas y validación física.
5. Consolidación de documentación, CI y retirada gradual de código antiguo.
