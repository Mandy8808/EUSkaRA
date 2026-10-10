<a id="evolution-pipeline-configuration-to-saved-results"></a>

# Pipeline de evolución: configuración a resultados guardados

[English](../../code-guide/evolution.md) · **Español**

[Guía de código](index.md) · [Evolución temporal](../temporal-evolution/index.md)

`evolve` coordina preparación, integración y almacenamiento. Empieza por
[evolve.py](../../../euskera/evolution/evolve.py) y sigue las funciones de preparación;
sus contenedores nombran los datos enviados a los integradores. `evolve` retorna
`None`. La salida guardada es el resultado público de un run.

```mermaid
flowchart TD
    C[Modelos y tres objetos de configuración] --> V[validate_models y Models]
    V --> R[resolve_configuration]
    R --> T[prepare_time_plan y prepare_output]
    T --> P[Comprobar recursos y destino]
    P --> I[prepare_initial_conditions]
    I --> A[prepare_absorption]
    A --> G[prepare_gravity]
    G --> D[Diagnósticos iniciales y finitud]
    D --> O[Reservar salida y escribir metadata]
    O --> Z[Inicializar escritores y guardar muestra cero]
    Z --> E[run_evolution]
    E --> K[PKP o integrador absorbente]
    K --> Q[Completar paso y sincronizar muestra]
    Q --> S[Diagnósticos y save_sample]
    S --> F[finalize_output al terminar correctamente]
    F --> U[read_output y análisis]
```

<a id="preparation-contracts"></a>

## Contratos de preparación

| Etapa | Fuente | Responsabilidad y resultado |
| --- | --- | --- |
| Modelos | [registry.py](../../../euskera/models/registry.py), [models.py](../../../euskera/models/models.py), [validation.py](../../../euskera/models/validation.py) | Una definición reúne constructor, esquema y validadores científicos/de run. Valida componentes y contribuciones; instancia en orden de inserción. Cada contribución suma amplitud al campo existente. |
| Configuración | [configuration.py](../../../euskera/evolution/preparation/configuration.py) | Resuelve evolución, salida y diagnósticos. La configuración canónica prevalece sobre los diccionarios de compatibilidad correspondientes. Los valores por defecto pertenecen a sus clases. |
| Tiempo | [time_plan.py](../../../euskera/evolution/preparation/time_plan.py) | Retorna `TimePlan(dt,num_steps,save_every)` usando `dtime`. `save_every` cuenta pasos, no tiempo físico. |
| Arreglos iniciales | [initial_conditions.py](../../../euskera/evolution/preparation/initial_conditions.py) | Evalúa `Models.call_model` y prepara mallas Fourier complejas/reales. Retorna `InitialConditions`: `psi`, densidades por componente, coordenadas espaciales/Fourier dispersas y `EvolutionGrids`. |
| Absorción | [absorption.py](../../../euskera/evolution/preparation/absorption.py) | Prepara amortiguación, normas iniciales por componente y contexto de historial aún sin abrir. Desactivada, usa contexto nulo. |
| Gravedad | [gravity.py](../../../euskera/evolution/preparation/gravity.py), [potential.py](../../../euskera/evolution/potential.py) | Prepara un solver reutilizable, suma densidades y añade potencial central prescrito. Retorna solver y `EvolutionState(psi,rho,phi)` inicial. |
| Salida | [output.py](../../../euskera/evolution/preparation/output.py) | Valida reglas antes de escribir. Inicializa escritores después de reservar salida y crear metadata. `rules=None` selecciona guardado clásico activo. |

<a id="arrays-units-and-ownership"></a>

## Arreglos, unidades y referencias

| Cantidad | Forma/tipo | Significado |
| --- | --- | --- |
| `psi` | `(C,N,N,N)`, complex128 en modelos incluidos | Amplitud, componentes primero |
| `rho_i` | `(C,N,N,N)`, real | `abs(psi)**2` por componente |
| `rho`, `phi`, radio | `(N,N,N)`, real | Densidad total, potencial gravitatorio total, distancia radial |
| `x`, `y`, `z` | `(N,1,1)`, `(1,N,1)`, `(1,1,N)` | Coordenadas centradas en celdas, extendidas mediante broadcasting |
| `k²` complejo | `(N,N,N)` | Número de onda angular al cuadrado, orden FFT |
| `k²` FFT real | `(N,N,N//2+1)` | Semiespectro en el último eje espacial |
| `Vcell` | escalar | `(gridlength/N)**3` en volumen de código |

Las celdas abarcan `[-L/2+L/(2N),L/2-L/(2N)]`; con `N` par no hay celda en cero.
Las FFT de onda transforman `(1,2,3)`, conservando componentes. Las del potencial
operan sobre densidad total tridimensional.

Las implementaciones `apply` pueden sumar sobre `psi` in situ. Los contenedores
conservan referencias, no copias. Los integradores modifican/reasignan arreglos
locales: el `EvolutionState` de entrada no se sincroniza al estado final.
Retornan `(rho,phi)` sin `psi` final; el coordinador descarta ese retorno y expone
los archivos guardados. Guarda explícitamente los campos que necesites analizar.

