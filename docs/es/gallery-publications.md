# Añadir los vídeos de un artículo a la galería

[English](../gallery-publications.md) · **Español**

Para una colección nueva se edita [el catálogo](../site/gallery.json) y se añade
una miniatura WebP por vídeo. La web genera las fichas, los enlaces por figura
y la cita BibTeX en inglés y español. Los MP4 se reproducen desde Zenodo.

Usaremos la [figura 7 de *Beyond the ground state*](https://doi.org/10.5281/zenodo.25808881)
como ejemplo. Ya figura en el catálogo. Para el siguiente artículo cambia los
identificadores y los metadatos antes de incorporar las entradas.

## 1. Preparar la colección en Zenodo

1. Reúne los MP4 y asigna a cada uno su figura, caso físico y vista.
   Usa nombres como `Fig7_normal_modes.mp4` con letras, números, guiones o
   guiones bajos. Comprueba en un navegador que se reproduce el vídeo H.264.
2. En la comunidad [EUSkaRA](https://zenodo.org/communities/euskara/) prepara
   el registro de vídeos. Verifica el título, el orden de los autores de la
   colección, el año y la licencia. La integración actual admite **CC BY 4.0**.
3. Cuando la colección sea pública, copia su **DOI de versión**, los nombres
   exactos de los MP4 y su tamaño en bytes. Verifica una descarga sin iniciar sesión.
   El DOI del software y el del artículo se citan por separado.

Antes de crear las miniaturas, abre una rama desde una copia limpia de
`main`. Sustituye `gallery/new-paper` por un nombre único para el artículo.

```bash
git switch main
git pull --ff-only origin main
git switch -c gallery/new-paper
```

## 2. Extraer un fotograma

Desde la raíz del repositorio, indica el identificador de la ficha y la ruta
al MP4 local. Elige un instante representativo en segundos. Este ejemplo usa
FFmpeg y FFprobe y conserva cualquier miniatura que ya exista gracias a `-n`.

```bash
id=proca-fig-7
movie="$HOME/Downloads/Fig7_normal_modes.mp4"
ffprobe -v error -show_entries format=size,duration -of json "$movie"
ffmpeg -n -ss 67 -i "$movie" -frames:v 1 -vf "scale=1088:-2" \
  -c:v libwebp -quality 90 "docs/site/gallery/$id.webp"
```

Redondea la duración a segundos enteros y escríbela como `m:ss`. Para la
figura 7, 152,43 segundos dan `2:32`. Comprueba que se distinguen los paneles,
los ejes y la escala. Conserva el MP4 fuera del repositorio.

## 3. Conectar artículo, figuras y vídeos

En [gallery.json](../site/gallery.json), agrega el objeto de `papers` a la lista
`papers` existente y el de `videos` a la lista `videos`. Este ejemplo mínimo
muestra una sola figura. Conserva las demás entradas y las categorías existentes.

```json
{
  "papers": [{
    "id": "proca-stars",
    "title": "Beyond the ground state: Formation and stability of nonrelativistic Proca stars",
    "authors": [
      "Diaz-Andrade, Galo", "Diez-Tejedor, Alberto", "Medina-Garcia, Jose Luis",
      "Roque, Armando A.", "Sarbach, Olivier"
    ],
    "year": 2026,
    "license": "CC BY 4.0",
    "video_doi": "10.5281/zenodo.25808881",
    "cover": "proca-fig-7",
    "summary": {
      "en": "Perturbations of nonrelativistic Proca stars.",
      "es": "Perturbaciones de estrellas de Proca no relativistas."
    },
    "figures": [{"label": "7", "videos": ["proca-fig-7"]}]
  }],
  "videos": [{
    "id": "proca-fig-7",
    "zenodo": "proca-stars",
    "filename": "Fig7_normal_modes.mp4",
    "bytes": 18257626,
    "duration": "2:32",
    "tags": ["proca", "publication"],
    "title": {"en": "Normal modes", "es": "Modos normales"},
    "summary": {
      "en": "Separating growth and oscillation.",
      "es": "Cómo separar el crecimiento de la oscilación."
    },
    "notes": {
      "en": "Compare the residual oscillation with the linear prediction.",
      "es": "Compara la oscilación residual con la predicción lineal."
    }
  }]
}
```

- **Identificadores.** Usa minúsculas, números y guiones. El campo `zenodo`
  coincide con el `id` de la entrada de `papers`. `cover` y `figures[].videos`
  contienen identificadores de vídeo. El archivo WebP lleva el `id` del vídeo.
- **Filtros.** Empieza con `proca`, `scalar` o `ell`. Añade `publication` y,
  si corresponden, `collisions` o `volume`. Indica la polarización solo si se conoce.
- **Varias vistas.** En la figura 12 del catálogo, un mismo caso tiene una
  evolución completa y una vista 3D tardía. Incluye ambos identificadores en
  la misma figura. En cada vídeo define `variant` con textos `en` y `es`.
  En el secundario indica `alternate_of` con el identificador del principal.
  Usa `"players": true` en la figura para activar los selectores integrados.
- **Artículo pendiente.** Puedes añadir `doi` o `arxiv` más adelante, sin el
  prefijo de URL. Si Zenodo publica una nueva versión de los vídeos, actualiza
  `video_doi`, los metadatos y las miniaturas que hayan cambiado. Conserva los
  identificadores para que sigan funcionando los enlaces compartidos.

## 4. Revisar antes de publicar

Prepara el [entorno de documentación](website.md#build-and-preview) una vez.
Ejecuta estos comandos desde la raíz. Si la vista previa ya está abierta,
omite el último comando y recarga la página.

```bash
python -m json.tool docs/site/gallery.json > /dev/null
python scripts/check_documentation.py
.venv-docs/bin/python scripts/build_docs.py
.venv-docs/bin/python -m http.server 8000 --bind 127.0.0.1 --directory build/documentation/html
```

- Abre [la galería local](http://127.0.0.1:8000/es/gallery.html) y cambia de idioma.
- En **Por artículo**, comprueba el título, los autores, las figuras y cada
  vista. El enlace de ejemplo termina en `gallery/papers/proca-stars.html#figure-7`.
- Reproduce los vídeos desde el navegador, salta a un instante intermedio
  y comprueba la descarga. La compilación solo verifica los archivos y enlaces locales.
- Comprueba que **Copiar BibTeX de los vídeos** devuelve el DOI de la colección
  y que la cita del software al pie mantiene su propia autoría.

## 5. Proponer el artículo

Detén el servidor local con Ctrl+C o abre otra terminal en la raíz del proyecto.
Para cada vídeo, asigna a `id` el identificador real del paso 2 y repite
`git add`. Revisa que solo aparezcan el catálogo y las miniaturas previstas.
Los MP4 permanecen en Zenodo y el HTML se genera automáticamente.

```bash
git add -- docs/site/gallery.json "docs/site/gallery/$id.webp"
git diff --cached --stat
git diff --cached -- docs/site/gallery.json
```

Incluye el nombre del artículo en el mensaje del commit y sube la rama.

```bash
git commit -m "Add simulation videos for Beyond the ground state"
git push -u origin HEAD
```

Abre una [solicitud de cambios](https://github.com/Mandy8808/EUSkaRA/pulls)
(PR) hacia `main`. Incluye el DOI de los vídeos, las figuras que añadiste y
qué comprobaste en ambos idiomas. La PR genera una vista previa descargable.

## 6. Integrar y comprobar la publicación

1. **Todos** deben mantener la rama al día y esperar a que pase `ci-gate`.
   Si falla, corrige el problema en la misma rama y vuelve a subir los cambios.
2. **Los colaboradores** necesitan la aprobación de otra persona con permiso
   de escritura. Si cambia el contenido de la PR, vuelve a solicitar la revisión.
   **El propietario** (`Mandy8808`) puede integrar la PR sin otra aprobación
   mediante la excepción de revisión. El [flujo de trabajo](development.md#pull-requests)
   mantiene las pruebas obligatorias y bloquea los envíos directos a `main`.
3. Tras integrar la PR, abre la ejecución de `main` en
   [GitHub Actions](https://github.com/Mandy8808/EUSkaRA/actions). Espera a que
   terminen correctamente `ci-gate` y `deploy-documentation`. Si falla la
   validación, se conserva la web anterior.
4. En la [galería pública](https://mandy8808.github.io/EUSkaRA/es/gallery.html),
   comprueba en ambos idiomas una figura, la reproducción y el DOI de la colección.
   Actualiza tu copia local cuando hayas terminado.

```bash
git switch main
git pull --ff-only origin main
```

Añadir un artículo a la galería no requiere una nueva versión del paquete
ni un DOI nuevo para el software.
