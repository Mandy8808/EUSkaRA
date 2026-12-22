<a id="selective-simulation-output"></a>

# Salida selectiva de simulaciones

[English](../selective-output.md) · **Español**

Las reglas seleccionan **variables, geometría, orientación y tiempo** antes de
empezar. La simulación sigue siendo tridimensional: guardar un plano no cambia
ecuaciones ni malla de integración.

<a id="example-complete-plane-histories-and-the-last-100-volumes"></a>

## Ejemplo: historias de planos y últimos cien volúmenes

```python
from euskara import OutputConfig, SaveRule, All, Last, Final, TimeRange

output = OutputConfig(
    address="Data/selective_run",
    format="hdf5",  # "npz" is also supported.
    save_number=1000,
    rules=[
        SaveRule("plane", ["rho", "psi", "phi"], ["xy", "xz", "yz"]),
        SaveRule("line", ["rho", "psi", "phi"], ["x", "y", "z"]),
        SaveRule("volume", ["rho", "psi", "phi"], selection=Last(100)),
        SaveRule("diagnostics", ["Numb_Part", "Energ"], every=10),
    ],
)
# evolve(model_parameters, output_config=output, ...)
```

`rules=None` conserva `data_save`. Una lista explícita lo reemplaza, incluidos
defaults. `rules=[]` guarda solo malla/metadata y CSV obligatorio si hay absorción.
Variables de una regla comparten selección; usa reglas distintas para selecciones
distintas. Solapamientos se unen y cada muestra se escribe una vez.
Diagnósticos solicitados deben habilitarse también en `DiagnosticsConfig`.
Partículas y energía lo están por defecto. Activa `Pi`, `Ji` y `Frequency` explícitamente.

<a id="calendar-and-selections"></a>

## Calendario y selecciones

`save_number=N` define N intervalos y N+1 candidatos, índices 0..N. Un candidato
no necesariamente es un paso. Se conservan índices globales y tiempos físicos.

| Selección | Resultado |
| --- | --- |
| `All()` | Todos los elegibles, incluido inicial |
| `Last(100)` | Últimos cien elegibles, incluido final |
| `Final()` | Solo final |
| `TimeRange(start,stop)` | Intervalo físico cerrado |

`every=k` selecciona 0,k,2k,... y añade N si no es múltiplo. Después aplica
selección temporal. `Last(100),every=2` toma últimos cien de ese calendario reducido.
Si pides más de los disponibles, guarda todos y avisa. Un intervalo vacío produce
salida vacía legible. `save_initial=True` es de **cada regla** y añade 0 aunque
quede fuera; no quita muestras y puede producir 101 junto a `Last(100)`.
Default `False` no añade 0 fuera de selección; `All()` sí lo incluye. Malla y
metadata se guardan aunque ninguna regla elija inicial.

Con N=1000 y `Last(100),every=1`, índices 901..1000. Aplica esa selección a
líneas, planos y volúmenes si quieres solo ese intervalo; diagnósticos pueden usar
`All`. Paso fijo: `dtime` ajusta pasos usando `save_number`; cambiar reglas no
cambia paso, cambiar número de guardados puede hacerlo. No admite terminación
adaptativa con retención rodante de últimos cuadros.

<a id="orientations-variables-and-coordinates"></a>

## Orientaciones, variables y coordenadas

| Geometría | Orientación | Corte |
| --- | --- | --- |
| `plane` | `xy`, `xz`, `yz` | Fija z, y, x respectivamente, más cercano a cero |
| `line` | `x`, `y`, `z` | Fija los otros dos ejes más cerca de cero |
| `volume` | Ninguna | Volumen completo |

Todas admiten `rho`, `psi`, `phi`, preservando componentes complejas. Empates
cerca de cero usan primer índice. `output_manifest.json` guarda índices/posiciones
reales. Ejes mantienen x,y,z; plano yz tiene dimensiones y,z precedidas por
componentes si es `psi`.

<a id="diagnostics-and-the-potential-half-step"></a>

## Diagnósticos y medio paso de potencial

