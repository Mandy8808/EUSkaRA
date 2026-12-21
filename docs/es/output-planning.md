<a id="plan-output-and-read-the-correct-run"></a>

# Planificar salida y leer el run correcto

[English](../output-planning.md) · **Español**

<a id="preview-resources-before-starting"></a>

## Estimar recursos antes de empezar

```python
from euskara import EvolutionConfig, OutputConfig, SaveRule, Last, estimate_resources

evolution = EvolutionConfig(resol=64, gridlength=16, tmax=1)
output = OutputConfig(
    address="runs/local/my_experiment",
    save_number=100,
    rules=[
        SaveRule("plane", ["rho"], ["xy"]),
        SaveRule("line", ["rho"], ["x"]),
        SaveRule("volume", ["rho"], selection=Last(8)),
        SaveRule("diagnostics", ["Numb_Part", "Energ"]),
    ],
    max_output_bytes=2 * 1024**3,
    max_memory_bytes=None,
)
plan = estimate_resources(evolution, output, field_components=1)
print(plan)
print(plan.streams["volume_rho"])
```

La estimación no crea directorios ni mallas. Admite diccionarios y objetos tipados;
usa diagnósticos/componentes de la simulación. Reglas solapadas cuentan cada
stream/muestra una vez. Supone densidad/potencial float64 y onda complex128.
Disco incluye overhead, metadata y margen conservador de coexistencia de originales
con archivos consolidados: 2.2 veces la salida estimada, también en limpieza
incremental. Compresión y filesystem pueden cambiar consumo real.

La RAM estimada incluye campos y trabajo FFT; **no mide ni garantiza un máximo
real**: planes, Python y modelos pueden añadir memoria. Aporta `profile_bytes`
al estimar perfiles; `evolve` los cuenta automáticamente. Deja margen.
VGF incluye preparación `(4N)^3` y convolución persistente `(2N)^3`; el temporal
4N se libera, pero su pico importa. Consulta [memoria VGF (EN, estudio especializado)](../temporal-evolution/gravity-solvers.md#memory-planning).
Absorción añade tasa, factor, pesos, temporal real y acumuladores. CSV obligatorio
aparece en `plan.streams["absorption_history"]` independientemente de campos.
Consulta [contrato absorbente (EN, estudio especializado)](../temporal-evolution/absorbing-boundaries.md#what-is-saved-and-how-mass-is-accounted-for).

<a id="limits-and-existing-results"></a>

## Límites y resultados existentes

Antes de construir arreglos 3D, `evolve` imprime y comprueba:

- `max_output_bytes`: **2 GiB** por defecto; reduce salida, aumenta presupuesto
  positivo o usa `None` para desactivar.
- `max_memory_bytes`: límite positivo opcional de estimación.
- Disco libre, incluido espacio temporal de consolidación.
- Destino inexistente o directorio vacío, nunca symlink.

Fallar no crea run ni modifica archivos existentes. Tras validar campos, reserva
con `.euskara-running` exclusivo. Otro run no puede usarlo simultáneamente.
Final normal/excepción Python elimina marcador; resultados parciales permanecen.
Terminación abrupta puede dejarlo. Elige directorio nuevo para otro experimento.
No existe sobrescritura ni reanudación; recuperación de consolidación sigue en
[simulaciones](simulations.md). Estas protecciones son de `evolve`, no de todos
los escritores de bajo nivel.

<a id="research-notebook-defaults"></a>

## Defaults de notebooks de investigación

Previsualizan configuración efectiva. Modo selectivo conserva planos/líneas y
solo ocho volúmenes finales de densidad por defecto. `VOLUME_SAMPLES=0` los omite;
`VOLUME_VARIABLES` habilita onda/potencial explícitamente. Presupuestos:
`MAX_OUTPUT_GIB`, `MAX_MEMORY_GIB`. Modo clásico usa `data_save`.
Analizan `effective_output.address`, incluido sufijo `_selective`. Cambiar nombre
/perfil no deja ruta de análisis fija distinta. Repetir destino se rechaza:
cambia `name_save`. Sin campos opcionales se omiten gráficos; promedios requieren
al menos dos volúmenes de densidad con tiempos físicos.

<a id="one-reader-for-both-output-styles-and-formats"></a>

## Un lector para estilos y formatos

```python
from euskara.io import available_outputs, read_output, read_run_parameters, align_outputs

address = "runs/local/my_experiment"
print(read_run_parameters(address))
print(available_outputs(address))  # Metadata only; no field payloads loaded.

rho = read_output(address, "plane_xy_rho", last=2)
print(rho["coordinates"], rho["snapshot_index"], rho["time"], rho["time_source"])
energy = read_output(address, "save_energies_Energ")
print(energy["data"]["energy"])
```

`read_output` detecta NPZ/HDF5 clásico/selectivo. Nombres canónicos `volume_rho`,
`plane_xy_psi`, `line_x_phi` sirven en ambos. Aliases antiguos `save_line_rho`
y `save_plane_rho` corresponden a x y xy; clásico no tiene otras orientaciones.
El manifest selectivo manda: un stream ausente no cae silenciosamente en archivos
clásicos viejos. Duplicados clásicos ambiguos NPZ/HDF5 se rechazan.

`last=N`/`samples=slice(...)` seleccionan antes de cargar. Descubrir o leer planos
no carga volúmenes completos. Diagnósticos retornan arreglos con nombres
`mass_total`, `mass_components`, `energy`, `momentum`, `frequency_samples`.
Los NPZ nuevos contienen registros numéricos. Para diagnósticos NPZ antiguos con objetos consulta [migración](migration.md#numeric-diagnostics).

Tiempos guardados prevalecen. Solo clásico antiguo permite reconstrucción con
índices y calendario original `tmax/save_number`: `time_source="reconstructed_legacy"`.
Sin información, `time` queda vacío; no inventa cadencia. Selectivos nunca usan
esa reconstrucción uniforme. `align_outputs` intersecta índices y rechaza tiempos
conocidos inconsistentes, sin interpolar. `Visualization.video` usa el mismo
lector y alinea índices; selecciona nombres acordes a `coord`. FFmpeg solo se
necesita para exportación de video que lo utilice.
