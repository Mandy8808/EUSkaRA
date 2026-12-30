<a id="understanding-and-extending-euskara"></a>

# Comprender y extender EUSkaRA

[English](../../code-guide/index.md) · **Español**

[Inicio de documentación](../index.md) · [Política API](../api-policy.md)

Esta guía sigue los datos desde una configuración de entrada hasta los
resultados numéricos. El [inventario API (referencia compartida, EN)](../../api-inventory.md) permite localizar
cada función o clase; estas páginas explican cómo trabajan juntas.

El [experimento completo](../../../notebooks/workflows/00_complete_scientific_workflow.ipynb) sigue una estrella de Proca
sin nodos a través de los tres cálculos. Consulta el [ejemplo guiado](../workflows.md#complete-experiment)
para reproducir el espectro de densidad y el balance del núcleo.

| Tarea | Recorrido | Resultado |
| --- | --- | --- |
| Construir un fondo radial | [Pipeline de fondos](backgrounds.md) | Amplitudes radiales y potenciales del fondo |
| Analizar perturbaciones lineales | [Pipeline espectral](spectral.md) | Autovalores, autovectores y residuos |
| Evolucionar un campo tridimensional | [Pipeline de evolución](evolution.md) | Campos guardados, diagnósticos y metadata |
| Añadir funcionalidad | [Guía de extensión](extensions.md) | Modelo, observable, salida o método integrado con sus consumidores |

```mermaid
flowchart LR
    B[Ecuaciones radiales y condiciones de frontera] --> P[Fondo muestreado]
    P --> I[Interpolación y convenciones del fondo]
    I --> S[Operadores y modos espectrales]
    P --> M[Modelo inicial en malla cúbica]
    A[Modelo inicial analítico] --> M
    M --> E[Integración temporal]
    E --> O[Resultados guardados]
    O --> R[Análisis y visualización]
```

Son pipelines relacionados; no son tres etapas obligatorias de cada experimento.
Una evolución Gaussiana no requiere shooting ni cálculo espectral. Calcular un
espectro tampoco ejecuta una evolución tridimensional. Comprueba interpolación,
escalas y convenciones de potencial al conectarlos: `u` del fondo no equivale
automáticamente a `phi` de evolución.

<a id="conventions-to-carry-between-functions"></a>

## Convenciones entre funciones

Usa unidades adimensionales/de código del problema científico elegido. La API
no adjunta unidades ni convierte entradas físicas. Consulta las áreas científicas
para normalización y escalas; nombres parecidos no implican acoplamientos iguales.
El [manual matemático](../../../references/EUSkaRA_manual.pdf) deriva estas
convenciones y la conversión radial-evolución; la [guía de verificación](../theory/conventions.md)
enlaza sus comprobaciones numéricas.

`C` es el número de componentes, `N` la resolución cúbica, `m` el número de
muestras radiales y `S` el de muestras guardadas. Los ejes espaciales siguen
`(x,y,z)`, precedidos por el eje de componentes. Densidades reales; ondas y
autovectores pueden ser complejos. La densidad es `sum(abs(psi)**2, axis=0)`:
conserva interferencia dentro de cada componente, sin términos cruzados entre
componentes independientes.

`massVal` recibe densidad y aplica el peso radial. `Npar` recibe amplitud y
calcula su módulo cuadrado. Son contratos distintos. Ninguna rutina convierte
automáticamente a una unidad de masa física.

<a id="reading-source-and-validating-examples"></a>

## Leer las fuentes y validar ejemplos

Cada recorrido enlaza su implementación, describe los retornos importantes y
contiene un ejemplo Python pequeño y completo. Ejecútalos desde la raíz usando
el intérprete donde esté instalado EUSkaRA:

```bash
python scripts/run_code_guide.py
```

Por defecto ejecuta los bloques Python de los tres pipelines y cuatro tutoriales
de extensión en ambos idiomas,
en procesos separados. Usa `--language en` o `--language es` para una edición y `--section extensions` o `--section pipelines` para un grupo.
La evolución escribe temporalmente, lee sus resultados y elimina
la salida temporal. No ejecuta notebooks de investigación ni escribe en runs
existentes. Los ejemplos comprueban contratos, valores finitos e invariantes o
residuos; no constituyen estudios de convergencia física. Para probar la alternativa de NumPy,
repite el comando en un entorno sin pyFFTW.

Para cambiar código, consulta [desarrollo](../development.md),
[niveles API](../api-policy.md) y [migración](../migration.md).
La [arquitectura](../architecture.md) describe módulos; los recorridos describen
los datos que intercambian.

## Tutoriales prácticos de extensión

- [Modelo inicial](tutorials/new-model.md).
- [Integrador temporal](tutorials/new-integrator.md).
- [Frontera gravitatoria](tutorials/new-gravity-boundary.md).
- [Perfil absorbente](tutorials/new-absorber-profile.md).
