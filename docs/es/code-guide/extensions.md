<a id="extending-a-pipeline"></a>

# Extender un pipeline

[English](../../code-guide/extensions.md) · **Español**

[Guía de código](index.md) · [Comprobaciones de desarrollo](../development.md)

Empieza por la etapa responsable del comportamiento nuevo. Una medición suele
pertenecer a observables/análisis; un campo inicial distinto, a modelos. Un
nuevo término físico de evolución puede exigir cambiar integración y energía,
además del constructor inicial.

Los modelos iniciales comparten un registro. Diagnósticos, almacenamiento y
estimaciones de recursos todavía mantienen listas propias de nombres admitidos.
Añadir un modelo no añade automáticamente observables, términos dinámicos ni formatos.

<a id="add-an-initial-model"></a>

## Añadir un modelo inicial

1. Implementa el modelo en `euskara/models/`, siguiendo [Gaussianas](../../../euskara/models/gaussiana_model.py)
   para campos analíticos o [solitones](../../../euskara/models/soliton_model.py)
   para perfiles muestreados. El constructor recibe el diccionario agregado por
   `update_parameters`, no la lista original: cada valor es una lista de contribuciones.
2. Implementa `apply(field_components,parameters_simulation,grid_data=None,psi=None)
   -> (grid_data,psi,rho_i)`. Sin las dos entradas opcionales, crea malla centrada
   en celdas y onda. Con ambas, reutiliza coordenadas y suma al campo existente.
   Rechaza recibir solo una. Devuelve densidad de la onda completa, con interferencia
   dentro de componentes. Consulta [arreglos](evolution.md).
3. Añade una `ModelDefinition` en `MODEL_DEFINITIONS` de
   [registry.py](../../../euskara/models/registry.py): constructor, `parameter_types`,
   `validate_configuration` y, si corresponde, `required_parameters` y
   `validate_evolution`. Usa nombre canónico en minúsculas. `Models`, `dict_type`
   y la validación consultan esa definición sin nuevas ramas por nombre.
4. El validador recibe `(config,components,prefix)`, donde `config` es una
   contribución original. Comprueba finitud, formas, componentes y restricciones
   científicas antes de asignar campos. `parameter_types` controla claves/tipos
   al agregar. `required_parameters` comprueba completitud al construir `Models`,
   antes de conocer componentes. Los constructores radiales conservan aceptación
   histórica de entradas parciales; `evolve` valida completamente antes de asignar.
   `Models.call_model` directo depende de comprobaciones del builder; usa
   `validate_models` para entradas externas en esa ruta avanzada.
5. `validate_evolution(settings)` recibe configuración resuelta. Declara aquí
   restricciones de run, por ejemplo `Plim < rmax` con superposición radial.
   Un modelo analítico nuevo no hereda requisitos radiales por tener nombre nuevo.
6. Verifica contribución aislada y composición: componentes, identidad de densidad,
   finitud, reutilización de malla, rechazo antes de crear salida y un run corto.
   Consulta [pruebas Gaussianas](../../../tests/test_gaussian_configuration.py),
   [workflows científicos](../../../tests/test_scientific_workflows.py) y
   [registro](../../../tests/test_model_registry.py): modelo analítico añadido con
   una definición, composición en ambos órdenes, validadores y evolución completa.

`ModelDefinition` y `MODEL_DEFINITIONS` son exportaciones avanzadas de
`euskara.models`. Añade la definición en fuente y reinicia/reimporta; no cambies
modelos en caliente durante la simulación. El diccionario histórico
`models.models.MODEL_REGISTRY` se deriva al importar y permite sustituir
constructores conocidos; no registra por sí solo un esquema completo.
`dict_type` devuelve una copia para evitar modificar accidentalmente el esquema.
Una perturbación aditiva solo cambia condiciones iniciales; una interacción
no lineal también necesita actualización temporal y observables.

<a id="shared-allocation-and-radial-shape-checks"></a>

### Reserva compartida y comprobación de dimensiones radiales

Las cuatro clases de modelos incorporadas delegan la reserva de campos vacíos en
[ayudas internas de inicialización](../../../euskara/models/_initialization.py).
Sus métodos `initialize_wavefunction` conservan la selección del backend: NumPy
reserva arrays ordinarios y pyFFTW, arrays alineados. El campo auxiliar tiene
forma `(N,N,N)`; con C componentes, `(C,N,N,N)`. Cada llamada devuelve un buffer
nuevo de ceros `complex128`. Un modelo propio puede implementar el mismo contrato
sin heredar una clase base ni importar estas ayudas internas.

