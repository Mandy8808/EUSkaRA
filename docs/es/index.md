<a id="euskara-documentation"></a>

# Documentación de EUSkaRA

[English](../index.md) · **Español**

EUSkaRA conecta los fondos estacionarios, sus perturbaciones lineales y su
evolución tridimensional.

El nombre `EUSkaRA` proviene de **E**volution of **U**ltralight **S**elf-gravitating
fields using a ***k***-space **a**nd **R**eal-space **A**lgorithm. El esquema
de evolución aplica el paso cinético en el espacio de Fourier y el paso de
potencial en el espacio real. El acrónimo también rinde homenaje a la lengua
vasca, que sus hablantes llaman *euskara*.

[EUSkaRA 2.0.0](https://github.com/Mandy8808/EUSkaRA/releases/tag/v2.0.0) · [Citar el software · 10.5281/zenodo.25809677](https://doi.org/10.5281/zenodo.25809677)

<div class="landing-visual">

![Montaje histórico de visualizaciones de EUSkaRA](../../galleries/encabezado.png)

*Campos, potenciales y perfiles: una muestra visual de la galería histórica.*

</div>

<div class="landing-actions">

[Primera simulación](quickstart.md) · [Datos y vídeos](archive.md) · [Entender el código](code-guide/index.md) · [Extender EUSkaRA](code-guide/extensions.md)

</div>

| Área | Punto de partida |
| --- | --- |
| [Soluciones estacionarias](stationary-solutions/index.md) | Construir perfiles radiales y calcular sus cantidades físicas. |
| [Estabilidad espectral](spectral-stability/index.md) | Construir operadores de perturbación e inspeccionar autovalores y modos. |
| [Evolución temporal](temporal-evolution/index.md) | Preparar campos iniciales, evolucionarlos y analizar resultados guardados. |
| [Posprocesamiento](analysis.md#postprocessing) | Medir perfiles, radios y frecuencias a partir de las salidas guardadas. |
| [Estructura del paquete](package-structure.md) | Recorrer módulos, flujo de datos e implementaciones. |

<a id="simulation-gallery"></a>

## Simulaciones en imágenes

Fotogramas de vídeos conservados en el repositorio. Son ejemplos históricos;
no certifican la reproducibilidad con los parámetros actuales.

<div class="simulation-grid">

<div class="simulation-card">

![Colisión frontal](../assets/simulations/collision.webp)

**Colisión frontal**

Encuentro de configuraciones de Proca y solitón.

[Reproducir vídeo](archive.md#front-coll-proca-solit)

</div>

<div class="simulation-card">

![Halo escalar](../assets/simulations/halo.webp)

**Halo escalar**

Estructura espacial durante la evolución de un halo.

[Reproducir vídeo](archive.md#halo-boson)

</div>

<div class="simulation-card">

![Proca circular](../assets/simulations/proca.webp)

**Proca circular**

Configuración con polarización circular.

[Reproducir vídeo](archive.md#proca-circularp-0)

</div>

</div>

<a id="introduction"></a>

## Introducción

La [guía de código](code-guide/index.md) recorre los tres pipelines, sus contratos
de arreglos y puntos de extensión, con ejemplos pequeños ejecutables.
El [manual matemático](../../references/EUSkaRA_manual.pdf) explica ecuaciones y
convenciones en español. Consulta [normalizaciones y verificación](theory/conventions.md)
y las [fuentes y generación de PDF](../../references/README.es.md).

Empieza por [instalación](installation.md) e [inicio rápido](quickstart.md).
La [guía API](api.md) explica la configuración: los modelos iniciales usan
diccionarios; evolución, salida y diagnósticos también admiten configuración tipada.
Consulta [migración](migration.md) para compatibilidad. Las páginas teóricas de
cada área científica explican las convenciones físicas.


El [cierre de auditoría y los pendientes](api-policy.md#audit-closure-and-remaining-work)
distingue la limpieza completada, la compatibilidad conservada y las decisiones científicas/de publicación.

<a id="examples-and-development"></a>

## Ejemplos y desarrollo

- [Catálogo de notebooks (original)](../../notebooks/README.md) y [workflows pequeños ejecutables (original)](../../notebooks/workflows/README.md).
- [Desarrollo y validación](development.md).
- [Límites de la API y compatibilidad](api-policy.md), con el [inventario de definiciones y consumidores (referencia compartida, EN)](../api-inventory.md).
- [Referencia generada de módulos y símbolos (referencia compartida, EN)](../package-map.md).
- [Perfiles de referencia](../../profiles/README.md) y [datos de simulación](../../runs/README.md).
- [Preparación de publicaciones](releasing.md).
- [Revisiones históricas e informes (EN)](../reports/README.md).

La [guía de análisis](analysis.md) conecta inspección, perfiles radiales,
frecuencias, comparación de runs y notebooks de visualización.

[Panorama de documentación](README.md) · [Alcance bilingüe y mantenimiento](languages.md).

[Vista previa y publicación de la web](website.md) · [Añadir los vídeos de un artículo](gallery-publications.md).

- [Referencia API desde el código](reference-api.md)
