<a id="scientific-background"></a>

# Contexto científico

[English](../backgrounds.md) · **Español**

Para construir perfiles, consulta [disparo, ajuste y colocación](workflows/background-fitting.md) con amplitudes, números de partículas o condiciones mixtas.

EUSkaRA evoluciona campos autogravitantes en malla cartesiana tridimensional.
Schrödinger-Poisson (SP) describe un campo escalar no relativista; la extensión
Gross-Pitaevskii-Poisson (GPP) añade auto-interacción no lineal. La evolución usa
separación de operadores Fourier y potencial espectral.

Las configuraciones iniciales incluyen solitones, Gaussianas, estrellas
ℓ-bosón y estrellas de Proca, también multifrecuencia. `euskara.backgrounds`
proporciona shooting radial, perfiles y diagnósticos independientes.

1. [Fondos](theory/background-solutions.md): construir perfiles con ecuaciones y fronteras.
2. [Simulación dinámica](workflows/simulation.md): evolucionar un campo tridimensional.

En fondos, [shooting](workflows/background-shooting.md) selecciona frecuencias y
nodos; [fitting](workflows/background-fitting.md) corrige parámetros de frontera.

Referencias científicas principales:

- [arXiv:2412.06901](https://arxiv.org/pdf/2412.06901): fondos y observables.
- [arXiv:2512.04376](https://arxiv.org/pdf/2512.04376): perturbaciones espectrales y estabilidad.
- [arXiv:2208.13221](https://arxiv.org/pdf/2208.13221): método de corrección de frontera.

El [manual matemático](../../references/EUSkaRA_manual.pdf) conecta ecuaciones y
funciones. Sus [fuentes y derivación SP complementaria](../../references/README.es.md)
se conservan con los PDF regenerados. Lee [normalizaciones](theory/conventions.md)
antes de transferir perfiles. Consulta [API](api.md) y [arquitectura](architecture.md).

Para gráficos usa `euskara.visualization.background_plots`; los solvers de fondos
no deben controlar la configuración gráfica.

Para un multiplete escalar sin autointeracción, consulta [fondos ℓ-bosón y sus tres normalizaciones](workflows/background-fitting.md#ell-boson-backgrounds).
