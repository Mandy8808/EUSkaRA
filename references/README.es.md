# Fuentes teóricas y ediciones PDF

[English](README.md) · **Español**

Conservamos fuentes y PDF juntos. GitHub contiene la [guía práctica](../docs/es/code-guide/index.md),
contratos y extensión; los PDF ofrecen la explicación matemática continua.

La sección 9 (págs. 26–27) sigue [un equilibrio de Proca](../notebooks/workflows/00_complete_scientific_workflow.ipynb)
desde el cálculo espectral hasta la evolución 3D y el análisis del remanente.
Las figuras usan la sonda guardada por el ejemplo. Ambas fuentes incorporan
las mismas muestras.

| Documento | Fuente | Propósito |
| --- | --- | --- |
| [Manual español](EUSkaRA_manual.pdf) | [euskara_manual.tex](euskara_manual.tex) | Convenciones, ecuaciones, conversión entre pipelines, espectro, integración, observables y funciones. |
| [English manual](EUSkaRA_manual_en.pdf) | [euskara_manual_en.tex](euskara_manual_en.tex) | Misma estructura matemática, ecuaciones numeradas y enlaces a implementación. |
| [Derivación SP original, EN](SP_system.pdf) | [main.tex](main.tex), [bibliografía](bibliografía.bib) | Texto complementario con autoría conservada y erratas corregidas. |

## Inicialización radial

La sección 4.1 (pág. 9) explica la interpolación de amplitudes con signo,
la cobertura de la tabla y el corte. El [ejemplo ejecutable](../notebooks/backgrounds/08_radial_initialization.ipynb)
compara el número inicial de partículas con ambos métodos.

## Perturbaciones de Proca

La sección 5.4 (pág. 11) conecta el fondo con el espectro para las polarizaciones
lineal, circular y radial. El [ejemplo circular](../notebooks/spectral/proca_circular.ipynb)
separa las interacciones de densidad y espín. La sección 5.5 (pág. 12) explica
las componentes de los modos, los autovectores y la componente desocupada en multifrecuencia.

## Perturbaciones de estrellas ℓ-bosón sin autointeracción

La sección 5.6 (pág. 14) presenta la selección por paridad, las ecuaciones y la escala.
El capítulo 5 distingue los residuos absoluto y escalado y explica la comparación de cuartetos completos.
Consulta el [ejemplo de autovectores](../notebooks/spectral/01_ell_boson_parity.ipynb)
y las [verificaciones numéricas](../notebooks/spectral/02_ell_boson_validation.ipynb).

## Identificación de campañas

La sección 8.6 (pág. 25) explica cómo distinguir el estado físico de la variante
de malla y localizarlo en el [inventario de campañas](../docs/es/analysis.md#campaign-inventory).

## Analizar una simulación guardada

La sección 8 de los manuales (págs. 19–25) explica qué salidas guardar,
cómo comparar dos radios del núcleo y cómo interpretar los espectros y
el ajuste del remanente. El [notebook de ejemplo](../notebooks/workflows/remnant_characterization.ipynb)
genera sus propios datos. La página 23 compara un Proca radial y un multiplete escalar $\ell=1$ con la misma densidad inicial. Para trabajar con una simulación existente, consulta
la [guía de análisis](../docs/es/analysis.md) y el
[notebook de identificación](../notebooks/analysis/06_remnant_characterization.ipynb).

La sección 8.5 explica la [generación de videos](../docs/es/visualization.md#scientific-videos),
el tiempo físico y las flechas opcionales que dependen de la fase.

## Convenciones

Para el sector de densidad usado en notebooks: `r_E=r_B/sqrt(2)`,
`psi_E=r_B**gamma*f_B/sqrt(2*pi)`, `lambda_E=4*pi*LambT`. No identifica todos los
acoplamientos vectoriales con `lambda_value`. Consulta [convenciones](../docs/es/theory/conventions.md).

## Regenerar los PDF

Instala TeX Live/MacTeX con `latexmk`, pdfLaTeX, PGFPlots 1.18 o posterior y BibTeX. Desde raíz:

```bash
conda run -n ciencia python scripts/build_theory.py
```

Genera ambos manuales y derivación original. Auxiliares/logs en `build/theory/`,
ignorado por Git. Copia PDF correctos a `references/`; rechaza referencias/citas
pendientes, etiquetas duplicadas y cajas desbordadas. Manuales autónomos; original
requiere bibliografía externa. Constructor sin dependencias científicas Python.

Fija la fecha de los manuales en 2026-12-29 y conserva 2026-10-08 para la
derivación original de SP. Igualdad byte a byte entre máquinas exige
misma distribución TeX, fuentes y paquetes. Actualiza fechas y `SOURCE_DATE_EPOCH`
juntos al cambiar edición. Regenerar no sustituye revisión visual ni numérica.

## Mantenimiento

Edita fuentes, regenera y revisa PDF. Recetas/contratos permanecen en Markdown.
Actualiza ambos idiomas juntos. `python scripts/check_documentation.py` verifica
navegación, ejemplos y ecuaciones compartidas. Registra cambios en la
[auditoría](../docs/reports/documentation-code-audit-2026-10-07.md).
Consulta [alcance bilingüe](../docs/es/languages.md).
