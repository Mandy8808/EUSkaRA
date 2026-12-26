# Conservación del momento lineal con EUSkaRA

Todas las simulaciones se ejecutan mediante **`euskara.evolve`**, con potencial periódico, sin pared absorbente y con el diagnóstico existente `Pi`. No hay integrador propio ni modificaciones del paquete EUSkaRA. El estudio separa error de representación inicial, deriva durante la evolución, convergencia espacial y convergencia temporal.

## Notebooks

Ejecuta con el kernel `ciencia`, en orden:

1. [Validación](01_diagnostic_validation.ipynb): ondas planas, suma de componentes, P=Mv en un perfil localizado y error inicial del solitón al variar la malla. No evoluciona campos; contrasta el `Pi` existente con una expresión independiente de Parseval.
2. [Solitón en movimiento](02_single_moving_soliton.ipynb): referencia sencilla con momento inicial distinto de cero.
3. [Colisiones sin pared](03_collision_no_absorber.ipynb): dos velocidades opuestas y caso con velocidad común añadida. Fase relativa configurable por el usuario.
4. [Convergencia espacial](04_spatial_convergence.ipynb): aumenta N con L, condiciones físicas, duración y **dt efectivo fijos**.
5. [Convergencia temporal](05_temporal_convergence.ipynb): reduce dt con **N y campo inicial fijos**; verifica la identidad del campo inicial guardado por EUSkaRA.
6. [Comparación](06_compare.ipynb): tablas, curvas, vídeos xy/xz/yz y datos originales de `gravity_boundary_study` como referencia separada.

El caso perfectamente simétrico puede ocultar errores por cancelación. Los barridos incluyen un solitón en movimiento y una colisión con boost común. No se presupone que P₀ sea exactamente cero: se utiliza el valor medido en cada ejecución.

## Configuración

`_momentum.py` contiene configuración, construcción de modelos y análisis. Su función `run` llama a `eu.evolve`; no contiene ningún bucle de integración ni implementa operadores de evolución.

Los parámetros comunes se definen en `DEFAULTS`: L=64, N=64, duración=40, dt solicitado=0.0625, 80 intervalos de salida, cutoff=8 y rapidez=0.4. Se usa el perfil bosónico n=0 del repositorio, sin autointeracción. Los valores son exploratorios: verifica su resolución y convergencia antes de extraer conclusiones físicas.

En los notebooks 03–05, `RELATIVE_PHASE` acepta cualquier fase real en radianes, derecha respecto a izquierda. `BULK_VELOCITY` define la velocidad común del caso `boosted_collision`. Mantén fase, boost, perfil y demás condiciones físicas iguales cuando compares barridos de la misma colisión. Las celdas permiten ajustar las listas de resoluciones y pasos temporales.

EUSkaRA acepta `step_factor`, no un argumento dt directo. El helper elige `step_factor` para obtener un número entero de pasos por intervalo de salida y **verifica el resultado mediante el planificador temporal de EUSkaRA**. El dt efectivo no supera el solicitado. Las tablas guardan ambos valores, el factor y el número de pasos. En el barrido espacial se exige que dt efectivo sea igual para todas las mallas; en el temporal se comprueba que los pasos efectivos sean distintos.

Esto evita atribuir una mejora a N cuando también se está reduciendo automáticamente dt. Una meseta temporal puede reflejar error espacial dominante, y viceversa.

## Colisión con velocidad común en EUSkaRA 2.0

Para reproducir solo las dos evoluciones del [estudio espacial](04_spatial_convergence.ipynb),
desactiva el modo reducido y ajusta estas variables en la celda de configuración
antes de calcular `plans`. Conserva los demás valores predeterminados.

```python
SCENARIOS = ["boosted_collision"]
RESOLUTIONS = [96, 128]
COMMON_DT = 0.0625
```

Los centros iniciales están en $x=-10$ y $x=10$. Al sumar $0.15$ a las
velocidades $+0.4$ y $-0.4$ se obtiene $v_x=+0.55$ a la izquierda y
$v_x=-0.25$ a la derecha. El momento total inicial es distinto de cero,
lo que evita la cancelación por simetría de la colisión sin velocidad común.
La fase relativa es cero. Se usa una sola componente, sin autointeracción,
masa central ni absorción, con gravedad periódica y $L=64$.

Ambas mallas usan 640 pasos hasta $t=40$. Se mide el momento en $t=0$ y
cada ocho pasos, por lo que el máximo se toma sobre 81 muestras separadas
por $0.5$. El denominador de `drift_over_M0` es el número de partículas
inicial medido en cada malla, llamado `mass` en la tabla.

La referencia se calculó con `euskara.evolve` e interpolación radial lineal,
con pyFFTW y un hilo. El perfil de estado base es
[`profiles_const_lam_0_n_0_1.npz`](../../profiles/profiles_const_lam_0_n_0_1.npz)
con SHA-256 `f6fbb955da0cb722210ff5028e6309ebe326bd51b245a009d3ec8f5ef82a12ae`.
Para una repetición independiente, apunta `EUSKARA_MOMENTUM_STUDY` a una
carpeta nueva antes de iniciar el notebook. Los resultados históricos de
la versión 1.x usan otro perfil y se mantienen separados.

El [CSV de referencia](boosted_collision.csv) contiene 81 filas por malla.
`mass` corresponde a $N$, `energy` a $E$ y `P_x`, `P_y`, `P_z` a las
componentes de $\mathbf P$. La última columna se puede reconstruir a
partir de las anteriores con el siguiente ejemplo, ejecutado desde la raíz
del repositorio.

