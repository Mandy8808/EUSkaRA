<a id="visualisation"></a>

# Visualización

[English](../visualization.md) · **Español**

Inspecciona resultados mediante `euskara.visualization` y el
[notebook de vistas y videos (original)](../../notebooks/analysis/05_visualization_and_videos.ipynb).
Permite cortes, perfiles, densidades, potenciales e historias de diagnósticos.
HTML no requiere codificador; MP4 opcional necesita FFmpeg.

Gráficos de simulación están en `simulation_plots`; auxiliares como
`colorBar_and_normaliz` y `colored_line`, en `plot_tools`. Fondos usan
`plotUsingPerf`, `plotUsingDiscSol`, `plotUsingSol`, `plotPerf`, exportados desde
`euskara.visualization` y raíz. Defaults Matplotlib y `get_colors` están en
`visualization.configuration`.

Guarda el run en directorio propio y pásalo al notebook o función. Hay figuras
/videos en [galleries](../../galleries) y datos de ejemplo en [runs](../../runs).
Consulta [frecuencias (original)](../../notebooks/analysis/03_frequency_analysis.ipynb) y [API](api.md).

<a id="scientific-videos"></a>

## Videos científicos

Abre una simulación guardada en NPZ o HDF5 con `Visualization(run)`. Los
tres ejemplos generan simulaciones pequeñas sin perfiles externos.

| Modo | Qué muestra | Salida necesaria |
| --- | --- | --- |
| [`plane`](../../notebooks/workflows/01_video_planes_and_profiles.ipynb) | Densidad en XY, XZ o YZ | Densidad o campo en el plano o en un volumen |
| [`profiles`](../../notebooks/workflows/01_video_planes_and_profiles.ipynb) | Corte, densidades de las componentes en escala lineal y logarítmica y partes reales | Campo complejo en el plano o en un volumen |
| [`volume`](../../notebooks/workflows/02_video_volume_3d.ipynb) | Rotación de la densidad 3D | `volume_rho` o `volume_psi` |
| [`split`](../../notebooks/workflows/02_video_volume_3d.ipynb) | Corte y volumen simultáneos de una misma instantánea | Igual que `volume` |
| [`transition`](../../notebooks/workflows/03_video_cinematic_transition.ipynb) | Evolución en un plano, acercamiento, inclinación y giro | Historia del plano y un volumen final coincidente, o una serie de volúmenes |

<a id="from-a-slice-to-a-rotating-volume"></a>

### Del corte al volumen en rotación

Para ahorrar espacio, guarda planos de densidad durante la evolución y un
único volumen final. Pasa esta configuración a `evolve` mediante `output_config`.
La lista explícita reemplaza las reglas predeterminadas. Incluye también los
diagnósticos que necesites. Consulta la [salida selectiva](selective-output.md).

```python
from euskara import OutputConfig, SaveRule, Final

output = OutputConfig(
    address="runs/my_simulation", format="hdf5", save_number=100,
    rules=[SaveRule("plane", ["rho"], ["xy"]),
           SaveRule("volume", ["rho"], selection=Final())],
)
```

Tras la simulación, revisa el cambio de cámara y el último cuadro antes de exportar.

```python
from euskara import Visualization

viewer = Visualization("runs/my_simulation")
movie = viewer.movie("transition", center="com", fps=24, height=720,
                     transition_seconds=3, orbit_seconds=8)
movie.preview(movie.cut).savefig("start_of_zoom.png")
movie.preview(-1).savefig("last_frame.png")
movie.save("remnant.mp4")
```

La barra naranja indica el avance del video y la etiqueta de tiempo indica
el tiempo físico. Con `freeze=True` (predeterminado) se mantiene el último
estado durante el giro. Para `freeze=False` guarda varios volúmenes, por
ejemplo con `Last(20)`. La cámara comienza en la primera instantánea común
e interpola los volúmenes en tiempo físico hasta el último plano elegido.
Los índices originales y los tiempos físicos deben coincidir en el empalme.
Un plano por sí solo carece de información de profundidad. Si seleccionas un
único volumen en `volume` o `split`, la cámara gira a tiempo constante.

<a id="optional-polarization"></a>

### Polarización opcional

Las flechas están **desactivadas por defecto**, incluso con varias
componentes. Un campo escalar o una simulación que solo guarde densidad no
requieren polarización. Para el siguiente ejemplo utiliza **otra regla de
salida**, `SaveRule("plane", ["psi"], ["xy"])`, y un campo cuyas primeras
dos componentes sean las de un vector cartesiano.

```python
profiles = viewer.movie("profiles", plane="xy", polarization=False)
vector = viewer.movie("profiles", plane="xy", polarization=(0, 1))
vector.preview(0)
```

