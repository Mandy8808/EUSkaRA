<a id="architecture-and-simulation-flow"></a>

# Arquitectura y flujo de simulación

[English](../architecture.md) · **Español**

<a id="package-boundaries"></a>

## Límites del paquete

EUSkaRA reúne cuatro áreas de trabajo. La [guía de código](code-guide/index.md)
sigue llamadas/contratos y [extensión](code-guide/extensions.md).

| Namespace | Responsabilidad |
| --- | --- |
| `euskara.evolution` | Evolución 3D y potencial |
| `euskara.backgrounds` | Fondos radiales, shooting y perfiles |
| `euskara.spectral` | Perturbaciones lineales y autovalores |
| `euskara.postprocessing` | [Análisis de simulaciones guardadas](analysis.md#postprocessing) |

Son independientes:

```mermaid
flowchart LR
    Backgrounds[Construcción de fondos]
    Simulations[Simulación dinámica]
    Spectral[Estabilidad espectral]
    Shared[Observables y visualización compartidos]

    Backgrounds --> Shared
    Backgrounds -. perfiles interpolados .-> Spectral
    Spectral --> Shared
    Simulations --> Shared
    Simulations --> Processing[Posprocesamiento]
    Backgrounds -. perfil opcional .-> Simulations
```

Fondos separa shooting de fitting:

```mermaid
flowchart TD
    Equations[Ecuaciones del fondo]
    Shooting[Shooting]
    Profile[Perfil numérico]
    Fitting[Fitting]
    Final[Perfil corregido]

    Equations --> Shooting
    Shooting --> Profile
    Profile --> Fitting
    Fitting --> Final
```

Teoría/métodos: [fondos](theory/background-solutions.md),
[espectro](theory/spectral-method.md), [frontera](methods/boundary-value-method.md).
Corresponden respectivamente a arXiv 2412.06901, 2512.04376 y 2208.13221.
Servicios compartidos: `core` (mallas), `models` (iniciales), `observables`
(cantidades físicas), `io` (archivos), `visualization` (gráficos/videos).
No hay paquetes compatibles fuera de namespaces canónicos; importa esas fronteras.

<a id="evolution-pipeline"></a>

## Pipeline de evolución

`euskara.evolve`, también en `euskara.evolution`, coordina:

1. Validación/selección de modelos y diccionarios.
2. Mallas reales/Fourier con `gridlength`, `resol`.
3. Construcción de `psi` y `rho_i`.
4. Solver periódico/VGF reutilizable; `Upotential` suma densidades y gravedad central.
5. Dispatcher elige PKP o absorción; cinética Fourier y mismo solver gravitatorio.
6. Diagnósticos y guardado según configuración.

[Absorción (EN, estudio especializado)](../temporal-evolution/absorbing-boundaries.md) explica medios kicks y
balance. `potential.py` adapta; kernel periódico solo en `gravity/periodic.py`;
VGF en `gravity/vgf.py` usa FFT común para preparación/actualización. Reutiliza
solver en ambos integradores. Consulta [ciclo FFT (EN, estudio especializado)](../temporal-evolution/gravity-solvers.md#how-upotential-connects-to-gravity).
Modelos, mallas y diagnósticos pueden llamarse independientemente.

<a id="evolution-organization"></a>

### Organización de evolución

```text
evolution/
├── evolve.py                  run preparation and coordination
├── config.py                  evolution configuration and validation
├── fft_backend.py             shared real/complex FFT preparation
├── diagnostics.py             shared sample diagnostic selection and calculation
├── output.py                  shared sample writing and successful finalization
├── preparation/               resolve inputs before numerical preparation
│   ├── configuration.py        combine and validate both configuration interfaces
│   ├── time_plan.py            named timestep, step count and base save cadence
│   ├── initial_conditions.py   model fields and spatial/Fourier grids
│   ├── gravity.py              reusable solver and initial total potential
│   ├── absorption.py           damping, initial masses and unopened history
│   └── output.py               schedule validation and writer initialization
├── absorber.py                damping profiles and application
├── potential.py               total density and potential adapter
├── integrators/               ways to advance the field in time
│   ├── grids.py               named radial and Fourier grid references
│   ├── state.py               named initial wavefunction, density and potential
│   ├── parameters.py          named non-temporal integrator settings
│   ├── dispatcher.py          choose the integration route
│   ├── pkp.py                 conservative PKP, combined half-kicks
│   └── absorbing.py           symmetric or post-step damping
└── gravity/                   ways to calculate self-gravity
    ├── factory.py             choose the potential solver
    ├── periodic.py            periodic Poisson
    └── vgf.py                 isolated VGF
```

`resolve_configuration` combina defaults y ambas interfaces, devolviendo
`ResolvedConfiguration` con diccionarios y `OutputConfig` validado.
`evolve.py` coordina. `prepare_time_plan` devuelve `TimePlan(dt,num_steps,save_every)`
con `dtime`; dispatcher exige ese keyword en ambas rutas. `IntegratorParameters`
reemplaza lista `param`; `EvolutionState` reemplaza `fields` y mantiene referencias.
No sincroniza estado final; retorno bajo nivel sigue `(rho,phi)`. `EvolutionGrids`
reemplaza `distDat`, sin copiar/recalcular. PKP conserva alias local `ht` en NumExpr.

`prepare_initial_conditions` devuelve `InitialConditions` con onda, densidades,
coordenadas y mallas. Validación/construcción de modelos permanece en coordinador.
`prepare_gravity` devuelve `PreparedGravity(solver,state)`; el coordinador registra
método/backend. Preparación ensambla; algoritmos quedan en `gravity/`.
`prepare_absorption` devuelve operador, masas y contexto aún sin abrir en
`PreparedAbsorption`. Valida sin archivos; coordinador abre tras reservar salida
y cierra al finalizar. Desactivado, contexto nulo. Perfiles en `absorber.py`;
pasos en `integrators/absorbing.py`.
`prepare_output` valida sin escribir. `initialize_writers` abre solo dentro de
reserva tras metadata. Escritura inicial/evolucionada compartida en `output.py`;
coordinador aporta coordenadas iniciales.

Cualquier integrador puede usar gravedad periódica/aislada. `absorber.py` aplica
amortiguación, no es integrador independiente. Las implementaciones viven en
`integrators/`; se retiraron los módulos raíz de compatibilidad. Usa las rutas
canónicas de [migración](migration.md#evolution-integrator-imports).

<a id="model-registry"></a>

## Registro de modelos

[registry.py](../../euskara/models/registry.py) reúne constructor, tipos, validador,
claves tempranas y restricciones opcionales de evolución por `ModelDefinition`.
`Models` compone, `validate_models` valida contribuciones y
`validate_model_evolution` restricciones sin ramas por nombre. `dict_type` copia
esquema; mapa anterior se deriva al importar. Consulta [extensión](code-guide/extensions.md#add-an-initial-model).

| Nombre | Uso |
| --- | --- |
| `soliton` | Perfil radial |
| `gaussian_function` | Contribuciones Gaussianas |
| `ell_boson` | Multipletes escalares de estrellas ℓ-bosón |
| `proca` | Configuraciones/polarizaciones Proca |

Se aplican en orden suministrado; permite fondo y perturbaciones.

<a id="output-flow"></a>

## Flujo de salida

Default NPZ bajo `address` (`Data` por defecto), parámetros y selección `data_save`
de campos/planos/líneas/energías. HDF5 con h5py. Mantén salidas fuera de fuentes
versionadas, conservando parámetros. Gráficos de fondos y defaults Matplotlib
pertenecen a visualización.

`compute_sample_diagnostics` recibe estado sincronizado/planes y devuelve valores
ordenados para clásico y diccionario para selectivo. PKP cierra pendiente antes;
masa y tiempos siguen en integradores. `save_sample` escribe; `finalize_output`
consolida solo con éxito, conservando parciales en fallos. Diagnóstico inicial
usa NumPy sin planes de onda; evolución reutiliza planes preparados.
`fft_backend.py` centraliza resolución, planes reales, `RealFFT`, `ComplexFFT`.
Onda transforma `(1,2,3)`; potencial `(0,1,2)` con forma inversa explícita.
Periódico conserva preparación perezosa/aritmética NumExpr. VGF mantiene temporal
4N ESTIMATE y planes 2N persistentes. Los solvers importan directamente
`evolution.fft_backend`. Los flags de los integradores canónicos permanecen
y la preparación se comparte.
