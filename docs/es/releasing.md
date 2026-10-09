<a id="release-preparation"></a>

# Preparación de publicaciones

[English](../releasing.md) · **Español**

Versión declarada `1.2.0rc1`. Preparar distribución no publica, etiqueta ni cambia
visibilidad del repositorio.

<a id="verification"></a>

## Verificación

Antes de etiquetar exige CI correcta para el commit exacto. CI prueba Python
3.10 a 3.14 sin pyFFTW, regresiones analíticas con pyFFTW, colecciones automáticas
de notebooks y distribuciones. Descarga perfiles/notebooks necesarios con LFS.
Estudios completos siguen manuales. Validación local:

```bash
python -m pip install ".[test,notebooks,fftw]" build twine
python -m pytest
python scripts/check_markdown_links.py
python scripts/generate_package_map.py --check
python -m build
python -m twine check --strict dist/*
python scripts/check_distribution.py dist
```

Comprueba también entorno sin pyFFTW. CI instala wheel y fuente fuera del checkout
y ejecuta pruebas analíticas/gravitatorias para detectar archivos faltantes que
una instalación editable ocultaría. Distribuciones incluyen licencia del proyecto
y aviso BSD PyUltraLight. No incluyen pruebas de integración, notebooks, perfiles
ni runs: obténlos del repositorio/LFS. El archivo fuente puede construir el paquete.

<a id="release-decisions-still-requiring-maintainer-input"></a>

## Decisiones que requieren al mantenedor

- Completar autores en `CITATION.cff`; placeholders no son cita terminada. Aplazado.
- Elegir candidata/final y sincronizar pyproject, `euskera/__init__.py`, CITATION.
- Elegir canal/visibilidad. En revisión de 2026-10-05 era privado sin releases.
- Configurar credenciales/publicador confiable; CI solo crea artefactos descargables.

Después, actualiza changelog, verifica commit y publica esos artefactos exactos.
No reutilices versión publicada para archivos distintos.

<a id="scientific-scope"></a>

## Alcance científico

Pasar pruebas valida sus casos, no convergencia de cualquier run. El estudio
completo de seis solitones muestra deriva de momento reproducida por diagnósticos
Fourier independientes; fuerzas periódicas netas muestreadas no la explican como
fuerza neta de imágenes. Convergencia y aliasing siguen sin resolver. Aislado
presenta menor deriva, con gravedad aislada y cinética periódica.
El [notebook de validación (original)](../../notebooks/gravity_boundary_study/06_numerical_validation.ipynb)
registra límites. Absorción depende de incidencia/resolución. Conserva esos
límites en notas de publicación.
