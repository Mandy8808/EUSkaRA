<a id="angular-and-temporal-density-averages"></a>

# Promedios angulares y temporales de densidad

[English](../radial-averages.md) · **Español**

`angular_average` y `temporal_average`, desde `euskara.observables` o raíz,
convierten volúmenes cartesianos en perfiles y medias temporales. Consulta
[visualización](visualization.md), [API](api.md),
[notebook radial (original)](../../notebooks/analysis/02_radial_profiles.ipynb) y
[workflow autónomo (original)](../../notebooks/workflows/visualize_generated_data.ipynb).

<a id="definition-and-discretization"></a>

## Definición y discretización

Para centro fijo **c**:

$$\bar n(t,r)=\frac{1}{4\pi}\int n(t,\mathbf c+r\hat{\mathbf u})\,d\Omega.$$

Se aproxima promediando densidad de centros de celdas en capas esféricas: suma
/división por conteo. Celdas uniformes tienen igual volumen; no añadas `r²` ni
seno angular. Una capa finita da promedio radial ponderado por volumen, no
integral superficial exacta en punto medio. Reduce grosor y refina malla;
capas muy finas pueden quedar vacías o mal muestreadas, especialmente en origen.

`angular_average(density,coordinates,radial_edges,center=(0,0,0))` retorna
`(radii,profiles,counts)`:

- Densidad real finita `(nx,ny,nz)` o `(nt,nx,ny,nz)`.
- Coordenadas: tres vectores uniformes crecientes, diccionario `x,y,z` o mallas
  dispersas de `RealGrid`. Pasos por eje pueden diferir; no admite ejes no
  uniformes ni mallas densas de coordenadas.
- Bordes radiales explícitos, crecientes y no negativos.
- Radios: puntos medios de capas, no media de radios de celdas.
- Perfiles `(nr,)` o `(nt,nr)`; capas vacías contienen `NaN`.
- Conteos por capa compartidos entre tiempos.

Cada capa incluye borde inferior y excluye superior, salvo la última que incluye
el extremo. Ignora celdas fuera del rango. Radio exterior debe caber en límites
coordenada-centro de los tres ejes; así evita esferas incompletas. No hay wrapping
periódico ni extrapolación. Índices/conteos se calculan una vez por llamada;
reduce un snapshot a la vez sin crear otro volumen 4D.

Para `psi` de forma `(nt,ncomponents,nx,ny,nz)`, forma primero
`np.sum(np.abs(psi)**2,axis=1)`. Promediar onda antes de cuadrar mide otra cosa.
Planos/líneas no recuperan promedio 3D sin hipótesis extra de simetría.

<a id="temporal-mean-and-cumulative-mean"></a>

## Media temporal y acumulada

`temporal_average(profiles,times,*,t_start=None,t_end=None,cumulative=False)` calcula

$$\langle n\rangle_{t,\Omega}(r)=\frac{1}{t_b-t_a}\int_{t_a}^{t_b}\bar n(t,r)\,dt.$$

El primer eje corresponde a tiempos físicos estrictamente crecientes; exige
al menos dos muestras. Trapecios admiten intervalos irregulares, no es media
aritmética. Intervalo por defecto completo; límites opcionales internos y duración
positiva. Interpola linealmente perfiles en extremos entre muestras, sin extrapolar.
Elige `t_start` tras transitorio para relajación. Resolución temporal limita precisión.

Con `cumulative=True` retorna `(sample_times,means)`: medias desde inicio a cada
tiempo, incluidos extremos interpolados y muestras interiores. Primera fila
`NaN` por duración cero. NaNs de capas vacías se propagan. Ventanas móviles requieren
llamadas sucesivas con límites distintos.

<a id="reading-saved-volumes"></a>

## Leer volúmenes guardados

Guarda `SaveRule("volume",["rho"])` en [salida selectiva](selective-output.md)
y lee sus tiempos reales:

```python
import numpy as np
from euskara.io import read_output
from euskara.observables import angular_average, temporal_average

saved = read_output("runs/my_simulation", "volume_rho", last=100)
coordinates = saved["coordinates"]
rmax = min(min(-v[0], v[-1]) for v in coordinates.values())
dr = max(v[1] - v[0] for v in coordinates.values())
edges = np.linspace(0, rmax, max(1, int(rmax / dr)) + 1)
r, profiles, counts = angular_average(saved["data"], coordinates, edges)
mean_profile = temporal_average(profiles, saved["time"])
t, cumulative = temporal_average(profiles, saved["time"], cumulative=True)
```

`last=100` carga últimos cien o todos si hay menos; `samples=slice(20,100,2)`
selecciona antes de leer. Los tiempos siguen selección. En archivos históricos,
lee `save_rho{index}` en orden `snapshot_index` y usa `time`. Sin tiempos se
necesita calendario original; no supongas uniformidad selectiva. Centro fijo por llamada: para objetos móviles, recentra
cada snapshot con iguales bordes y comprueba que las capas caben en todos.

<a id="saved-run-profiles"></a>

