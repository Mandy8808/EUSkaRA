<a id="documentation-website"></a>

# Web de documentación

[English](../website.md) · **Español**

[Inicio de documentación](index.md) · [Desarrollo](development.md)

La web se construye a partir de las guías Markdown de `docs/`. Edita esas guías;
no hay una segunda copia del contenido que mantener. Las páginas inglesas y
españolas comparten un sitio con buscador y conservan sus enlaces recíprocos de
idioma. Las páginas especializadas e históricas mantienen su idioma original.

<a id="build-and-preview"></a>

## Construcción y vista previa

Usa Python 3.11 o posterior y un entorno separado para documentación; no hace falta el entorno numérico
`ciencia`. Desde la raíz del repositorio:

```bash
python -m venv .venv-docs
.venv-docs/bin/python -m pip install -r docs/site/requirements.txt
.venv-docs/bin/python scripts/build_docs.py
.venv-docs/bin/python -m http.server 8000 --directory build/documentation/html
```

Abre `http://localhost:8000/` para inglés o `http://localhost:8000/es/` para español.
Detén el servidor con Ctrl+C. En Windows usa `.venv-docs/Scripts/python.exe`.
El constructor trata los avisos de Sphinx como errores y comprueba los enlaces
locales y anclas generados. No ejecuta notebooks ni importa el paquete numérico.

El HTML incluye buscador, navegación, fórmulas y diagramas Mermaid. MathJax y
Mermaid se cargan desde sus CDN configuradas, por lo que necesitan conexión a
internet en el navegador. Los manuales se incluyen como descargas PDF; recupera
`references/*.pdf` mediante Git LFS antes de construir desde un clon nuevo.
Un archivo puntero provoca un error explícito de construcción.

<a id="content-and-source-links"></a>

## Contenido y enlaces al código

`scripts/build_docs.py` prepara fuentes temporales para Sphinx y conserva los
ejemplos de código. Añade navegación, adapta anclas y dirige los enlaces a
código, notebooks y catálogos externos hacia GitHub. Los enlaces de documentación
permanecen dentro de la web. Las descargas PDF conservan archivos locales.

Los grupos de navegación están en `GROUPS` en el constructor. Añade cada guía
nueva al grupo correspondiente y, al traducirla, a `docs/languages.json`.
Las demás páginas Markdown se incluyen en referencias adicionales. Ejecuta las
comprobaciones documentales existentes y la construcción web después de editar.
Usa `--revision COMMIT` para fijar enlaces a GitHub; Read the Docs utiliza
automáticamente la revisión que está construyendo.

Esta primera versión usa la guía API, el inventario y el mapa de módulos actuales.
Los tutoriales de extensión cubren modelos iniciales, integradores temporales,
fronteras gravitatorias y perfiles absorbentes. La [referencia API](reference-api.md) se genera desde las firmas y docstrings en
cada construcción, sin importar el paquete numérico.
`scripts/generate_api_reference.py` utiliza la lista pública mantenida en
`scripts/audit_api_surface.py`; mejora el docstring del código para actualizar una ficha.

<a id="publication"></a>

## Publicación

El despliegue con GitHub Pages está preparado, pero no está activo. GitHub rechazó
la activación porque el plan actual no admite Pages para este repositorio privado.
El repositorio sigue siendo privado. Para publicar se necesita un plan compatible
o un repositorio público. Las direcciones previstas después de activar son:

- [English](https://mandy8808.github.io/EUSkaRA/)
- [Español](https://mandy8808.github.io/EUSkaRA/es/)

En **Settings → Pages** del repositorio, selecciona **GitHub Actions** como origen.
Cuando Pages esté disponible, establece la variable de Actions del repositorio
`EUSKARA_PAGES_ENABLED` en `true`, en **Settings → Secrets and variables → Actions → Variables**.
Hasta entonces se omiten la carga para Pages y el despliegue; CI sigue generando
un artefacto HTML descargable. Con la variable activada, el trabajo de despliegue
publica al subir cambios a `main` o ejecutar CI manualmente en `main`.
Las solicitudes de cambios generan un artefacto HTML para revisión y no
publican. Solo el trabajo de despliegue recibe permiso de escritura en Pages; el
contenido del repositorio permanece de solo lectura para el flujo.
Los enlaces y recursos son relativos, por lo que funcionan bajo la ruta `/EUSkaRA/`.

El repositorio también incluye `.readthedocs.yaml` como alternativa opcional.
Descarga solo los PDF mediante LFS e instala las dependencias documentales.
Para usar Read the Docs hay que importar el repositorio en una cuenta de ese
servicio y habilitar allí las ramas/versiones deseadas.
