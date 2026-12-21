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
