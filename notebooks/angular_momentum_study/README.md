# Momento angular en EUSkaRA

Los tres primeros ejemplos usan campos analíticos. Los dos últimos utilizan el perfil
de estado base del repositorio y ejecutan `euskara.evolve` sin absorción, con gravedad
periódica y sin autointeracción. El diagnóstico está desactivado por defecto.

| Notebook | Qué comprueba |
| --- | --- |
| [01. Diagnóstico](01_diagnostic_validation.ipynb) | Diferencia entre tres amplitudes cartesianas y tres escalares. |
| [02. Momento orbital](02_orbital_angular_momentum.ipynb) | Vórtices $L_z=mN$ y traslación del origen para un paquete móvil. |
| [03. Espín de Proca](03_proca_spin.ipynb) | Polarizaciones lineal, radial y circular, evolución breve y lectura HDF5. |
| [04. Colisión descentrada](04_off_axis_collision.ipynb) | Dos solitones con parámetro de impacto 3, cortes de densidad y evolución de $J_z$. |
| [05. Convergencia](05_convergence.ipynb) | Seis evoluciones para estudiar malla, tiempo y tamaño de caja por separado. |

## Reproducción

Ejecuta cada notebook con el entorno del proyecto. Para los dos últimos, descarga el
perfil desde la raíz del repositorio si todavía es un puntero de Git LFS.

```bash
git lfs pull --include="profiles/profiles_const_lam_0_n_0_1.npz,notebooks/angular_momentum_study/*.ipynb" --exclude=""
```

Para ejecutar los cinco ejemplos como en GitHub Actions, desde la raíz del
repositorio con las dependencias de notebooks instaladas, usa el siguiente
comando. Cada ejecución crea una carpeta nueva dentro de `angular-results`
para las seis simulaciones y conserva los notebooks ejecutados.

```bash
python scripts/run_notebook_smoke.py --collection angular_momentum_study --output-dir angular-results
```

Al ejecutar los notebooks interactivamente, el directorio por defecto es
`runs/angular_momentum_study/offset_linear_v2`.
Define `EUSKARA_ANGULAR_STUDY` antes de abrir el kernel para utilizar otra carpeta.
Los notebooks 04 y 05 comparten la ejecución de referencia. Para contrastar
una revisión distinta del código usa una carpeta nueva. El ejemplo 03 trabaja
en una carpeta temporal. Los ejemplos no necesitan reproducir las simulaciones
del estudio de momento lineal.

Las colisiones usan `radial_interpolation="linear"` y `dr=0.005`.
Para reproducir el [CSV histórico](angular_comparison_left.csv), selecciona
`left` en las llamadas a `collision` y `sweep` de los notebooks 04 y 05
y elige otra carpeta. La verificación del manifiesto impide mezclar métodos.

## Interpretación

Para cada componente se calcula la corriente mediante derivadas de Fourier.
El producto vectorial de la posición con la corriente total da la densidad orbital.
El espín es intrínseco. Para la polarización $(1,i,0)/\sqrt{2}$ se obtiene $S_z=N$.
La representación se determina como explica la [guía de evolución](../../docs/es/temporal-evolution/index.md#angular-momentum).
El [manual en inglés](../../docs/temporal-evolution/index.md#angular-momentum) incluye la misma convención.

Los centros iniciales están en $(-9,1.5,0)$ y $(9,-1.5,0)$ y las velocidades
son $(0.6,0,0)$ y $(-0.6,0,0)$. Para dos perfiles escalares iguales y separados,
$J_z/N(0)\simeq-0.9$. Se mide la deriva respecto al valor inicial de cada ejecución.
El [CSV de referencia](angular_comparison.csv) resume los máximos de
$\lVert\mathbf J(t)-\mathbf J(0)\rVert_2/N(0)$ sobre 41 muestras desde $t=0$ hasta
$t=20$ con separación $0.5$. Son cantidades en unidades de momento angular por partícula.

| Control | Valores comparados | Deriva máxima |
| --- | --- | --- |
| Resolución con $L=48$ y $\Delta t=0.0625$ | $48^3$, $64^3$, $96^3$ | 0.019001, 0.009578, 0.009567 |
| Paso con $64^3$ y $L=48$ | 0.125, 0.0625, 0.03125 | 0.009576, 0.009578, 0.009579 |
| Lado de caja con $\Delta x=0.75$ y $\Delta t=0.0625$ | 48, 60 | 0.009578, 0.003057 |

El máximo apenas cambia al reducir el paso o pasar de $64^3$ a $96^3$ con
$L=48$. Al ampliar la caja disminuye por un factor de 3.13. La sensibilidad
al dominio es relevante porque una caja periódica cúbica carece de simetría
rotacional continua. Estos ensayos no aíslan una causa única ni establecen
un orden de convergencia.
