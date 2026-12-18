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

<a id="explicit-package-exports"></a>

## Exportaciones explícitas de paquetes

Todos los namespaces de paquete declaran `__all__`. Se conservan las funciones
y clases de EUSkaRA, incluidos los 89 nombres raíz, kernels avanzados y servicios
directos de preparación. Fondos usa imports explícitos con los mismos 22 nombres
declarados. Este cambio no reduce la API científica.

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
validado. Diagnósticos siguen ese orden; se rechazan claves desconocidas,
valores no booleanos y `Ji=True` antes de preparar salida.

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
`1.2.0rc2`. Actualiza los imports directos antes de usar este checkout. También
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

`fitting` recibe `active=None` al final y lo pasa a `algebSyst`, reemplazando
`remNul`. Cambia `remNul=False` por `active=None` y `remNul=True` por máscara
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

Referencias pasaron de `simulation_data/<name>/` a `runs/<name>/` sin cambiar
contenido. Nuevos notebooks de investigación usan `runs/local/<name>/`; workflows
pequeños, `runs/workflows/<notebook>/`. Consulta [inventario](../../runs/README.md).
Runs locales n=0 retirados durante limpieza deben regenerarse para sus análisis
legacy. Ese traslado no cambió algoritmos.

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
coherentes al mismo componente, suma amplitudes primero. `gamma=1` solo para
perfiles reducidos de amplitud física `r*s(r)`; densidad ya física usa `gamma=0`.

`quad` interpola densidad; puede diferir a resolución finita de cuadrar una
amplitud interpolada. Recalcula masas derivadas y revisa convergencia radial.
Notebooks actuales forman densidad explícita; archivos históricos conservan bytes
y requieren migración antes de ejecutar. Fondos ya aportaban cuadrados.

Métodos `quad`, `simpson`, `trapz`, `trapezoid`; últimos dos usan el mismo trapecio
SciPy. Métodos desconocidos dan `ValueError`. Radios finitos, no negativos,
estrictamente crecientes; densidad finita, real, no negativa y alineada.
Interpolación cuadrática por defecto necesita tres muestras.
