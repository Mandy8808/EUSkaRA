[Inicio](index.md) · [Evolución](temporal-evolution/index.md)

<a id="analysing-saved-simulations"></a>

# Analizar simulaciones guardadas

[English](../analysis.md) · **Español**

La [colección de análisis (original)](../../notebooks/analysis/README.md) ofrece cinco entradas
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

<a id="selection-time-and-memory"></a>

## Selección, tiempo y memoria

Los cinco notebooks usan `euskara.io.analysis.select_run`. Revisa el inventario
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

Cada stream conserva sus tiempos físicos. Comparar runs no
equipara snapshots con tiempos. Videos comparativos rechazan calendarios o
coordenadas incompatibles sin interpolación silenciosa. Tiempos inválidos dan error.

`euskara.io.analysis.iter_output` selecciona posiciones antes de cargar campos.
Las reducciones radiales usan memoria acotada y guardan NPZ reducidos, sin segunda
historia completa. Los videos cargan cuadros seleccionados con salto. Derivados
van en `runs/analysis`, separados de los datos fuente.

<a id="interpreting-absorption-and-frequencies"></a>

## Absorción y frecuencias

`mass_history` usa el CSV de absorción si existe. Sin historial, el balance
corregido no está disponible. Para salida tardía, el balance es relativo al primer
total restante+masa absorbida guardado. No se afirma conservación corregida de
energía o momento con absorción.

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
from euskara.observables.analysis import signal_spectrum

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
y puedes justificar el desplazamiento. El [ejemplo del solitón](../../notebooks/analysis/legacy/soliton_frequency.ipynb)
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
from euskara.observables.analysis import signal_spectrum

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

<a id="postprocessing"></a>

## Posprocesamiento

El [notebook de ejemplo](../../notebooks/workflows/postprocessing.ipynb)
combina una evolución corta con controles sintéticos. Para analizar directamente
la salida del [inicio rápido](quickstart.md), ejecuta lo siguiente.

```python
import numpy as np
from euskara.observables.postprocessing import core_history, probe_spectra

run = "runs/example"
signal = probe_spectra(run)
h = core_history(run, np.linspace(0., 5., 11), core_radius=1.5)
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
así definido puede incluir materia no ligada. La masa exterior queda excluida.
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

<a id="centres-and-averaging"></a>

## Centros y promedios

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
