<a id="public-api-guide"></a>

# Guía de API pública

[English](../api.md) · **Español**

Para construir perfiles, consulta [disparo, ajuste y colocación](workflows/background-fitting.md) con amplitudes, números de partículas o condiciones mixtas.

Consulta [límites y compatibilidad](api-policy.md) para distinguir entradas
recomendadas, avanzadas e internas. El [inventario (referencia compartida, EN)](../api-inventory.md) lista
funciones/clases, exportaciones y consumidores. Que un nombre esté exportado
no determina su nivel de soporte. Hay entradas en raíz, namespaces y módulos.

```python
from euskara.evolution import evolve
from euskara.evolution import EvolutionConfig
from euskara.io import OutputConfig
from euskara.observables import DiagnosticsConfig
from euskara.backgrounds import system
from euskara.core import RealGrid
from euskara.observables import massVal
```

<a id="choosing-an-import"></a>

## Elegir un import

Elige según la responsabilidad y la preparación requerida:

| Nivel | Uso | Ejemplos |
| --- | --- | --- |
| Public | Configurar ejecuciones, componer modelos, leer resultados y calcular cantidades seleccionadas | `evolution.evolve`, `models.Models`, `io.read_output`, `observables.massVal`, `spectral.classify_modes` |
| Advanced | Usar directamente solvers científicos, builders, integradores preparados o gráficos | `backgrounds.system`, `spectral.spectrum`, `models.build_soliton`, `evolution.integrators.PKP`, `visualization.imagshow2D` |
| Internal | Coordinar preparación, buffers y ciclo de salida | `evolution.preparation.prepare_initial_conditions`, `evolution.preparation.prepare_output` |

Los ejemplos llevan prefijo `euskara.`. Los métodos avanzados siguen admitidos;
el consumidor aporta formas, convenciones y ciclo descritos en la
[guía de código](code-guide/index.md). La preparación interna sigue exportada
para coordinación y pruebas existentes; usa `evolve` para una ejecución completa.

