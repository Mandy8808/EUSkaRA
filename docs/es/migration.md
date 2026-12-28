<a id="migration-and-compatibility"></a>

# Migración y compatibilidad

[English](../migration.md) · **Español**

<a id="moving-to-euskara"></a>

## Migración a EUSkaRA

[Reinstala el paquete](installation.md) en el entorno de tus scripts o
notebooks y reinicia los kernels activos. Usa `import euskara` y el prefijo
`EUSKARA_` en las variables de entorno, por ejemplo `EUSKARA_PROJECT_ROOT`.
Los nombres anteriores no tienen alias. Para GitHub Pages, configura la
variable del repositorio [`EUSKARA_PAGES_ENABLED`](website.md).

La [política API](api-policy.md#compatibility-matrix) distingue adaptadores admitidos
y candidatos de limpieza. Un candidato no implica advertencia activa ni fecha
de retirada. Aquí se registran cambios reales y cómo adaptar consumidores.

<a id="spectral-diagnostics"></a>

## Diagnósticos espectrales

En los notebooks anteriores sustituye `table["residual"]` por `table["absolute_residual"]` para consultar el error original. Usa `table["scaled_residual"]` para clasificar. El segundo argumento de `classify_modes` se llama `scaled_residuals` y recibe `diagnostics["scaled_residuals"]`. Si solo guardaste el residuo absoluto, vuelve a ejecutar el solver con `diagnostics=True`. Dividir por el autovalor no reconstruye la norma del operador.

En [la comparación entre mallas](spectral-stability/index.md#comparing-mode-reports), `n_modes` es un mínimo por sector. Usa `pairs` para el número efectivo y `mode` para recuperar cada autovector.

Las llamadas a `backgroundOper`, los bloques de polarización, `spectrum` y `LamJval` siguen siendo válidas.
[ProcaBackground](spectral-stability/index.md#proca-background) usa interpolación cúbica de Hermite
si el perfil tiene derivadas y splines cúbicos en caso contrario. Si un notebook anterior
usaba interpolación lineal o rellenaba la cola con ceros, compara modos en la misma malla
dentro del perfil o usa un empalme asintótico. Indica `couplings=(lambda_n, lambda_s)`
para conservar un acoplamiento de espín no nulo. Por defecto se supone $\lambda_s=0$.

Las versiones antiguas de `profiles_multifrequency.npz` rellenaban $u_z$ con ceros. Para recuperar el potencial común usa `load_profile(path, index=0, trusted=True)` solo con colecciones históricas de confianza y pasa el resultado a [MultifrequencyBackground](spectral-stability/index.md#multifrequency-background). Las amplitudes y las energías ocupadas se conservan. Recalcula los espectros que incluían el bloque vacío y vuelve a identificar los modos por sector y autovector. Los índices pueden cambiar. Para acoplamientos nulos y $J=0$, los valores anteriores $(n\pi/R)^2$ correspondían a una caja libre.

<a id="numeric-diagnostics"></a>

## Diagnósticos numéricos y archivos antiguos

Desde 2.0.0 los diagnósticos NPZ clásicos y selectivos guardan un registro
numérico por muestra con los mismos nombres que HDF5. Se conservan las claves
de las muestras y el diccionario que devuelve `read_output`. Sustituye el
acceso por posición en los NPZ por lecturas por nombre. Define `run` como la
carpeta de resultados.

```python
from euskara.io import read_output

mass = read_output(run, "save_energies_Numb_Part")
print(mass["time"], mass["data"]["mass_total"])
```

Los diagnósticos NPZ antiguos con objetos requieren `trusted=True` en
`read_output`, `iter_output` o `mass_history`. Verifica antes la procedencia e
integridad de los archivos. Pickle puede ejecutar código. La opción no habilita
pickle en campos ni mallas. En los NPZ clásicos conserva la metadata original
con el orden de los diagnósticos. `Visualization.loadData` y `load_profile`
también requieren autorización explícita para los objetos antiguos.
En un NPZ, el error puede aparecer al acceder a un miembro del archivo.

<a id="saved-run-imports"></a>

## Importaciones para analizar simulaciones guardadas

Sustituye `euskara.observables.analysis` y `euskara.observables.postprocessing`
por `euskara.postprocessing` en las importaciones. Se eliminaron los dos módulos
anteriores. Puedes conservar las llamadas a las funciones y los datos guardados.

```python
from euskara.postprocessing import (
    radial_history, signal_spectrum, core_history, probe_spectra,
    fit_growth, mode_sidebands, match_profiles,
)
```

La búsqueda y la lectura de simulaciones siguen en `euskara.io.analysis`.

<a id="frequency-analysis"></a>

## Análisis de frecuencias

Se retiraron `main_frequency`, `frequMet1` y `frequMet2` de la raíz y de
`euskara.observables`. También se eliminó el módulo `euskara.observables.frequency`.
No quedan alias. Se conservan `DiagnosticsConfig(Frequency=True)` y los datos
`frequency_samples`. Si la simulación ya guardó las muestras complejas y sus
tiempos físicos, puedes analizarlas directamente.

Usa [`signal_spectrum`](analysis.md#frequency-probes) para cada componente.
Pasa primero los tiempos físicos y después la señal unidimensional. Para
$\psi=A e^{-iEt}$, `complex_phase=True` devuelve el pico con signo en
`peak_omega` y la estimación $-d\arg\psi/dt$ en `phase_omega`. La FFT anterior
daba el signo opuesto y utilizaba otra ventana y otro relleno. Recalcula a
partir de las muestras complejas originales. El ajuste de la parte real por
sí solo no distinguía el signo. El resultado actual no incluye parámetros
de ajuste ni su covarianza. Para oscilaciones de densidad real usa el modo
predeterminado.

En espectros de densidad con un número par de muestras, `omega` y `power`
incluyen ahora el [extremo de Nyquist](analysis.md#nyquist-and-sampling).
Su longitud aumenta en uno hasta `N // 2`. Usa las frecuencias devueltas por
la función al representar los datos. El formato de las simulaciones se conserva.

<a id="explicit-package-exports"></a>

## Exportaciones explícitas de paquetes

Todos los paquetes declaran `__all__`. La [tabla de exportaciones](../api-inventory.md#exports-by-package)
recoge los nombres de la raíz, los kernels avanzados y los servicios de preparación. Fondos conserva las entradas anteriores y añade `RadialProfile` y `load_profile`.

Visualización expone 21 auxiliares explícitos de EUSkaRA. Se retiraron del
namespace sus nombres accidentales de dependencias: `np`, `plt`, `mpl`,
`font_manager`, `mcolors`, `cycler`, `LinearSegmentedColormap` y `LineCollection`.
Importa esas bibliotecas directamente:

```python
import numpy as np
import matplotlib.pyplot as plt
import matplotlib as mpl
import matplotlib.font_manager as font_manager
import matplotlib.colors as mcolors
from cycler import cycler
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.collections import LineCollection
```

`from euskara.visualization import *` importa solo funciones/clases declaradas,
sin dependencias ni objetos de submódulo. Siguen disponibles imports directos
como `from euskara.visualization import simulation_plots`. Consulta
[API](api.md#choosing-an-import) para elegir entradas y la
[tabla generada](../api-inventory.md#exports-by-package) para sus niveles.

<a id="nearest-sampled-value"></a>

## Valor muestreado más cercano

Para un array no vacío de muestras reales finitas y una dimensión, usa NumPy.
En un empate se elige el primer mínimo; conserva valor e índice por separado:

```python
import numpy as np

values = np.asarray([2., 4., 4.])
target = 3.
index = int(np.argmin(np.abs(values - target)))
nearest = values[index]
```

Se eliminó el helper independiente sin consumidores. Esta receta busca una
muestra, sin interpolar, y presupone las condiciones de entrada anteriores.

<a id="archive-consolidation"></a>

## Consolidación de archivos

Usa `JoinFilesInOneZip` de `euskara.io` para consolidar snapshots NPZ. Se retiraron
el escritor de multiprocesamiento y el extractor en memoria sin consumidores.
El escritor vigente verifica el archivo, lo publica y después elimina las fuentes
por defecto (`cleanup_policy="after_success"`). Si falla, conserva fuentes y
archivos de recuperación y reintenta con el mismo destino y política. Rechaza
miembros duplicados. Consulta las [pruebas](../../tests/test_save_data.py).

Los miembros NPY pierden el sufijo `.npy`, conservando sus bytes; otras extensiones
se mantienen. El código que espere recortar cuatro caracteres de todo nombre
debe adaptarse a los nombres reales. El escritor vigente no reproduce esa
transformación antigua para ZIP arbitrarios. La opción `incremental` elimina
lotes verificados antes de publicar y ofrece menos garantías de recuperación
si se corrompe el archivo parcial.

Se conserva la lectura de resultados históricos. Retirar un escritor sin uso
no exige reescribir los archivos científicos existentes.

<a id="run-parameters"></a>

## Parámetros de una ejecución

Usa `read_run_parameters` de `euskara.io` (también exportada en la raíz).
Se eliminaron los helpers antiguos para leer una sola clave de texto y sus
exportaciones raíz/tools. Pasa el directorio de la ejecución y selecciona una
clave del diccionario resultante:

```python
from euskara.io import read_run_parameters

parameters = read_run_parameters("runs/my_simulation")
resolution = parameters["resol"]
optional_value = parameters.get("optional_key")
```

El lector prioriza `run_metadata.json` y recurre a `parameters.txt` si no hay
JSON. Interpreta literales de texto, conservando decimales y listas; no fuerza
conversiones a entero mediante una tabla fija de claves. Las claves ausentes
no se incluyen: acceder con corchetes lanza `KeyError`, mientras `.get()` retorna
su valor por defecto. Sin ninguno de los archivos de metadatos retorna un
diccionario vacío. Se conserva la lectura de metadatos históricos de texto.

<a id="2d-plotting"></a>

## Gráficos 2D

Usa `imagshow2D` de `euskara.visualization` (también exportada en la raíz).
Se eliminó la implementación 2D antigua sin consumidores actuales. La función
vigente retorna `(fig, axes)`; el eje principal es `axes[0]`, también con un solo
panel. Configura guardado y límites de color con `filename`, `dpi` y `v_vals`.

<a id="central-model-definitions"></a>

## Definiciones centrales de modelos

Nombres, diccionarios, composición ordenada y builders no cambian.
`ModelDefinition` y `MODEL_DEFINITIONS` son exportaciones avanzadas nuevas de
`euskara.models`; validación y restricciones viven con constructor/esquema en
[registry.py](../../euskara/models/registry.py).

[Añadir un modelo](code-guide/extensions.md#add-an-initial-model) requiere una
definición, no ramas separadas en `dict_type`, validación y `evolve`. `dict_type`
sigue disponible y retorna copia. `models.models.MODEL_REGISTRY` se deriva al
importar y admite sustituir constructores conocidos; editarlo solo no registra
un esquema. Reinicia tras cambios. Builders directos conservan comprobaciones;
`evolve` valida todo antes de asignar campos.

La API de modelos sigue siendo diccionario de nombres a listas de contribuciones:

```python
model_parameters = {"gaussian_function": [{...}]}
```

Los argumentos `simulation_parameters_update`, `salva_data_update` y
`comp_conserv_update` siguen admitidos. La configuración tipada solo cubre
`EvolutionConfig`, `OutputConfig`, `DiagnosticsConfig`. Se combina con modelos
por diccionario. Sobre claves solapadas prevalece la configuración canónica.
Consulta [API](api.md) y [simulaciones](simulations.md).

La fusión empieza con defaults, después diccionario histórico y al final
configuración canónica. Un diccionario canónico modifica solo claves suministradas;
una instancia tipada aporta todas, incluidos defaults. Por ejemplo, `resol=256`
histórico más `num_threads=4` canónico parcial conserva ambos. Se valida la mezcla.
Salida sigue igual: `data_save` explícito reemplaza toda la selección, sin activar
flags omitidos; si falta, conserva la anterior. La instancia `OutputConfig`
completa `data_save` con defaults según su constructor. Las reglas usan el objeto
validado. Los diagnósticos siguen ese orden. Se rechazan claves desconocidas
y valores no booleanos antes de preparar la salida. `Ji=True` ahora activa el
[momento angular](temporal-evolution/index.md#angular-momentum). Sigue desactivado
por defecto. Las series anteriores conservan sus muestras originales.

<a id="evolution-integrator-imports"></a>

## Imports de integradores

Las implementaciones están en `euskara.evolution.integrators`. Siguen disponibles
`euskara.evolve`, `euskara.PKP`, `euskara.Upotential`.

| Import retirado | Canónico |
| --- | --- |
| `euskara.evolution.evolut_routines` | `euskara.evolution.integrators.pkp` |
| `euskara.evolution.absorbing_evolution` | `euskara.evolution.integrators.absorbing` |
| `euskara.evolution.dispatcher` | `euskara.evolution.integrators.dispatcher` |
| `euskara.evolution.gravity.fft_backend` | `euskara.evolution.fft_backend` |

Se retiraron las cuatro rutas antiguas en la versión de trabajo actual
`2.0.0`. Actualiza los imports directos antes de usar este checkout. También
se retiraron los atributos de módulo antiguos del dispatcher: importa `pkp`
o `absorbing` directamente de `euskara.evolution.integrators`. Aplica overrides
de backend a los módulos canónicos. Tres notebooks de absorción mantenidos ya
usan esos imports, conservando sus resultados y metadatos. Los algoritmos y
las llamadas públicas de conveniencia no cambian.

Se retiró `num_steps` posicional independiente de `PKP`, la ruta absorbente y
`run_evolution`. Omite ese argumento entre antiguos `distDat`
y `obj`; aporta keyword obligatorio `time_plan=TimePlan(dt=ht,num_steps=num_steps,
save_every=its_per_save)` desde `euskara.evolution.preparation`.
La lista `param` se reemplaza por `params`, un `IntegratorParameters` de
`euskara.evolution.integrators`:

```python
params = IntegratorParameters(
    opening_half_kick=halfstepornot,
    num_threads=num_threads,
    cmass=cmass,
    resol=resol,
    lambda_value=lambda_value,
    sample_positions=max_pos,
)
```

Es tercer argumento posicional o `params=params`. `sample_positions` contiene
un índice tridimensional por componente, o `None` sin frecuencias.
La lista `fields=[phisp,psi,rho]` se reemplaza por `EvolutionState`:

```python
state = EvolutionState(psi=psi, rho=rho, phi=phisp)
```

Es segundo argumento o `state=state`; conserva referencias sin copiar. Las
actualizaciones locales retornan `(rho,phi)` y no sincronizan ese contenedor al
final. `distDat` se reemplaza por `EvolutionGrids`:

```python
grids = EvolutionGrids(
    radius=distarray,
    k_squared=karray2,
    real_fft_k_squared=rkarray2,
)
```

Es cuarto argumento o `grids=grids`; referencias existentes, sin recomputar.
`kvec` sigue separado. `euskara.evolve` público no cambia.

La metadata nueva de absorción toma `gravity_boundary` del solver preparado.
Runs VGF antiguos pueden haber anotado erróneamente `periodic` en ese campo;
no se reescriben. Comprueba `evolution.potential_boundary` y `potential_solver`.

<a id="explicit-active-fields-in-background-fitting"></a>

## Campos activos explícitos en fitting

La función de bajo nivel `backgrounds.fitting` conserva `active=None` y añade
`history` y `residual_rtol` como argumentos por nombre. Los fallos y el agotamiento
de iteraciones generan excepciones. Usa `backgrounds.solvers.fitting` para
obtener máscaras automáticas y perfiles muestreados.
En `algebSyst`, cambia `remNul=False` por `active=None` y `remNul=True` por máscara
física como `[True,True,False]`; actualiza llamadas posicionales. Un booleano
único no es máscara.

Sin máscara se resuelve todo incluso con ceros en RHS. Campos inactivos necesitan
máscara para evitar singularidad. Estado aumentado y perfiles no cambian.
Consulta [workflow](workflows/background-fitting.md).

<a id="gaussian-inputs-and-hdf5-diagnostics"></a>

## Gaussianas y diagnósticos HDF5

El orden de claves Gaussianas no importa. Posición, amplitud y anchuras son
obligatorias; faltantes causan `ValueError`. HDF5 usa datasets numéricos nombrados
en grupos de snapshot versionados. Usa `read_hdf5_diagnostics` en vez de tratar
cada grupo como arreglo único. Escritores directos necesitan `diagnostic_names`;
el pipeline lo aporta. NPZ no cambia. Consulta [HDF5](simulations.md#hdf5-diagnostics).

<a id="validated-runs-and-physical-time"></a>

## Runs validados y tiempo físico

`t0` no nulo se rechaza, no se ignora. `tmax` es duración desde cero. Flags/formatos
inválidos, no finitos y modelos incorrectos fallan antes de crear salida.
`copy_profiles=True` archiva perfiles. `t` conserva contador histórico; prefiere
`time` y `snapshot_index`. Escritores directos deben aportar `physical_time`.
Los lectores antiguos conservan claves; filtra nombres de snapshot al enumerar
archivos para excluir metadata. Cada simulación añade `run_metadata.json`;
consulta [procedencia](simulations.md#run-provenance-and-optional-profile-copies).

<a id="simulation-data-directories"></a>

## Directorios de datos

Las [diez campañas históricas](../../runs/README.md) mantienen sus nombres.
Las plantillas actuales escriben en `runs/simulations/<familia>/<experimento>/<caso>/`,
con una variante opcional. Para el primer estado excitado radial suministrado,
`vector/proca_radial/n1` sustituye a `vector/proca_radial/default`.
Usa `RUN_PATH` para leer las carpetas anteriores `default` o `runs/local` sin moverlas.
Las [etiquetas de campaña](simulations.md#campaign-labels) son opcionales. Si faltan
los nodos, quedan sin especificar. Los ejemplos de flujo completo conservan `runs/workflows/<notebook>/`.

<a id="resource-budgets-and-existing-output-directories"></a>

## Presupuestos y directorios existentes

`evolve` rechaza destinos no vacíos antes de asignar modelos y reserva salida
mientras escribe. No hay sobrescritura ni reanudación de simulación. Usa dirección
nueva; recuperación de consolidación sigue disponible.
`max_output_bytes` vale 2 GiB por defecto; aumenta explícitamente o usa `None`.
`max_memory_bytes` limita estimación de trabajo opcionalmente. Disco libre incluye
espacio de consolidación. Consulta [recursos](output-planning.md).
`read_output` admite NPZ/HDF5 clásicos y aliases, además de selectivos.

<a id="radial-mass-one-density-contract"></a>

## Polarización del remanente

Los resúmenes antiguos pueden incluir `direction_tensor` para tres escalares.
`identify_remnant` requiere una reducción marcada como vector cartesiano.
Vuelve a ejecutar `radial_profiles(run, edges, components=True)` o
`characterize_remnant(run)`. Si aparece `"unknown"`, consulta la base original
antes de elegir `field_representation="scalar"` o `"vector"` en la llamada.
Consulta el [ejemplo de Proca y del multiplete escalar](../../notebooks/workflows/remnant_characterization.ipynb).

## Masa radial: un contrato de densidad

`euskara.massVal`, `euskara.observables.massVal`, `euskara.tools.massVal` y
`euskara.tools.tools.massVal` son la **misma función** de
`observables/background_conserv_quant.py`. Integra `sigtot` como densidad sin
cuadrado adicional. Se eliminó la implementación separada que cuadraba amplitud.

Es corrección deliberada de root/tools. Si pasabas amplitud `s`, usa:

```python
mass = euskara.massVal(r, np.abs(s)**2)
```

Si ya pasabas densidad, **no** la eleves otra vez. Para componentes independientes:
`np.sum(np.abs(profiles)**2,axis=0)` con forma `(components,radii)`. Para aportes
coherentes al mismo componente, suma amplitudes primero. Usa `gamma=ell` para el cuadrado
del perfil reducido del multiplete de amplitud `r**ell*f(r)`, `gamma=1` para
polarización radial y `gamma=0` para densidad física.

`quad` interpola densidad; puede diferir a resolución finita de cuadrar una
amplitud interpolada. Recalcula masas derivadas y revisa convergencia radial.
Notebooks actuales forman densidad explícita; revisa los notebooks históricos sin migrar antes de ejecutarlos. Fondos ya aportaban cuadrados.

Métodos `quad`, `simpson`, `trapz`, `trapezoid`; últimos dos usan el mismo trapecio
SciPy. Métodos desconocidos dan `ValueError`. Radios finitos, no negativos,
estrictamente crecientes; densidad finita, real, no negativa y alineada.
Interpolación cuadrática por defecto necesita tres muestras.

## Exportación y empalme radial

Las cuatro colecciones de referencia se regeneraron con los nombres y formatos
que usan las simulaciones. El empalme suave puede cambiar las muestras y las
masas integradas. Conserva los archivos anteriores para reproducir resultados
previos. Para reemplazar una colección desde su notebook activa `EXPORT=True`
y `OVERWRITE_PROFILE=True`. La exportación está desactivada por defecto.

El método local divide por el paso radial y el método gravitatorio normaliza con
la energía del campo. Para un perfil individual usa `result.export_profile` y
`load_profile`. El perfil radial distribuido se llama `profiles_rad_lam_0_n_0_1.npz`.
Consulta la [guía de empalme](workflows/background-fitting.md).

### Inicialización 3D de tablas anteriores

La opción predeterminada `radial_interpolation="linear"` cambia la representación
de los perfiles en la malla. Para repetir una campaña usa `radial_interpolation="left"`
y la tabla original. Las tablas cortas ahora generan un error con ambos métodos.
Elige `radial_extrapolation="zero"` solo si quieres cortar el campo. Una ejecución
antigua que repetía el último valor fuera del perfil requiere revisar la condición
inicial. Guarda una copia de las tablas con `OutputConfig(copy_profiles=True)`.
Consulta el [contrato de muestreo](simulations.md#muestreo-de-amplitudes-radiales).