Las flechas representan las partes reales de las componentes elegidas
divididas por la raíz de la densidad total. Dependen de la fase del campo.
Se ocultan cuando la densidad es inferior o igual al 0.1% del máximo del
plano. `polarization=True` elige el par cartesiano del corte (0 y 2 para XZ).
Un par explícito fija el orden. Se rechazan componentes inexistentes. En
`split` las flechas requieren `volume_psi`. En `transition` aparecen durante
la historia inicial del plano. En `volume` se muestra solo la densidad.
Para un perfil escalar basta la primera línea del ejemplo. El corte de los
perfiles pasa por el punto de la segunda coordenada más cercano a cero.
La leyenda muestra el valor real de la coordenada fija.

La llamada original `Visualization(run, (fig, axes)).video(...)` conserva
los paneles personalizados, las líneas y la reproducción en HTML. Ahora
muestra por defecto la densidad de un plano complejo. Para recuperar las
flechas anteriores indica `plot2D="polarization"`.

<a id="sampling-camera-and-export"></a>

### Muestreo, cámara y exportación

- `samples=slice(0, None, 2)` toma posiciones guardadas alternas. Para la
  transición incluye el volumen que coincide con el último plano.
  `movie.time` contiene el tiempo físico de cada cuadro. Un número fijo
  de cuadros por intervalo puede producir una velocidad física variable
  si el muestreo es irregular.
- `frames_per_sample=2` inserta un cuadro intermedio por intervalo antes
  del movimiento de cámara. La densidad se interpola linealmente. Para un
  campo complejo se alinea cada componente mediante la fase del producto
  interno, se interpolan las amplitudes y se restituye la fase. Con `omegas`
  en unidades angulares se multiplica cada componente por exp(+i ω t).
  Mide frecuencias con las instantáneas originales.
- `center="box"`, `"peak"`, `"com"` o una posición XYZ fija definen el
  centro del recorte 3D. `span` es la longitud del lado en unidades de la
  simulación. El recorte permanece dentro de la malla. El máximo puede
  saltar de un objeto a otro durante una colisión y el centro de masa
  cartesiano puede cambiar bruscamente al cruzar una frontera periódica.
  Elige un centro fijo cuando importe distinguir los objetos.
- `azimuth` y `elevation` se miden en grados. `transition_seconds` se
  reparte entre el acercamiento y la inclinación. `orbit_seconds` fija el
  periodo del giro. `opacity` controla la atenuación. El renderizado integra
  emisión y absorción a lo largo de rayos que atraviesan la densidad.
  Un píxel combina varias profundidades. Usa el plano para leer valores locales.
- `scale="log"` usa por defecto un intervalo fijo de seis décadas. Elige
  `"linear"` o pasa `limits=(1e-6, 1.)` para comparar corridas con la misma
  escala y evitar la búsqueda inicial del máximo. `cmap`, `title` y
  `background` controlan el estilo. El fondo admite `"black"` y `"white"`.
- `height` es la altura par en píxeles para un cuadro 16:9. `fps` indica
  los cuadros por segundo. `movie.preview(i)` devuelve una figura de Matplotlib.
  `movie.html()` y `movie.save("clip.html")` sirven para videos cortos
  dentro del límite de tamaño de Matplotlib. Usa MP4 con FFmpeg y libx264
  para videos largos. Para reemplazar un archivo indica `overwrite=True`.

<a id="output-by-variable-geometry-and-time"></a>

## Salida por variable, geometría y tiempo

[Salida selectiva](selective-output.md): `SaveRule`, `All`, `Last`, `TimeRange`,
`Final`, diagnósticos independientes, planos/ejes y coordenadas reales.

<a id="angular-and-temporal-averages"></a>

## Promedios angulares y temporales

[Promedios](radial-averages.md): `angular_average`, `temporal_average`, métodos,
volúmenes y tiempos físicos.

<a id="reference-and-local-runs"></a>

## Runs de referencia y locales

Consulta el [inventario](../../runs/README.md). Elige una corrida con `RUN_INDEX`
o `RUN_PATH`. Deja ambos valores predeterminados para usar
`EUSKARA_ANALYSIS_OUTPUT`. Sin
volúmenes de densidad ni onda, omiten promedios radiales completos. Lee la
[guía de análisis](analysis.md). El [workflow pequeño (original)](../../notebooks/workflows/visualize_generated_data.ipynb)
genera sus volúmenes y es el ejemplo completo más corto. Consulta
[lectura y recursos](output-planning.md) para detección de formato, muestras,
tiempos y lector de videos.

`Visualization.loadData` desactiva pickle por defecto. Los NPZ nuevos contienen registros numéricos. Para diagnósticos NPZ antiguos con objetos consulta [migración](migration.md#numeric-diagnostics).
