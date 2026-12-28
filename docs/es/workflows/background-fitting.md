<a id="background-fitting-workflow"></a>

# Construir un fondo radial

[English](../../workflows/background-fitting.md) · **Español**

Elige el método según los datos que conoces. Las tres funciones de `euskara.backgrounds.solvers` trabajan en las [unidades del fondo](../theory/conventions.md) y devuelven un `BackgroundResult`.

| Datos disponibles | Función | Qué comprueba |
| --- | --- | --- |
| Amplitudes centrales, nodos e intervalos para los potenciales | `shooting` | Cruces del campo y su derivada hasta el radio pedido |
| Semilla, amplitudes y radio exterior | `fitting` | Residuo de los campos en la frontera después de Newton |
| Perfil aproximado y una restricción por componente | `collocation` | Ecuaciones, frontera, números de partículas y rama |

Para un solo campo, pasa el resultado validado a [ProcaBackground](../spectral-stability/index.md#proca-background).
Elige `"linear"` o `"circular"` para $\gamma=0$, o `"radial"` para $\gamma=1$.
Si necesitas un dominio espectral mayor, extiende primero la solución con `result.to_profile(outer_radius=...)`.
En el caso radial la conversión de $f$ a $\sigma=rf$ se hace una sola vez. Si hay interacción de espín, indica ambos acoplamientos.

Para un fondo Proca multifrecuencia puedes pasar el resultado validado directamente a [MultifrequencyBackground](../spectral-stability/index.md#multifrequency-background). El adaptador conserva el potencial común incluso si alguna amplitud es nula.

## Del disparo al ajuste

Este ejemplo resuelve dos campos con un potencial gravitatorio común. Los intervalos acotan los valores centrales de $u_i=E_i-V$. El solver calcula las energías en la referencia de vacío exterior.

```python
from euskara.backgrounds import solvers

a = [0.28, 0.25]
nodes = [0, 1]
seed = solvers.shooting(a, nodes, [[0.001, 2.0]] * 2, r_max=20.)
seed.validate()
fit = solvers.fitting(initial=seed, tol=1e-10)
fit.validate()
print(fit.summary())
```

El disparo devuelve una semilla parcial con `converged=False` si agota su presupuesto. Comprueba el radio y `residuals` antes de usarla. Para comenzar directamente con Newton, usa `amplitudes`, `potentials`, `nodes` y `r_max` en lugar de `initial`. El argumento `radii` permite resolver primero en radios intermedios crecientes.

## Restricciones de colocación

Para cada componente ocupada fija su amplitud o su número de partículas. Usa `None` en la posición libre. Puedes especificar todos los números mediante `particle_numbers` o indicar el total y fracciones positivas que sumen uno. La continuación recorre vectores de fracciones intermedias para seguir la rama.

```python
fixed = solvers.collocation(fit, nodes=nodes, r_max=20., amplitudes=a)
number = solvers.collocation(
    fit, nodes=nodes, r_max=60., total_particles=43.5,
    fractions=[0.4, 0.6], continuation=[[0.2, 0.8], [0.3, 0.7]],
)
mixed = solvers.collocation(
    fit, nodes=nodes, r_max=60., amplitudes=[number.central_amplitudes[0], None],
    particle_numbers=[None, 26.1],
)
for result in (fixed, number, mixed):
    result.validate()
    print(result.particle_numbers, result.nodes, result.energies)
```

Con $R=60$ y $N=43.5$, la solución tiene $N_x=17.4$, $N_y=26.1$ y energías aproximadas de −0.457303 y −0.264058. La condición mixta reproduce ese estado. La primera llamada usa amplitudes y radio diferentes. Compara los métodos a igual radio y repite en un dominio mayor para medir el efecto de truncamiento.

Para iniciar la colocación desde datos muestreados, proporciona un diccionario con `r`, `profiles`, `derivatives`, `potential`, `potential_derivative` y `energies`. La forma de los campos es `(componentes, radios)`. Si falla la malla, revisa la semilla y acorta el paso entre objetivos. El número de nodos se comprueba después de cada solución y no está garantizado por la colocación.

<a id="active-fields"></a>

## Campos activos

El disparo y Newton conservan el orden de los campos nulos. En la colocación incluye solo componentes ocupadas. Para polarización radial de un campo usa `gamma=1` y reconstruye la amplitud física multiplicando por el radio. La autointeracción se especifica con `Lambda`.

## Diagnóstico y archivos

`summary()` resume amplitudes, energías, residuos y masas. `history` conserva los ensayos de disparo, los residuos y el condicionamiento de Newton o las etapas de continuación. `plot()` muestra campos físicos y potencial. `save(path)` y `solvers.BackgroundResult.load(path)` usan NPZ numérico con metadatos JSON. Estos archivos permanecen en unidades del fondo. La exportación a evolución requiere la conversión descrita en la guía de normalizaciones.

## Empalme con la cola asintótica

Usa `result.to_profile()` si la malla numérica cubre el corte que necesitas. Para extenderla, especifica `outer_radius` en unidades de fondo. En un dominio finito el ajuste impone $f_i(R)=0$. Empalmar en ese cero eliminaría toda la cola.

Con el potencial en el calibre de vacío, $V\simeq-B/r$ y $B=\sum_i N_i/(4\pi)$. Es la suma de las contribuciones de los campos. Despreciando la autointeracción local en la región de baja densidad, la ecuación de cada componente es

$$
f_i''+\frac{2(1+\gamma)}r f_i'+\left(E_i+\frac{B}{r}\right)f_i\simeq 0.
$$

Al sustituir $r^{p_i}e^{-k_i r}$ y anular los términos de orden $1$ y $1/r$ se obtiene $k_i=\sqrt{-E_i}$ y $p_i=B/(2k_i)-1-\gamma$. Cada energía ligada es negativa. El empalme conserva el signo al normalizar en $a$.

$$
L_i(r)=f_i(a)\exp[-k_i(r-a)]\,(r/a)^{p_i}.
$$

Esta potencia multiplicada por una exponencial es el término dominante. Para resolver la ecuación exterior también a radio finito, escribe $z=2k_i r$ y $f_i=e^{-k_i r}u(z)$. La ecuación es $zu''+(2+2\gamma-z)u'+p_i u=0$. El empalme usa la rama decreciente expresada con la función de Tricomi $U$.

$$
T_i(r)=f_i(a)e^{-k_i(r-a)}
\frac{U(-p_i,2+2\gamma,2k_i r)}{U(-p_i,2+2\gamma,2k_i a)}.
$$

Dado que $U(-p,b,z)\sim z^p$, se recupera $L_i$ a orden dominante. Para evaluar la derivada se usa $\partial_z U(-p,b,z)=p U(1-p,b+1,z)$.

1. Escoge $a$ después del último nodo, donde el campo físico ya decrece en valor absoluto. El valor inicial es `match_radius=0.72*R`, ajustado al primer punto de malla que alcanza ese radio. El extremo $b$ queda a mitad de camino entre $a$ y $R$, sobre la malla.
2. En $[a,b]$ usa $s=(r-a)/(b-a)$ y $w=s^2(3-2s)$. El perfil es $F_i=(1-w)f_i+wT_i$. La derivada incluye $w'(T_i-f_i)$. Como $w'$ se anula en los extremos, el campo y su primera derivada se unen de forma continua. Aplica el mismo peso al potencial y a $-B/r$.
3. Antes de $a$ se conserva el cálculo numérico. Después de $b$ se evalúa la cola analítica. `tail_points` controla los puntos adicionales a partir de $R$. El factor radial $r^\gamma$ se aplica al construir la amplitud física.

Se comprueban los nodos y, para cada campo ocupado, la condición $|f_i'(a)/f_i(a)-T_i'(a)/T_i(a)|\leq0.1 k_i$. La variación relativa de cada $N_i$ debe ser como máximo `mass_rtol`, por defecto $10^{-6}$. El método rechaza el empalme si no se cumplen los controles. Conviene variar $a$ y ampliar el dominio de integración. Aumentar solo el radio de exportación deja intacta la solución de partida.

### Ejemplo reproducible

El [notebook de empalme](../../../notebooks/backgrounds/05_asymptotic_matching.ipynb) compara la segunda configuración multifrecuencia de amplitudes $(0.145,0.23)$, nodos $(0,1)$, $R=60$ y $N_y\simeq35.097824$. La tabla muestra $\Delta N_y$ respecto de esa misma solución numérica. Las tres primeras filas usan el mismo radio inicial y final.

| Cálculo | Inicio | Radio final | Cambio de $N_y$ |
| --- | ---: | ---: | ---: |
| Pendiente anterior sin dividir por el paso | 32.985 | 132.985 | $+6.33\times10^{-3}$ |
| Pendiente local corregida | 32.985 | 132.985 | $+2.30\times10^{-6}$ |
| Empalme suave | 32.985 | 132.985 | $+5\times10^{-12}$ |
| Empalme suave por defecto | 43.2 | 140 | $+3\times10^{-12}$ |

**Comparación con el archivo anterior.** En la entrada 1 de `profiles_multifrequency.npz`, integrar $4\pi r^2 f_y^2$ por Simpson sobre cada malla da $N_y=34.654009$ en el archivo anterior y $35.097824$ en el regenerado. El cambio del 1.28 % incluye el recálculo del fondo y el nuevo muestreo. Para aislar la contribución de la cola, compara el mismo fondo antes y después del empalme. Al extenderlo de $R=60$ a $150$ resulta $\Delta N_y\simeq 2.92\times10^{-12}$. Resolver de nuevo hasta $R=90$ con tolerancia $10^{-9}$ cambia $N_y$ en $-1.16\times10^{-8}$ respecto al fondo sin extender. Esta entrada sirve de semilla para el problema con $N=43.5$, cuya solución tiene $N_y=26.1$.

**Comprobación independiente de la amplitud.** Al resolver hasta $R=90$ se obtiene $f_y(60)\simeq-1.59231\times10^{-9}$. Normalizando en $a=43.2$, el error relativo en $r=60$ es del 7.5 % con $L_y$ y de unas tres partes por millón con $T_y$. La masa integrada apenas pesa en esta región. Un cambio pequeño de $N_i$ por sí solo no garantiza precisión local. Los últimos dígitos de $\Delta N_y$ dependen de la cuadratura.

Con `extend(..., met=1)` se estima la pendiente de $\log|r^{1+\gamma} f|$ entre dos radios, dividiendo por $\Delta r$. Con `met=2` se normaliza la cola con el mismo $k_i$ calculado de $E_i$. Estas funciones de bajo nivel unen en un punto. Para el empalme suave y los controles usa `to_profile` o `export_profile`.

### Preparar las condiciones iniciales

Este ejemplo guarda una sola configuración. La tercera componente es nula. El directorio temporal protege los archivos de referencia.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from euskara.backgrounds import load_profile, solvers

a = [.145, .23]
seed = solvers.shooting(a, [0, 1], [[.001, 2.]]*2, r_max=16.)
seed.validate()
fit = solvers.fitting(seed, radii=[16, 18, 20], r_max=22., tol=1e-9)
result = solvers.collocation(fit, nodes=[0, 1], amplitudes=a, r_max=60., tol=1e-8)
with TemporaryDirectory() as folder:
    path = Path(folder) / "two_frequencies.npz"
    result.export_profile(path, outer_radius=140., components=3, units="evolution")
    profile = load_profile(path)
print(profile.tail, profile.betas, profile.particle_numbers)
tables = profile.sample(dr=.002, cutoff=30.)
assert tables.shape == (3, 15001)
```

Para encerrar el corte entre muestras, `sample` incluye el primer nodo en el corte o a su derecha. Si excede el dominio, ajusta `dr` o extiende el fondo antes del muestreo. Consulta la [inicialización 3D](../simulations.md#muestreo-de-amplitudes-radiales).

`load_profile` devuelve un `RadialProfile` en unidades de evolución por defecto. Tanto `match_radius` como `outer_radius` y los diagnósticos de `profile.tail` siempre se expresan en unidades de fondo. El lector aplica una sola vez $r_E=r_B/\sqrt{2}$, $\psi_E=r_B^\gamma f_B/\sqrt{2\pi}$ y $\lambda_E=4\pi\Lambda$. Conserva las energías y el potencial. `sample` devuelve una tabla por componente al paso solicitado, sin extrapolar.

- `result.save(path)` guarda un estado del solver para reanudar el análisis. `result.export_profile(path)` crea un NPZ numérico con `r`, `profiles`, `betas` y unidades explícitas. Para reemplazar un archivo existente se requiere `overwrite=True`. La exportación sin `outer_radius` conserva el dominio original.
- Los archivos numéricos anteriores sin etiqueta de unidades que contienen `r/profiles/betas` se interpretan en unidades de evolución. Para recuperar las amplitudes físicas en unidades del fondo solicita `units="background"`.
- Desde la raíz del proyecto, `load_profile("profiles/profiles_multifrequency.npz", index=1, trusted=True)` lee la segunda configuración de referencia. Para mallas distintas utiliza la unión de los puntos dentro del dominio común. Los archivos históricos de varios campos suponen acoplamiento cero. Usa `trusted=True` únicamente con archivos de procedencia conocida porque deserializan objetos Python.
- El disparo identifica una rama. Su exportación por sí sola no certifica el equilibrio. Refina la semilla y comprueba la sensibilidad a $R$ antes de interpretar una evolución.

Consulta el [método numérico](../methods/boundary-value-method.md) y los ejemplos ejecutables.

- [Disparo](../../../notebooks/backgrounds/01_shooting_method.ipynb)
- [Ajuste por sensibilidades](../../../notebooks/backgrounds/02_fitting_method.ipynb)
- [Colocación y condiciones mixtas](../../../notebooks/backgrounds/03_collocation_method.ipynb)
- [Comparación de métodos](../../../notebooks/backgrounds/04_solver_comparison.ipynb)
- [Ejemplo original con N prescrito](../../../notebooks/backgrounds/profile_multifrequency_N43p5_fraction0p6.ipynb)

### Perfiles que usan las simulaciones

Las cuatro colecciones regeneradas conservan los nombres y formatos de lectura.
En ellas y en `three_frequencies_012.npz` el empalme extiende el perfil hasta
$R=150$ en unidades del fondo. La simulación de tres frecuencias usa este último
archivo con tres campos ocupados y nodos $(0,1,2)$. El caso de masa fija
`multifrequency_N43p5_fraction0p6.npz` utiliza la segunda configuración de
`profiles_multifrequency.npz` como semilla y conserva su propia solución numérica
hasta $R=60$, sin añadir una cola. El JSON asociado recoge las masas y los residuos.
Antes de recalcular los modos de perturbación, comprueba qué archivo de fondo
corresponde a la evolución.

<a id="ell-boson-backgrounds"></a>

## Estrellas ℓ-bosón sin autointeracción

Para elegir un fondo usa el entero $\ell\ge0$ y el número de nodos interiores $n$.
Un único perfil radial $\sigma=r^\ell f$ y una sola energía estacionaria $E_B$
describen el multiplete. El inicializador multiplica $\sigma$ por
$\sqrt{4\pi/(2\ell+1)}\,Y_{\ell m}$. Al sumar las densidades resulta $\rho_B=\sigma^2$.
En las [unidades de fondos](../theory/conventions.md), $u=E_B-\Phi_B$ y

$$ f''+\frac{2(\ell+1)}r f'=-u f,\qquad
u''+\frac2r u'=-r^{2\ell}f^2,\qquad N_B=4\pi\int r^2\sigma^2\,dr. $$

Usamos $f'(0)=u'(0)=0$, $u(0)=1$ y $f(R)=0$ en el dominio numérico.
El cero en el origen para $\ell>0$ y el exterior quedan fuera del conteo de nodos.
La referencia de vacío da $E_B=u(R)+Ru'(R)<0$.

| `normalization` | Condición | Uso |
| --- | --- | --- |
| `"natural"` | $u(0)=1$ | Escala predeterminada del cálculo |
| `"ags"` | $N_B=4\pi(2\ell+1)$ | Comparar con [AGS](https://github.com/Mandy8808/Papers-numerical-implementation/tree/2a09310a0ece9e932e954798621b1e84468a7dec/AGS_ell_boson) |
| `"particles"` | $N_B=$ `total_particles` | Comparar ramas a número total fijo |

**Unidades de `total_particles`.** Este argumento fija el total del multiplete en
unidades del fondo ($N_B$). Para obtener un valor objetivo $N_E$ en la evolución,
usa $N_B=4\pi\sqrt{2}\,N_E$. Por ejemplo, $N_E=43.5$ requiere
`total_particles=4*np.pi*np.sqrt(2)*43.5` ($N_B\simeq773.061631$).
En el ejemplo siguiente, `total_particles=43.5` da $N_E\simeq2.447735$.
`to_profile(units="evolution")` ya aplica la conversión al perfil.

```python
from euskara.backgrounds import solvers

b = solvers.ell_boson(2, nodes=1)
ags = solvers.normalize_ell_boson(b, "ags")
fixed = solvers.normalize_ell_boson(b, "particles", total_particles=43.5)
print(b.nodes, b.energies[0], ags.ags_energy, fixed.total_particles)

profile = b.to_profile(outer_radius=2*b.r[-1])
model = profile.to_ell_boson(dr=0.002, cutoff=10.)
field_components = 2*b.ell + 1
```

Puedes elegir la escala al resolver o cambiarla después sin repetir la integración.
Para $\sigma_s(r)=s^2\sigma(sr)$ se obtiene $N_s=sN_B$ y $E_s=s^2E_B$.
`energies[0]` mide $E_B$ en la escala seleccionada. `ags_energy` siempre devuelve
la cantidad `en` del artículo, igual a $2E_B$ en la escala AGS.

`method="shooting"` ajusta $f(0)$ mediante bisección. `"fitting"` refina el
disparo por sensibilidades. `"collocation"` es la opción predeterminada para
resolver en un dominio más amplio y extender la cola. Compara los métodos con
el mismo `r_max` en unidades naturales. El radio del resultado cambia al
reescalar. Los residuos e historial corresponden a la integración original.
Para valores grandes de $\ell$ o $n$ contrasta nodos, energía y flujo al variar
`r_max`, `points` y `tol`. La precisión de los números de punto flotante limita el rango útil.

**Transferencia a 3D.** `profiles[0]` contiene $f$. `to_profile` reconstruye
$\sigma$ y su derivada antes de convertir unidades. El empalme usa radios del
fondo reescalado y comprueba la variación de $N_B$. Si Tricomi pierde precisión
numérica se integra hacia dentro la pendiente logarítmica de la rama decreciente.
`export_profile` y `load_profile` conservan $\ell$ y un solo perfil.
`dr` y `cutoff` se expresan en unidades de evolución. Usa `Plim=cutoff`,
`lambda_value=0.` y $N_E=N_B/(4\pi\sqrt2)$ para contrastar la norma de la malla.
Cada armónico contiene $N_E/(2\ell+1)$ en el continuo.

Consulta los ejemplos de [normalización](../../../notebooks/backgrounds/06_ell_boson_backgrounds.ipynb)
y [empalme y evolución 3D](../../../notebooks/backgrounds/07_ell_boson_3d.ipynb).
Usa la solución radial para calcular el [espectro por paridad](../spectral-stability/index.md#ell-boson-spectrum).