Las tres clases radiales comparten también la comprobación de longitudes de los
vectores de contribuciones. Esa comprobación acepta mappings parciales en llamadas
directas; no sustituye la validación completa y científica del registro. Las
restricciones angulares, de polarización y solapamiento siguen en sus respectivas
implementaciones. Las [pruebas de reserva](../../../tests/test_model_initialization.py)
protegen el fallback, la alineación, la independencia de buffers y los errores
por dimensiones de las llamadas directas.

<a id="grid-reuse-and-thread-configuration"></a>

### Reutilización de malla y configuración de hilos

Para un campo nuevo, los cuatro modelos incorporados usan la misma ayuda interna
`create_grid_and_wavefunction`: `RealGrid` crea coordenadas dispersas centradas
en celdas y el array completo de radios; después el modelo reserva su onda con
componentes. Los defaults y claves obligatorias de simulación siguen siendo
responsabilidad del llamador. Esta ayuda no selecciona backend ni configura hilos.

Al componer modelos, `apply` debe reutilizar tanto `grid_data` como `psi`;
proporcionar solo uno se rechaza antes de reservar memoria o cambiar hilos.
La reutilización puede reservar un buffer radial auxiliar. Las contribuciones
se suman a la onda existente y la densidad se recalcula desde la amplitud completa,
incluyendo interferencia. Las [pruebas de malla](../../../tests/test_model_initialization.py)
comprueban coordenadas, identidad de objetos, ausencia de reserva de otra onda
con componentes, malla sin modificaciones y densidad combinada en los cuatro modelos.

La configuración de hilos conserva su orden anterior. El `apply` gaussiano
configura NumExpr y Numba antes de construir malla/campo, con un hilo por defecto.
Los métodos de adición radiales configuran Numba antes de sus kernels; el `apply`
radial configura NumExpr después de la adición, antes de calcular la densidad
final. Estos setters cambian el estado de hilos de las bibliotecas y no lo
restauran. Moverlos todos a la preparación de malla cambiaría las llamadas directas,
por lo que permanecen en sus métodos responsables. Un modelo nuevo debe indicar
explícitamente su comportamiento respecto a los hilos.

<a id="numba-input-boundary"></a>

### Preparación de entradas para Numba

Los builders de perfiles muestreados (`build_soliton`, `build_ell`, `build_proca`)
aceptan secuencias de Python o arrays NumPy para el centro y el perfil radial.
Aplican `np.asarray` antes de llamar a Numba, conservando los tipos de los arrays
existentes y evitando compilar listas reflejadas, cuyo soporte está obsoleto.
Sigue este criterio al añadir un modelo compilado: prepara arrays en el builder
Python, fuera de los bucles paralelos. Los kernels avanzados esperan arrays NumPy
para estas entradas; sus firmas y fórmulas numéricas no cambian.

Las [pruebas de entradas](../../../tests/test_model_kernel_inputs.py) comparan
listas y arrays con un campo analítico con corte, escala, velocidad y fase,
y tratan las advertencias de obsolescencia pendiente de Numba como errores.

<a id="add-an-observable-or-diagnostic"></a>

## Añadir un observable o diagnóstico

Para datos guardados, implementa primero una función pura en observables o
análisis. Especifica ejes, unidades, forma de salida, coordenadas y si recibe
amplitud o densidad. Expón el [nivel API](../api-policy.md) apropiado y muestra
un ejemplo. Esta ruta no exige cambiar integración ni almacenamiento.

Para registrar una cantidad durante evolución, conecta también:

| Consumidor | Cambio requerido |
| --- | --- |
| [DiagnosticsConfig](../../../euskara/observables/config.py) | Flag validado, conservando defaults anteriores. |
| [Conserv](../../../euskara/observables/simulation_conserv_quant.py) | Cálculo, contexto, forma numérica y orden de componentes. |
| [compute_sample_diagnostics](../../../euskara/evolution/diagnostics.py) | Mantener valores clásicos ordenados y valores programados con nombre; usar estado sincronizado y planes FFT. |
| [SaveRule](../../../euskara/io/schedule.py), [OutputSchedule](../../../euskara/io/selected_output.py) | Ampliar nombres permitidos y selección; el diagnóstico de una regla debe estar habilitado. |
| [save_data.py](../../../euskara/io/save_data.py) | Nombres aceptados y codificación `_diagnostic_datasets` en NPZ/HDF5. |
| [reading.py](../../../euskara/io/reading.py) | Nombres numéricos estables y compatibilidad de lectura histórica. |
| [planning.py](../../../euskara/io/planning.py) | Bytes por muestra y arreglos de trabajo adicionales. |

