<a id="api-boundaries-and-compatibility-policy"></a>

# Límites de API y política de compatibilidad

[English](../api-policy.md) · **Español**

Actualización del 21 de diciembre de 2026 para `2.0.0`, incluida la
corrección de masa. El [inventario (referencia compartida, EN)](../api-inventory.md) registra cada definición,
fuente, exportación, consumidor estático y decisión. Esta política guía uso y limpieza.

<a id="levels-of-use"></a>

## Niveles de uso

| Nivel | Uso | Mantenimiento |
| --- | --- | --- |
| **Public** | Configuración, composición, recursos, lectura común y cantidades seleccionadas | Conservar contrato; correcciones incompatibles requieren migración y prueba científica. |
| **Advanced** | Solvers, integradores, builders, diagnósticos, investigación y gráficos directos | Entradas para especialistas con formas, convenciones y ciclo explícitos; menos aisladas de cambios internos que `evolve`. Cambios de firma requieren migración. |
| **Internal** | Coordinación, validación, FFT, programación de escritores y auxiliares | Implementación del paquete. Notebooks nuevos deben usar Public/Advanced. Servicios ya exportados siguen accesibles hasta migración explícita. |
| **Candidato a deprecación** | Propuesta de limpieza independiente del nivel | No es retirada activa. Documenta sustitución, migra consumidores y elige versión antes de borrar o advertir. |