Gravedad sigue `laplacian(phi)=4*pi*rho` en unidades de código. El solver periódico
fija modo cero; VGF aislado tiene otra frontera. `Upotential` añade `-cmass/r`,
con contribución central cero donde `r=0`. La onda sigue
`i*d_t psi=[-laplacian/2+phi+lambda_value*rho/2]*psi`. Fase cinética:
`exp(-i*k²*dt/2)`; medio kick:
`exp(-i*dt*(phi+lambda_value*rho/2)/2)`.
Consulta [gravedad (EN, estudio especializado)](../../temporal-evolution/gravity-solvers.md) y
[absorción (EN, estudio especializado)](../../temporal-evolution/absorbing-boundaries.md).

<a id="stepping-sampling-and-file-effects"></a>

## Pasos, muestreo y archivos

[run_evolution](../../../euskera/evolution/integrators/dispatcher.py) selecciona una
vez [PKP](../../../euskera/evolution/integrators/pkp.py) o la
[ruta absorbente](../../../euskera/evolution/integrators/absorbing.py). Ambas usan el
solver gravitatorio elegido. La absorción actúa en cada paso, independientemente
del guardado. Frontera gravitatoria y amortiguación se seleccionan por separado.

PKP combina medios kicks contiguos entre muestras; completa el medio kick pendiente
antes de un diagnóstico guardado. La ruta absorbente entrega un paso completo.
[compute_sample_diagnostics](../../../euskera/evolution/diagnostics.py) recibe arreglos
sincronizados y planes FFT preparados; no avanza tiempo ni escribe archivos.
[save_sample](../../../euskera/evolution/output.py) guarda. Conserva ese orden al
añadir diagnósticos.

El tiempo empieza en cero (`t0=0`). `tmax` es duración. `dtime` fija el paso y
calendario base mediante redondeo al número de guardados. Las reglas seleccionan
ese calendario; no cambian `dt`. Lee `time` y `snapshot_index` por separado.
`Frequency` guarda muestras complejas en máximos iniciales de densidad, no una
frecuencia ajustada directamente.

El coordinador modifica hilos y puede graficar el estado inicial. La reserva
requiere destino vacío y evita runs simultáneos en esa dirección. Metadata y
parámetros preceden a snapshots. Al terminar bien se consolidan archivos `end_*`;
un fallo puede dejar archivos parciales recuperables. Consulta
[planificación](../output-planning.md). `potential_backend` controla FFT
gravitatorias; las de onda usan automáticamente pyFFTW disponible o NumPy.
No es un interruptor global de todos los cálculos.

<a id="minimal-executable-example"></a>

## Ejemplo mínimo ejecutable

Construye un campo inicial independientemente, comprueba densidad, ejecuta una
simulación pequeña y lee una línea final. Malla gruesa y duración corta prueban
el pipeline, no convergencia física. La salida temporal se elimina tras leer;
para conservar el experimento elige un directorio nuevo vacío.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
import euskera as eu
from euskera.io import SaveRule, Final, read_output

models = {"gaussian_function": [{
    "positions_gaussiana": [0.0, 0.0, 0.0],
    "amplitude": 1.0, "sigma": [1.0, 1.0, 1.0],
}]}
evolution = eu.EvolutionConfig(gridlength=4.0, resol=4, tmax=0.01)
grid, (psi, rho_i) = eu.Models(**models).call_model(
    field_components=1, parameters_simulation=evolution.to_dict(),
)
assert psi.shape == rho_i.shape == (1, 4, 4, 4)
np.testing.assert_allclose(rho_i, np.abs(psi)**2)

with TemporaryDirectory(prefix="euskera-guide-") as directory:
    address = str(Path(directory) / "run")
    output = eu.OutputConfig(address=address, save_number=1, rules=[
        SaveRule("line", ["rho", "psi"], ["x"], selection=Final()),
    ])
    result = eu.evolve(
        models, evolution_config=evolution, output_config=output,
        diagnostics_config=eu.DiagnosticsConfig(Numb_Part=False, Energ=False),
    )
    assert result is None
    density = read_output(address, "line_x_rho")
    wave = read_output(address, "line_x_psi")
    assert density["data"].shape == (1, 4)  # sample, x
    assert wave["data"].shape == (1, 1, 4)  # sample, component, x
    np.testing.assert_allclose(density["data"], np.sum(abs(wave["data"])**2, axis=1))
    np.testing.assert_allclose(density["time"], [evolution.tmax])
    assert density["coordinates"]["x"].shape == (4,)
    assert np.isfinite(density["data"]).all()
    assert (Path(address) / "parameters.txt").is_file()
print("Evolution, final output, coordinates and density identity: OK")
```

El lector antepone un eje de muestras a volúmenes, planos y líneas; `psi` conserva
componentes. Los diagnósticos retornan un diccionario de arreglos. Usa `last=` o
`samples=` para limitar memoria. En salidas clásicas antiguas el tiempo puede
inferirse o estar ausente: comprueba `time_source`. Continúa con
[análisis de runs guardados](../analysis.md).

Consulta los [contratos de referencia API](../reference-api.md#advanced-integrators) para firmas, formas y limitaciones de estas funciones.