```python
import numpy as np
import pandas as pd

data = pd.read_csv("notebooks/momentum_study/boosted_collision.csv")
for n, group in data.groupby("resolution"):
    group = group.sort_values("time")
    p = group[["P_x", "P_y", "P_z"]].to_numpy()
    drift = np.linalg.norm(p - p[0], axis=1) / group["mass"].iloc[0]
    np.testing.assert_allclose(drift, group["drift_over_M0"], atol=1e-14, rtol=0)
    print(n, drift.max(), group["time"].iloc[drift.argmax()], drift[-1])
```

| Malla | Máximo de $\epsilon_P$ | Tiempo del máximo | $\epsilon_P(40)$ | Máx. $\lvert\Delta N\rvert/N(0)$ | Máx. $\lvert\Delta E\rvert/\lvert E(0)\rvert$ |
| --- | ---: | ---: | ---: | ---: | ---: |
| $96^3$ | $5.171\times10^{-3}$ | $28.5$ | $4.996\times10^{-3}$ | $1.66\times10^{-13}$ | $3.05\times10^{-3}$ |
| $128^3$ | $3.877\times10^{-4}$ | $18.5$ | $3.636\times10^{-4}$ | $2.73\times10^{-13}$ | $3.42\times10^{-3}$ |

El máximo de $\epsilon_P$ disminuyó por un factor de 13.34 al refinar la
malla. Los máximos de cada columna se calculan por separado. La columna
`max_energy_change` de `study.summary` da el cambio absoluto de energía.
Para obtener la última columna de esta tabla se divide por $\lvert E(0)\rvert$.
La [guía de evolución](../../docs/es/temporal-evolution/index.md#linear-momentum-in-a-boosted-collision)
explica el alcance de esta comparación.

### Reproducir el muestreo anterior

Para reproducir el [CSV histórico](boosted_collision_left.csv) de la revisión
`c92c99b`, elige `radial_interpolation="left"` en `SETTINGS` antes de definir
`BASE`. Usa una carpeta nueva con `EUSKARA_MOMENTUM_STUDY` para cada opción.
La referencia actual usa `linear`. Ambas usan `dr=0.005`, `Plim=8` y
`radial_extrapolation="error"`. Las 162 muestras históricas se reprodujeron
con diferencias absolutas inferiores a $10^{-12}$.

| Malla | $N(0)$ lineal | $N(0)$ extremo izquierdo |
| --- | ---: | ---: |
| $96^3$ | 4.904860136 | 4.917852927 |
| $128^3$ | 4.904860158 | 4.925061655 |

La menor diferencia inicial entre mallas ayuda a separar el error de
muestreo de la deriva durante la evolución. Comprueba también la estabilidad
de los resultados al reducir el paso radial.

## Datos y conservación

La carpeta predeterminada es `runs/momentum_study/periodic_linear_v2/`. Para un experimento distinto define `EUSKARA_MOMENTUM_STUDY` con una carpeta nueva y úsala en los seis notebooks.

Se guardan las salidas HDF5 estándar de EUSkaRA:

- `save_energies_Pi`: momento lineal calculado por el diagnóstico de producción.
- `save_energies_Numb_Part` y `save_energies_Energ`: masa y energía.
- Planos de densidad xy/xz/yz en el calendario común.
- Campos complejos inicial y final; no se guarda toda la historia volumétrica.

Los análisis derivados se exportan como CSV y PNG. Los vídeos sincronizados se muestran y guardan como HTML; la exportación MP4 es opcional y requiere ffmpeg. Las ejecuciones son secuenciales y los notebooks muestran la estimación de recursos de EUSkaRA.

La medida principal es εP(t)=|P(t)−P(0)|/M(0), con unidades de velocidad, **no un porcentaje**. También se muestran las componentes de ΔP/M₀, balance de masa y cambio de energía. No se divide por |P₀|, que puede ser casi cero.

Los manifiestos registran el motor `euskara.evolve`, perfil, escenario, configuración y calendario efectivo. Se comprueban los tiempos y los parámetros efectivos de las salidas. Solo se reutilizan casos completos compatibles; no se sobrescriben datos parciales ni de otro experimento.

**Los resultados del antiguo integrador instrumentado no se reutilizan.** La nueva carpeta predeterminada y la versión del manifiesto distinguen ambos flujos. Se retiraron los notebooks antiguos de momento absorbido y de convergencia combinada; ahora 04 y 05 separan N y dt.

## Alcance

Esta etapa se centra en gravedad periódica sin pared. La gravedad aislada, el tamaño de caja y la contabilidad del momento absorbido quedan para estudios posteriores. El notebook 06 puede leer los cuatro casos anteriores de `gravity_boundary_study`, pero son condiciones físicas distintas y se presentan aparte. En sus casos con pared el momento del campo puede cambiar por extracción; no se dispone de momento retirado para reconstruir el balance.

Los notebooks pueden conservar resultados de ejecuciones anteriores. El objetivo es comprobar si la deriva disminuye sistemáticamente al refinar, no afirmar de antemano su causa ni su orden de convergencia. Las pruebas estáticas comprueban que el código compila, que no hay errores guardados y que no se vuelve al integrador antiguo, sin ejecutar notebooks ni borrar sus resultados.

## Comprobación reducida

Define `EUSKARA_MOMENTUM_STUDY_SMOKE=1` y una carpeta de salida explícita, y ejecuta los seis notebooks. Usa duración=0.04, cuatro intervalos y mallas pequeñas (N=16/24), manteniendo efectivos los barridos independientes. Valida el flujo de **EUSkaRA**, los diagnósticos, las tablas y los vídeos; no representa una colisión completa ni demuestra convergencia física.
