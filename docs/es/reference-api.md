# Referencia API desde el código

[English](../reference-api.md) · **Español**

La web genera una ficha para cada una de las 23 entradas públicas seleccionadas
en el [inventario API](../api-inventory.md). Cada ficha incluye la firma del código,
anotaciones, valores predeterminados, docstrings, importaciones disponibles y un
enlace a la implementación. Las clases incluyen sus métodos públicos y, en las
dataclasses, los campos del constructor.

Usa la [guía práctica API](api.md) para aprender a llamar a EUSkaRA, las
[guías de los pipelines](code-guide/index.md) para comprender el flujo y los
[tutoriales de extensión](code-guide/extensions.md) para añadir capacidades. La
referencia generada complementa estas explicaciones. Una selección de 39 funciones científicas y contratos de extensión adicionales
también dispone de fichas generadas. Conservan su nivel Public/Advanced/Internal
del inventario; documentarlos no convierte toda función importable en API estable.

La referencia se crea al [construir la web](website.md). Se analiza el código Python
sin importar EUSkaRA ni ejecutar cálculos numéricos. Cambiar una firma pública o
un docstring actualiza su ficha en la siguiente construcción. Los docstrings del
código se mantienen en inglés y se comparten entre las dos ediciones; la navegación
y las explicaciones introductorias están en inglés y español.

En GitHub puedes consultar el [inventario API](../api-inventory.md) y los archivos
fuente enlazados. Las fichas generadas están disponibles en la edición web.

<a id="curated-advanced-reference"></a>

## Referencia avanzada seleccionada

Estas secciones conectan el pipeline numérico con sus contratos individuales.
Cada ficha web enlaza su guía e implementación. Los docstrings describen formas,
convenciones de unidades del código, resultados, efectos y limitaciones; su texto
en inglés se comparte entre ediciones. No se incluyen todas las entradas Advanced
del inventario completas; los contratos internos siguen marcados Internal.

<a id="advanced-backgrounds"></a>

### Fondos radiales

<!-- api-reference:backgrounds -->

Usa `solvers.shooting`, `solvers.fitting` y `solvers.collocation` con [esta guía](workflows/background-fitting.md).
El disparo conserva cada índice de componente y se comprueba la integración antes de aceptar la frontera o muestrear perfiles. Las pruebas reproducen R1 y R2 de la [auditoría](../reports/repository-package-audit-2026-10-10.md).

<a id="advanced-spectral"></a>

### Análisis espectral

<!-- api-reference:spectral -->

`spectrum` construye un sector angular; `LamJval` repite sectores. Consulta el
[pipeline espectral](code-guide/spectral.md) para interpolación del fondo,
convenciones de autovalores y residuos. Los residuos discretos no sustituyen
la convergencia respecto a resolución y radio.

Usa `mode_report` para identificar una componente y `extract_mode` para obtener su
[autovector complejo y sus coeficientes radiales](spectral-stability/index.md#mode-components-and-eigenvectors).
Para la [comparación por sectores y bandas](spectral-stability/index.md#comparing-mode-reports),
`compare_mode_reports` completa la última familia y llama a `match_eigenvalues`
para asignar sus miembros. `mode_report` devuelve `absolute_residual` y
`scaled_residual`. El umbral `residual_tol` solo se aplica al segundo.

<a id="advanced-models"></a>

### Contrato de modelos iniciales

<!-- api-reference:models -->

`ModelDefinition` describe constructores, esquemas y validación. El registro
`MODEL_DEFINITIONS` es un diccionario, no una función adicional; su papel y un
ejemplo completo están en el [tutorial de modelos](code-guide/tutorials/new-model.md).
Añadir condiciones iniciales no añade una ecuación de evolución.

<a id="advanced-gravity"></a>

### Fronteras gravitatorias

<!-- api-reference:gravity -->

`GravityGrid`, `PotentialSolver.solve` y `build_potential_solver` describen
geometría, propiedad de arrays y selección. El
[tutorial de fronteras](code-guide/tutorials/new-gravity-boundary.md) explica el
registro `SOLVERS` y los cambios de validación. Elegir frontera gravitatoria
no cambia las FFT periódicas de la cinética.

<a id="advanced-integrators"></a>

### Integración temporal

<!-- api-reference:integrators -->

`run_evolution`, `PKP`, `evolve` de absorción y `absorbing_step` describen selección
y pasos. `EvolutionState`, `EvolutionGrids`, `IntegratorParameters` y `TimePlan`
describen sus entradas. Consulta el
[tutorial de integradores](code-guide/tutorials/new-integrator.md), el
[pipeline de evolución](code-guide/evolution.md) y el
[tutorial de absorción](code-guide/tutorials/new-absorber-profile.md).
No hay un selector general de integradores; el resultado `(rho, phi)` no es el
resultado de `evolve` de alto nivel, y `EvolutionState` no contiene el estado final.

<a id="advanced-angular-momentum"></a>

### Momento angular

<!-- api-reference:angular-momentum -->

Consulta la [detección de campos y el convenio de espín](temporal-evolution/index.md#angular-momentum) antes de interpretar una terna de amplitudes.

<a id="advanced-functionals"></a>

### Funcionales de energía radial

<!-- api-reference:functionals -->

`energEng`, `Tf`, `Ff` y `EnFuncion` distinguen autovalor del fondo, funcionales
cinético/cuártico e identidad de energía estacionaria. Consulta la
[teoría de fondos](theory/background-solutions.md) y la
[guía de normalización](theory/conventions.md). No convierten automáticamente
a energía de evolución ni a unidades físicas.