Conservar partículas/energía completas requiere poco disco, aunque energía/momento
pueden ser costosos; `every` reduce cálculos. `Frequency` guarda onda compleja
para análisis, no es conservada. Para FFT elige calendario uniforme: si `every`
no divide N, último intervalo puede ser menor.
Cada diagnóstico tiene stream `save_energies_Numb_Part`, `_Energ`, `_Pi`, [`_Ji`](temporal-evolution/index.md#angular-momentum), `_Frequency`;
pueden tener reglas/calendarios propios. `Conserv` se llama una vez por instante
para unión de diagnósticos.

Sin absorción, PKP combina medios kicks cuando no necesita salida. Si alguna regla
pide campos/diagnósticos, completa el pendiente **una vez**, obtiene todo y abre
el siguiente con medio kick. También para solo `rho`/`phi`. Cierra al terminar,
aunque no guardes final. Comparaciones admiten redondeo.
Con absorción, cada paso ya incluye kicks y amortiguación; guardar no añade nada.
`absorption_history.csv` sigue calendario base y paso final independientemente de
reglas/flags. Consulta [balance (EN, estudio especializado)](../temporal-evolution/absorbing-boundaries.md#what-is-saved-and-how-mass-is-accounted-for).
Los diagnósticos iniciales habilitados se calculan para validar aunque no se
escriban. FFT y potencial siguen siendo necesarios antes de la ventana final;
el ahorro proviene de extracción, escritura y diagnósticos omitidos.

<a id="reading-and-visualization"></a>

## Lectura y visualización

```python
from euskara import read_output
from euskara.visualization import plot_output

volume = read_output("Data/selective_run", "volume_psi")
print(volume["snapshot_index"], volume["time"])
# volume["data"]: (samples, components, nx, ny, nz)

plane = read_output("Data/selective_run", "plane_yz_phi")
print(plane["coordinates"], plane["fixed_coordinates"])
plot_output("Data/selective_run", "plane_yz_phi", sample=-1)
plot_output("Data/selective_run", "line_z_psi", sample=-1, component=0)

energy = read_output("Data/selective_run", "save_energies_Energ")
print(energy["time"], energy["data"]["energy"])
```

`read_output` admite clásico/selectivo NPZ/HDF5. `last`/`samples` limitan carga.
Campos se apilan por muestra; diagnósticos son diccionario numérico. Los NPZ nuevos contienen registros numéricos. Para diagnósticos NPZ antiguos con objetos consulta [migración](migration.md#numeric-diagnostics).
`plot_output` usa coordenadas/tiempos reales. `sample=-1` es última posición del
stream, no índice global; `psi` muestra módulo del componente elegido.
Clásicos admiten nombres canónicos. Animación intersecta índices y usa tiempos
cuando existen. Formatos escriben por muestra y consolidan en `end_*`; usa destino
nuevo, no hay reanudación de simulación.

<a id="backward-compatibility"></a>

## Compatibilidad anterior

`salva_data_update` y `OutputConfig(data_save=...)` siguen admitidos. Con
`rules=None`, `data_Objgenerator`/`fdata_save` preservan nombres, inicial y
cadencia común. Planos clásicos xy, líneas x. Lista explícita usa `OutputSchedule`;
`data_save` se valida pero no selecciona. Nunca escriben ambos mecanismos.
`rules=[]` pide cero campos/diagnósticos, no equivale a omitir reglas.
`output_config` prevalece sobre `salva_data_update`. `USE_SELECTIVE_OUTPUT` es
comodidad del notebook, no argumento de `evolve`; false conserva configuración
anterior pasando `output_config=None`. Nombres nuevos como `plane_yz_phi` exigen
lector común o acceso directo, no los entiende todo código antiguo automáticamente.

<a id="examples-and-verification"></a>

## Ejemplos y verificación

[Notebook selectivo (original)](../../notebooks/workflows/selective_output.ipynb): caso pequeño,
comparación plano-volumen, energía y gráficos. Notebooks de simulación tienen
sección opcional y conservan inicialmente modo viejo para sus análisis.
Pruebas cubren formatos, orientaciones, campos complejos, tiempos independientes,
selecciones vacías/solapadas y equivalencia numérica de salida completa/parcial.

<a id="recoverable-consolidation"></a>

## Consolidación recuperable

`cleanup_policy="after_success"` y `consolidation_batch_size=16` aplican a cada
escritor, incluida malla/diagnósticos, independientemente de selección temporal.
Consulta [recuperación](simulations.md#consolidation-and-disk-space). Para reintentar,
usa nombre real, por ejemplo `StoreSolution(address,"volume_psi",format="hdf5")`
y `close_file("end_volume_psi")`, con política original. No repitas evolución en
un destino interrumpido.

<a id="load-only-selected-saved-samples"></a>

## Cargar solo muestras guardadas seleccionadas

Seleccionar al leer evita volúmenes no deseados sin cambiar lo guardado:

```python
saved = read_output(address, "volume_rho", last=100)
# Or select saved positions 20, 22, ..., 98:
saved = read_output(address, "volume_rho", samples=slice(20, 100, 2))
```

`last` entero positivo, devuelve todos si hay menos. `samples` es slice de
posiciones, no IDs originales; límites negativos permitidos, paso positivo.
Opciones excluyentes; ninguna carga todo. Selecciona tiempos/índices junto a datos.
Vacíos retornan metadata/campos vacíos; tiempos desconocidos siguen vacíos.
Solo metadata se carga completa; payloads no elegidos no se leen/descomprimen.
Se usa stack seleccionado preasignado y un snapshot temporal, evitando duplicar
volúmenes en lista. Aun deben caber en RAM; no es reducer streaming.
Consulta [promedios](radial-averages.md).

<a id="resource-budgets"></a>

## Presupuestos

[Planificación](output-planning.md): 2 GiB default, RAM, protección de directorios
y defaults de notebooks.
