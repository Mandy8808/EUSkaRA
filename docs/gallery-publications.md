# Add a paper’s videos to the gallery

**English** · [Español](es/gallery-publications.md)

For a new collection, edit [the catalogue](site/gallery.json) and add a WebP
poster for each video. The site generates bilingual video pages, figure links
and a BibTeX citation. The MP4 files stream from Zenodo.

This guide uses [Figure 7 of *Beyond the ground state*](https://doi.org/10.5281/zenodo.25808881).
It already exists in the catalogue. For the next paper, change the IDs and
metadata before appending the entries.

## 1. Prepare the collection on Zenodo

1. Match each MP4 to its figure, physical case and view. Choose filenames
   such as `Fig7_normal_modes.mp4` containing letters, digits, hyphens or
   underscores. Check that the H.264 video plays in a browser.
2. Prepare a video record in the [EUSkaRA community](https://zenodo.org/communities/euskara/).
   Verify the title, author order for this collection, year and licence.
   The current integration supports **CC BY 4.0**.
3. Once the collection is public, copy its **version DOI**, exact MP4 filenames
   and file sizes in bytes. Try a download while signed out. Cite the software
   and the paper separately using their respective identifiers.

Before creating posters, start a branch from a clean checkout of `main`.
Replace `gallery/new-paper` with a unique branch name for the paper.

```bash
git switch main
git pull --ff-only origin main
git switch -c gallery/new-paper
```

## 2. Extract a frame

From the repository root, set the video ID and path to the local MP4.
Choose a representative time in seconds. This example uses FFmpeg and
FFprobe. The `-n` flag preserves any existing poster.

```bash
id=proca-fig-7
movie="$HOME/Downloads/Fig7_normal_modes.mp4"
ffprobe -v error -show_entries format=size,duration -of json "$movie"
ffmpeg -n -ss 67 -i "$movie" -frames:v 1 -vf "scale=1088:-2" \
  -c:v libwebp -quality 90 "docs/site/gallery/$id.webp"
```

Round the duration to the nearest second and enter it as `m:ss`. For Figure 7,
152.43 seconds becomes `2:32`. Check that the panels, axes and scale are visible.
Keep the MP4 outside the repository.

## 3. Connect the paper, figures and videos

In [gallery.json](site/gallery.json), append the object under `papers` to the
existing `papers` list and the object under `videos` to the existing `videos`
list. This minimal example shows one figure. Keep the existing entries and categories.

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

- **IDs.** Use lowercase letters, digits and hyphens. The `zenodo` field matches
  the `id` of the entry in `papers`. Both `cover` and `figures[].videos` refer to
  video IDs. Name the WebP after the video ID.
- **Filters.** Start with `proca`, `scalar` or `ell`. Add `publication` and, where
  appropriate, `collisions` or `volume`. Specify polarization only when known.
- **Multiple views.** Figure 12 in the catalogue pairs full evolutions with
  late-time 3D views. List both IDs under the same figure. Give both videos a
  `variant` with `en` and `es` labels. On the secondary video set `alternate_of`
  to the primary ID. Add `"players": true` to the figure to enable inline selectors.
- **Pending paper.** You can add `doi` or `arxiv` later using bare identifiers.
  If Zenodo publishes a new version of the videos, update `video_doi`, metadata
  and affected posters. Preserve the IDs so that shared links keep working.

## 4. Review before publishing

Set up the [documentation environment](website.md#build-and-preview) once.
Run these commands from the repository root. If the preview server is already
running, skip the last command and reload the page.

```bash
python -m json.tool docs/site/gallery.json > /dev/null
python scripts/check_documentation.py
.venv-docs/bin/python scripts/build_docs.py
.venv-docs/bin/python -m http.server 8000 --bind 127.0.0.1 --directory build/documentation/html
```

- Open the [local gallery](http://127.0.0.1:8000/gallery.html) and switch languages.
- Under **By publication**, check the title, credits, figures and each view.
  The example link ends in `gallery/papers/proca-stars.html#figure-7`.
- Play the videos in a browser, seek to a point midway through and check the
  download. The build only validates local files and links.
- Ensure **Copy video BibTeX** returns the collection DOI and the software
  citation in the footer retains its own author list.

## 5. Propose the paper

Stop the preview server with Ctrl+C or open another terminal in the project
root. For each video, set `id` to its actual ID from step 2 and repeat
`git add`. Check that only the catalogue and the intended posters are staged.
Keep the MP4 files on Zenodo. The build generates the HTML automatically.

```bash
git add -- docs/site/gallery.json "docs/site/gallery/$id.webp"
git diff --cached --stat
git diff --cached -- docs/site/gallery.json
```

Include the paper name in the commit message and push the branch.

```bash
git commit -m "Add simulation videos for Beyond the ground state"
git push -u origin HEAD
```

Open a [pull request](https://github.com/Mandy8808/EUSkaRA/pulls) (PR) against
`main`. Include the video DOI, the figures you added and what you checked in
both languages. The PR produces a downloadable preview.

## 6. Merge and verify publication

1. **Everyone** must keep the branch up to date and wait for `ci-gate` to
   pass. If it fails, fix the problem on the same branch and push again.
2. **Collaborators** need approval from another contributor with write
   access. Request another review if the diff changes. **The owner**
   (`Mandy8808`) may use the review exception when merging the PR without
   another approval. The [workflow](development.md#pull-requests) still
   requires the tests and blocks direct pushes to `main`.
3. After merging, open the run on `main` in
   [GitHub Actions](https://github.com/Mandy8808/EUSkaRA/actions). Wait for
   both `ci-gate` and `deploy-documentation` to succeed. If validation fails,
   the previous site stays online.
4. On the [live gallery](https://mandy8808.github.io/EUSkaRA/gallery.html),
   check a figure link, playback and the collection DOI in both languages.
   Update your local checkout when you finish.

```bash
git switch main
git pull --ff-only origin main
```

Adding a paper to the gallery does not require a new package release
or a new software DOI.
