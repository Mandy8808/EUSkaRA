<a id="release-preparation"></a>

# Preparación de publicaciones

[English](../releasing.md) · **Español**

Versión prevista `2.0.0`. Preparar distribución no publica, etiqueta ni cambia
visibilidad del repositorio.

<a id="verification"></a>

## Verificación

Sube el candidato a una rama `review/` para probarlo antes de integrarlo.
Comprueba que la validación del commit exacto termine correctamente antes de
etiquetarlo. La matriz de Python 3.10 a 3.14 prueba la alternativa NumPy.
El [trabajo de notebooks](development.md) ejecuta la batería completa con pyFFTW,
incluidas las comprobaciones estáticas del archivo histórico, y los ejemplos
automáticos. Las campañas completas siguen siendo manuales.

Para validar la distribución localmente, ejecuta estos comandos.

```bash
python -m pip install ".[test,notebooks,fftw]" build twine
python scripts/check_release.py
python scripts/fetch_data.py tests archive
EUSKARA_REQUIRE_LFS=1 python -m pytest
python scripts/check_markdown_links.py
python scripts/generate_package_map.py --check
python -m build
python -m twine check --strict dist/*
python scripts/check_distribution.py dist
```

Comprueba también entorno sin pyFFTW. CI instala wheel y fuente fuera del checkout
y prueba fondos, modos, evolución, diagnósticos y el ejemplo inicial para detectar archivos que
una instalación editable ocultaría. Distribuciones incluyen licencia del proyecto
y aviso BSD PyUltraLight. No incluyen pruebas de integración, notebooks, perfiles
ni campañas. El repositorio incluye esos recursos y las instrucciones de descarga. El archivo fuente puede construir el paquete.

La [guía de instalación](installation.md) explica la prueba separada en Python
3.10 con NumPy 1.26.1 / SciPy 1.15.0. El verificador de identidad exige que
proyecto, versión importable, cita y changelog coincidan; la validación de
archivos también compara las versiones empaquetadas. Conserva intacta la etiqueta
`v1.2.0rc1`. Crea `v2.0.0` solo tras CI correcta para el commit elegido.

<a id="release-decisions-still-requiring-maintainer-input"></a>

## Decisiones que requieren al mantenedor

- Revisar la autoría de software y los dos avisos de licencia antes de publicar `2.0.0`.
- Confirmar la ejecución del [ejemplo instalado](quickstart.md) con ambos formatos de distribución.
- Elegir canal/visibilidad. En revisión de 2026-10-05 era privado sin releases.
- Configurar credenciales/publicador confiable; CI solo crea artefactos descargables.

Después, actualiza changelog, verifica commit y publica esos artefactos exactos.
No reutilices versión publicada para archivos distintos.

<a id="scientific-scope"></a>

## Alcance científico

La [auditoría del 2026-10-10](../reports/repository-package-audit-2026-10-10.md)
documentó R1 y R2. Antes de publicar, ejecuta las [pruebas de regresión](../../tests/test_radial_solvers.py) de los tres métodos y revisa la comparación en varios dominios. Comprueba también el [empalme y la lectura de perfiles](../../tests/test_profile_io.py) en ambas distribuciones instaladas.

Pasar pruebas valida sus casos, no convergencia de cualquier run. El estudio
completo de seis solitones muestra deriva de momento reproducida por diagnósticos
Fourier independientes; fuerzas periódicas netas muestreadas no la explican como
fuerza neta de imágenes. Convergencia y aliasing siguen sin resolver. Aislado
presenta menor deriva, con gravedad aislada y cinética periódica.
El [notebook de validación (original)](../../notebooks/gravity_boundary_study/06_numerical_validation.ipynb)
registra límites. Absorción depende de incidencia/resolución. Conserva esos
límites en notas de publicación.
