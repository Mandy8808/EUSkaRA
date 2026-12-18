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
necesita calendario original; no supongas uniformidad selectiva. El notebook
muestra ambas rutas. Centro fijo por llamada: para objetos móviles, recentra
cada snapshot con iguales bordes y comprueba que las capas caben en todos.

<a id="validation"></a>

## Validación

`tests/test_radial.py` cubre campos constantes, capas vacías, esfera trasladada,
bordes, Gaussiana, tiempos irregulares, ventanas interpoladas, acumulados y
entradas inválidas. El workflow autónomo guarda volúmenes y grafica perfiles
instantáneos/promediados usando tiempos físicos del archivo.