La versión es candidata: Public indica contrato a preservar, no garantía retroactiva
de argumentos idénticos en versiones anteriores. [Masa root/tools](migration.md#radial-mass-one-density-contract)
registra corrección. `__all__` indica exportaciones, no madurez/estabilidad.
Clasificar no elimina nombres, cambia firmas ni resultados.

Todos los paquetes declaran ahora `__all__`; la
[tabla generada](../api-inventory.md#exports-by-package) cuenta niveles por paquete.
La [migración de frecuencias](migration.md#frequency-analysis) detalla las funciones retiradas. Se retiraron ocho nombres accidentales
de dependencias en `visualization`; [migración](migration.md#explicit-package-exports)
documenta los imports directos que los sustituyen.

<a id="recommended-public-surface"></a>

## Superficie pública recomendada

Son 23 definiciones preferidas. Imports raíz son conveniencia; namespace propietario
aclara responsabilidad, con el mismo objeto.

| Responsabilidad | Símbolos y ubicación | Contrato |
| --- | --- | --- |
| Simulación | `evolution.evolve`, `EvolutionConfig` | Valida, prepara, evoluciona y guarda. Retorna `None`; lee salida. |
| Diagnósticos/salida | `observables.DiagnosticsConfig`, `io.OutputConfig` | Instancias completas; diccionarios parciales modifican claves presentes. |
| Composición | `models.Models` | Diccionarios de nombre a listas, composición ordenada y registro central. |
| Mallas | `core.RealGrid`, `KGrid` | Orden, coordenadas dispersas y normalización Fourier. |
| Masa | `observables.massVal` | Densidad sin cuadrado adicional; representación/dominio explícitos. |
| Recursos | `io.estimate_resources`, `ResourceEstimate` | Sin preparar campos/escribir; RAM estimada no es pico medido. |
| Selección | `io.SaveRule`, `All`, `Last`, `TimeRange`, `Final` | Geometría/variables/tiempo en calendario base, sin cambiar integración. |
| Lectura | `io.available_outputs`, `read_run_parameters`, `read_grid`, `read_output`, `align_outputs` | Archivos reales, selección previa, coordenadas/índices/tiempos y alineación compatible. |
| Promedios | `observables.angular_average`, `temporal_average` | Capas completas, centros/ventanas y tiempo físico. |
| Modos | `spectral.classify_modes` | `exp(lambda*t)`, residuos/tolerancias y flags superpuestos. |

Todos llevan prefijo `euskara.`:

```python
from euskara.evolution import evolve, EvolutionConfig
from euskara.io import OutputConfig, SaveRule, Final, read_output
from euskara.observables import DiagnosticsConfig, massVal
```

<a id="advanced-surface-by-workflow"></a>

## Superficie avanzada por workflow

No son retiradas programadas. El inventario enumera definiciones/consumidores.

| Workflow | Entradas | Conocimiento requerido |
| --- | --- | --- |
| Fondos | `system`, `systemMultifrequency`, `systemMultFreqTot`, `MultFreq_solveG2`, `MultFreq_solveG2_vO`, `profilesFromSolut` | Estado ODE, intervalos, representación; integrar corto no demuestra estado ligado. |
| Métodos de fondo | `backgrounds.solvers.shooting`, `fitting`, `collocation`, `BackgroundResult` | Diagnósticos por método, rama, datos en unidades radiales y [restricciones](workflows/background-fitting.md). |
| Shooting/fitting | `shoot`, `freq_shoot`, `freq_shoot2`, `identify`, `identify2`, `fitting`, `algebSyst`, `MatrizDXDu` | Eventos, máscaras, sensibilidades, campos activos y tolerancias. |
| Extensiones radiales | `mainExt`, `extend`, `sParam`, `Asy_uProf`, `Asy_sProf`, `Asy_sProf_v2`, `extend_Met1`, `extend_Met2` | Colas, frecuencias, masas, componentes y radio de unión. |
| Espectro | `cheb`, `cheb2`, `chevQuant`, `backgroundOper`, bloques, `MultMii`, `MultMij`, `spectrum`, `LamJval`, `match_eigenvalues`, `mode_report`, `extract_mode`, `compare_mode_reports`, `Organize`, `Reference_row`, `Organize_row`, `sep` | Fronteras, orden, escalas, conversión y convergencia. |
| Campos iniciales | Clases/builders de modelos, `add_gaussian`, `compute_sph_harm_grid`, `compute_polarization_vec`, `solitonProf` | Formas, componentes, normalización, interpolación/composición. |
| Integración | `PKP`, `absorbing_step`, `run_evolution`, contenedores y `TimePlan`; `integrators.absorbing.evolve` es ruta interna | Preparación, sincronización, buffers, tiempo obligatorio, escritores y balance. Prefiere coordinador. |
| Gravedad | `Upotential`, `GravityGrid`, `PotentialSolver`, `build_potential_solver` | Densidad total/componentes, gauge/frontera, solver reutilizable y FFT. |
| Observables | `Npar`, `Energ`, `Pi`, `Conserv`, `centpotetE`, `selfinterCondensateE`, `selfinterFieldE`, `kintE`, `energEng`, `Tf`, `Ff`, `EnFuncion` | Convenciones, estado sincronizado, volumen, pesos externos/propios y medidas radiales. |
| Análisis guardado | `io.analysis.discover_runs`, `select_run`, `iter_output`, `mass_history`; `postprocessing.radial_history`, `radial_profiles`, `core_history`, `signal_spectrum`, `probe_spectra`, `mode_sidebands`, `fit_growth`, `match_profiles`, `stability_report`, `remnant_candidates`, `identify_remnant`, `potential_offset`, `characterize_remnant`, `visualization.postprocessing.plot_remnant` | Cobertura real, memoria acotada, ausencia de historial, centros, muestreo/gauge. Entradas de módulo son intencionales. |
| Absorción | `AbsorptionTolerances`, `AbsorptionValidationWarning`, `assess_absorption` | Avisos, calibración y distinción balance/absorción suficiente. |
| Almacenamiento | `StoreSolution`, `data_Objgenerator`, `fdata_save`, `nameData`, `JoinFilesInOneZip`, `read_hdf5_diagnostics`, `JoinFilesInOneHDF5` directo | Esquemas, tiempos/contadores, fuentes y recuperación. |
| Gráficos | `plot_output`, `Visualization`, funciones/configuración | Geometría, figura/ejes, defaults globales y dependencias opcionales. |
| Auxiliares | `dtime`, `overlap`, `overlap_check`, `progressbar`, `update_simulation_parameters`, `update_parameters`, `dict_type`, kernels exportados | Semántica y requisitos numéricos; registro de modelos requiere su definición completa. |

<a id="internal-coordination"></a>

## Coordinación interna

Preparación de evolución, validación, planificación de escritores, backend FFT y
helpers privados son servicios internos aunque alguno se exporte. Usa los
recorridos para entenderlos, sin convertir su importabilidad en API general.
El inventario es la clasificación de cada definición.

<a id="compatibility-matrix"></a>

## Matriz de compatibilidad

| Interfaz | Decisión y sustitución |
| --- | --- |
| Raíz `PKP`, builders, kernels Numba | Conservar exports Advanced; preferir namespace propietario y `evolve` para runs. |
| `tools.massVal`, `tools.tools.massVal` | Conservar reexport sin fórmula duplicada; migrar llamadas de amplitud a densidad. |
| Diccionarios históricos de configuración | Admitidos; objetos tipados completos y diccionarios parciales fusionan distinto. |
| `model_parameters` | Interfaz principal vigente, no adaptador obsoleto. |
| `from_legacy`, `to_dict` | Conservar: usados por preparación, recursos, absorción y pruebas. Nombre no implica retirar. |
| `data_save`, `rules=None`, escritores clásicos | Ruta default activa. Conservar hasta unificación equivalente de calendarios, diagnósticos, formatos/recuperación. |
| Nombres antiguos `save_rho`, `save_plane_rho`, `save_line_rho` y variantes | Conservar lectura; canónicos `volume_rho`, `plane_xy_rho`, `line_x_rho`. No inventar orientaciones clásicas. |
| Archivos clásicos, `parameters.txt`, contador `t` | Conservar lectura admitida; preferir tiempo físico/índice/JSON/manifest. Reconstruir solo layouts comprobados; desconocido sigue desconocido. |
| Diagnósticos HDF5 esquema 1 | Conservar lector versionado; no promete encodings arbitrarios sin versión. |
| Diagnósticos NPZ y perfiles | Los datos numéricos se leen por defecto. Los objetos antiguos requieren `trusted=True`. Consulta [migración](migration.md#numeric-diagnostics). |
| `Upotential(obj=None)` y par FFT | Conservar retorno de tres valores sin obj, dos con obj. Preferir solver preparado en extensiones. |
| `pyfftwOpt` y overrides `pyfftw` | Simplificar solo con cobertura equivalente. Backend gravitatorio no controla todos los campos/FFT. |
| `Ji` | True se rechaza; sin sustituto implementado. No anunciarlo ni convertirlo silenciosamente a false. |
| Listas posicionales integradores/`num_steps` | Ya migradas a contenedores y `time_plan` en los módulos canónicos. |
| `remNul`/`t0` no nulo | Ya reemplazado/rechazado: máscara `active` y comienzo cero. |
| Notebooks archivados | Conservar procedencia; ejecutar copia migrada. Salida histórica no prueba ejecutabilidad actual. |

<a id="cleanup-candidates-and-completed-removals"></a>

## Candidatos de limpieza y eliminaciones completadas

Conteos excluyen reexports/auto-uso. Cero consumidores detectados no descarta externos.

| Pieza | Decisión | Antes de retirar |
| --- | --- | --- |
| Kernels inicializadores exportados | Posible API futura menor; conservar ahora | Inventariar usos y ofrecer builders equivalentes. |

El flujo de frecuencias usa `DiagnosticsConfig(Frequency=True)` para registrar
muestras complejas y `euskara.postprocessing.signal_spectrum` para analizarlas.
La [guía de migración](migration.md#frequency-analysis) explica el signo,
el diccionario de resultados y la retirada de los estimadores anteriores.

<a id="cleanup-review-and-priority"></a>

## Revisión y prioridad de limpieza

Se retiraron el helper de valor cercano sin consumidores y la ruta ZIP antigua
de multiprocesamiento. [Migración](migration.md#archive-consolidation) explica
el escritor canónico y la [búsqueda de valor cercano](migration.md#nearest-sampled-value).
Las [pruebas de almacenamiento](../../tests/test_save_data.py) cubren bytes,
nombres, duplicados, borrado de fuentes y recuperación tras fallos mediante
fixtures temporales, sin modificar resultados científicos.

VGF y los workflows de absorción usan imports canónicos. Se retiraron cuatro
rutas de módulo obsoletas y los atributos antiguos del dispatcher; consulta
[migración de imports](migration.md#evolution-integrator-imports).
Adaptadores de configuración, lectores históricos y
kernels exportados siguen admitidos. La limpieza de gráficos y lectores de parámetros se registra en
[migración](migration.md#run-parameters). Los candidatos restantes no tienen versión
de retirada ni aviso de deprecación asignados.

<a id="audit-closure-and-remaining-work"></a>

## Cierre de auditoría y trabajo pendiente

La auditoría local de documentación, contratos y compatibilidad queda cerrada
el 9 de octubre de 2026 para el árbol de trabajo `1.2.0rc1`. El
[informe fechado de cierre](../reports/documentation-code-audit-2026-10-07.md#cierre-final-y-pendientes--9-de-octubre-de-2026)
registra cambios, evidencias y límites; las secciones anteriores conservan los
hallazgos originales y los conteos intermedios de pruebas.

| Área | Resultado completado |
| --- | --- |
| Contratos científicos | Una integral de masa radial basada en densidad, integración trapezoidal operativa, convenciones de fase/normalización reconciliadas y pruebas analíticas. |
| Comprensión y extensión | Tres recorridos ejecutables de pipelines, contratos de funciones/arrays, registro central de modelos y recetas de extensión. |
| Documentación | Guías vigentes y manuales matemáticos conectados en inglés/español, fuentes TeX versionadas, instrucciones reproducibles de generación PDF y controles de desactualización. |
| Limpieza | Helpers sin uso y aliases de módulos revisados y retirados con migración; exports explícitos; reserva, comprobación de dimensiones radiales y creación de mallas compartidas. Los hilos conservan su orden anterior. |
| Validación | Ambos entornos FFT comprobados, contratos de advertencias explícitos y salidas de notebooks de investigación conservadas. Los conteos detallados pertenecen al informe fechado. |

La [matriz de compatibilidad](#compatibility-matrix) sigue vigente: se admiten
adaptadores de configuración, salida clásica, lectores históricos y kernels científicos avanzados. No hay otras retiradas programadas.
La ausencia de consumidores estáticos no demuestra que pueda romperse código externo.

Quedan fuera del cierre: convergencia física e investigación de la deriva de
momento en estudios; revisión de consumidores externos antes de retirar más API;
y decisiones de autoría, versión y publicación de la [guía de lanzamiento](releasing.md).
Las comprobaciones locales no certifican CI remoto ni publicación. La conciliación
matemática cubre los sectores implementados y documentados, no toda derivación ni
modelo físico arbitrario. Los cambios futuros deben mantener sincronizados ambos
idiomas, contratos numéricos y pruebas pertinentes.

<a id="rules-for-changes-and-maintenance"></a>

## Reglas de cambios y mantenimiento

Correcciones numéricas: cantidad, antes/después, consumidores y caso analítico.
Deprecación: sustituto completo/límites, aviso útil cuando corresponda, migración
y versión elegida. Import, argumentos y lectura se retiran por decisiones separadas.
Los cambios aplicados se registran en migración; las retiradas futuras propuestas
siguen sin fecha. No elimines solver ni cambies
convención física por conteo estático. Conserva lectura aunque retires escritor.

```bash
python scripts/audit_api_surface.py
python scripts/audit_api_surface.py --check
python scripts/check_markdown_links.py
```

Primer comando regenera; `--check` compara sin escribir. Cambios editoriales de
nivel se actualizan en script y política. Inventario indexa evidencias; [API](api.md)
explica uso y [migración](migration.md) usuarios existentes.
