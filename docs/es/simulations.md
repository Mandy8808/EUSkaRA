<a id="running-simulations"></a>

# Ejecutar simulaciones

[English](../simulations.md) · **Español**

Configura `model_parameters` por diccionario y elige evolución/salida.
Modelos en [arquitectura](architecture.md); formas en [API](api.md) y
[ejemplos](../../notebooks). Configuración tipada distingue tres grupos:

```python
from euskara.evolution import EvolutionConfig
from euskara.io import OutputConfig
from euskara.observables import DiagnosticsConfig

evolution = EvolutionConfig(gridlength=10, resol=128, tmax=1)
output = OutputConfig(address="runs/my_experiment", save_number=20)
diagnostics = DiagnosticsConfig()
euskara.evolve(model_parameters, evolution_config=evolution,
               output_config=output, diagnostics_config=diagnostics)
```

Se admiten diccionarios históricos `simulation_parameters_update`, `salva_data_update`,
`comp_conserv_update`. Por defecto NPZ y parámetros en `address`; HDF5 disponible
con `h5py`. Mantén salida fuera de fuentes versionadas y conserva parámetros,
notebook y versión juntos. Consulta [workflows](workflows.md) y [gráficos](visualization.md).

<a id="campaign-labels"></a>

## Nombres de las simulaciones

Los [notebooks de simulación](../../notebooks/simulations/README.md) usan
`runs/simulations/<familia>/<experimento>/<caso>/`. Por ejemplo, `proca_radial/n1`
identifica el primer estado excitado radial. Añade una variante para comparar
resoluciones o condiciones de frontera. Aquí `L80_R180` indica una caja de
longitud 80 y 180 puntos por eje. La configuración de evolución fija esos valores.

```python
from pathlib import Path
from euskara.io import OutputConfig

base = Path("runs/simulations/vector")
labels = dict(experiment="proca_radial", case="n1", nodes=[1], variant="L80_R180")
target = base / labels["experiment"] / labels["case"] / labels["variant"]
output = OutputConfig(address=str(target), save_number=20, campaign=labels)
```

El diccionario `campaign` es opcional. Si lo usas, indica `experiment` y `case`.
Se admiten letras A–Z o a–z y dígitos, además de puntos, guiones y guiones bajos
a partir del segundo carácter. La variante opcional `variant` sigue la misma regla.
Solo `address` determina el destino. En las plantillas, `EUSKARA_SIMULATION_OUTPUT`
permite reemplazar la carpeta de la familia. Elige un directorio vacío para cada ejecución.

`nodes` es una secuencia opcional de enteros no negativos. Usa `[1]` para un
perfil radial excitado, `[0, 0]` para las entradas radial y lineal de la colisión
y `[0, 1, 2]` para los perfiles ocupados $x,y,z$ del ejemplo de tres frecuencias.
El número de nodos describe el estado radial y es independiente del índice de
almacenamiento. Un archivo propio puede contener un estado excitado en el índice 0.
Omite `nodes` o pasa `None` si desconoces el valor. Las etiquetas las declara
quien configura la ejecución. Revisa el caso y los nodos al cambiar de perfil.