Verifica muestra inicial y evolucionadas, salida clásica/selectiva, NPZ/HDF5,
comportamiento desactivado y cadencia independiente. Usa un caso analítico
independiente. Las [pruebas de momento angular](../../../tests/test_angular_momentum.py)
cubren estas rutas y comprueban que `Pi` y `Ji` compartan la FFT.

<a id="add-an-output-or-geometry"></a>

## Añadir una salida o geometría

Para campos existentes, prefiere `SaveRule`: `volume`, `plane` y `line` admiten
`rho`, `psi`, `phi`, selección temporal y todas las orientaciones cartesianas.
Consulta [salida selectiva](../selective-output.md).

Un campo derivado exige validación, selección en `OutputSchedule.save`, metadata
de ejes/coordenadas, estimación de bytes y lector. Una geometría nueva necesita
semántica de cortes/coordenadas. Otro formato necesita ciclo de escritura,
consolidación, recuperación y despacho de lectura; añadir una cadena a
`OutputConfig` es insuficiente. Conserva índices y tiempo físico. Verifica
ida/vuelta con valores conocidos y recuperación de escritura interrumpida.
Mantén lectores antiguos aunque se retire su escritor.

<a id="add-a-gravity-solver-or-stepping-method"></a>

## Añadir gravedad o un método temporal

Sigue [PotentialSolver](../../../euskara/evolution/gravity/base.py): `solve(rho)`
recibe densidad total real `(N,N,N)` y devuelve potencial float64 propio de igual
forma para `laplacian(phi)=4*pi*rho`. Reutiliza preparación y planes; no es
seguro compartir la instancia entre hilos. `Upotential` añade potencial externo.

Registra frontera/método en [factory.py](../../../euskara/evolution/gravity/factory.py),
define `auto` si corresponde y revisa validación, recursos y procedencia.
Compara con referencia independiente de igual frontera y ambas rutas de integración.
Consulta [pruebas gravitatorias](../../../tests/test_gravity_solvers.py).

Un integrador va en `evolution/integrators/`. Sigue entradas del dispatcher:
`EvolutionState`, `EvolutionGrids`, `IntegratorParameters`, `TimePlan`, solver
y escritores preparados. Añade selección/validación explícita; actualmente se
selecciona por absorción. Conserva sincronización completa antes de diagnósticos,
tiempos físicos, finalización correcta y recuperación. Comprueba fases con onda
plana y potencial constante, después orden de convergencia. Consulta
[pruebas de fase](../../../tests/test_evolution_phase_convention.py).

<a id="extend-radial-or-spectral-equations"></a>

## Extender ecuaciones radiales o espectrales

Define orden del estado, límites regulares, parámetros centrales y residuos de
frontera. Añade eventos, shooting y sensibilidades si habrá fitting.
El muestreador llama directamente a `systemMultifrequency`; no es adaptador
genérico para cualquier RHS. Otra ecuación puede necesitar muestreador propio
o una generalización diseñada. Explicita amplitudes físicas/reducidas.

Para otra polarización, añade bloques en [blocks.py](../../../euskara/spectral/blocks.py),
validación, selección, `extras` y patrón de colocación en
[eigensolver.py](../../../euskara/spectral/eigensolver.py). El ensamblaje supone tres
pares de sectores y tamaño `6*(N-1)`; otro número exige cambiar el contrato.
Comprueba dimensiones, límite independiente resoluble, alineación de autovectores
con residuos y convergencia de resolución/dominio antes de conclusiones físicas.

<a id="finish-the-integration"></a>

## Completar la integración

Documenta entradas/retornos y un consumidor mínimo. Actualiza el recorrido,
selecciona exportaciones según política API y regenera referencias:

```bash
python scripts/generate_package_map.py
python scripts/audit_api_surface.py
python scripts/generate_package_map.py --check
python scripts/audit_api_surface.py --check
python scripts/check_markdown_links.py
python scripts/run_code_guide.py
```

Ejecuta pruebas de la etapa y verificaciones requeridas. Cambios de significado
numérico o esquemas guardados necesitan migración. Los candidatos legacy siguen
disponibles hasta migrar consumidores; consulta inventario antes de retirar nombres.

## Tutoriales prácticos de extensión

- [Modelo inicial](tutorials/new-model.md).
- [Integrador temporal](tutorials/new-integrator.md).
- [Frontera gravitatoria](tutorials/new-gravity-boundary.md).
- [Perfil absorbente](tutorials/new-absorber-profile.md).