## Perfiles de simulaciones guardadas

El [inicio rápido](quickstart.md) genera la simulación gaussiana del ejemplo.
Lee los volúmenes una sola vez y compara dos radios con los datos reducidos.

```python
import numpy as np
from euskara.postprocessing import radial_profiles, core_history

p = radial_profiles("runs/example", np.linspace(0, 5, 11))
print(p["time"][-1], p["fraction_radii"][-1])
print(p["enclosed_mass"][-1, -1] / p["box_mass"][-1])
for radius in (1.5, 2.0):
    h = core_history(p, core_radius=radius)
    print(radius, h["mean_core_mass"], h["core_mass_std"])
```

`radial_profiles` da prioridad a `volume_rho` para la densidad total. Si solo
existe `volume_psi`, suma las densidades de las componentes. Con
`components=True` usa **únicamente** `volume_psi` tanto para el total como para
cada componente, incluso si los tiempos de ambos archivos son distintos.
Guarda el campo mediante `SaveRule("volume", ["psi"])`. Consulta el
[ejemplo de dos campos](../../notebooks/workflows/postprocessing.ipynb).
El cálculo mantiene en memoria una instantánea y sus arreglos de trabajo.
Para los radios fraccionarios ordena las distancias una vez mientras se
conserven la malla y el centro.

Con `components=True`, el resultado incluye `field_representation`. Solo
`"vector"` añade `direction_tensor`, `radial_mass` y `off_center_mass`. Un
triplete sin representación conocida conserva los perfiles y las sondas.
Para interpretar `"unknown"`, consulta el [análisis del remanente](analysis.md).

Elige un punto cartesiano, `center="com"` para el centro de masa de toda la
caja o `center="peak"` para el primer máximo de la densidad total en el orden
del arreglo. Todas las componentes comparten centro. El cálculo usa coordenadas
cartesianas sin corregir cruces periódicos. Revisa `centers` para detectar saltos
entre objetos. En polarización radial, el máximo puede pertenecer a una capa
alejada del centro de simetría. Conviene usar un centro conocido o el centro
de masa si el objeto está bien localizado.

Los bordes `edges` parten de cero y terminan en una esfera completa. `stride`
selecciona posiciones guardadas antes de leerlas. `t_start` y `t_end` conservan
las muestras guardadas en el intervalo cerrado. Verifica los límites efectivos
en `time`. Para integrar una subventana con extremos interpolados, pasa todos
los perfiles y tiempos a `temporal_average`.

| Resultado | Significado |
| --- | --- |
| `profiles`, `angular_std` | Media y desviación estándar poblacional de las densidades de las celdas dentro de cada capa en cada instante. El espesor de la capa y el gradiente radial contribuyen a la dispersión. |
| `mean_density`, `density_std` | Media y desviación cuadrática media de los perfiles de capa con pesos trapezoidales en tiempo físico. Ambas quedan indefinidas con una sola instantánea. |
| `shell_mass`, `enclosed_mass` | Suma de $n_i\Delta V$ por capa y acumulada hasta su borde exterior. Solo la última capa incluye el borde superior. Las capas vacías aportan cero. |
| `central_density`, `peak_density` | Media de las celdas más cercanas al centro dentro de la esfera, incluyendo empates, y máximo en toda la caja. |
| `rms_radius` | $\sqrt{\sum_i n_i r_i^2 / \sum_i n_i}$ dentro de la esfera exterior. |
| `fraction_radii`, `fractions` | Distancias mínimas de celdas que encierran las fracciones solicitadas (por defecto 0.50, 0.90 y 0.99) de las partículas dentro de la esfera exterior. |
| `box_mass` | Número de partículas en toda la caja, útil para comprobar qué fracción abarca la esfera exterior. |

Los radios se calculan con las distancias de las celdas y permanecen iguales
al cambiar los bordes intermedios. Si la esfera está vacía o la componente es
inactiva, los radios valen `NaN`. Prueba varios radios exteriores antes de
interpretar $R_{90}$ como medida de tamaño. El corte geométrico por sí solo
no determina si la materia está ligada gravitacionalmente.

Los perfiles tienen forma `(tiempo, capa)`. El prefijo `component_` añade
un eje después del tiempo. Así, `component_profiles` tiene forma
`(tiempo, componente, capa)` y `component_mean_density` tiene forma
`(componente, capa)`. Los radios fraccionarios de cada componente usan su propio
número de partículas en la esfera. Las densidades se suman, aunque en general
sus dispersiones no son aditivas. El [notebook de análisis](../../notebooks/analysis/02_radial_profiles.ipynb)
guarda los arreglos numéricos en `radial_history.npz` y los radios en
`radial_sizes.csv`.

<a id="validation"></a>

## Validación

`tests/test_radial.py` cubre campos constantes, capas vacías, esfera trasladada,
bordes, Gaussiana, tiempos irregulares, ventanas interpoladas, acumulados y
entradas inválidas. El workflow autónomo guarda volúmenes y grafica perfiles
instantáneos/promediados usando tiempos físicos del archivo.
