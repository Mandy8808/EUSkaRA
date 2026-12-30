[Inicio](index.md) · [Evolución](temporal-evolution/index.md)

<a id="analysing-saved-simulations"></a>

# Analizar simulaciones guardadas

[English](../analysis.md) · **Español**

La [colección de análisis (original)](../../notebooks/analysis/README.md) ofrece seis entradas
independientes a resultados existentes. Admite NPZ/HDF5 clásicos y selectivos
mediante lectores comunes. No inicia evolución.

1. [Inspeccionar (original)](../../notebooks/analysis/01_inspect_run.ipynb): metadata, ruta,
   streams disponibles, masa, energía y momento.
2. [Perfiles radiales (original)](../../notebooks/analysis/02_radial_profiles.ipynb): reducir
   un volumen a la vez, guardar centros/conteos y comparar ventanas tardías.
3. [Frecuencia (original)](../../notebooks/analysis/03_frequency_analysis.ipynb): sonda compleja
   fija, intervalo temporal y distinción entre fase y oscilaciones de densidad.
4. [Comparar runs (original)](../../notebooks/analysis/04_compare_runs.ipynb): curvas nativas
   sobre cobertura física común y medias radiales compatibles opcionales.
5. [Vistas y videos (original)](../../notebooks/analysis/05_visualization_and_videos.ipynb):
   cortes, proyecciones verdaderas y exportación explícita.
   Consulta [videos científicos](visualization.md#scientific-videos) para
   volúmenes en rotación, flechas opcionales y la transición entre 2D y 3D.
6. [Caracterización del remanente](../../notebooks/analysis/06_remnant_characterization.ipynb)
   mide el core y el halo, compara ventanas y contrasta candidatos de equilibrio.

<a id="campaign-inventory"></a>

## Buscar una campaña

Desde la raíz del repositorio, este ejemplo muestra el primer estado excitado
radial en todas las resoluciones disponibles. Los índices originales sirven
para `select_run` mientras se use el mismo inventario.

```python
from euskara.io.analysis import discover_runs

inventory = discover_runs("runs")
for i, row in enumerate(inventory):
    if row.get("experiment") == "proca_radial" and row.get("nodes") == [1]:
        print(i, row["gridlength"], row["resolution"], row["duration"], row["path"])
```

Cada fila incluye ruta, experimento, caso, variante, modelo, polarización,
$\ell$, nodos, longitud de caja, puntos por eje y duración configurada. El
modelo indica qué inicializador se usó. El ejemplo cartesiano multifrecuencia
utiliza `soliton` con una ley de transformación vectorial. El experimento
permite distinguirlo de un solitón escalar. Un guion indica información
desconocida o no aplicable. Comprueba `status` antes de elegir una fila.

Las [etiquetas de campaña](simulations.md#campaign-labels) proceden de
`run_metadata.json` o, en su ausencia, del archivo de texto. En las
[diez campañas históricas](../../runs/README.md), `historical=True` exige que
coincidan la carpeta del catálogo y la suma del archivo de parámetros en
`runs/SHA256SUMS`. En el caso histórico `two_frequencies` se desconocen los
nodos. El caso nuevo `nx0_ny1_nz2` tiene tres perfiles ocupados.
El inventario lee metadatos sin cargar los campos. Usa las
[sumas de comprobación](../../runs/README.md#checksums) para verificar las descargas.

Si solo hay parámetros históricos, `status` muestra `Historical data missing` y el comando
para obtener la campaña. Actualiza el inventario después de descargarla.
Si la descarga es parcial, `available_outputs` conserva las señales utilizables
y excluye las que dependen de punteros, incluida la malla espacial.
`select_run` detiene la selección si todas las señales están pendientes.
`trusted=True` no resuelve una descarga pendiente.

<a id="selection-time-and-memory"></a>

## Selección, tiempo y memoria

Los seis notebooks usan `euskara.io.analysis.select_run`. Revisa el inventario
y elige una corrida mediante `RUN_INDEX` o `RUN_PATH` en la celda de selección.
Los índices empiezan en cero. Este ejemplo selecciona la cuarta fila.

```python
RUN_INDEX = 3
RUN_PATH = ""
```

Para repetir un análisis, usa `RUN_INDEX = None` y una ruta como
`RUN_PATH = "runs/profile_proca_radial_n_1"`. Las rutas relativas parten de la
raíz del proyecto. Las absolutas pueden apuntar fuera del repositorio incluso
si el inventario está vacío. Con los valores predeterminados (`None` y `""`),
se usa `EUSKARA_ANALYSIS_OUTPUT`. La elección explícita tiene prioridad.
Si se indican ambos selectores, falta la selección o el valor es inválido,
la celda se detiene antes de escribir archivos de análisis.

Comprueba la ruta completa, la resolución, el tamaño de la caja, los tiempos
configurados, el número de componentes y los datos disponibles. Las corridas
antiguas pueden carecer de algunos metadatos. Los índices pueden cambiar al
actualizar el inventario. El análisis registra la ruta y los parámetros en
`source.json`.

Los guiones que representan datos ausentes solo aparecen al mostrar el
inventario. Filtra con las columnas numéricas originales de `table` y conserva
los índices. Los seis notebooks usan `runs/analysis/<nombre>-<digest>/`.
El identificador `digest` contiene los ocho primeros caracteres hexadecimales
del SHA-256 de la ruta absoluta resuelta de la simulación. Cada ejecución de
la celda de análisis del notebook 06 crea una subcarpeta `remnant-.../` con su
propio `source.json`. Los resultados anteriores conservan su ubicación, incluidas
las carpetas antiguas con identificadores de diez caracteres.

`euskara.io.analysis.iter_output` selecciona las muestras antes de leer cada
campo. Los perfiles radiales se calculan un volumen a la vez. Los videos
solo cargan los cuadros seleccionados. Los videos comparativos requieren
tiempos físicos y coordenadas del plano compatibles.

<a id="comparing-runs-at-shared-times"></a>

## Comparar simulaciones en un intervalo común

En el [notebook 04](../../notebooks/analysis/04_compare_runs.ipynb), añade cada
simulación a `RUNS` con una etiqueta distinta. El notebook registra las rutas
en `comparison_inputs.json`. Entre los historiales disponibles de masa, energía
y momento, toma el mayor de los tiempos iniciales y el menor de los finales.
Las figuras `run_comparison.png` y `comparison_mass_balance.png` usan ese
intervalo cerrado. Cada curva conserva sus propias muestras. El notebook avisa
si falta algún diagnóstico y se detiene si los intervalos no se solapan o si
alguna curva carece de muestras en el intervalo común.

Por ejemplo, con historiales en $[0,8]$ y $[1,7]$, ambas figuras muestran
$[1,7]$. La primera simulación conserva como referencias la masa y el momento
guardados en $t=0$. Si una simulación tiene absorbedor y falta el registro de
masa absorbida, se omite solo su balance corregido. Las demás curvas mantienen
los mismos límites temporales.

Con `COMPUTE_RADIAL = False`, el notebook 04 omite la lectura de volúmenes.
Tras comprobar el tamaño de los archivos, usa `COMPUTE_RADIAL = True` para comparar las
simulaciones que tengan `volume_rho` o `volume_psi`. El promedio usa el 40%
final del intervalo común de los **volúmenes**, que debe tener duración positiva.
Si cubren $[6.25,8]$ y $[5.25,7]$, coinciden en $[6.25,7]$ y el promedio se toma
en $[6.7,7]$. El promedio radial usa la regla del trapecio en tiempo físico.
Si un extremo cae entre dos muestras, `temporal_average` interpola linealmente
el perfil en ese instante. Las curvas de diagnóstico conservan sus tiempos
originales. Revisa `start` y `end` en `compared_radial_profiles.csv` y comprueba
si hay transitorios antes de interpretar el promedio.

<a id="interpreting-absorption-and-frequencies"></a>

## Absorción y frecuencias

`mass_history` usa el CSV de absorción si existe. Cuando el absorbedor está
activo y falta ese historial, el balance corregido queda sin determinar. Con
el absorbedor desactivado se usa la masa restante. Si la primera muestra es
tardía, el balance mide el cambio en la suma de masa restante y absorbida
desde esa muestra, normalizado por la masa restante en ese instante. La
corrección de masa no implica conservación de energía o momento con absorción.

<a id="frequency-probes"></a>

## De las muestras guardadas a las frecuencias con signo

Los NPZ nuevos contienen registros numéricos. Para diagnósticos NPZ antiguos con objetos consulta [migración](migration.md#numeric-diagnostics).

Pasa `diagnostics_config=DiagnosticsConfig(Frequency=True)` a `evolve`.
Con salida selectiva incluye `SaveRule("diagnostics", ["Frequency"])`
entre las reglas de salida. Cada componente se muestrea en una posición
fija elegida a partir de su máximo inicial de densidad. Define `run` como
el directorio de resultados. Usa al menos ocho tiempos físicos uniformemente
espaciados del propio diagnóstico.

En el notebook de frecuencias, usa `STREAM = "save_energies_Frequency"`
para elegir esta sonda cuando también se haya guardado una línea o un volumen
del campo complejo. Si faltan ambos, el notebook usa el diagnóstico automáticamente.

```python
import numpy as np
from euskara.io import read_output
from euskara.postprocessing import signal_spectrum

probe = read_output(run, "save_energies_Frequency")
t = probe["time"]
samples = np.asarray(probe["data"]["frequency_samples"])
if samples.ndim == 1:
    samples = samples[:, None]

for j, psi in enumerate(samples.T):
    if not np.any(psi):
        continue
    result = signal_spectrum(t, psi, complex_phase=True)
    print(j, result["peak_omega"], result["phase_omega"], result["phase_residual"])
    density = signal_spectrum(t, np.abs(psi)**2)
    print(j, density["peak_omega"])
```

Para $\psi=A e^{-iEt}$, la fase estima $E=-d\arg\psi/dt$. Por ejemplo,
$\exp(+0.4it)$ da $E=-0.4$. El pico de la FFT corresponde al máximo de
potencia en la malla de frecuencias. Revisa `phase_residual` antes de
identificar una pendiente con un único modo. Cerca de ceros del campo,
`phase_omega` puede ser `None`. Una densidad constante carece de pico
oscilatorio. Para señales reales se buscan solo frecuencias positivas.
`bin_width` y `nyquist` describen el muestreo.

Un desplazamiento constante $U_{\rm sim}=U_{\rm ref}+C$ desplaza la energía
estacionaria en $+C$. Resta $C$ únicamente si coinciden el modelo y la escala
y puedes justificar el desplazamiento. El [ejemplo del solitón](../../notebooks/analysis/legacy/README.md)
ilustra esta comprobación por separado. Consulta la [migración](migration.md#frequency-analysis).

<a id="nyquist-and-sampling"></a>

### Muestreo y frecuencia de Nyquist

Usa el intervalo físico $\Delta t$ **entre muestras guardadas**. Para $N$
muestras uniformes, `nyquist` es el límite angular $\pi/\Delta t$ y
`bin_width` es la separación $2\pi/(N\Delta t)$. Una ventana más larga
permite distinguir frecuencias más próximas. Guardar muestras con mayor
frecuencia eleva el límite de Nyquist.

En una señal real, `signal_spectrum` resta la media, aplica la ventana de
Hann y devuelve los índices de frecuencia desde 1 hasta $\lfloor N/2\rfloor$.
Con $N$ par, el último valor es Nyquist y aparece una sola vez. Con $N$
impar, el último queda medio intervalo de frecuencia por debajo de ese
límite. `power` contiene el módulo al cuadrado de la FFT sin duplicar la
potencia de los términos interiores.

Una densidad que alterna entre 3 y 1 cada unidad de tiempo tiene periodo 2.
Su frecuencia angular es $\pi$.

```python
import numpy as np
from euskara.postprocessing import signal_spectrum

k = np.arange(64)
density = 2.0 + (-1.0)**k
result = signal_spectrum(k, density)
np.testing.assert_allclose(result["peak_omega"], np.pi)
assert result["omega"].size == 32
print(result["peak_omega"], result["nyquist"])
```

En el campo complejo, `complex_phase=True` conserva el espectro con signo.
En el límite exacto las muestras de $e^{+i\pi k}$ y $e^{-i\pi k}$ coinciden.
El valor positivo del extremo es una convención de la FFT. Ni el pico ni la
pendiente de fase permiten determinar el signo en ese punto. Si el máximo
está cerca del límite, repite el cálculo con menor $\Delta t$ entre salidas
para comprobar si hay aliasing.

### Varios picos y espectrograma de densidad

En [03_frequency_analysis.ipynb](../../notebooks/analysis/03_frequency_analysis.ipynb)
elige una componente, una sonda fija y un intervalo con muestreo uniforme.
El notebook ordena hasta cinco máximos interiores por espectro en
`frequency_peaks.csv`. La prominencia inicial mínima es $10^{-3}$ de la
potencia máxima y la separación mínima es de dos bins. Revisa los extremos
en el espectro completo. La lista puede cambiar al variar los umbrales o
el intervalo. Un pico secundario puede surgir por fuga espectral.

Con densidad variable y al menos 32 muestras, también guarda
`density_spectrogram.png` y `density_spectrogram.npz` con los tiempos
centrales de las ventanas, frecuencias angulares y potencia en escala lineal.
La STFT usa ventanas de Hann completas de $L=\min(256,\lfloor N/2\rfloor)$
muestras, un solapamiento cercano al 75 % y la sustracción de la media
local. La separación es $2\pi/(L\Delta t)$. Una ventana más corta mejora la
localización temporal a costa de la resolución en frecuencia.

Si hay dos frecuencias $\omega_1$ y $\omega_2$ en un mismo campo, busca un
batido a $|\omega_1-\omega_2|$ en la densidad de esa componente. Cada campo
puede tener su sonda en una posición diferente. Para sumar densidades usa
un mismo punto espacial.

<a id="postprocessing"></a>

## Posprocesamiento

Usa `euskara.postprocessing` para analizar una simulación guardada. Si trabajas
con notebooks anteriores, consulta los [cambios de importación](migration.md#saved-run-imports).

El [notebook de ejemplo](../../notebooks/workflows/postprocessing.ipynb)
combina una evolución corta con controles sintéticos. Para analizar directamente
la salida del [inicio rápido](quickstart.md), ejecuta lo siguiente.

```python
import numpy as np
from euskara.postprocessing import core_history, probe_spectra, radial_profiles

run = "runs/example"
signal = probe_spectra(run)
profiles = radial_profiles(run, np.linspace(0., 5., 11))
h = core_history(profiles, core_radius=1.5)
print(profiles["fraction_radii"][-1])
print(h["mean_core_mass"], h["core_mass_std"], h["relative_core_drift"])
print(signal["components"][0]["phase"]["bin_width"])
```

`probe_spectra` conserva los índices de las componentes y usa `None` para una
señal nula. El intervalo de 0.5 del ejemplo es demasiado corto para resolver
frecuencias cercanas. Selecciona `t_start` y `t_end` en corridas largas e inspecciona
el residuo de fase, el ancho de bin y la frecuencia de Nyquist.

`core_history` necesita volúmenes de densidad o del campo complejo. Cuenta cada
celda por su centro y suma $\rho\,\Delta V$ dentro de $r<R_c$ y en el halo
$R_c\le r\le R_{\rm out}$. Elige $R_c$ entre los bordes interiores. El halo
así definido puede incluir materia no ligada. Las partículas exteriores se cuentan por separado.
`mean_density` y `density_std` son la media y dispersión temporales de cada
capa, ponderadas por trapecios. `relative_core_drift` compara los extremos
de la ventana con la masa inicial de esa ventana. Repite con varios radios,
ventanas, centros y resoluciones antes de interpretar una posible estabilidad.

En un intervalo lineal explícito, `fit_growth(t, y, t_start=a, t_end=b)`
ajusta $\log y$ para una envolvente positiva. Para una norma cuadrática
$N_J \propto e^{2\Gamma t}$ indica `squared=True`. Se informan $\Gamma$ y el
residuo RMS logarítmico. `mode_sidebands(E, eigenvalues)` da las posibles
frecuencias del campo $E\pm|\operatorname{Im}\lambda|$ con la misma referencia
de potencial y unidades. El espectro de densidad puede mostrar diferencias.

`match_profiles` compara la densidad total con un conjunto de fondos
`RadialProfile` en unidades de evolución hasta `r_max`. Utiliza el error
relativo $L^2$ con peso $r^2\Delta r$. A escala fija compara los perfiles
suministrados. Con autointeracción nula se puede ajustar una escala común
$s$ mediante `scale_bounds`, usando $\psi_s(r)=s^2\psi(sr)$ y $E_s=s^2E$.
El ajuste es aproximado y depende de la biblioteca de candidatos. Las
fracciones de partículas corresponden al modelo ajustado. Contrasta cada
componente y frecuencia por separado antes de identificar un remanente
multifrecuencia.

<a id="remnant-characterization"></a>

## Caracterización del remanente

El [ejemplo autocontenido](../../notebooks/workflows/remnant_characterization.ipynb)
genera sus propios datos. El [notebook de análisis](../../notebooks/analysis/06_remnant_characterization.ipynb)
lee una campaña existente. El ejemplo supone que `run` cubre ambos extremos
y tiene varios volúmenes por ventana. Elige una carpeta nueva para cada informe.

```python
from euskara.postprocessing import characterize_remnant, remnant_candidates, stability_report

models = remnant_candidates(multifrequency_fractions=(.2, .4, .6))
result = characterize_remnant(
    run, t_start=3000., t_end=4000., components=True,
    core_method="profile_fit", candidates=models, tolerance=.10,
    output_dir="reports/late_remnant",
)
print(result["notes"])
for row in result["comparison"]:
    print(row["name"], row["density_error"], row["agreement_radius"])
core = result["core"]
if core is not None:
    print(core["core_radius"], core["mean_core_mass"])
    check = stability_report(core, windows=[(3000., 3500.), (3500., 4000.)])
    for w in check["windows"]:
        print(w["interval"], w["statistics"]["core_mass"])
```

`characterize_remnant` devuelve `profiles`, `core`, `halo`, `stability`, `frequencies`,
`equilibrium`, la clasificación `comparison` y las aclaraciones `notes`.
Con `output_dir` guarda un resumen, las tablas CSV disponibles y `remnant.png`.
Protege los archivos existentes. Para obtener la figura en memoria usa
`euskara.visualization.postprocessing.plot_remnant(result)`. Con `components=True`
lee los volúmenes complejos si existen. Usa `components=False` para la
densidad total y `use_potential=False` para omitir el potencial.
La esfera por defecto cabe en la malla si el centro permanece fijo. Para
centros móviles se usa un cuarto de la extensión del eje más corto. Reduce
`edges` si el desplazamiento lleva la esfera fuera de la malla.

<a id="the-core-and-the-surrounding-material"></a>

### El core y la materia circundante

Elige `core_method` en el análisis completo o `method` en `core_history`.
Cada método fija un radio para todo el intervalo. Así se evita confundir
el desplazamiento de la frontera con transporte de partículas.

| Método | Selección |
| --- | --- |
| `fixed` | Indica un borde interior mediante `core_radius`. Es la opción predeterminada de `core_history`. |
| `half_density` | Interpola el primer cruce descendente de la mitad del máximo del perfil promedio y toma el borde interior más cercano. Admite un core radial hueco. |
| `mass_fraction` | Primer borde interior que encierra al menos la fracción `mass_fraction` (0.5 por defecto) del número medio dentro de la esfera exterior. |
| `profile_fit` | Radio de acuerdo continuo con el mejor ajuste de densidad. Es la opción predeterminada del análisis completo. |

`core_mass`, `halo_mass` y `exterior_mass` son números de partículas. Su suma
es `box_mass`. El halo es geométrico y puede incluir partículas que escapan.
`core_component_fraction` divide el número de cada componente en el core
por el total del core. `core_fraction` y `halo_fraction` usan la caja completa.
`boundary_mass_fraction` mide la capa cartesiana exterior de una celda de
espesor, que puede solaparse con las regiones anteriores. `core_position`
es el centro elegido. `central_density` promedia las celdas más cercanas y
`peak_radius` mide la distancia al máximo de la caja. `core_rms_radius`
usa las distancias reales dentro del core. Las fracciones indefinidas dan NaN.

<a id="time-windows"></a>

### Ventanas temporales

`stability_report` usa pesos trapezoidales en tiempo físico. En cada ventana
mide la variación relativa de la densidad promediada angularmente,

$$
\delta_{\rm core}(t)=
\left[\frac{\sum_{j\in C}c_j(t)[n_j(t)-\langle n_j\rangle_t]^2}
{\sum_{j\in C}c_j(t)\langle n_j\rangle_t^2}\right]^{1/2}.
$$

El conjunto $C$ contiene las capas del core pobladas durante toda la ventana
y $c_j$ cuenta sus celdas. La curva general usa todo el intervalo. Cada
ventana devuelve también la media, desviación estándar, dispersión relativa,
deriva entre extremos, pendiente por mínimos cuadrados y amplitud pico a pico.
El radio RMS permite seguir los cambios de tamaño. Para obtener una frecuencia
angular se exigen al menos ocho muestras uniformes y un pico tras eliminar
la tendencia desde el segundo bin de la FFT hasta antes de Nyquist.

La tasa opcional `relaxation_rate` mide la envolvente de una magnitud
oscilante. Incluso con amplitud constante, ajustar una recta sobre ciclos
incompletos puede alterar la altura de los máximos y simular amortiguamiento.
Para evitar ese sesgo se interpola entre los dos mínimos vecinos de cada
máximo y entre los dos máximos vecinos de cada mínimo. La mitad de la
diferencia absoluta respecto a esa referencia local estima la amplitud.

El estimador aplica los siguientes controles.

- Exige al menos ocho muestras por período estimado, extremos alternos con
  prominencia de al menos el 5 % del rango sin tendencia y separaciones entre
  extremos del mismo tipo dentro del 25 % del período. Refina los extremos
  por interpolación cuadrática.
- Descarta los extremos sin vecinos a ambos lados. Exige al menos cuatro
  máximos y cuatro mínimos interiores. Ajusta $\log A$ frente al tiempo por
  separado en cada grupo. Cada ajuste debe cubrir un rango logarítmico
  superior a 0.01 y tener $R^2\geq0.9$.
- Las pendientes deben tener el mismo signo y diferir como máximo en el 25 %
  de la mayor pendiente en valor absoluto. La tasa es el negativo de su media
  en unidades de tiempo inverso de la simulación. Un valor positivo indica
  amortiguamiento y uno negativo indica crecimiento.

`relaxation_extrema` cuenta los extremos interiores utilizados y
`relaxation_r2` da el menor de los dos coeficientes de determinación.
Ambos ajustes comparten muestras y su acuerdo sirve como control de
consistencia. `None` indica que la tasa quedó sin resolver. Ese resultado
es insuficiente para concluir que la tasa es cero o que el objeto es estable.

<a id="core-validation"></a>

### Validación del core

El [ejemplo reproducible](../../notebooks/workflows/core_stability.ipynb)
genera un estado fundamental perturbado y compara las cuatro aperturas en los
25 volúmenes de una evolución corta de $40^3$ celdas. Contrasta los números
de partículas del core, halo y exterior y el radio RMS con sumas cartesianas
directas. Estos resultados ilustran la dependencia del radio en el intervalo
$0\leq t\leq6$, con radio exterior 8. La dispersión es la desviación estándar
temporal ponderada dividida por la media de $N_c$. La deriva es
$(N_c(t_f)-N_c(t_i))/N_c(t_i)$.

| Método | $R_c$ | $\langle N_c\rangle$ | Dispersión | Deriva |
| --- | ---: | ---: | ---: | ---: |
| `fixed` | 3.0 | 2.33027 | 0.144 % | +0.469 % |
| `half_density` | 1.0 | 0.47865 | 0.785 % | +1.980 % |
| `mass_fraction` (50 %) | 1.5 | 1.26530 | 0.554 % | +1.498 % |
| `profile_fit` (5 %) | 2.5 | 2.14150 | 0.243 % | +0.777 % |

En los mismos datos, una tolerancia del 10 % da acuerdo hasta el último
borde. En ese caso solo se obtiene una cota inferior de la extensión del
acuerdo. Ninguno de estos radios establece si la materia está ligada
gravitacionalmente. Compara $N_c$, el radio RMS, las densidades central y
máxima y $\delta_{\rm core}$ en conjunto. Mantén la apertura elegida al
cambiar de ventana temporal.

El notebook prueba también 288 señales sintéticas con una tendencia lineal,
16 fases, seis cadencias y tasas $0,\pm0.025$. Los 96 controles de amplitud
constante dejaron la tasa sin resolver. Las otras 192 estimaciones tuvieron
el signo correcto y errores absolutos inferiores a $10^{-4}$. Esta prueba
cubre oscilaciones aisladas. Los batidos, la presencia de varios objetos o
un período variable pueden invalidar la interpretación exponencial.

El [notebook para campañas guardadas](../../notebooks/analysis/06_remnant_characterization.ipynb)
registra los cuatro métodos en `aperture_windows.csv`, incluidos los radios
sin resolver o acotados. Reutiliza los mismos perfiles para el intervalo
completo y sus dos mitades. Ambas mitades comparten el punto medio.
Si la deriva cambia de signo, conviene inspeccionar la serie temporal
antes de sacar conclusiones.

<a id="identifying-the-remnant"></a>

### Identificación del remanente

`identify_remnant(profiles, candidates=models)` compara la densidad media
con fondos fundamental ($n=0$), lineal excitado ($n=1$), radial
($\gamma=1,n=0$) y multifrecuencia ($n_x,n_y=0,1$). La referencia
multifrecuencia predeterminada tiene $N_y/N=0.6$. `remnant_candidates`
resuelve otras fracciones por continuación con $N=43.5$ en unidades del
fondo. Un barrido finito ordena las opciones ensayadas. También puedes
pasar un diccionario de nombres y objetos `RadialProfile`. Si hay
autointeracción, proporciona fondos con el mismo acoplamiento a escala fija.
Para omitir el ajuste usa `candidates=False` con un radio geométrico.

#### Refinar la fracción y revisar las comprobaciones

Usa `refine_fractions` en `identify_remnant` o `characterize_remnant` con
los fondos predeterminados. Esta opción sustituye la plantilla fija de 0.6.
Para una biblioteca propia o una lista fija usa solo `candidates`. Elige
al menos dos fracciones crecientes estrictamente entre cero y uno.

```python
from euskara.postprocessing import characterize_remnant

report = characterize_remnant(
    run, components=True, use_potential=True,
    refine_fractions=(.2, .3, .4, .5), fraction_tol=.001,
    output_dir="reports/refined_remnant",
)
eq = report["equilibrium"]
if eq is not None:
    print(eq["name"], eq["configuration"], eq["identification"], eq["checks"])
    search = eq["fraction_search"]
    print(search["fraction"], search["at_boundary"])
    print(eq["component_indices"], eq["component_fractions"], eq["component_errors"])
    print(eq["frequency_error"], eq["relative_frequency_error"])
```

En cada ensayo se resuelve el equilibrio $(0,1)$ y se reajusta la escala
radial a la misma densidad total. Se minimiza el error entre los vecinos
de la mejor muestra inicial. Las muestras iniciales, incluidos los extremos,
siguen siendo candidatas. Solo el mejor ajuste multifrecuencia compite con
las demás familias. Consulta todos los ensayos en `fraction_scan.csv`.
Si `at_boundary` es verdadero, prueba un intervalo más amplio. Varía la
malla inicial para buscar otros mínimos. La tolerancia numérica
`fraction_tol` no mide la incertidumbre física.

El [ejemplo controlado de la Fig. 6](../../notebooks/workflows/remnant_characterization.ipynb)
muestrea un equilibrio conocido. En el orden del solucionador la fracción
corresponde a la componente excitada. Con `component_indices=[1,0]`, los
canales guardados $(x,y)$ tienen nodos $(1,0)$ y el valor ajustado de
$N_y/N$ es $1-f$. La malla inicial omite el valor introducido $f=0.35$.
Con los mismos datos cartesianos, 14 y 42 capas dan aproximadamente
0.658 y 0.651 para la fracción del canal $y$. Esta comparación evalúa el
promedio radial. La resolución espacial de la evolución permanece fija.

#### Interpretar el informe de identificación

`name` indica el mejor ajuste en densidad. `configuration` conserva la
candidatura provisional si hay acuerdo en densidad y ninguna comprobación
la contradice. Consulta `identification` y las comprobaciones individuales
de `checks` en memoria o en `summary.csv`.

| Identificación | Interpretación |
| --- | --- |
| `density_only` | Hay acuerdo en densidad. Faltan las comparaciones independientes de componentes y energías desplazadas. |
| `partial` | Hay información adicional y queda al menos una comprobación incompleta. |
| `supported` | Concuerdan la densidad, los perfiles por componente y las frecuencias resueltas con las energías desplazadas. |
| `conflict` | Las componentes o frecuencias contradicen el ajuste. |
| `unresolved` | Falla el acuerdo global o continuo en densidad sin otro conflicto. |

Estas etiquetas resumen los diagnósticos. No asignan una probabilidad a
la identificación. Para descartar un ajuste por componentes se usa el error
relativo conjunto. El respaldo completo exige además que cada componente
asignada cumpla `tolerance`, que el potencial cubra la malla de comparación
y que haya una frecuencia medida por amplitud activa. Las frecuencias
distintas deben separarse más de dos bins de la FFT. Una sola amplitud
radial compartida por varios campos carece de asignación única a un canal.

`equilibrium.csv` relaciona las componentes del modelo con los canales
guardados e incluye `component_relative_l2`, normalizado por la norma de la
componente observada. `energy_comparison.csv` incluye el residuo con signo y
`relative_frequency_error` $=|\omega-E_{\rm shifted}|/|E_{\rm shifted}|$.
Multiplica por 100 para obtener el porcentaje. Si el denominador es cero,
el error relativo queda indefinido. Las frecuencias introducidas sin el
ancho de bin permiten calcular residuos, pero falta resolución conocida
para verificar el acuerdo espectral.

#### Ajuste de densidad y energías

A acoplamiento cero el ajuste usa $f_s(r)=s^2 f(sr)$, $N_s=sN$ y $E_s=s^2E$.
Los límites automáticos van de la mitad al doble de la raíz cuarta del
cociente entre densidades máximas, dentro del dominio del modelo. Fija
`scale_bounds=(1., 1.)` para conservar la escala. El ajuste evalúa cada
modelo en el radio medio de las celdas de cada capa poblada hasta `r_max`.
Ordena el error relativo $L^2$ ponderado por el número medio de celdas.
Refina la malla radial para evaluar el efecto de esta aproximación.

El intervalo de acuerdo empieza en la primera capa resuelta y termina
antes de que $|n_j-n_j^{\rm eq}|/\max(n_j,0.01n_{\max})$ supere
`tolerance`, que vale 0.10 por defecto. Deben coincidir al menos tres
capas, incluido el máximo. `radius_censored=True` indica una cota inferior
en la última capa ensayada. Si el core llena la esfera, incluye su superficie
exterior. Sin un radio resuelto, `core`, `halo` y `stability` quedan en `None`.
Puede existir acuerdo local aunque el ajuste global falle.

La primera entrada describe el mejor modelo ensayado. Los nodos, amplitudes
centrales, derivadas, números de partículas y energías pertenecen al modelo.
`configuration` ofrece un candidato provisional y requiere acuerdo local y
global en densidad. El código compara las componentes mediante la permutación
de menor error en la base guardada. Señala errores excesivos por componente
y discrepancias superiores a dos bins de la FFT con una única frecuencia
o con las energías desplazadas. Una rotación de base puede mezclar las
componentes.

**¿Qué representan los tres canales?** Con `components=True`, `radial_profiles`
y `characterize_remnant` leen el valor de `field_representation` y comprueban
la declaración del modelo. Un ajuste llamado `"radial"` describe una plantilla
de densidad. La prueba de polarización usa el campo vectorial complejo de
forma independiente.

| Campo en `volume_psi` | `field_representation` en el informe | Prueba de polarización |
| --- | --- | --- |
| Proca o vector cartesiano declarado | `"vector"` | Proyecciones lineal y radial |
| Escalares, incluido `ell_boson` con $\ell=1$ | `"scalar"` | Se omite |
| Triplete sin ley de rotación conocida | `"unknown"` | Se omite con una nota |
| Solo densidad total o `components=False` | `None` | No disponible |

En el [ejemplo ejecutable](../../notebooks/workflows/remnant_characterization.ipynb),
un Proca radial y un multiplete $\ell=1$ tienen la misma densidad inicial.
Ambos conservan los perfiles y las sondas por canal. El resultado escalar
devuelve `polarization=None` y `polarization_metrics={}`.
Para un vector cartesiano, `polarization_metrics` mide la
fracción en la proyección radial fuera del origen y el mayor autovalor de
la matriz real normalizada de correlación del campo. Si una sola de esas
fracciones alcanza 0.95 se asigna la etiqueta radial o lineal correspondiente.
Con la densidad sola, `polarization` queda indeterminada.

Para datos antiguos con tres canales sin declarar, indica la base únicamente
si la conoces. Usa `field_representation="scalar"` para escalares independientes
o `field_representation="vector"` para amplitudes cartesianas. Se rechazan
las opciones que contradigan los metadatos o el modelo. Si guardaste un
resumen sin la representación, vuelve a procesar `volume_psi` para medir la
polarización. La columna de valores de `summary.csv` registra la representación.

La convención es $\psi_a\propto e^{-iE_at}$. Primero se buscan las sondas
`Frequency` y luego las posiciones fijas de los máximos iniciales de
`volume_psi`. Se excluyen el bin cero y Nyquist de la comparación con signo.
Una componente ausente o un muestreo irregular pueden impedir la medición.
Revisa `phase_omega`, `phase_residual` y `bin_width`. Los archivos antiguos
con objetos requieren activar `trusted=True` tras verificar su origen.

En el mismo intervalo, `potential_offset` calcula el desplazamiento común

$$
\Delta U=\frac{\sum_{\mathbf{x}} n_{\rm eq}(\mathbf{x})
[\langle U_{\rm num}(\mathbf{x})\rangle_t-U_{\rm eq}(\mathbf{x})]}
{\sum_{\mathbf{x}} n_{\rm eq}(\mathbf{x})},
\qquad E_a^{\rm shifted}=E_a^{\rm eq}+\Delta U.
$$

El promedio usa trapecios y las celdas cartesianas comunes en el sistema
del remanente, con traslaciones lineales y sin envoltura periódica.
`potential_truncated` señala una limitación del dominio del modelo.
Una única instantánea final es insuficiente. Sin cobertura, las energías
desplazadas y los errores de frecuencia quedan en `None`. `frequency_error`
es la frecuencia medida menos la energía desplazada en el orden emparejado.
El desplazamiento se aplica una sola vez a las energías del fondo.
Los autovalores de las perturbaciones permanecen invariantes. Cuando hay
mediciones, `energy_comparison.csv` vincula cada componente del modelo con
su canal guardado y deja en blanco las comparaciones sin desplazamiento.

<a id="centres-and-averaging"></a>

## Centros y promedios

La [guía de perfiles](radial-averages.md#saved-run-profiles) explica cómo usar
`center="com"` y `components=True`. Reutiliza el resultado de `radial_profiles`
con distintos radios en `core_history` sin volver a leer los volúmenes. Para
obtener solo perfiles y conteos con menos memoria, usa `radial_history`.

Consulta [promedios radiales](radial-averages.md). Centro fijo y seguimiento del
máximo son explícitos; el máximo puede saltar entre objetos al fusionar. Se
exportan centros/conteos. Se exigen capas completas, sin recentrado periódico
implícito. Las medias temporales integran por trapecios en tiempo físico y
ventanas elegidas.

<a id="related-workflows-and-validation"></a>

## Workflows relacionados y validación

El [estudio de seis solitones (original)](../../notebooks/absorbing_boundary_study/README.md)
añade corrientes entrantes/salientes, continuidad local y tres vistas sincronizadas.
[Absorción (EN, estudio especializado)](../temporal-evolution/absorbing-boundaries.md) define el historial exacto;
[planificación](output-planning.md) indica qué guardar.

El [archivo de notebooks](../../notebooks/analysis/legacy/README.md) incluye el ejemplo actualizado del solitón.
`tests/test_analysis_workflow.py` comprueba señales analíticas y salidas NPZ/HDF5
sintéticas reales. No ejecuta simulaciones de investigación.