La raíz declara 87 nombres que incluyen 22 funciones o clases Public, 56 Advanced,
ocho espacios de nombres y metadatos de versión. Para analizar salidas usa
[`euskara.postprocessing`](analysis.md#postprocessing). Para clasificar modos usa
`classify_modes` en `euskara.spectral`. La
[tabla de exports](../api-inventory.md#exports-by-package) registra los 15
paquetes. Todos declaran `__all__` explícitamente; los 21 auxiliares gráficos son
funciones/clases de EUSkaRA, sin reexportar NumPy o Matplotlib. Importa esas
bibliotecas directamente según [migración](migration.md#explicit-package-exports).

<a id="running-a-simulation"></a>

## Ejecutar una simulación

### `euskara.evolve`

```python
euskara.evolve(
    model_parameters,
    field_components=1,
    salva_data_update=None,
    simulation_parameters_update=None,
    comp_conserv_update=None,
    evolution_config=None,
    output_config=None,
    diagnostics_config=None,
    info=False,
)
```

`model_parameters` asocia nombre a lista de diccionarios. Ejemplo Gaussiano:

```python
import euskara

model_parameters = {
    "gaussian_function": [{
        "positions_gaussiana": [0.0, 0.0, 0.0],
        "amplitude": 1.0,
        "sigma": [1.0, 1.0, 1.0],
    }]
}

euskara.evolve(
    model_parameters,
    simulation_parameters_update={
        "gridlength": 4.0,
        "resol": 64,
        "tmax": 0.5,
    },
    salva_data_update={
        "address": "runs/local/gaussian_run",
        "save_number": 5,
    },
)
```

Para código nuevo, la configuración tipada valida al construir:

```python
evolution = EvolutionConfig(gridlength=4.0, resol=64, tmax=0.5)
output = OutputConfig(address="runs/local/gaussian_run", save_number=5)
diagnostics = DiagnosticsConfig(Numb_Part=True, Energ=True)
euskara.evolve(model_parameters, evolution_config=evolution,
               output_config=output, diagnostics_config=diagnostics)
```

Las configuraciones canónicas prevalecen sobre los diccionarios correspondientes
`simulation_parameters_update`, `salva_data_update`, `comp_conserv_update`,
que siguen admitidos. `to_dict()` y `from_legacy()` conectan dataclasses y kernels.
Opciones principales: `lambda_value`, `num_threads`, `gridlength`, `resol`,
`step_factor`, `t0`, `tmax`, `rmax`, `Plim`, `cmass`, `plott0`, `Boverlap`,
`methodEnerg`. Defaults en `EvolutionConfig`, `OutputConfig`, `DiagnosticsConfig`;
el resolver los combina con entradas. Consulta [reglas de fusión](migration.md).

<a id="initial-models"></a>

## Modelos iniciales

`euskara.Models` valida y compone configuraciones:

```python
models = euskara.Models(
    gaussian_function=[{
        "positions_gaussiana": [0.0, 0.0, 0.0],
        "amplitude": 1.0,
        "sigma": [1.0, 1.0, 1.0],
    }]
)
grid_data, (psi, rho_i) = models.call_model(
    field_components=1,
    parameters_simulation={"gridlength": 4.0, "resol": 32},
)
```

Builders directos `build_soliton`, `build_ell`, `build_proca`, `build_1d_gaussian`
están disponibles para especialistas. Prefiere el registro para validación uniforme.
Los modelos se definen una vez en `euskara.models.registry.MODEL_DEFINITIONS`
con `ModelDefinition`, exportada también por `euskara.models`. Esquema y
validadores alimentan composición y comprobaciones previas a asignación.
Consulta [añadir modelos](code-guide/extensions.md#add-an-initial-model).

<a id="radial-mass"></a>

## Masa radial

`massVal(r,sigtot,gamma=0,fac=4*np.pi,kind="quadratic",fill_value="extrapolate",
integrationMetho="quad")` integra **densidad**, no amplitud. Todos los imports
comparten implementación. Pasa `np.abs(s)**2`, o suma de módulos cuadrados de
componentes independientes. Métodos: `quad`, `simpson`, `trapezoid`/`trapz`.
Consulta [convenciones](stationary-solutions/index.md#physical-quantities-definition-and-calculation)
y [corrección incompatible root/tools](migration.md#radial-mass-one-density-contract).

<a id="grids-potentials-and-diagnostics"></a>

## Mallas, potencial y diagnósticos

- `RealGrid(gridlength=10,resol=128)`: coordenadas espaciales.
- `KGrid(gridlength=10,resol=128,realspace=False)`: datos Fourier.
- `Upotential(...)`: potencial Poisson.
- `euskara.evolution.gravity.build_potential_solver(...)`: [solver preparado (EN, estudio especializado)](../temporal-evolution/gravity-solvers.md).
- `Npar(psi,Vcell)`: número de partículas.
- `Energ(...)` y auxiliares: energía.
- `DiagnosticsConfig(Frequency=True)` registra las muestras complejas.
  [`euskara.postprocessing.signal_spectrum`](analysis.md#frequency-probes)
  analiza cada componente con sus tiempos guardados.

El [recorrido de evolución](code-guide/evolution.md) precisa formas, unidades,
referencias, muestreo y salida; [fondos](code-guide/backgrounds.md) y
[espectro](code-guide/spectral.md) cubren los demás pipelines. Lee contratos antes
de usar configuraciones completas de investigación.

VGF: `EvolutionConfig(potential_boundary="isolated",potential_solver="vgf",
potential_backend="auto")`; gravedad periódica es default. `auto` usa pyFFTW
si existe, NumPy si no, en preparación y actualizaciones. `Upotential` recibe
solver por `obj` o tuplas históricas FFT: retorna `(phi,rho,fft_objects)` con
`obj=None`, `(phi,rho)` en caso contrario. Ambas rutas periódicas usan el mismo
kernel. Consulta [contratos gravitatorios (EN, estudio especializado)](../temporal-evolution/gravity-solvers.md).

<a id="background-workflow"></a>

## Workflow de fondos

`BackgroundResult.to_profile()` reconstruye las amplitudes físicas y `export_profile(path)` guarda una configuración numérica. `euskara.backgrounds.load_profile` devuelve un `RadialProfile` en unidades de evolución por defecto. Consulta la [guía de empalme y exportación](workflows/background-fitting.md).

`euskara.backgrounds` ofrece `system`, `systemMultifrequency`, `systemMultFreqTot`,
`shoot`, `freq_shoot`, `profilesFromSolut`. Chebyshev y operadores pertenecen a
`euskara.spectral`; `energEng` y `massVal` a `euskara.observables`.
Módulos canónicos: `.systems`, `.solvers`, `.shooting`, `.asymptotics`, `.initial_data`, `.profiles`, `.fitting`.

```python
from euskara.backgrounds import system
system(...)
```

Es una API más baja que `evolve`; consulta notebook/docstring para elegir solver.
`fitting(...,active=None)` corrige el sistema completo. Para campos idénticamente
nulos, proporciona máscara booleana en orden de incógnitas/ecuaciones, por ejemplo
`active=[True,True,False]`. `algebSyst(arg,active=None,info=False)` solo enmascara
la corrección lineal, pone incógnitas inactivas a cero y conserva estado aumentado.
Consulta [fitting](workflows/background-fitting.md) y [migración](migration.md).
Gráficos espectrales: `euskara.visualization.spectral_plot`.

<a id="background-plotting"></a>

### Gráficos de fondos

`plotUsingPerf`, `plotUsingDiscSol`, `plotUsingSol`, `plotPerf` reciben perfiles
discretos o `solve_ivp`. Devuelven figura/ejes, salvo `plotUsingPerf`, que devuelve
ejes. Defaults en `euskara.visualization.configuration`.

<a id="reading-hdf5-diagnostics"></a>

### Leer diagnósticos HDF5

`euskara.io.read_hdf5_diagnostics(path)` lee esquema 1 y retorna
`{snapshot_index:{quantity_name:value}}` en orden numérico.
`StoreSolution(...,diagnostic_names=...)` y `data_Objgenerator(...,comp_conserv=...)`
permiten escritura con nombre; `evolve` proporciona metadata. Consulta
[HDF5](simulations.md#hdf5-diagnostics).

<a id="run-validation-and-timing"></a>

### Validación y tiempos

`evolve` valida configuración fusionada y campos antes de crear salida. `t0=0`;
`tmax` es duración. `OutputConfig(copy_profiles=False)` controla copias.
`StoreSolution.save_file(data,ti,physical_time=None)` y
`fdata_save(...,physical_time=None)` separan tiempos de contadores.

<a id="output-by-variable-geometry-and-time"></a>

## Salida por variable, geometría y tiempo

Consulta [salida selectiva](selective-output.md): reglas, selecciones temporales,
diagnósticos, planos/ejes y coordenadas.

<a id="angular-and-temporal-averages"></a>

## Promedios angulares y temporales

Consulta [promedios](radial-averages.md): funciones, cálculo y volúmenes con tiempo físico.

<a id="resource-planning-and-common-readers"></a>

## Recursos y lectores comunes

Consulta [planificación](output-planning.md): `estimate_resources`, presupuestos,
protección de resultados y lectura clásica/selectiva NPZ/HDF5.

## Referencia desde el código

Consulta la [referencia API generada](reference-api.md) para ver firmas, valores predeterminados, docstrings y enlaces al código.

Para un multiplete escalar sin autointeracción, consulta [fondos ℓ-bosón y sus tres normalizaciones](workflows/background-fitting.md#ell-boson-backgrounds).

[Espectro por paridad](spectral-stability/index.md#ell-boson-spectrum) con `spectral.ell_boson_channels`, `spectral.ell_boson_spectrum` y `spectral.EllBosonSpectrum`.
