# Auditoría de documentación, arquitectura y compatibilidad

Fecha: 7 de octubre de 2026. Base: `8739bfb`, versión declarada `1.2.0rc1`, más cambios locales existentes.

**Estado al 9 de octubre de 2026:** auditoría local cerrada en el alcance de
documentación, contratos y limpieza acordada. Consulta el
[cierre final y pendientes](#cierre-final-y-pendientes--9-de-octubre-de-2026).
El dictamen, hallazgos y plan iniciales que siguen describen el estado del
7 de octubre; los seguimientos registran su resolución. Los conteos y pendientes
de cada etapa son históricos y no sustituyen el estado final.

## Dictamen

EUSkaRA tiene una separación útil entre construcción de fondos, estabilidad espectral y evolución temporal. La preparación de simulaciones, gravedad, integradores, diagnósticos y salida ya están separados. No recomiendo reescribir esa arquitectura. Recomiendo cerrar contratos científicos ambiguos, escribir una guía de extensión y consolidar documentación repetida antes de retirar compatibilidad.

Mantener **código, guía práctica, contratos y fuentes teóricas en el mismo repositorio**. Publicar un PDF versionado como edición de lectura de la teoría. Separar la teoría del repositorio o mantenerla únicamente en PDF dificultaría revisar conjuntamente cambios en ecuaciones, algoritmos y convenciones. No mantener dos explicaciones teóricas independientes que puedan divergir.

Esta auditoría entrega hallazgos y un plan; no modifica los algoritmos ni autoriza por sí misma una ruptura de API.

## Alcance y evidencia

Inventario transversal de las 37 páginas Markdown de `docs/`, los nueve README de notebooks, documentación raíz, fuentes teóricas de `references/`, estructura de 83 módulos Python, exportaciones, puntos de extensión, compatibilidad y pruebas. Lectura dirigida del código y de los contratos: no equivale a una revisión matemática línea por línea de todos los kernels ni a una reproducción de todos los experimentos.

Había cambios locales previos en `euskara/io/analysis.py`, `euskara/observables/analysis.py`, `euskara/observables/radial.py` y los cinco notebooks actuales de análisis. Se conservaron. Los resultados siguientes corresponden al árbol local, no exclusivamente al commit base.

Comprobaciones realizadas:

- Suite local sin pyFFTW (`.venv`): **409 passed, 25 skipped, 29 warnings**. Las 25 omisiones corresponden a pyFFTW ausente.
- Suite completa en `ciencia`, con pyFFTW: **434 passed, 29 warnings**, sin omisiones. No se ejecutó aquí la matriz remota de CI.
- Entorno `.venv`: Python 3.13.13, NumPy 2.5.3, SciPy 1.18.1. Entorno `ciencia`: Python 3.12.13, NumPy 2.4.6, SciPy 1.18.0, pyFFTW 0.15.1.
- Comprobador de destinos Markdown/Mermaid: correcto. No valida todas las anclas ni el contenido semántico.
- Comprobador del mapa generado, antes de su regeneración por pytest: desactualizado.
- Reproducción directa de la discrepancia de masa y de la rama trapezoidal: confirmadas.
- No se ejecutaron los notebooks completos ni simulaciones de investigación; tampoco se recompiló o certificó el PDF existente, ni se cotejaron los artículos externos con todas las fórmulas.

El test del mapa regenera el archivo durante la suite. Se restituyó su contenido inicial para que esta auditoría no introduzca una actualización incidental.

## Hallazgos prioritarios

### A1 — Alta: dos funciones públicas de masa con contratos contradictorios

Evidencia: [tools.massVal](../../euskara/tools/tools.py#L320), [observables.massVal](../../euskara/observables/background_conserv_quant.py#L58) y [exportación raíz](../../euskara/__init__.py#L17).

Ambas describen `sigtot` como densidad e incluyen como ejemplo la suma de cuadrados de amplitudes. Sin embargo, `tools.massVal` integra `r**(2*(gamma+1))*sigtot**2`, mientras que `observables.massVal` integra `r**(2*(gamma+1))*sigtot`. `euskara.massVal` exporta la primera; la guía de fondos presenta la segunda.

Reproducción mínima, sin simulaciones:

```python
import numpy as np
import euskara
from euskara.observables import massVal
r = np.linspace(0, 1, 9)
density = np.full(9, 2.0)
euskara.massVal(r, density, fac=1)  # 1.3333333333333333
massVal(r, density, fac=1)          # 0.6666666666666666
```

Consecuencia: cambiar solamente el import cambia la cantidad calculada. No son alias intercambiables. Esto no demuestra que toda simulación existente tenga masa incorrecta: el problema está en estas entradas públicas y depende de qué dato recibe cada consumidor.

La misma discrepancia se reprodujo en `ciencia`; su NumPy 2.4.6 tampoco expone `np.trapz`.

Acción: definir explícitamente masa desde densidad y, si se necesita, masa desde amplitud; revisar consumidores Python y celdas de notebooks antes de migrarlos. Añadir prueba analítica con densidad no unitaria, equivalencia de exportaciones canónicas y casos multicomponente/radial. No sustituir una función por otra silenciosamente.

### A2 — Alta: opción documentada de integración trapezoidal falla

En [background_conserv_quant.py](../../euskara/observables/background_conserv_quant.py#L103), la rama alternativa usa `np.trapz`. La reproducción anterior con `integrationMetho='trapz'` produce `AttributeError` en NumPy 2.5.3. El proyecto no acota NumPy a versiones que conserven ese nombre.

Además, cualquier valor diferente de `quad` o `simpson` cae en esa rama: una errata de configuración no se rechaza. La rama Simpson sí funcionó en el entorno auditado.

Acción: adoptar una integración trapezoidal compatible con el rango de dependencias declarado, validar los nombres admitidos y probar las tres rutas contra una integral conocida. Resolver junto con A1, manteniendo separada la corrección de fórmula de la compatibilidad de dependencias.

### A3 — Alta para extensibilidad: el registro de modelos no encapsula su contrato

[models.py](../../euskara/models/models.py) contiene `MODEL_REGISTRY`, otro catálogo en `dict_type` y una validación especial de Gaussianas en `Models.__init__`. [validation.py](../../euskara/models/validation.py#L34) considera perfil radial a todo modelo distinto de `gaussian_function`. [evolve.py](../../euskara/evolution/evolve.py) también aplica restricciones según ese nombre.

Consecuencia: añadir una clase al registro no basta para incorporar otro modelo analítico. La validación puede exigirle perfiles, betas y otros parámetros que no utiliza. El camino directo mediante `Models` y el camino mediante `evolve` tampoco aplican exactamente la misma validación.

Acción: primero documentar todos los puntos actuales; después reunir constructor, esquema y validador por modelo en una definición única. Un nuevo modelo debería requerir su implementación y registro, sin introducir condiciones por nombre en el coordinador. La prueba de aceptación debe incorporar un modelo analítico mínimo no gaussiano y componerlo con uno existente.

### A4 — Media: faltan contratos consultables para aprender y extender

El mapa generado enumera símbolos y enlaces; no explica entradas, salidas o invariantes. [api.md](../api.md) remite al notebook para formas de arrays. La entrada principal [evolve](../../euskara/evolution/evolve.py#L33) carece de docstring.

La guía de gravedad ya tiene un contrato útil en [PotentialSolver](../../euskara/evolution/gravity/base.py), pero falta un recorrido equivalente para modelos, observables e integradores. El índice de funciones no puede sustituirlo.

Acción: documentar primero las fronteras entre módulos, con forma, tipo, unidades, mutabilidad, retornos, efectos de disco y errores. Explicar que `evolve` escribe resultados y devuelve `None`; distinguir `rho_i` por componente de `rho` total; explicar que `EvolutionState` es entrada y no queda sincronizado como resultado final.

### A5 — Media: documentación de uso desfasada respecto al código

Casos concretos:

- [Workflow de simulación](../workflows/simulation.md#optional-absorbing-layer) dice que Poisson permanece periódico. El código permite elegir gravedad aislada VGF independientemente del absorbedor.
- [API](../api.md#running-a-simulation) sitúa los defaults en `evolution.evolve`; ahora se resuelven desde las configuraciones y `preparation/configuration.py`.
- [Desarrollo](../development.md#executable-notebook-examples) habla de cuatro workflows y de ejecutar cada notebook del directorio. Hay siete automáticos y tres marcados manuales; el runner omite estos últimos salvo selección explícita.
- [Arquitectura](../architecture.md#package-boundaries) presenta dos workflows principales; la portada presenta tres áreas científicas. Conviene explicar explícitamente estabilidad espectral como pipeline propio dependiente de fondos.
- El mapa de símbolos estaba desactualizado en el estado inicial.

Acción: fijar una página canónica por concepto y enlazarla desde las demás; trasladar registros de refactorización y recuentos históricos a informes fechados.

### A6 — Media: los controles documentales pueden ocultar desactualización

[test_package_map_is_current](../../tests/test_package_map.py#L14) ejecuta primero el generador y después `--check`. Puede pasar aunque el mapa versionado estuviese desactualizado, y modifica el árbol durante las pruebas. El comprobador de enlaces declara expresamente que no revisa fragmentos.

Acción: comprobar el mapa sin modificarlo; probar el generador por separado sobre un destino temporal. Verificar anclas documentales y contratos de ejemplos críticos. Distinguir siempre «enlace existente» de «ejemplo correcto».

### A7 — Media: teoría aún insuficiente como manual autocontenido

Las páginas [background-solutions](../theory/background-solutions.md) y [spectral-method](../theory/spectral-method.md) son mapas conceptuales y bibliográficos útiles, pero no contienen la derivación completa del problema, las ecuaciones discretizadas ni una tabla integral de convenciones.

Ya existen [fuente LaTeX](../../references/main.tex) y [PDF](../../references/SP_system.pdf). No hay que empezar de cero. Antes de convertirlos en manual oficial hay que reconciliarlos con el código actual: la ecuación adimensional de la fuente, línea 277, escribe `-i ∂t Ψ`, mientras que los multiplicadores del [PKP](../../euskara/evolution/integrators/pkp.py#L93) son `exp(-i h k²/2)` y corresponden al signo `+i ∂t Ψ` para ese Hamiltoniano. Es una inconsistencia interna que requiere corrección o explicación de convención; no se certificó aquí toda la derivación ni la sincronía del PDF.

También faltan una conexión sistemática con autointeracción, familias multicomponente, gravedad aislada y convenciones espectrales actuales. Publicar el PDF sin esta conciliación trasladaría ambigüedades a un formato menos fácil de mantener.

## Qué conservar, simplificar y retirar

| Pieza | Estado observado | Recomendación y condición |
| --- | --- | --- |
| Rutas raíz antiguas de integradores y alias FFT de gravedad | Identificadas inicialmente como aliases sin algoritmos propios | Retiradas el 9 de octubre tras migrar los imports de tres notebooks; las rutas canónicas se registran en migración. |
| `evolution/gravity/fft_backend.py` | Alias de cuatro líneas al backend común | Mismo tratamiento; beneficio inmediato de borrado mínimo. |
| Atributos antiguos del dispatcher y flags `pyfftwOpt` | Compatibilidad también usada para seleccionar/forzar backends en pruebas | Revisar conjuntamente con alias; retirar nombres no elimina automáticamente estas dependencias. |
| `tools.massVal` | Implementación diferente, exportada públicamente | Candidato prioritario a desambiguación y deprecación, después de revisar contratos y consumidores. |
| `tools.py` completo | Mezcla tiempo, parámetros, solapamiento, progreso, persistencia y masa | Dividir por responsabilidad gradualmente. `dtime`, guardado de parámetros y progreso siguen en uso; no borrar el módulo entero. |
| Inicialización de los cuatro modelos | Se repiten asignación de campos, selección FFTW, creación de malla y configuración de hilos | Extraer ayudas pequeñas después de fijar contrato. Preservar orden de composición, buffers y resultados. Evitar una jerarquía de clases innecesaria. |
| Escritores llamados legacy | Son la ruta actual cuando `rules is None` | No son código muerto. Unificar salida solo con equivalencia explícita de calendarios, diagnósticos, formatos y recuperación. |
| Lectores de datos antiguos | Permiten analizar resultados científicos ya guardados | Conservar aunque se retire la escritura antigua. Compatibilidad de datos merece una política distinta de compatibilidad de imports. |
| `from_legacy` | Se usa también dentro de planificación/configuración actuales | No retirar por el nombre. Evaluar un nombre más claro como adaptación de mappings sin cambiar comportamiento. |
| `Ji` | Opción visible, rechazada explícitamente por no implementada | Documentar como no soportada; retirarla de la configuración solo con migración de consumidores. |
| Notebooks `legacy/` | Archivo de procedencia; los diez de simulación tienen manifiesto y pruebas de integridad | No borrar como limpieza rutinaria. Si se externalizan, conservar bytes, hashes, destino accesible y actualizar tests/enlaces antes de retirarlos. |
| Informes históricos | Ya identificados como históricos en su índice | Conservar; evitar presentarlos como referencia vigente. |
| API raíz amplia | Exporta coordinadores, kernels y utilidades | Definir niveles: público estable, avanzado, interno, deprecado. Reducir exportaciones por etapas, no de una vez. |

La ausencia de llamadas internas no prueba que una función pública carezca de usuarios externos. No se auditó código downstream.

## Documentación propuesta

Una sola entrada principal, con cuatro recorridos. Las rutas siguientes son propuestas, no archivos ya creados.

| Recorrido | Contenido | Formato y mantenimiento |
| --- | --- | --- |
| Empezar y usar | Instalación, ejemplo mínimo, lectura de resultados y elección de workflow | Markdown, ejemplos pequeños comprobables |
| Entender la implementación | Pipeline, contratos de arrays, ciclo de buffers FFT, diagnósticos, almacenamiento | Markdown junto al código y docstrings |
| Extender | Nuevo modelo, observable, solver gravitacional e integrador; pruebas exigidas | Recetas completas con archivos exactos y ejemplo ejecutable |
| Estudiar teoría | Unidades, ecuaciones, discretización, análisis de error y correspondencia con funciones | Fuente versionada y PDF generado de una versión identificada |

Estructura editorial sugerida: `docs/index.md` como entrada; guías prácticas por las tres áreas; una guía de arquitectura; una sección de extensión; referencia de API; teoría; validación; migración; informes históricos. `docs/README.md` puede quedar como redirección breve. No crear otro árbol de guías que repita el actual.

El PDF teórico debería contener:

1. Variables físicas, adimensionalización, signos, normalizaciones y unidades.
2. Ecuaciones y condiciones de frontera por familia; perfiles, nodos, shooting y corrección de frontera.
3. Perturbaciones, convención temporal, operadores Chebyshev, bloques y conversión de autovalores.
4. Evolución: splitting, autointeracción, solución de Poisson, modo cero, VGF y periodicidad cinética.
5. Absorción, balance de masa y límites de interpretación de energía/momento.
6. Observables, interpolación/integración y estimación de errores mediante convergencia.
7. Tabla «ecuación → función → prueba → ejemplo».

Cada PDF debe identificar versión de EUSkaRA, commit, fecha y fuentes. La guía web/Markdown conserva al menos las convenciones necesarias para usar cada función correctamente. Publicar PDFs como artefactos de versión; conservar fuentes y receta de generación en GitHub. No hace falta elegir ahora una nueva plataforma documental.

## Pipeline que debe explicar la guía

```mermaid
flowchart TD
    B[Fondos: sistema radial, shooting y fitting] --> P[Perfil validado]
    P --> S[Operadores, bloques y espectro]
    P -. entrada opcional .-> M[Modelos iniciales]
    C[Configuración y validación] --> T[Plan temporal, reglas de salida y recursos]
    T --> M
    M --> G[Mallas y campos iniciales]
    G --> A[Absorbedor opcional y gravedad preparada]
    A --> D[Diagnósticos iniciales y validación de campos]
    D --> O[Reserva de salida, metadatos y muestra inicial]
    O --> I[Dispatcher: PKP o evolución con absorción]
    I --> Q[Estado sincronizado, diagnósticos y muestras]
    Q --> F[Finalización de salida]
    F --> R[Lectura, análisis y visualización]
```

Para cada flecha deben indicarse datos entregados, responsable de validarlos y propietario de arrays/archivos. Un diagrama de módulos sin esos contratos no enseña a extender el sistema.

## Recetas de extensión necesarias

### Nuevo modelo de condición inicial

Contrato actual: `apply(field_components, parameters_simulation, grid_data=None, psi=None)` devuelve `grid_data, psi, rho_i`. El campo complejo y densidad por componente tienen forma `(C,N,N,N)`; las coordenadas espaciales pueden ser dispersas/broadcastables. La densidad total usada por gravedad tiene forma `(N,N,N)`. Al componer, se debe preservar el campo recibido y recalcular coherentemente la densidad del campo resultante.

Puntos actuales: implementación del modelo, `MODEL_REGISTRY`, `dict_type`, `validate_models`, restricciones por nombre en `evolve`, exportaciones y guía. La nueva documentación debe mostrar también el cambio propuesto hacia un registro único, distinguiendo claramente contrato actual de diseño futuro.

Aceptación: forma/dtype correctos, parámetros inválidos rechazados antes de salida, caso analítico, composición en ambos órdenes cuando proceda y simulación mínima que pueda leerse con la API común.

### Nuevo observable

Distinguir un observable posterior al cálculo —que puede vivir en `observables` sin tocar evolución— de uno muestreado durante la simulación. Este último requiere revisar `DiagnosticsConfig`, resolución de configuración, despacho `Conserv`, nombres/orden de `SampleDiagnostics`, variables permitidas en `SaveRule`, estimaciones de recursos y escritura/lectura NPZ/HDF5. No basta con añadir una función matemática.

Aceptación: referencia analítica, significado/unidades, dimensiones del resultado, calendario correcto y persistencia/lectura en las rutas que se declaren soportadas. En PKP medir sobre el estado con el medio kick completado.

### Nuevo solver de gravedad

Implementar `PotentialSolver`, constructor compatible con la fábrica y registro `(boundary, method)`. `solve` recibe densidad total y devuelve un array propio real de potencial; no debe exponer un buffer que cambie en la llamada siguiente. Revisar selección automática, estimación de memoria, metadatos y validación para la nueva frontera. Los integradores consumen el contrato existente.

Aceptación: solución analítica adecuada a la frontera, normalización/signo, reutilización y propiedad de arrays, backends soportados y convergencia.

### Nuevo integrador

Usar `TimePlan`, `IntegratorParameters`, `EvolutionState`, `EvolutionGrids` y el solver preparado. Definir el punto de sincronización, mutaciones del campo y retornos; integrar diagnóstico, calendarios, absorbedor si se soporta, finalización y manejo de errores. El dispatcher actual distingue absorción activada/desactivada; añadir un método seleccionable requiere diseñar también su configuración.

Aceptación: invariantes aplicables, orden temporal, equivalencia en límites conocidos, tiempos de muestras y coherencia entre campo, densidad y potencial. No convertir dos algoritmos distintos en uno solo para reducir líneas.

## Plan de trabajo y criterios de cierre

| Orden | Cambio independiente | Criterio de terminado |
| --- | --- | --- |
| 1 | Resolver contratos de masa y rama trapezoidal | Integrales analíticas verificadas, consumidores clasificados y migración explícita |
| 2 | Corregir contradicciones de docs y control del mapa | Check sin mutaciones, anclas relevantes y ejemplos coherentes con código |
| 3 | Guía de arquitectura y contratos | Un lector puede seguir una simulación desde configuración hasta lectura sin reconstruir contratos desde notebooks |
| 4 | Guía de extensión y registro de modelos | Modelo analítico de ejemplo incorporable sin condiciones por nombre en `evolve` |
| 5 | Extraer utilidades repetidas de modelos/tools | Mismos resultados y composición; menor duplicación sin cambiar convenciones físicas |
| 6 | Conciliar teoría y generar manual | Fuentes revisadas, PDF reproducible, versión identificada y tabla ecuación/código/prueba |
| 7 | Retirar compatibilidad seleccionada | Lista de consumidores migrados, advertencia y versión de retirada; lectura histórica preservada |

No empezaría eliminando los cuatro alias ni moviendo toda la teoría fuera de GitHub. El mayor beneficio está en eliminar ambigüedad científica y hacer explícitos los contratos de extensión. Las decisiones de ruptura y archivo deben basarse en la matriz anterior, no en que un nombre contenga `legacy`.

## Seguimiento: etapa 1 implementada — 7 de octubre de 2026

Por decisión explícita del mantenedor, se conserva una única `massVal` que
integra densidad **sin elevar la entrada al cuadrado**. Se eliminó la función
alternativa de `tools.py`; los imports raíz, observables y tools exponen el mismo
objeto definido en `observables/background_conserv_quant.py`. No se añadió una
segunda API de masa desde amplitud.

Se revisaron los consumidores: los dos de fondos ya entregaban densidad; diez
llamadas repartidas entre nueve notebooks actuales de simulación entregaban
amplitudes y ahora pasan `np.abs(sd)**2` explícitamente. Las versiones archivadas
no se editaron; sus README explican la migración necesaria para ejecutarlas.
Este cambio forma la densidad antes de interpolar, por lo que puede cambiar la
masa tabulada respecto al método eliminado. No se modificaron campos iniciales
ni algoritmos de evolución. Véase [migración](../migration.md#radial-mass-one-density-contract).

La integración trapezoidal usa SciPy y acepta `trapz` y `trapezoid`. Se validan
nombres de método y muestras radiales. La fuente `references/main.tex` corrige
`-i` a `+i` en la ecuación adimensional; la guía explica la fase `exp(-i E t)`.
El PDF anterior no se regeneró y está identificado como anterior a la corrección.

Validación de esta etapa:

- 64 pruebas específicas de masa y fase correctas en `ciencia`, con pyFFTW.
- 50 pruebas correctas y 18 omisiones por falta de pyFFTW en `.venv`, incluyendo
  las pruebas específicas y los workflows científicos pequeños.
- Suite completa en `ciencia`: **509 correctas, 1 fallo, 29 avisos**. Durante el
  trabajo aparecieron archivos de colisiones frontales ajenos a esta etapa;
  `tests/test_frontal_collisions.py::test_notebook_code_compiles` falla porque
  exige salidas vacías y un notebook contiene resultados guardados. No se
  modificaron esos archivos ni se eliminaron sus resultados para hacer pasar
  la prueba. No se afirma que la suite completa esté verde.
- Diez llamadas actuales verificadas con entrada de densidad; las pruebas de
  integridad de los notebooks archivados pasan dentro de la suite.
- Enlaces de documentación correctos y mapa de símbolos regenerado.

Los hallazgos A1 y A2 y la corrección puntual de signo de A7 quedan atendidos.
La revisión matemática integral y la generación del manual PDF siguen siendo
la etapa 5; las demás etapas del plan no se han implementado aquí.

## Seguimiento: etapa 2 implementada — 8 de octubre de 2026

La [política de API](../api-policy.md) define las fronteras Public, Advanced e
Internal y distingue el soporte actual de una candidatura a deprecación. El
[inventario de definiciones y consumidores](../api-inventory.md) cubre 83 módulos
y 197 funciones/clases distintas: 23 Public, 126 Advanced y 48 Internal. Se
registran implementación, re-exports, responsabilidad, referencias estáticas
entre archivos/celdas y decisión por elemento. Métodos de clase siguen el nivel
de su clase, con las adaptaciones de configuración explicadas expresamente.
No se interpreta un contador cero como prueba de ausencia de usuarios externos.

La matriz distingue compatibilidad de módulos, argumentos y lectura de datos.
Se mantienen aliases, mappings de configuración, `from_legacy`, escritores
clásicos activos, lectores históricos y las interfaces científicas avanzadas.
No se modifican exportaciones, firmas, algoritmos ni resultados en esta etapa.

Se identifican candidatos concretos para una retirada futura:

- Los kernels de modelos se conservan como exportaciones avanzadas; su posible
  traslado a una frontera interna requiere una migración posterior.

Los estimadores históricos de frecuencia se conservan: no son sustitutos
intercambiables del análisis nuevo por sus convenciones y retornos. Los notebooks
archivados mantienen su procedencia y la lectura de datos conserva una política
independiente de la eventual retirada de imports o escritores.

Se añadió `scripts/audit_api_surface.py` para regenerar/comprobar el inventario
sin importar EUSkaRA ni ejecutar notebooks. Sus reglas editoriales se mantienen
junto al generador; los imports de notebooks se propagan entre celdas en orden
almacenado. El análisis estático no resuelve imports dinámicos ni rebinding.
La documentación de entrada, desarrollo, contribución, API y migración enlaza
las nuevas fronteras. Se corrigió además la atribución documental de Chebyshev
al namespace de fondos y la ubicación descrita de los valores por defecto.

Validación: **48 pruebas seleccionadas correctas en `ciencia`**, incluyendo las
tres nuevas del inventario, exportaciones reales, aliases de integradores y
lectura unificada. Las pruebas del generador verifican que un import no utilizado
no cuente como consumidor, que un alias permanezca disponible entre celdas y
que las definiciones duplicadas se registren sin inventar dos bindings activos.
El inventario regenerado, los destinos Markdown/Mermaid y el diff de esta etapa
pasan sus comprobaciones. No se repitió la suite completa ni los estudios físicos
porque esta etapa define/documenta interfaces y añade una herramienta de auditoría.

La siguiente etapa es la guía de arquitectura, contratos y recorridos de los
pipelines. La retirada efectiva de compatibilidad sigue siendo una etapa posterior.

## Seguimiento: etapa 3, guía del código (2026-10-08)

Se añadió [la guía del código](../code-guide/index.md), con recorridos de fondos,
análisis espectral y evolución temporal, más una guía de extensión. Cada recorrido
enlaza las funciones responsables, incluye un diagrama y documenta entradas,
retornos, dimensiones, convenciones, referencias compartidas y efectos de archivo.
La guía de extensión describe los consumidores que deben modificarse actualmente
para incorporar modelos, diagnósticos, salidas, solvers de gravedad y métodos de
integración o nuevas ecuaciones radiales/espectrales. No presenta el registro
actual como un mecanismo automático de plugins.

Se aclararon contratos que podían inducir errores:

- `profilesFromSolut` devuelve una tupla de nueve elementos, no un diccionario.
  Su lista de masas repite la masa de la densidad total; no representa masas
  individuales. La integración de una semilla no equivale a shooting convergido.
- `KGrid(realspace=True)` sí prepara la malla de media transformada real.
- Las coordenadas espaciales son dispersas y centradas en celdas; las ondas
  conservan un eje de componentes separado de los tres ejes espaciales.
- `evolve` devuelve `None`; los contenedores de preparación no representan un
  estado final sincronizado. Los resultados públicos se leen de las salidas.
- En `spectrum`, autovectores y residuos se alinean con el primer retorno
  ordenado, no con el segundo sin ordenar. `LamJval(real=True)` filtra valores
  con parte real exactamente distinta de cero, sin aplicar una tolerancia.
- Absorción y frontera gravitatoria se seleccionan independientemente. La
  opción de backend gravitatorio no controla todas las FFT de la simulación.

Se añadieron/ampliaron docstrings en `evolve`, `Models.call_model`, `RealGrid`,
`KGrid`, `profilesFromSolut`, `spectrum` y `LamJval`. Se corrigió la documentación
de workflows automáticos/manuales y se enlazaron los recorridos desde las áreas
científicas, API, arquitectura y desarrollo. Los inventarios se regeneraron.
La prueba del mapa de módulos ahora comprueba frescura sin reescribir el documento;
antes su regeneración previa ocultaba mapas desactualizados.

`scripts/run_code_guide.py` ejecuta los bloques Python originales de las tres
guías, cada uno en un intérprete separado, sin mantener copias de los ejemplos.
La evolución usa un directorio temporal. Validación de esta etapa:

- Los tres ejemplos pasan en `ciencia`, con pyFFTW disponible, y en `.venv`,
  con fallback NumPy. Verifican masa radial analítica, diferenciación de un
  polinomio, dimensiones/residuos espectrales y lectura de campos/coordenadas/
  tiempo físico al terminar una evolución pequeña.
- **84 pruebas seleccionadas correctas en `ciencia`**, con cuatro avisos esperados
  de las pruebas de limpieza incremental: workflows científicos, numerics
  espectrales, inventario API, mapa de módulos, enlaces y preparación de runs.
- Inventario y mapa actuales, enlaces locales Markdown/Mermaid y compilación
  de fuentes correctos. El comprobador de enlaces no verifica anclas ni URLs externas.

No se modificaron algoritmos, exportaciones, formatos ni resultados de notebooks
en esta etapa. No se repitió la suite completa ni se ejecutaron estudios físicos
de convergencia. La documentación está en inglés, coherente con las guías del
repositorio; este registro de auditoría conserva el resumen en español.
La reorganización de registros y eliminación de redundancias corresponde a la
etapa 4; la reconciliación y generación del manual teórico en PDF sigue pendiente.

## Seguimiento: etapa 4, registro central y limpieza inicial (2026-10-08)

Se creó [models/registry.py](../../euskara/models/registry.py). Cada
`ModelDefinition` reúne constructor, tipos de parámetros, comprobación de cada
contribución, claves exigidas al construir `Models` y restricciones opcionales
de la configuración de evolución. Los cuatro modelos existentes se definen en
`MODEL_DEFINITIONS`; `Models`, `dict_type`, `validate_models` y la validación
de restricciones de evolución consultan esas definiciones.

Se retiraron las listas de tipos por nombre de `dict_type`, la excepción
específica de Gaussianas de `Models` y las ramas por nombre de la validación
general. `evolve` ya no supone que todo modelo distinto de una Gaussiana sea
radial: aplica el validador de evolución declarado por cada modelo. Las
restricciones de solitón, ell-boson y Proca conservan su comportamiento; las
funciones numéricas que construyen sus campos no se modificaron.

La interfaz de usuario sigue siendo un diccionario de contribuciones, en orden
de inserción. `dict_type` devuelve una copia de los tipos y el mapa histórico
`models.models.MODEL_REGISTRY` se deriva al importar, conservando la posibilidad
de sustituir constructores de nombres conocidos. Ese mapa no registra por sí
solo un modelo completo; el flujo de desarrollo recomendado es añadir una
definición fuente y reiniciar el intérprete. Los constructores radiales mantienen
su aceptación histórica de configuraciones parciales al instanciarse; la
validación completa antes de asignar campos sigue en `evolve`. Los builders
directos mantienen sus comprobaciones para sus consumidores avanzados.

Limpieza realizada y decisiones de compatibilidad:

| Pieza | Decisión en esta etapa |
| --- | --- |
| Aliases de integradores/backend y lectores históricos | Conservados; no se retiraron imports ni compatibilidad de archivos en esta etapa. |

Se actualizaron arquitectura, API, extensión, migración y política de limpieza,
y se regeneraron mapa e inventario. Este último cubre ahora 84 módulos y 199
definiciones: 23 públicas, 127 avanzadas y 49 internas; las constantes de registro
se explican en las guías y no se cuentan como funciones/clases.

Validación:

- 24 casos nuevos en `tests/test_model_registry.py`: contratos de los cuatro
  modelos, rechazos antes de crear archivos, restricciones radiales, compatibilidad
  de constructores y un modelo analítico de prueba añadido con una sola definición.
  Ese modelo se compone con Gaussianas en ambos órdenes y completa una evolución
  uniforme con solución independiente conocida. Sus validadores propios se ejecutan.
- Comparación antes/después en `ciencia`: 20 arreglos de ondas/densidades iniciales
  y ondas/densidades/potenciales finales para los cuatro modelos pasan con
  `rtol=atol=1e-12`. Son ejemplos pequeños, no estudios físicos de convergencia.
- Suite completa final en `ciencia`: **544 correctas, 2 fallidas, 31 avisos**.
  Las dos fallidas son `test_frontal_collisions.py::test_notebook_code_compiles`
  y `test_momentum_study.py::test_notebooks_are_clean_and_do_not_use_old_integrator`:
  exigen ausencia de resultados/celdas ejecutadas, pero esos notebooks contienen
  resultados guardados del trabajo existente. No se modificaron ni borraron sus
  resultados. Una ejecución anterior también detectó el mapa desactualizado; se
  regeneró y esa comprobación pasa en la ejecución final.
- En `.venv` con NumPy pasan los 34 casos de registro y configuración Gaussiana.
  Los tres ejemplos de la guía pasan nuevamente en `ciencia` con pyFFTW.
- Mapa/inventario actuales, enlaces locales, compilación y revisión de espacios
  correctos. No se publicaron cambios ni se generó un nuevo PDF teórico.

Esta etapa completa la centralización de modelos y la eliminación de redundancia
sin binding activo. La retirada de interfaces legacy todavía utilizables requiere
su migración posterior. La siguiente etapa del plan es reconciliar la teoría y
preparar su manual PDF reproducible.

## Seguimiento: etapa 5, teoría y PDFs reproducibles (2026-10-08)

Se añadió el [manual teórico y matemático en español](../../references/EUSkaRA_manual.pdf),
con [fuente LaTeX versionada](../../references/euskara_manual.tex), índice y 10
páginas. Reúne convenciones y escalas físicas, ecuaciones y observables de
evolución, fondos radiales y corrección de frontera, conversión entre pipelines,
operadores espectrales, integración temporal, gravedad y absorción. Incluye
una tabla de correspondencia entre operaciones matemáticas y funciones, con
24 enlaces a archivos fuente comprobados localmente.

La organización mantiene en Markdown las recetas, contratos y extensión del
código, y en LaTeX/PDF la explicación matemática continua. Se conservan ambos
formatos en GitHub: el PDF es una edición legible, no sustituye la fuente editable.
El [documento SP original](../../references/SP_system.pdf) se conserva como
derivación complementaria, con sus autores y una nota de edición corregida;
también fue regenerado y tiene 10 páginas.

Correspondencias aclaradas:

- Evolución utiliza cinética `-Laplacian/2`, fuente de Poisson `4*pi*rho` e
  interacción `lambda_value*rho/2`. Los fondos usan amplitudes reducidas,
  potencial efectivo `u` y otra normalización; sus parámetros no son idénticos
  por compartir nombres parecidos.
- Para el sector compatible dependiente de densidad, se derivó la conversión
  general de longitud. La elección de los notebooks da `r_E=r_B/sqrt(2)`,
  `psi_E=r_B**gamma*f_B/sqrt(2*pi)`, `phi_E=E_B-u_B`, `lambda_E=4*pi*LambT`
  y `M_E=M_B/(2*pi*sqrt(2)**3)`. Se distingue esta conversión de la escala
  `alpha`, del remuestreo de tablas y de su truncamiento.
- `massVal` recibe densidad sin volver a elevarla al cuadrado; `Npar` recibe
  amplitud. `energEng` estima una frecuencia del fondo bajo su referencia
  asintótica; no es el funcional energético de un campo arbitrario.
- Poisson periódico resta la densidad media mediante su modo cero; VGF
  aproxima gravedad aislada, pero no cambia la periodicidad de la FFT cinética.
  Absorción y frontera gravitatoria son decisiones independientes.
- Los acoplamientos vectoriales del análisis espectral no se atribuyen
  automáticamente al integrador de evolución. El manual explica residuos y
  clasificación sin presentar un residuo pequeño como prueba de estabilidad
  física o convergencia continua.

Erratas corregidas en `references/main.tex`, además del signo temporal de la
etapa 1: factores de duración y paréntesis en las cuadraturas del potencial;
un módulo ausente en la densidad; un `i` ausente en Fourier; un laplaciano
aplicado dos veces en la derivación de Green; constantes físicas retenidas en
una fórmula anunciada como adimensional; índices/medidas inconsistentes del
propagador drift-kick-drift; etiquetas de los pasos cronológicos e indicación
del orden del producto de operadores. Se aclararon la aproximación local del
ordenamiento temporal y la dependencia implícita del propagador no lineal.
Se retiró un paquete LaTeX no utilizado que entraba en conflicto con las macros
existentes y se corrigió una etiqueta duplicada. No se cambiaron integradores
ni algoritmos científicos en esta etapa.

La [guía de convenciones](../theory/conventions.md) conecta estos puntos con
las pruebas y los recorridos de código. Se actualizaron las entradas principales,
las notas de fase y los enlaces que advertían que el PDF estaba desactualizado.
[references/README.md](../../references/README.md) documenta qué leer, cómo
mantener fuentes/PDFs y cómo reproducir la edición.

El constructor [build_theory.py](../../scripts/build_theory.py) compila ambos
textos con `latexmk`, pdfLaTeX y BibTeX. Fuerza la recompilación, fija las fechas
de metadata para esta edición, deja auxiliares en `build/theory/` y rechaza
referencias/citas sin resolver, etiquetas duplicadas y cajas desbordadas.
La reproducibilidad byte a byte entre máquinas requiere además la misma
distribución TeX, fuentes y paquetes.

Validación realizada:

- **120 pruebas seleccionadas correctas en `ciencia`**, con pyFFTW disponible:
  convenciones teóricas, fase, masa radial, regresiones científicas, numerics
  espectrales, enlaces, mapa e inventario API.
- De ellas, **20 son nuevas**: sustitución de las derivadas reales del sistema
  radial en las ecuaciones estacionaria y de Poisson transformadas, variando
  acoplamiento, componentes y escala; conversión de masa con reconstrucción
  de perfiles para `gamma=0` y `gamma=1`.
- Ambos PDFs compilan sin referencias pendientes ni cajas desbordadas. Se
  renderizaron e inspeccionaron visualmente sus 20 páginas; se corrigieron
  saltos que dejaban páginas casi vacías en el manual. La extracción de texto
  no contiene referencias `??`. El compilador integrado del editor confirmó
  también el manual autónomo; el original usa su bibliografía externa.
- Una recompilación forzada adicional produjo hashes SHA-256 idénticos para
  ambos PDFs en este entorno. Los 24 enlaces del manual a archivos fuente
  existen; inventario, mapa, enlaces Markdown y compilación Python correctos.

No se repitió la suite completa de la etapa 4. Sus dos fallos por exigir notebooks
sin resultados guardados siguen registrados arriba; no se borraron esos resultados
ni se ejecutaron nuevos estudios físicos. Esta etapa completa el manual y su
generación, sin afirmar una validación de todas las soluciones o artículos.

## Documentación bilingüe y navegación — 8 de octubre de 2026

Alcance confirmado: guías vigentes, los tres pipelines y el manual matemático.
Se mantienen **35 pares de páginas en inglés y español**, con portadas,
selectores recíprocos, navegación hacia la API y guías para extender modelos
y operaciones. La edición española está en `docs/es/`; ambas ediciones son
accesibles desde el README principal. Los informes históricos y estudios
especializados conservan su idioma original, indicado en sus enlaces. El mapa
generado y el inventario API se comparten entre idiomas.

El catálogo `docs/languages.json` declara los pares y las excepciones.
`scripts/check_documentation.py` verifica cobertura, enlaces locales y anclas
de sección, acceso desde cada portada, selectores recíprocos y coincidencia de
los ejemplos ejecutables. También contrasta las ecuaciones y los enlaces al
código de los manuales. No comprueba disponibilidad de sitios externos ni
sustituye la revisión lingüística o científica.

Los manuales español e inglés tienen diez páginas cada uno, con los mismos
26 entornos matemáticos, 29 ecuaciones numeradas y 24 enlaces al código.
Se conectan con las guías prácticas de su idioma. El catálogo de referencias
también tiene ambas ediciones; el constructor ahora genera los dos manuales
y el texto SP original. Se inspeccionaron las veinte páginas de los manuales
renderizados y se ajustó la separación del selector de idioma en la portada
española. La compilación no dejó referencias pendientes ni cajas desbordadas;
el compilador integrado confirmó asimismo el manual inglés.

Validación realizada:

- **128 pruebas seleccionadas correctas en `ciencia`**, incluidas ocho nuevas
  para detectar enlaces rotos, páginas inaccesibles y divergencias entre idiomas.
- **Seis ejemplos ejecutables correctos en cada entorno**: tres pipelines por
  idioma, con NumPy en `.venv` y con pyFFTW en `ciencia`.
- Comprobación completa de navegación bilingüe correcta; inventario API y mapa
  del paquete actualizados; revisión de espacios del diff sin errores.

No se modificaron algoritmos científicos en este paso. No se repitió la suite
completa: siguen pendientes los dos fallos de la etapa 4 debidos a pruebas que
exigen notebooks sin resultados guardados. Los resultados se conservaron.
El siguiente cierre debe resolver ese contrato de pruebas y priorizar las
retiradas legacy según consumidores, reemplazos y equivalencia numérica.

## Etapa 6 — Cierre funcional y revisión legacy — 8 de octubre de 2026

**Resultado final: 582 pruebas correctas, cero fallos y cero omisiones en
`ciencia`, con pyFFTW disponible.** Quedan resueltos los dos fallos registrados
en las etapas anteriores. El cierre cubre la implementación y las pruebas
actuales; no demuestra convergencia de todos los experimentos físicos.

### Contrato de los notebooks

Las comprobaciones de colisiones frontales y del estudio de momento exigían
salidas vacías y, en el segundo caso, contadores de ejecución nulos. Los once
notebooks ya contenían resultados exitosos. Ahora las pruebas permiten esos
resultados, compilan las celdas y rechazan cualquier salida guardada de tipo
`error`. Se conserva la comprobación que impide recuperar el integrador antiguo
del estudio de momento.

No se editó ni ejecutó ninguno de esos once notebooks: se compararon sus hashes
SHA-256 antes y después del cierre. Sus bytes, salidas y contadores son idénticos.
Sus README y `CONTRIBUTING.md` explican la distinción entre estudios ejecutados
y plantillas de simulación, que siguen teniendo su contrato de entrega sin
ejecutar. Aprobar las comprobaciones estáticas no valida la correspondencia
entre cada salida histórica y el código actual.

### Limpieza aplicada y decisiones

- VGF importa el backend FFT canónico desde `evolution.fft_backend`, sin pasar
  por el módulo de compatibilidad de gravedad. Las pruebas de backends con
  absorción importan igualmente los integradores canónicos. Se conserva el
  alias y se comprueba explícitamente su identidad y estado compartido.
- Las comprobaciones de almacenamiento cubren ZIP; la identidad del alias
  tiene prueba propia. La lectura vigente de parámetros tiene cobertura en
  `tests/test_unified_reading.py`.
- En NPZ ordinario, ambas rutas ZIP eliminan `.npy` y preservan bytes. La
  extracción vieja también recorta cuatro caracteres de extensiones ajenas,
  como `.txt`; la actual las conserva. La recuperación del escritor actual y
  su validación de duplicados tienen cobertura existente; las pruebas nuevas
  no simulan fallos del multiprocesamiento antiguo.
- No se eliminaron más funciones o módulos. Los adaptadores y lectores activos
  siguen siendo necesarios; las funciones candidatas tienen diferencias de
  contrato o exportaciones existentes. La ausencia de consumidores productivos
  detectados en este repositorio no descarta usuarios externos.

La [política API](../api-policy.md#cleanup-review-and-priority) y su
[edición española](../es/api-policy.md#cleanup-review-and-priority) registran
las alternativas a las interfaces retiradas. Cada retirada requiere una
migración concreta; no se asignó una versión de retirada ni se añadieron avisos
de deprecación. El inventario se regeneró para incluir los consumidores de
prueba y las decisiones actualizadas.

### Validación y límites pendientes

- Suite completa en `ciencia`: **582 passed, 31 warnings**, incluidos casos
  que fuerzan NumPy y casos con pyFFTW. No se ejecutaron los experimentos de
  producción completos; las simulaciones de las pruebas usan fixtures pequeñas.
- Las 31 advertencias se reparten entre tres avisos del pico fuera de la región
  central, dos de Numba por listas reflejadas y 26 avisos del borrado incremental
  que las pruebas de recuperación activan deliberadamente. No se silenciaron.
  La futura compatibilidad con Numba requiere revisar las entradas de los
  kernels preservando la API numérica; no impide aprobar esta suite actual.
- Navegación de los 35 pares EN/ES, enlaces, inventario API y mapa del paquete
  comprobados. Los manuales y algoritmos científicos no se modificaron en
  este cierre.

La auditoría de documentación y contratos actuales queda cerrada. La retirada
gradual de interfaces legacy es trabajo posterior definido por la prioridad
anterior; la convergencia física de nuevos estudios requiere su propia validación.

## Limpieza 2D aplicada — 8 de octubre de 2026

Por decisión explícita del usuario, se eliminó la implementación 2D antigua
sin consumidores productivos, sus dos casos de prueba de compatibilidad y sus
referencias en políticas, inventario, mapa e informe. `imagshow2D` es la función
vigente para este propósito; devuelve `(fig, axes)` y el eje principal es
`axes[0]`. La [migración inglesa](../migration.md#2d-plotting) y
[española](../es/migration.md#2d-plotting) documentan el uso actual.

Se regeneraron inventario y mapa: quedan 198 definiciones, con 23 Public,
126 Advanced y 49 Internal. No quedaron menciones al símbolo retirado en los
archivos revisados del repositorio. Se comprobaron imports canónicos y gráficos
de uno/dos paneles. La suite completa en `ciencia` terminó con **580 pruebas
correctas y 31 advertencias**, sin fallos ni omisiones; la reducción de dos casos
corresponde a las pruebas retiradas. La navegación de los 35 pares EN/ES y las
referencias locales siguen siendo válidas.

## Limpieza de lectores de parámetros — 8 de octubre de 2026

Por decisión explícita del usuario, se eliminaron los dos helpers antiguos que
leían una sola clave de texto, sus exportaciones raíz/tools y sus dos pruebas
de compatibilidad. No tenían consumidores productivos ni notebooks dependientes.
La función vigente es `read_run_parameters`: recibe el directorio de una ejecución
y devuelve un diccionario; prioriza JSON y conserva la lectura de `parameters.txt`
si no hay JSON. Las guías de migración EN/ES explican selección de claves,
conversión de literales y comportamiento ante claves o metadatos ausentes.

Se conservaron las comprobaciones del lector vigente en una prueba propia de
`tests/test_unified_reading.py`: decimales, listas, claves ausentes, prioridad
JSON y aplanamiento de las opciones de salida. Se regeneraron mapa e inventario;
quedan 196 definiciones: 23 Public, 124 Advanced y 49 Internal. No quedaron
referencias a los símbolos retirados en los archivos revisados del repositorio.

La suite completa en `ciencia`, con pyFFTW, terminó con **579 pruebas correctas,
31 advertencias y ningún fallo u omisión**. Se retiraron dos casos legacy y se
conservó la cobertura vigente en un caso independiente. Navegación de los 35
pares bilingües, enlaces, mapa e inventario correctos. No se modificaron lectores
de campos, formatos de resultados, notebooks ni algoritmos científicos.

## Helpers sin consumidores y ruta ZIP antigua — 9 de octubre de 2026

Se continuó la limpieza retirando tres funciones internas: el helper de valor
cercano y la pareja formada por escritor ZIP de multiprocesamiento y extractor
en memoria. Ninguna tenía consumidores productivos ni notebooks dependientes;
solo quedaban comprobaciones de compatibilidad para el helper y la extracción.
Se retiraron esas pruebas y el import de `zipfile` que dejó de usarse en el
módulo de guardado. `glob` se conserva porque lo utiliza el escritor vigente.

La alternativa de búsqueda usa NumPy y conserva el primer mínimo en empates
para muestras reales finitas, no vacías y de una dimensión. La consolidación
vigente usa `JoinFilesInOneZip`: conserva bytes, elimina `.npy` de miembros NPY
y mantiene otras extensiones. Esta última diferencia requiere adaptar código
externo que esperase recortar todos los nombres. Las guías EN/ES explican el
contrato, la recuperación y las políticas de borrado.

La cobertura de payloads y nombres del ZIP vigente se trasladó a dos casos de
`tests/test_save_data.py`; se conservan las pruebas existentes de duplicados,
fallos, publicación y limpieza. Solo se usan fixtures temporales. Los lectores
históricos y las rutas públicas de guardado permanecen disponibles; no se
reescribieron archivos científicos ni se ejecutaron experimentos de producción.

Validación final: **578 pruebas correctas en `ciencia`, con pyFFTW, 31
advertencias y ningún fallo u omisión**. Se comprobaron imports canónicos y la
receta NumPy. Mapa e inventario regenerados: 193 definiciones en 84 módulos,
con 23 Public, 124 Advanced y 46 Internal. Los 35 pares EN/ES siguen conectados
y no quedan referencias a los símbolos retirados en los archivos revisados.
Los aliases de módulos, adaptadores de configuración, kernels exportados y
métodos de frecuencia se conservan por sus contratos y consumidores vigentes.

## Retirada de aliases de módulos — 9 de octubre de 2026

Se retiraron los cuatro módulos de compatibilidad de integradores/backend FFT
y los dos atributos antiguos del dispatcher. Los algoritmos ya estaban en sus
módulos canónicos; esta retirada elimina rutas de importación, sin modificar
sus implementaciones. La [tabla EN](../migration.md#evolution-integrator-imports)
y [tabla ES](../es/migration.md#evolution-integrator-imports) identifican las
rutas retiradas y los reemplazos en la versión de trabajo `1.2.0rc1`.

La revisión encontró tres consumidores mantenidos de la ruta absorbente antigua:
`absorbing_boundaries.ipynb`, `absorber_incidence_3d.ipynb` y
`absorber_reflection_calibration.ipynb`, en `notebooks/workflows/`. Se sustituyó
únicamente la ruta del import por `evolution.integrators.absorbing`. Se comparó
la estructura completa antes/después, aceptando solo ese cambio de código, y
se verificaron hashes de salidas/contadores. Resultados, metadatos y demás celdas
permanecen iguales. Todas las celdas de código compilan tras transformar la
sintaxis IPython, y los símbolos importados existen en la ruta canónica.
No se ejecutaron de nuevo los tres experimentos.

Se retiraron cuatro casos que comprobaban exclusivamente identidad de aliases;
se conservan selección del integrador, identidad del export público `PKP` y
cobertura de backends, fases, absorción y resultados. No quedan imports antiguos
en código, pruebas o notebooks mantenidos. Las rutas anteriores se conservan
solo como información de migración y ubicación histórica en documentación.

La suite completa en `ciencia`, con pyFFTW disponible, terminó con **574 pruebas
correctas, 31 advertencias y ningún fallo u omisión**. Se verificó también que
las cuatro rutas retiradas ya no son importables. Inventario y mapa regenerados:
80 módulos, 193 definiciones, con 23 Public, 124 Advanced y 46 Internal. La
navegación de los 35 pares EN/ES y los enlaces siguen correctos.

Los imports externos que usen las rutas retiradas deben migrar según la tabla.
Los exports de conveniencia `evolve`, `PKP`, `Upotential`, adaptadores de
configuración, lectores históricos y kernels científicos permanecen disponibles.

## Revisión de exports y límites de API — 9 de octubre de 2026

Se revisaron los 13 namespaces de paquete y sus consumidores estáticos. La raíz
declara 89 nombres: 22 bindings Public, 59 Advanced, siete namespaces y metadatos
de versión. El inventario general contiene 23 definiciones Public porque
`classify_modes` se exporta desde `euskara.spectral`, sin reexport en la raíz.
La preparación declara 12 nombres: `TimePlan` es Advanced y los otros once son
Internal, conservados para coordinación y pruebas. La clasificación describe
uso recomendado; no equivale a retirar las interfaces científicas avanzadas.

El hallazgo concreto fue `visualization`: carecía de `__all__` e incorporaba
accidentalmente ocho nombres externos mediante imports con `*`: `np`, `plt`,
`mpl`, `font_manager`, `mcolors`, `cycler`, `LinearSegmentedColormap` y
`LineCollection`. No se detectaron consumidores mantenidos de esos reexports.
Se retiraron del namespace de visualización; las guías EN/ES indican sus imports
directos. Sus 21 funciones/clases propias se conservan. Los imports directos de
submódulos siguen disponibles, pero ya no entran mediante el wildcard del paquete.

`backgrounds` usa ahora imports explícitos con los mismos 22 nombres declarados.
Todos los paquetes declaran `__all__`. Se comparó la superficie científica de
cada paquete antes/después mediante nombres y procedencias de las funciones y
clases; coincide. Los doce paquetes que ya tenían `__all__` conservan también
sus listas completas y orden. No se retiraron kernels, solvers, lectores o
servicios internos por su clasificación; requieren preservar contratos y
consumidores, incluso cuando solo apoyan flujos avanzados.

El [inventario](../api-inventory.md#exports-by-package) genera ahora un resumen
por paquete con nombres declarados y conteos Public/Advanced/Internal. La
[guía EN](../api.md#choosing-an-import) y [ES](../es/api.md#choosing-an-import)
explican la elección de imports y conectan con los pipelines y la migración.
Se corrigió la descripción de la raíz: contiene entradas generales y avanzadas,
y la importación de visualización no era opcional.

Validación final: **576 pruebas correctas, 31 advertencias y ningún fallo u
omisión en `ciencia`, con pyFFTW**. Dos pruebas nuevas comprueban listas
explícitas, nombres únicos, existencia de exports, el resultado real de
`import *` y ausencia de bibliotecas externas expuestas por visualización.
El contraste entre inventario estático y objetos reales sigue pasando. La
navegación de los 35 pares bilingües, enlaces, mapa e inventario están correctos.
No se modificaron notebooks, resultados, manuales ni algoritmos numéricos.

## Preparación de entradas Numba — 9 de octubre de 2026

Las advertencias de obsolescencia pendiente procedían de listas de centros
recibidas por kernels compilados. Los builders `build_soliton`, `build_ell` y
`build_proca` convierten ahora centros y perfiles radiales mediante `np.asarray`
antes de llamar a Numba. La API de los builders sigue aceptando secuencias;
los arrays existentes conservan su dtype. Los kernels avanzados reciben arrays,
sin introducir conversiones en los bucles paralelos ni modificar sus firmas,
decoradores o fórmulas. Sus docstrings describen ahora los parámetros reales,
el muestreo radial y el retorno único de los builders.

La [guía EN](../code-guide/extensions.md#numba-input-boundary) y
[ES](../es/code-guide/extensions.md#numba-input-boundary) explican este límite
para extender modelos. Se añadieron [seis casos analíticos](../../tests/test_model_kernel_inputs.py):
tres builders con listas y arrays, comprobando corte radial, escala, fase,
velocidad, suma sobre una onda existente y conservación de las entradas.
Las advertencias de obsolescencia pendiente de Numba se tratan como errores
en estos casos.

Antes de editar se guardaron campos y densidades de dos contribuciones por
modelo, con NumPy y pyFFTW en `ciencia`. Las 12 salidas después del cambio
coinciden con las anteriores con tolerancia `rtol=atol=1e-12`; la comparación
estructural de los tres kernels, excluyendo docstrings, confirma que no cambian
sus algoritmos. Ese recorrido emitía seis advertencias de Numba antes y cero
después. No se repitieron experimentos de producción ni se alteraron resultados
guardados o manuales matemáticos.

La suite completa termina con **582 pruebas correctas, 29 advertencias y ningún
fallo u omisión**, en `ciencia` con pyFFTW. Desaparecen las dos advertencias de
Numba de la suite anterior. Las restantes son tres avisos diagnósticos del
estudio de halo y 26 avisos de limpieza incremental en pruebas de almacenamiento;
no se han silenciado. El cambio protege las rutas de los builders: una llamada
directa a un kernel avanzado debe respetar el contrato de arrays documentado.
Inventario y mapa están regenerados; siguen conectados los 35 pares EN/ES.
Los seis ejemplos ejecutables de las guías EN/ES también pasan en ambos entornos:
NumPy en `.venv` y pyFFTW en `ciencia`.

## Extracción de tareas comunes de los modelos — 9 de octubre de 2026

Se eliminaron dos bloques duplicados mediante
[ayudas internas](../../euskara/models/_initialization.py): reserva de campos
complejos vacíos en los cuatro modelos y comprobación de longitudes de vectores
de contribuciones en los tres modelos radiales. No se añadió una jerarquía de
clases ni se unificaron los algoritmos científicos. Cada clase conserva
`initialize_wavefunction` y, cuando corresponde, `validate_parameters`, con sus
firmas anteriores. La selección de NumPy/pyFFTW sigue en cada modelo mediante
su flag existente; el helper recibe el allocator elegido.

Se preservan campos auxiliares `(N,N,N)`, campos con componentes `(C,N,N,N)`,
dtype `complex128`, reserva independiente y alineación de pyFFTW. La comprobación
de dimensiones mantiene mensajes y aceptación de mappings parciales en llamadas
directas; no sustituye la validación completa del registro. No cambiaron la
construcción de malla, hilos, composición, corte radial, polarización o fórmulas.

Las [pruebas nuevas](../../tests/test_model_initialization.py) incluyen ocho
casos de reserva (cuatro modelos por dos backends) y seis casos de validación
directa. Comprueban buffers independientes, ceros iniciales, formas y dtype,
alineación real, fallback que no accede al allocator opcional y errores por
longitudes incorrectas. Los 54 casos centrados en modelos pasan en `ciencia`;
en `.venv`, sin pyFFTW, pasan 50 y se omiten explícitamente los cuatro casos
que requieren ese backend.

Antes de la extracción se guardaron campos y densidades de dos contribuciones
por cada uno de los cuatro modelos, con ambos backends. Las 16 salidas después
del cambio coinciden con tolerancia `rtol=atol=1e-12`; los tres kernels radiales
conservan su estructura y no aparecen advertencias de Numba. No se modificaron
notebooks, resultados guardados o manuales matemáticos.

La [guía EN](../code-guide/extensions.md#shared-allocation-and-radial-shape-checks)
y [ES](../es/code-guide/extensions.md#shared-allocation-and-radial-shape-checks)
explican las responsabilidades compartidas y cómo implementar el mismo contrato
en modelos propios. El inventario y mapa regenerados contienen 81 módulos y
195 definiciones: 23 Public, 124 Advanced y 48 Internal. Las dos nuevas ayudas
son internas, sin nuevos reexports; se conservan los 89 nombres de la raíz.

Validación final: **596 pruebas correctas, 29 advertencias y ningún fallo u
omisión** en la suite completa de `ciencia`. Los seis ejemplos ejecutables EN/ES
pasan con NumPy en `.venv` y con pyFFTW en `ciencia`. Siguen correctos los enlaces,
secciones y conexiones de los 35 pares bilingües. Las advertencias restantes
conservan el diagnóstico anterior: tres del estudio de halo y 26 de limpieza
incremental en almacenamiento, sin silenciamiento adicional.

## Contratos explícitos de advertencias — 9 de octubre de 2026

Se revisaron los dos grupos que componían las 29 advertencias del resumen
anterior: avisos de región fija del núcleo en análisis del halo y avisos de
riesgo de limpieza incremental en consolidación NPZ/HDF5. No se cambiaron
emisores, algoritmos, defaults, políticas de limpieza o resultados guardados.
Tampoco se añadieron filtros globales para ignorar avisos.

La [fixture de almacenamiento](../../tests/conftest.py) registra todas las
advertencias dentro de cada llamada comprobada, con repetición activada, y
verifica lista exacta de categorías, mensajes completos y cantidades. La política
`after_success` debe permanecer sin avisos. La cobertura incluye consolidación,
preparación de malla, publicación fallida, reintento y journal corrupto.
Los tests que esperan excepciones conservan sus comprobaciones de integridad y
recuperación. Una simulación con los defaults de salida ejercitados consolida
cinco archivos: malla, tres líneas y diagnósticos; el test espera cinco avisos
incrementales. El resumen anterior de 29 no contaba todas las emisiones
repetidas: el filtro habitual de warnings agrupa algunas por ubicación.

Las [pruebas del halo](../../tests/test_absorber_halo_study.py) verifican el
mensaje completo por caso, la categoría y el desplazamiento del máximo. El
campo uniforme existente no tiene un máximo único: `argmax` elige una esquina
fuera del núcleo y el aviso es esperado, sin que ese fixture implique movimiento
físico de un halo. Se añadió un campo gaussiano real centrado que no debe emitir
el aviso, conservando las pruebas de lectura, tiempos, corriente y balance.
Son datos sintéticos estacionarios, sin evolución ni validación de convergencia.

La [guía EN](../development.md#expected-warnings) y
[ES](../es/development.md#expected-warnings) describen estos contratos y la
verificación con `python -m pytest -W error`. Capturar y comprobar un aviso en
una prueba no elimina el riesgo de pérdida de datos ni valida la masa del núcleo
cuando su máximo queda fuera. Los avisos siguen activos en el uso normal.

La primera suite completa con `-W error` reveló además `ResourceWarning` en
tres lecturas CSV de pruebas: una en
[test_absorbing_evolution.py](../../tests/test_absorbing_evolution.py) y dos en
[test_absorption_output.py](../../tests/test_absorption_output.py). Los seis
fallos correspondientes procedían de esos lectores de pruebas sin cierre
explícito, no de los escritores de producción. Se cambiaron a contextos `with`
para cerrar los archivos al terminar la lectura, sin modificar las comprobaciones
numéricas ni añadir filtros. Estos avisos no figuraban entre los 29 del resumen
habitual, que normalmente omite `ResourceWarning`.

Validación final: **597 pruebas correctas, ningún fallo ni omisión y ninguna
advertencia sin comprobar** en `ciencia`, ejecutando la suite completa con
`-W error`. Las 115 pruebas centradas en almacenamiento, preparación y halo
pasan también con `-W error` en `.venv` sin pyFFTW. Los 35 pares EN/ES mantienen
sus enlaces, secciones y conexiones; inventario y mapa siguen actuales.
Las 29 advertencias del resumen anterior quedan cubiertas por expectativas
explícitas de las pruebas, sin retirarlas durante el uso normal. No se
modificaron código de producción, manuales o resultados de investigación.

## Construcción compartida de mallas y revisión de hilos — 9 de octubre de 2026

Los cuatro modelos incorporados usan ahora
`create_grid_and_wavefunction`, en las
[ayudas internas](../../euskara/models/_initialization.py), para crear una malla
centrada en celdas y reservar su onda inicial. Se conserva `RealGrid`, con sus
coordenadas dispersas y radios completos, y la reserva se delega en el método
del modelo para mantener su backend y posibilidad de override. El modelo
gaussiano conserva sus defaults de llamada directa; los modelos radiales
siguen requiriendo la configuración de simulación correspondiente.

La composición reutiliza la malla y onda suministradas; no reserva una nueva
onda con componentes ni reconstruye coordenadas. Los buffers auxiliares radiales
siguen siendo necesarios. Se mantienen las firmas, retornos, guardia que exige
malla y onda juntas, fórmulas y densidad de la amplitud combinada. Se corrigió
además el docstring de `proca_Model.apply`, que nombraba equivocadamente ℓ-boson.

La revisión de hilos encontró diferencias reales de orden y de punto de entrada.
El `apply` gaussiano configura NumExpr y Numba antes de construir malla/campo;
los métodos radiales de adición configuran Numba antes de sus kernels y su
`apply` configura NumExpr después de añadir perfiles, antes de la densidad final.
Se conservaron esos setters y su orden. Extraerlos a la construcción compartida
cambiaría el comportamiento de llamadas directas de adición; envolver setters
individuales sin lógica común tampoco simplificaría el código. No se añadió
una abstracción de hilos ni se modificaron sus efectos globales.

Se añadieron [doce casos de contrato](../../tests/test_model_initialization.py):
cuatro comprueban coordenadas centradas, identidad y conservación de la malla,
reutilización de la onda, contribución sobre amplitud compleja y densidad con
interferencia; ocho comprueban rechazo de reutilización incompleta antes de
reservar memoria o cambiar hilos. Los 66 casos centrados en modelos pasan en
`ciencia`; en `.venv` sin pyFFTW pasan 62 y se omiten únicamente los cuatro
casos de reserva alineada que requieren ese backend.

Los campos y densidades guardados antes del cambio para dos contribuciones por
cada modelo y ambos backends coinciden después: 16 arrays con tolerancia
`rtol=atol=1e-12`. Los tres kernels radiales conservan su estructura y no se
emiten advertencias de Numba. No se ejecutaron experimentos de producción ni
se modificaron resultados de investigación o manuales matemáticos.

La [guía EN](../code-guide/extensions.md#grid-reuse-and-thread-configuration) y
[ES](../es/code-guide/extensions.md#grid-reuse-and-thread-configuration) explican
las responsabilidades de construcción, reutilización y hilos. Inventario y mapa
regenerados: 81 módulos y 196 definiciones, con 23 Public, 124 Advanced y 49
Internal. La nueva ayuda es interna, sin nuevos reexports. Los seis ejemplos de
pipelines EN/ES pasan tanto con NumPy en `.venv` como con pyFFTW en `ciencia`.

Validación final: **609 pruebas correctas, ningún fallo ni omisión y ninguna
advertencia sin comprobar** en la suite completa de `ciencia` con `-W error`.
Los enlaces, secciones y conexiones de los 35 pares EN/ES siguen correctos.
La revisión de duplicación de mallas e hilos queda cerrada con la extracción
limitada a la construcción que comparte el mismo contrato.

<a id="cierre-final-y-pendientes--9-de-octubre-de-2026"></a>

## Cierre final y pendientes — 9 de octubre de 2026

Queda cerrada la auditoría local de documentación, contratos, extensibilidad y
limpieza acordada para el árbol de trabajo `1.2.0rc1`. Este cierre incluye los
seguimientos y retiradas autorizadas posteriores a la etapa 6. No equivale a una
publicación, una certificación de CI remoto o una validación exhaustiva de toda
la física del proyecto. Las secciones iniciales se conservan como diagnóstico
histórico; sus problemas abiertos y conteos ya no describen el estado final.

| Hallazgo inicial | Resolución y evidencia vigente |
| --- | --- |
| A1: contratos contradictorios de masa | Una implementación canónica que integra densidad sin volver a elevarla al cuadrado; aliases sin fórmula duplicada, pruebas analíticas y [migración](../migration.md#radial-mass-one-density-contract). |
| A2: rama trapezoidal | Implementación compatible con NumPy actual y regresiones de integral radial, conservando el significado de densidad. |
| A3: extensión de modelos dispersa | Constructor, esquema y validadores en `ModelDefinition`; pruebas de modelo analítico adicional, composición y evolución. |
| A4: contratos y recorridos insuficientes | [Guía de código](../code-guide/index.md) con tres pipelines ejecutables, entradas/retornos, formas, efectos y [recetas de extensión](../code-guide/extensions.md). |
| A5: documentación vigente desfasada | Guías EN/ES conectadas, responsabilidades y defaults reconciliados; informes fechados separados de la referencia mantenida. |
| A6: controles que ocultaban desactualización | Mapa e inventario comprobados sin regenerar durante sus pruebas; navegación, anclas documentales, ejemplos bilingües y ecuaciones compartidas verificados. |
| A7: manual insuficiente/inconsistente | Manuales EN/ES y derivación SP corregida, fuentes versionadas, construcción reproducible y conciliación de convenciones del sector implementado. Evidencia de compilación/revisión visual en las etapas teóricas; no revisión exhaustiva de todos los artículos o modelos. |

Limpieza completada: implementación 2D antigua, lectores de parámetros sueltos,
helper de muestra cercana, escritor ZIP de multiprocesamiento/extractor y cuatro
aliases de módulos retirados tras revisar consumidores. Se migraron imports de
notebooks sin eliminar resultados. Los exports son explícitos, se retiraron
nombres de dependencias expuestos accidentalmente y se preservó la superficie
científica. Los modelos comparten reserva, comprobaciones de dimensiones y
creación de malla; los setters de hilos permanecen donde su orden conserva el
contrato. Los avisos de Numba de los builders se resolvieron preparando arrays,
y los avisos de almacenamiento/halo se verifican explícitamente en las pruebas.

La política de soporte permanece en la [guía EN](../api-policy.md#audit-closure-and-remaining-work)
y [ES](../es/api-policy.md#audit-closure-and-remaining-work). Se mantienen los
adaptadores de configuración, escritura clásica activa, lectores históricos,
estimadores de frecuencia con convenciones distintas y kernels científicos
avanzados. No hay otra retirada programada. La revisión estática no auditó
usuarios externos; una futura ruptura requiere evaluar sustitutos y migración.

### Evidencia final y límites de las comprobaciones

- Última suite completa en `ciencia`, con pyFFTW: **609 pruebas correctas**, sin
  fallos, omisiones o advertencias sin comprobar, con `-W error`. Corresponde al
  código de producción final; este paso de cierre modifica únicamente documentación.
- Suite completa de cierre en `.venv`, sin pyFFTW: **562 pruebas correctas y 47
  omisiones explícitas por ausencia de pyFFTW**, con `-W error`, sin fallos ni
  advertencias sin comprobar. Esas 47 pruebas sí se ejecutan en `ciencia`.
- Los seis ejemplos EN/ES se ejecutaron con éxito en ambos entornos después del
  último cambio de modelos. Las comparaciones de 16 campos/densidades antes y
  después de las extracciones coincidieron con `rtol=atol=1e-12`.
- Inventario final: 81 módulos y 196 definiciones, con 23 Public, 124 Advanced y
  49 Internal; 89 nombres declarados en la raíz. Los dos idiomas conservan 35
  pares de guías vigentes. Informes históricos y estudios especializados siguen
  en su idioma original, según el alcance elegido.
- Los controles documentales verifican archivos, anclas Markdown de las guías,
  conexiones, ejemplos y paridad de ecuaciones/enlaces fuente entre manuales.
  No prueban por sí solos la semántica de cada párrafo, enlaces externos,
  equivalencia entre PDF y TeX o convergencia física. Los PDFs no se recompilaron
  ni reinspeccionaron en este cierre: no se modificó la teoría desde su edición
  previamente compilada y revisada, registrada en las etapas anteriores.
- Se conservaron resultados y procedencia de notebooks. No se repitieron
  experimentos de investigación ni se publicaron commits, tags o distribuciones.

### Trabajo pendiente fuera de esta auditoría

| Pendiente | Condición para abordarlo |
| --- | --- |
| Convergencia y deriva de momento en estudios | Diseñar una validación física específica, variando resolución espacial/temporal y examinando aliasing y condiciones de frontera. Las pruebas pequeñas no resuelven esa pregunta científica. |
| Retiradas adicionales de API o salida clásica | Evidencia de consumidores externos, sustituto completo y contrato de migración. No eliminar por antigüedad o clasificación Internal/Advanced. |
| Publicación de una versión | Completar autoría diferida, elegir versión/canal, comprobar CI para el commit elegido y configurar publicación según [releasing](../releasing.md). No se hicieron esas decisiones ni acciones aquí. |
| Mantenimiento posterior | Actualizar guías EN/ES, pruebas y, si cambian ecuaciones, fuentes/PDFs juntos. Regenerar inventario/mapa cuando cambie el código; registrar correcciones incompatibles en migración. |

No quedan tareas de implementación pendientes dentro del alcance de limpieza y
documentación acordado. Los pendientes anteriores requieren un objetivo de
investigación, migración o publicación separado; no son fallos ocultos de este cierre.

Comprobaciones documentales después de redactar el cierre: **16 pruebas correctas**
de navegación bilingüe, inventario/exportaciones y mapa, con `-W error`.
El comprobador documental confirma los 35 pares conectados y la paridad de
manuales; inventario y mapa siguen actuales. La revisión estática confirma la
ausencia de las definiciones retiradas y los cuatro módulos alias, y la lista
completa de exports raíz conserva sus 89 nombres.

## Revisión previa al commit y subida — 9 de octubre de 2026

Tras la solicitud explícita de revisar, versionar y subir todos los cambios,
se comprobó el conjunto completo, incluidos los estudios de colisiones y momento
que estaban sin versionar y las mejoras previas de análisis. Se eliminaron espacios
finales en tres módulos de análisis y el helper de colisiones, sin cambiar su lógica. La revisión de patrones
de credenciales no encontró coincidencias en los archivos de texto nuevos/modificados;
esto no equivale a una auditoría exhaustiva de seguridad.

Se compilaron las fuentes de los 28 notebooks nuevos/modificados y no contienen
errores guardados. Los outputs/contadores previos de los notebooks de investigación
modificados coinciden con sus originales LFS. Los cinco notebooks de análisis
ampliados conservan sus nuevos resultados; sus versiones originales no tenían
salidas. Los resultados multimedia grandes permanecen en Git LFS.

Se detectó y corrigió una omisión de CI: la descarga explícita LFS no incluía
los once notebooks de colisiones/momento que sus pruebas estáticas necesitan.
Se añadieron ambos directorios a esa descarga y se verificó la cobertura de los
once archivos. No se añadieron ejecuciones automáticas de estudios completos.

La suite completa final en `ciencia` pasó con **609 pruebas**, con `-W error`.
Se construyeron wheel y sdist mediante el backend setuptools declarado y se
verificaron su contenido y licencias. **88 pruebas de masa, modelos y reserva**
pasaron importando directamente el wheel fuera del checkout. Los artefactos
se generaron en un directorio temporal y no se publican a un índice de paquetes.
La documentación bilingüe, mapa e inventario siguen correctos. Las referencias
remotas se actualizaron antes de versionar; no había divergencia con `origin/main`.
Esta sección registra la revisión previa; el recibo de commit/push se comunica
tras confirmar ambas operaciones, sin afirmar aquí una ejecución de CI remoto.