El código guarda `output.campaign` en `run_metadata.json` y `campaign` en
`parameters.txt`. Consulta el [inventario de análisis](analysis.md#campaign-inventory)
y el [catálogo histórico](../../runs/catalog.csv).

<a id="gravitational-boundary-and-fft-backend"></a>

## Frontera gravitatoria y backend FFT

Default periódico; para VGF aislado:

```python
evolution = EvolutionConfig(
    gridlength=12, resol=32, tmax=1,
    potential_boundary="isolated",
    potential_solver="vgf",
    potential_backend="auto",
)
```

`auto` usa pyFFTW si existe, si no NumPy, incluida preparación VGF. `numpy`
fuerza NumPy; `pyfftw` exige dependencia. Solver se crea una vez y reutiliza.
[Gravedad (EN, estudio especializado)](../temporal-evolution/gravity-solvers.md): kernel compartido, preparación,
planes y memoria. Metadata guarda método/backend efectivos.

<a id="runs-with-absorption"></a>

## Runs con absorción

Actívala en `EvolutionConfig`; consulta [parámetros (EN, estudio especializado)](../temporal-evolution/absorbing-boundaries.md#enabling-the-option)
y [archivos/balance (EN, estudio especializado)](../temporal-evolution/absorbing-boundaries.md#what-is-saved-and-how-mass-is-accounted-for).
Reglas de campos/diagnósticos siguen vigentes. CSV `absorption_history.csv` siempre
se escribe con absorción, incluso sin campos/diagnósticos: masa restante y acumulada
absorbida en unidades de código. Gravedad se elige por separado.
`absorber_min_width_cells` y `absorber_balance_tolerance` controlan avisos, no dinámica.
Reflexión/cambio del núcleo necesitan referencias en
[análisis posterior (EN, estudio especializado)](../temporal-evolution/absorbing-boundaries.md#advisory-warnings-and-user-controlled-tolerances).

<a id="gaussian-configurations"></a>

## Configuraciones Gaussianas

Cada contribución requiere `positions_gaussiana`, `amplitude`, `sigma`, sin importar
orden de claves:

```python
model_parameters = {
    "gaussian_function": [{
        "amplitude": 1.0,
        "sigma": [1.0, 0.8, 1.2],
        "positions_gaussiana": [0.0, 0.0, 0.0],
    }]
}
```

Faltantes dan `ValueError`; `Gaussiana_Model` directo exige listas de igual longitud.

<a id="hdf5-diagnostics"></a>

## Diagnósticos HDF5

`OutputConfig(format="hdf5",...)` selecciona formato. Con `save_energies`, `evolve`
transmite nombres habilitados. `end_save_energies.hdf5` contiene un grupo por snapshot:

```text
save_energies_0/
    mass_total
    mass_components
    energy
    momentum
    frequency_samples
save_energies_1/
    ...
t
```

Solo cantidades habilitadas: partículas dan `mass_total`, `mass_components`;
energía `energy`; momento `momentum` de tres entradas; frecuencia
`frequency_samples` complejas (valores de onda en sondas, no frecuencias ajustadas).
Cada grupo guarda `schema_version=1`, `diagnostic_names` en orden de cálculo.
Sin diagnósticos quedan grupos vacíos.

Sufijos y `t` son contadores. Runs nuevos añaden `snapshot_index` y tiempo físico
`time` suministrado tras paso completo. No reconstruyas por conteo de archivos.
`t0=0`; `tmax` duración. Escritura directa puede aportar `physical_time`; si falta
algún timestamp se omite dataset `time`, no se adivina.

```python
from euskara.io import read_hdf5_diagnostics

snapshots = read_hdf5_diagnostics("runs/my_experiment/end_save_energies.hdf5")
for counter, quantities in snapshots.items():
    print(counter, quantities.get("energy"))
```

El lector retorna diccionario en orden numérico con cantidades escalares/arreglos,
valida esquema y no lee diagnósticos históricos sin etiquetas. Campos/malla siguen
legibles con h5py. Se conserva el retorno posicional de `Conserv`. Los NPZ nuevos contienen registros numéricos. Para diagnósticos NPZ antiguos con objetos consulta [migración](migration.md#numeric-diagnostics).
En escritura directa, aporta nombres en orden exacto de `Conserv`:

```python
from euskara.io import StoreSolution

store = StoreSolution(
    "runs/my_experiment", "save_energies", format="hdf5",
    diagnostic_names=["Numb_Part", "Energ"],
)
# cData must contain [particle_number_result, energy_result] in that order.
store.save_file(cData, ti=0)
store.close_file("end_save_energies")
```

También puedes pasar `comp_conserv` a `data_Objgenerator`. El escritor HDF5 no
infiere nombres por posiciones/formas.

<a id="input-validation-and-run-preparation"></a>

## Validación y preparación

Ambas interfaces se validan tras fusión, antes de crear directorio/parámetros.
Se preparan/verifican campos, potencial y energía inicial habilitada antes de
escribir. Números finitos; anchuras, espaciado y escalas positivos; perfiles
radiales reales finitos 1D con al menos dos muestras. Componentes consistentes:
Proca tres, ell `2*ell+1`. Se rechazan formatos/flags desconocidos y métodos
energéticos distintos de 1/2. Dataclasses modificadas se revalidan al iniciar.

## Muestreo de amplitudes radiales

Para `soliton`, `proca` y `ell_boson`, el radio que consulta cada objeto es
$s=\sqrt{\alpha}\,|\mathbf{x}-\mathbf{x}_0|$. Tanto `Plim` como `dr` se
expresan en esta coordenada, en unidades de evolución. El radio de corte en la
caja es `Plim/sqrt(alpha)`. Cada componente tiene una tabla uniforme que
comienza en cero. El paso radial es independiente del paso cartesiano.

```python
from euskara import EvolutionConfig

cfg = EvolutionConfig(
    Plim=4.0,
    radial_interpolation="linear",
    radial_extrapolation="error",
)
```

- `linear` interpola la amplitud con signo antes de aplicar factores angulares,
  polarizaciones y fases. Entre dos muestras usa $(1-w)f_j+w f_{j+1}$, con
  $u=s/\mathrm{dr}$, $j=\lfloor u\rfloor$ y $w=u-j$. En el extremo usa la última muestra.
- `left` selecciona $f_j$ para reproducir el muestreo anterior. Para reproducir
  una campaña usa también su tabla original y su mismo paso.
- `error` exige $(M-1)\,\mathrm{dr}\geq\mathrm{Plim}$ para cada tabla de $M$
  valores, salvo redondeo numérico. La validación señala objeto y componente
  antes de reservar la malla o crear una salida.
- `zero` trunca cada componente más allá de su última muestra. Puede introducir
  una discontinuidad. Ambos métodos anulan el campo fuera de `Plim`.

Por ejemplo, con `dr=0.01` y `Plim=4` se requieren al menos 401 valores.
Una tabla de 101 llega a 1. Para conservar una cola física, [extiende el fondo](workflows/background-fitting.md)
antes de muestrear. Si el corte cae entre nodos, `RadialProfile.sample` incluye
el nodo siguiente o pide ajustar `dr` cuando ese nodo rebasa el dominio original.
El inicializador conserva la normalización suministrada. Comprueba $N(0)$ a
paso cartesiano fijo con el [ejemplo ejecutable](../../notebooks/backgrounds/08_radial_initialization.ipynb).
El archivo `run_metadata.json` registra las dos opciones.

<a id="run-provenance-and-optional-profile-copies"></a>

## Procedencia y copias de perfiles

`run_metadata.json` acompaña a `parameters.txt` y registra el identificador de
la simulación, la fecha, las versiones de Python y de las dependencias, el
motor FFT, la configuración efectiva, el paso temporal y el número de pasos.
Las escalas reflejan la regla `alpha=1` cuando hay autointeracción.

`versions.euskara` registra la versión del módulo importado. La interpretación
de los campos Git depende de dónde cargó Python el código de EUSkaRA.

- **Código fuente o instalación editable.** El commit actual debe incluir
  `pyproject.toml` y `euskara/io/provenance.py` en la raíz del proyecto.
  `git.revision` identifica ese commit. `git.dirty` indica si hay cambios
  pendientes en la copia de trabajo, incluidos archivos sin seguimiento
  visibles para Git.
- **Instalación desde un wheel o una distribución fuente.** Una instalación
  normal en `site-packages` registra `null` en ambos campos, incluso si el
  entorno virtual está dentro del repositorio Git de tu análisis.

Un valor desconocido se guarda como `null`. Solo `git.dirty: false` confirma
que la copia estaba limpia. Guarda los cambios locales por separado y conserva
la distribución exacta o la revisión del código con los resultados. Los
metadatos antiguos pueden contener el commit del repositorio que albergaba
el entorno virtual. Comprueba esa revisión antes de reutilizarla.

Descriptores radiales guardan SHA-256 de dtype, forma y bytes contiguos; identifican,
no reconstruyen. Para guardar arreglos numéricos en `input_profiles.npz`:

```python
output = OutputConfig(address="runs/reproducible", copy_profiles=True)
```

`copy_key` indica entrada del archivo. Gaussianas puras no tienen perfiles.
Conserva metadata, perfiles y revisión. NPZ/HDF5 retienen `t` y añaden tiempo/índice.

<a id="output-by-variable-geometry-and-time"></a>

## Salida por variable, geometría y tiempo

Consulta [salida selectiva](selective-output.md): reglas, selecciones, diagnósticos,
planos/ejes y coordenadas.

<a id="consolidation-and-disk-space"></a>

## Consolidación y espacio de disco

NPZ/HDF5 escriben snapshots y consolidan en archivo **por salida habilitada**.
Configura cuándo borrarlos:

```python
output = OutputConfig(
    address="runs/my_experiment",
    format="npz",                         # or "hdf5"
    cleanup_policy="after_success",       # default; or "incremental"
    consolidation_batch_size=16,          # positive number of source files
)
```

| Política | Borrado | Disco |
| --- | --- | --- |
| `after_success` | Tras cerrar, verificar y publicar todo | Coexisten originales y nuevo archivo completo |
| `incremental` | Tras cerrar/verificar/registrar cada lote | Originales pendientes + archivo creciente; corrupción puede perder originales ya borrados |

Incremental emite `RuntimeWarning`. Lote cuenta archivos fuente, incluida metadata
cuando corresponda, no bytes. Lotes pequeños liberan antes pero añaden operaciones;
no fija límite de disco. Si S=tamaño originales, N=nuevo, A=destino previo,
default necesita pico S+N+A más overhead; aproximadamente N adicional libre.
Incremental: pendientes+creciente+A; lote actual se retiene hasta verificar.
Compresión puede diferir: NPZ DEFLATE; esta ruta HDF5 no comprime. Otras salidas
ocupan disco aparte.

Se construye `.consolidation-*.partial` junto al destino y publica por rename en
mismo filesystem, sin segunda copia completa. Conserva final previo hasta reemplazo.
Verifica checksums tras copiar y archivo completo antes de publicar; añade lecturas,
no otra copia. Opciones funcionan en diccionarios legacy, `StoreSolution` y
`JoinFilesInOneZip`/`JoinFilesInOneHDF5` de `euskara.io.save_data`.

<a id="retrying-an-interrupted-consolidation"></a>

### Reintentar una consolidación interrumpida

Conserva snapshots pendientes, parcial oculto y `<destination>.consolidation.json`.
Journal registra fuentes, lotes verificados y checksums. Repite `close_file` con
igual destino/política; no reinicies simulación ni reescribas snapshots. Un store
nuevo puede recuperar también tiempos:

```python
from euskara.io import StoreSolution

store = StoreSolution(
    "runs/my_experiment", "save_rho", format="npz",  # or "hdf5"
    cleanup_policy="incremental",                  # match the failed attempt
)
store.close_file("end_save_rho")
```

Funciones bajas reciben lista/patrón original, o `[]` si existe journal, y mismo
destino/política. Recuperación verifica, evita duplicados y completa limpieza
interrumpida tras publicar. No borra fuentes cambiadas. Al finalizar desaparecen
journal y parcial.

Exige parcial legible: kill/apagón durante escritura puede corromper ZIP/HDF5;
journal no es backup ni repara eso. Fallar recuperación no borra más originales.
`after_success` conserva todos antes de publicar; incremental puede haber perdido
los borrados. Se sincronizan archivos/journals y directorio POSIX antes de limpiar,
sujeto a durabilidad de almacenamiento. Un escritor por salida; no cambies
fuentes durante consolidación. Protege consolidación, no escrituras de snapshots.

<a id="resource-planning-and-common-readers"></a>

## Recursos y lectores comunes

Consulta [planificación](output-planning.md): estimaciones, presupuestos, resultados
existentes y lector común clásico/selectivo NPZ/HDF5.

<a id="ell-boson-scope"></a>

## Alcance de los modelos con momento angular

`solvers.ell_boson` construye el [fondo escalar sin autointeracción](workflows/background-fitting.md#ell-boson-backgrounds)
para un entero $\ell\ge0$. Usa `profile.to_ell_boson(dr, cutoff)` con el
perfil físico. El inicializador 3D aplica los armónicos normalizados en orden
$m=-\ell,\ldots,\ell$. Elige `field_components=2*ell+1`, `Plim=cutoff` y
`lambda_value=0.`. Para $\ell=2$ son cinco componentes con el mismo perfil radial.

Para el [espectro por paridad](spectral-stability/index.md#ell-boson-spectrum)
se usa el fondo radial con `spectral.ell_boson_spectrum`. El momento total
$J$ y los canales orbitales $L$ describen la perturbación. El índice $m$
identifica las componentes del fondo en la malla 3D.
