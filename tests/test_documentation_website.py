"""Verify links survive the Markdown-to-website boundary."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("website_builder", ROOT / "scripts/build_docs.py")
website = importlib.util.module_from_spec(spec)
spec.loader.exec_module(website)


def test_links_are_portable_and_examples_are_preserved(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    original = docs / "index.md"
    source = tmp_path / "generated"
    source.mkdir()
    text = ('[English](./code-guide/../index.md#start)\n'
            '[Source\nimplementation](../euskara/example.py#L12)\n'
            '```python\nexample = "[link](../example.md)"\n```\n')
    result = website.transform(text, original, tmp_path, source, "v1/feature")
    assert '[English](index.html#start)' in result
    assert 'blob/v1%2Ffeature/euskara/example.py#L12' in result
    assert 'example = "[link](../example.md)"' in result


def test_pdf_is_bundled_and_lfs_pointer_is_rejected(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    pdf = tmp_path / "manual.pdf"
    pdf.write_bytes(b"%PDF-1.7\nexample")
    source = tmp_path / "generated"
    result = website.transform('[Manual](../manual.pdf)', docs / 'index.md', tmp_path, source, 'main')
    assert '_static/manual.pdf' in result
    assert (source / '_static/manual.pdf').read_bytes() == pdf.read_bytes()
    pdf.write_text('version https://git-lfs.github.com/spec/v1\n')
    with pytest.raises(ValueError, match='Git LFS pointer'):
        website.transform('[Manual](../manual.pdf)', docs / 'index.md', tmp_path, source, 'main')


def test_built_language_links_and_fragments_are_checked(tmp_path):
    (tmp_path / 'es').mkdir()
    (tmp_path / 'index.html').write_text('<a href="es/index.html#inicio">Español</a>')
    translated = tmp_path / 'es/index.html'
    translated.write_text('<h1 id="inicio">Inicio</h1><a href="../index.html">English</a>')
    assert website.check_html(tmp_path) == []
    translated.write_text('<h1 id="otro">Inicio</h1><a href="missing.html">Missing</a>')
    errors = website.check_html(tmp_path)
    assert any('missing anchor es/index.html#inicio' in error for error in errors)
    assert any('missing missing.html' in error for error in errors)


def test_gallery_links_include_both_the_poster_and_the_movie(tmp_path):
    (tmp_path / 'index.html').write_text('<video src="a.mp4" poster="a.jpg" controls></video>')
    issues = website.check_html(tmp_path)
    assert len(issues) == 2
    for name in ['a.mp4', 'a.jpg']:
        assert any(name in issue for issue in issues)
        (tmp_path / name).touch()
    assert not website.check_html(tmp_path)


def test_web_previews_are_complete_and_streamable():
    media = ROOT / 'docs/site/media'
    films = sorted(media.glob("*.mp4"))
    assert len(films) == 9
    for film in films:
        data = film.read_bytes()
        assert 0 < data.find(b'moov') < data.find(b'mdat')
        assert film.with_suffix('.jpg').read_bytes().startswith(b'\xff\xd8')
        for edition in ('docs', 'docs/es'):
            page = (ROOT / edition / 'archive.md').read_text()
            assert page.count(f'<!-- preview:{film.stem} -->') == 1


def test_landing_pages_keep_the_full_documentation_and_local_movie(tmp_path, monkeypatch):
    """Build the source tree without Sphinx, simulation outputs or a video encoder."""
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    # API docstring conversion needs Sphinx and runs in the separate website build.
    monkeypatch.setattr("generate_api_reference.generate", lambda *args: None)
    website.prepare(ROOT, tmp_path, "main")
    for lang, other in [("", "es/"), ("es/", "../")]:
        home = (tmp_path / lang / "index.md").read_text()
        guide = (tmp_path / lang / "documentation.md").read_text()
        assert "\ndocumentation\n" in home
        assert f"]({other}documentation.html)" in guide
        assert "quickstart.html" in guide and "archive.html" in guide
    folder = tmp_path / "_static/landing"
    data = (folder / "six-solitons.mp4").read_bytes()
    assert 0 < data.find(b"moov") < data.find(b"mdat")
    assert (folder / "six-solitons.webp").read_bytes()[8:12] == b"WEBP"
    assert (tmp_path / "_templates/landing.html").is_file()


def test_gallery_archive_associations_and_separate_exports(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    from build_gallery import catalogue

    data = catalogue(ROOT, "ref/branch", website.REPOSITORY)
    movies = data["videos"]
    legacy = {key: film for key, film in movies.items() if "legacy" in film}
    assert {v["filename"] for v in legacy.values()} == {
        p.name for p in (ROOT / "docs/site/media").glob("*.mp4")
    }
    assert all(v["original"].endswith("/25803911/files/" + v["filename"] + "?download=1")
               for v in legacy.values())
    assert {v["checksum"] for v in legacy.values()} == {
        line.split("  ")[0] for line in (ROOT / "runs/SHA256SUMS").read_text().splitlines()
        if "  galleries/Videos/" in line
    }
    primary = movies["proca-solit-0"]
    other = "proca-solit-0-root-export"
    assert other in primary["versions"] and other not in data["cards"]
    assert movies[other]["checksum"] != primary["checksum"]
    assert primary["parameters"]["nodes"] == "1"
    assert primary["parameters"]["polarization"] == "radial"
    assert not movies["ell-boson-1"]["parameters"]["polarization"]
    for key, entry in legacy.items():
        if key in {other, "front-coll-proca-solit"}:
            assert not {"parameters", "notebook_zip", "data_zip"} & entry.keys()
        else:
            assert entry["campaign"] + ".zip" in entry["data_zip"]
            assert entry["legacy_notebook"] in entry["notebook_path"]
            assert "historical-notebooks.zip" in entry["notebook_zip"]
    assert "ref%2Fbranch/notebooks/gravity_boundary_study/" in movies["six-solitons"]["notebook_url"]
    assert "checksum" not in movies["six-solitons"]


def test_new_paper_generates_bilingual_routes_and_stable_figure_links(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import build_gallery

    load = build_gallery.load
    paper = {
        "id": "test-paper", "title": "Test publication", "arxiv": "0000.00000",
        "video_doi": "10.0000/example", "figures": [
            {"label": "4a", "videos": ["six-solitons", "halo-boson"]},
            {"label": "5", "videos": ["halo-boson"]},
        ],
    }

    def with_paper(path):
        manifest = load(path)
        if path.name == "gallery.json":
            manifest["papers"].append(paper)
            manifest["categories"]["empty"] = {"en": "Unused", "es": "Sin usar"}
        return manifest

    monkeypatch.setattr(build_gallery, "load", with_paper)
    pages = build_gallery.prepare_gallery(ROOT, tmp_path, "main", website.REPOSITORY, website.toctree)
    data = load(tmp_path / "_gallery.json")
    assert "empty" not in data["categories"]
    assert [ref["anchor"] for ref in data["videos"]["halo-boson"]["references"]] == ["4a", "5"]
    for prefix in ("", "es/"):
        gallery = (tmp_path / prefix / "gallery.md").read_text()
        assert "gallery/papers/test-paper" in gallery
        for route in ["papers/test-paper", *data["videos"]]:
            path = prefix + "gallery/" + route
            assert path in pages
            assert (tmp_path / (path + ".md")).is_file()


def test_gallery_rejects_broken_routes_or_missing_sources(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    from build_gallery import connect_papers, index

    for keys in (["../home"], ["same", "same"]):
        with pytest.raises(ValueError, match="gallery ID"):
            index([{"id": key} for key in keys])
    paper = {"doi": "10.0000/example", "figures": [{"label": "2", "videos": ["missing"]}]}
    with pytest.raises(ValueError, match="collection DOI"):
        connect_papers({"paper": paper}, {})
    paper["video_doi"] = "10.0000/test"
    with pytest.raises(ValueError, match="Unknown video"):
        connect_papers({"paper": paper}, {})


def test_replots_have_independent_media_and_correct_calendars(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    from build_gallery import catalogue

    videos = catalogue(ROOT, "main", website.REPOSITORY)["videos"]
    views = {k: v for k, v in videos.items() if v.get("render")}
    assert len(views) == 7
    assert sum(v["frames"] for v in views.values()) == 3217
    for key, film in views.items():
        assert film["layout"] == "replot"
        assert film["render"]["arrows"] == bool(film["parameters"]["polarization"])
        assert film["asset"] == f"replots/{key}"
        assert film["archive_duration"] and film["original"].endswith(".mp4?download=1")
        media = ROOT / "docs/site" / (film["asset"] + ".mp4")
        data = media.read_bytes()
        assert 0 < data.find(b"moov") < data.find(b"mdat")
        for field in ("thumb", "poster"):
            assert (ROOT / "docs/site" / film[field]).read_bytes()[8:12] == b"WEBP"


def test_proca_publication_uses_zenodo_and_only_local_posters(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    from build_gallery import catalogue

    data = catalogue(ROOT, "main", website.REPOSITORY)
    paper = data["papers"]["proca-stars"]
    assert paper["video_doi"] == "10.5281/zenodo.25808881"
    assert paper["license"] == "CC BY 4.0"
    assert len(paper["authors"]) == 5 and "Olivier Sarbach" in paper["byline"]
    assert [f["anchor"] for f in paper["figures"]] == [str(i) for i in range(3, 13)]
    films = {k: v for k, v in data["videos"].items() if v.get("zenodo") == paper["id"]}
    assert len(films) == paper["count"] == 17
    assert len(set(data["cards"]) & films.keys()) == 14
    assert len({v["filename"] for v in films.values()}) == 17
    assert sum(v["bytes"] for v in films.values()) == 1608246532
    for key, film in films.items():
        assert "asset" not in film
        assert film["stream"] == "https://zenodo.org/records/25808881/files/" + film["filename"]
        assert film["original"] == film["stream"] + "?download=1"
        assert film["filename"].startswith("Fig" + film["references"][0]["anchor"] + "_")
        assert film["poster"] == "gallery/" + key + ".webp"
        assert (ROOT / "docs/site" / film["poster"]).read_bytes()[8:12] == b"WEBP"
    last = paper["figures"][-1]
    assert last["players"] and len(last["cards"]) == 3 and len(last["videos"]) == 6
    for key in last["cards"]:
        movie = films[key]
        alternate, = movie["versions"]
        assert movie["filename"].endswith("_full.mp4")
        assert films[alternate]["filename"].endswith("_two_panels.mp4")
        assert films[alternate]["alternate_of"] == key


@pytest.mark.parametrize("problem", ["no-credit", "no-figure", "filename", "wrong-record"])
def test_unattributed_or_broken_remote_video_is_rejected(monkeypatch, problem):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import build_gallery

    load = build_gallery.load

    def broken(path):
        manifest = load(path)
        if path.name == "gallery.json":
            film = next(item for item in manifest["videos"] if item.get("zenodo") == "proca-stars")
            paper = next(item for item in manifest["papers"] if item["id"] == "proca-stars")
            if problem == "no-credit":
                del paper["authors"]
            elif problem == "no-figure":
                paper["figures"].pop(0)
            elif problem == "filename":
                film["filename"] = "../elsewhere.mp4"
            else:
                paper["video_doi"] = "10.5281/zenodo.123/other"
        return manifest

    monkeypatch.setattr(build_gallery, "load", broken)
    with pytest.raises(ValueError, match="credits|Missing figure|Invalid Zenodo"):
        build_gallery.catalogue(ROOT, "main", website.REPOSITORY)


def test_publication_tutorial_builds_the_same_minimal_collection_in_both_languages(monkeypatch):
    """The documented Figure 7 example must work with just the shared categories."""
    import json
    import re

    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import build_gallery

    load = build_gallery.load
    manifest = ROOT / "docs/site/gallery.json"
    catalogue = load(manifest)
    examples = []
    for folder in ("docs", "docs/es"):
        guide = (ROOT / folder / "gallery-publications.md").read_text(encoding="utf-8")
        example, = re.findall(r"```json\n(.*?)\n```", guide, re.DOTALL)
        examples.append(json.loads(example))
    assert examples[0] == examples[1]

    def with_example(path):
        if path == manifest:
            return dict(examples[0], categories=catalogue["categories"])
        return load(path)

    monkeypatch.setattr(build_gallery, "load", with_example)
    data = build_gallery.catalogue(ROOT, "main", website.REPOSITORY)
    assert data["cards"] == ["proca-fig-7"]
    clip = data["videos"]["proca-fig-7"]
    original = next(row for row in catalogue["videos"] if row["id"] == clip["id"])
    for field in ("filename", "bytes", "duration", "zenodo"):
        assert clip[field] == original[field]
    assert clip["source_ref"]["anchor"] == "7"
    assert clip["stream"] == "https://zenodo.org/records/25808881/files/Fig7_normal_modes.mp4"
