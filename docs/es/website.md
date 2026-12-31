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
.venv-docs/bin/python -m http.server 8000 --bind 127.0.0.1 --directory build/documentation/html
```

Abre `http://127.0.0.1:8000/` para inglés o `http://127.0.0.1:8000/es/` para español.
Detén el servidor con Ctrl+C. En Windows usa `.venv-docs/Scripts/python.exe`.
El constructor trata los avisos de Sphinx como errores y comprueba los enlaces
locales y anclas generados. No ejecuta notebooks ni importa el paquete numérico.

El HTML incluye buscador, navegación, fórmulas y diagramas Mermaid. MathJax y
Mermaid se cargan desde sus CDN configuradas, por lo que necesitan conexión a
internet en el navegador. Los PDF y las vistas previas de vídeo se distribuyen en Git convencional.
Un archivo puntero provoca un error explícito de construcción.

<a id="project-home-page"></a>

## Portada del proyecto

Las portadas comparten la plantilla `docs/site/templates/landing.html` y los
archivos de `docs/site/landing/`. **Documentación** abre el índice completo
con buscador en `documentation.html` en el idioma seleccionado. Vuelve a
construir el sitio después de editar la plantilla o las guías.

La animación muestra seis solitones en interacción. Arrastra la barra para
pausar y elegir un tiempo de simulación. Si el navegador solicita reducir el
movimiento, la animación empieza en pausa. La web utiliza el MP4 y la imagen
inicial incluidos. Las [notas de visualización](../assets/simulations/README.md#six-solitons)
explican el origen de los datos, la interpolación y cómo regenerar el vídeo.

<a id="simulation-gallery"></a>

## Galería de simulaciones

Abre `es/gallery.html` o `gallery.html` en la vista local. La imagen abre
el reproductor y el título lleva a la ficha científica. En los vídeos locales, al pasar el ratón
aparece una vista previa silenciosa si la configuración de movimiento y datos lo permite. El filtro por tema (por ejemplo,
`?filter=collisions`) se conserva al cambiar de idioma. Cada vídeo tiene una
ruta estable `es/gallery/<id>.html`. Las dos exportaciones del solitón de
Proca comparten tarjeta y conservan sus descargas y sumas de verificación.

El catálogo de `docs/site/gallery.json` enlaza los nueve vídeos históricos
con sus [originales en Zenodo](https://doi.org/10.5281/zenodo.25803911).
Siete fichas identifican una campaña y un notebook histórico. En la colisión
frontal y la exportación de 800 × 350 falta confirmar esa correspondencia.
Los seis solitones tienen su propio MP4 local, notebook y notas de visualización.
La web toma los [parámetros](../../runs/catalog.csv) y los manifiestos de
[campañas](../../runs/archives.json) y [notebooks](../../notebooks/legacy-archive.json)
sin descargar los datos. El tiempo de simulación se distingue de la duración
del vídeo. La polarización aparece solo cuando se especifica.

<a id="replotting-historical-data"></a>

### Regenerar las vistas históricas

Siete vídeos se han generado de nuevo a partir de los [datos archivados](https://doi.org/10.5281/zenodo.25796655).
Los [reproductores históricos](archive.md#videos) conservan las nueve vistas originales.
Cada cuadro nuevo usa un plano XY guardado y su perfil en X. La línea discontinua
señala la coordenada central positiva exacta de la malla. El tiempo se reconstruye
a partir del índice guardado y del intervalo uniforme de la salida clásica.
Una escala logarítmica fija cubre seis décadas por debajo de la densidad máxima
de todos los planos del vídeo. Para Proca lineal y circular se muestra la región
central comprendida entre ±12 unidades de simulación. Solo las configuraciones
vectoriales llevan [flechas de polarización](visualization.md#optional-polarization).

Para regenerar una vista, instala EUSkaRA, Matplotlib y FFmpeg con libx264 y WebP.
Ejecuta estos comandos desde la raíz del repositorio.

```bash
python scripts/fetch_data.py --campaign halo_0
python -m docs.site.render_gallery halo-boson
```

Omite el identificador para regenerar las siete vistas una vez recuperadas las
campañas. El programa comprueba las sumas de verificación, los tiempos, los perfiles
y, para campos vectoriales, la densidad calculada a partir del campo complejo.
Las nuevas vistas y miniaturas de `docs/site/replots/` adaptan datos publicados con
licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) por G. Diaz-Andrade,
A. Diez-Tejedor, J. L. Medina-Garcia y A. A. Roque. El DOI de los vídeos identifica
los originales. Estas vistas cambian los ejes, la escala de color y la velocidad
de reproducción, conservando la evolución numérica.

<a id="adding-a-published-collection"></a>

### Añadir una colección publicada

En **Por artículo**, abre *Beyond the ground state* para recorrer las figuras 3 a 12.
El filtro `?filter=publication` reúne 14 fichas y 17 archivos. La figura 12 ofrece
una evolución completa y una vista tardía de dos paneles con el remanente en 3D
para cada caso. Puedes compartir esa sección con
`es/gallery/papers/proca-stars.html#figure-12`.

Los fotogramas WebP proceden de los [vídeos originales](https://doi.org/10.5281/zenodo.25808881)
de G. Diaz-Andrade, A. Diez-Tejedor, J. L. Medina-Garcia, A. A. Roque y O. Sarbach
(CC BY 4.0). Se han reducido para la web. El reproductor solicita los MP4
a Zenodo al reproducirlos. Las miniaturas, fichas y citas funcionan sin conexión.
Usa **Copiar BibTeX de los vídeos** para citar la colección y **Copiar enlace**
para compartir la ficha. La cita del software se encuentra en el pie de página.

[Añadir los vídeos de un artículo](gallery-publications.md) para seguir el ejemplo paso a paso, desde el registro en Zenodo hasta la verificación pública.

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

La web de GitHub Pages utiliza la ruta de proyecto `/EUSkaRA/`.
La [comunidad en Zenodo](https://zenodo.org/communities/euskara/) reúne los registros históricos.

- [English](https://mandy8808.github.io/EUSkaRA/)
- [Español](https://mandy8808.github.io/EUSkaRA/es/)

Sigue el [flujo de solicitudes de cambios](development.md#pull-requests)
para actualizar la web, también al [añadir un artículo](gallery-publications.md).
Los colaboradores necesitan una aprobación independiente. El propietario
(`Mandy8808`) puede omitir esa revisión al integrar una PR. Todos necesitan
la rama al día y `ci-gate` en verde. Tras integrar la PR, consulta la **nueva
ejecución en main** en [GitHub Actions](https://github.com/Mandy8808/EUSkaRA/actions).
La web se actualiza cuando pasan `ci-gate` y `deploy-documentation`.

En **Settings → Pages** del repositorio, selecciona **GitHub Actions** como origen.
Cuando Pages esté disponible, establece la variable de Actions del repositorio
`EUSKARA_PAGES_ENABLED` en `true`, en **Settings → Secrets and variables → Actions → Variables**.
La integración continua (CI) genera una vista previa HTML descargable incluso
con Pages desactivado. Las solicitudes de cambios generan esa vista para su
revisión. Solo un envío a `main` o una ejecución manual de CI en `main` puede
publicarla.

La comprobación `ci-gate` espera a que terminen las pruebas de cada versión de
Python, las dos configuraciones de dependencias mínimas, los notebooks, la
distribución del paquete y la documentación. Si algún trabajo falla, se cancela
o se omite, Pages conserva la web anterior. Una vez resuelto el problema,
repite los trabajos fallidos o envía la corrección mediante una solicitud de
cambios. Mantén `ci-gate` como requisito de `main` y añade las nuevas validaciones
a su lista `needs` en el [flujo de CI](../../.github/workflows/ci.yml).
Solo el trabajo de despliegue tiene permiso de escritura en Pages. El flujo
dispone de acceso de solo lectura al contenido del repositorio.
Los enlaces y recursos son relativos, por lo que funcionan bajo la ruta `/EUSkaRA/`.

El repositorio también incluye `.readthedocs.yaml` como alternativa opcional.
Instala las dependencias documentales y genera el mismo catálogo y la misma galería.
Para usar Read the Docs hay que importar el repositorio en una cuenta de ese
servicio y habilitar allí las ramas/versiones deseadas.
