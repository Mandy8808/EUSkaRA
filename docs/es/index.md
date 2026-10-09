<a id="euskera-documentation"></a>

# Documentación de Euskera

[English](../index.md) · **Español**

Euskera conecta fondos estacionarios, sus perturbaciones lineales y su evolución
tridimensional. Elige la tarea científica; cada área enlaza ejemplos prácticos,
teoría, métodos numéricos e implementación.

| Área | Punto de partida |
| --- | --- |
| [Soluciones estacionarias](stationary-solutions/index.md) | Construir perfiles radiales y calcular sus cantidades físicas. |
| [Estabilidad espectral](spectral-stability/index.md) | Construir operadores de perturbación e inspeccionar autovalores y modos. |
| [Evolución temporal](temporal-evolution/index.md) | Preparar campos iniciales, evolucionarlos y analizar resultados guardados. |
| [Estructura del paquete](package-structure.md) | Recorrer módulos, flujo de datos e implementaciones. |

<a id="introduction"></a>

## Introducción

La [guía de código](code-guide/index.md) recorre los tres pipelines, sus contratos
de arreglos y puntos de extensión, con ejemplos pequeños ejecutables.
El [manual matemático](../../references/Euskera_manual.pdf) explica ecuaciones y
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
