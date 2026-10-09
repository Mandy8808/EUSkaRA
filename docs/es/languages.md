# Idiomas y navegación de la documentación

[English](../languages.md) · **Español**

Empieza en [inglés](../index.md) o [español](index.md). Cada guía mantenida tiene
selector recíproco. Las traducciones conservan aliases de anclas inglesas para
que enlaces desde API y extensión lleguen a la sección prevista.

El alcance bilingüe cubre guías vigentes de uso/desarrollo, los tres pipelines,
su teoría/métodos y ambas ediciones del manual. Inventario API y mapa generados
son referencias compartidas en inglés: identificadores y enlaces tienen un solo
generador. Informes históricos, estudios especializados de gravedad/absorción
y notebooks conservan idioma original, indicado en navegación española. No se
afirma traducir todos los artefactos históricos ni docstrings.

El [catálogo teórico](../../references/README.es.md) enlaza PDF y fuentes;
la [guía de código](code-guide/index.md), contratos/ejemplos;
la [política API](api-policy.md), compatibilidad; [extensión](code-guide/extensions.md),
implementaciones y consumidores.

<a id="updating-both-languages"></a>

## Actualizar ambos idiomas

`docs/languages.json` registra páginas pareadas, referencias compartidas, estudios
y manuales. Actualiza ambas versiones. Conserva ejemplos Python/shell idénticos;
traduce prosa/diagramas, no identificadores. Conserva entornos de ecuaciones en
ambos manuales. Cambia explicación en ambas fuentes, regenera y revisa ambos PDF.

```bash
python scripts/check_documentation.py
conda run -n ciencia python scripts/run_code_guide.py --language all
python scripts/build_theory.py
```

Comprueba enlaces locales, anclas, selectores, accesibilidad, ejemplos y ecuaciones
/enlaces fuente compartidos. No visita sitios externos ni prueba calidad de
traducción o corrección matemática. Consulta [desarrollo](development.md) y
[auditoría](../reports/documentation-code-audit-2026-10-07.md).
