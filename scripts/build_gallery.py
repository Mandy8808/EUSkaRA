"""Generate searchable bilingual routes and resolve the local video catalogue."""
import csv
import json
import re
from pathlib import Path
from urllib.parse import quote


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def download(record, filename):
    return f"https://zenodo.org/records/{record}/files/{quote(filename)}?download=1"


def index(items):
    result = {}
    for item in items:
        key = item["id"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", key) or key in result:
            raise ValueError(f"Invalid or duplicate gallery ID: {key}")
        result[key] = item
    return result


def zenodo_source(video, papers):
    """Derive both URLs from the cited version, keeping builds offline."""
    paper = papers.get(video["zenodo"], {})
    record = re.fullmatch(r"10\.5281/zenodo\.([1-9]\d*)", paper.get("video_doi", ""))
    filename = video.get("filename", "")
    if not record or not re.fullmatch(r"[\w-]+\.mp4", filename):
        raise ValueError(f"Invalid Zenodo record or MP4 filename for {video['id']}")
    if not paper.get("authors") or not paper.get("year") or paper.get("license") != "CC BY 4.0":
        raise ValueError(f"Missing credits or unsupported licence for {video['id']}")
    if not isinstance(video.get("bytes"), int) or video["bytes"] <= 0:
        raise ValueError(f"Invalid video size for {video['id']}")
    url = download(record[1], filename)
    video.update(original=url, stream=url.split("?")[0], layout="external",
                 poster=f"gallery/{video['id']}.webp", mb=round(video["bytes"] / 1e6, 1))


def connect_papers(papers, videos):
    """One paper can reference several videos per figure and vice versa."""
    for paper_id, paper in papers.items():
        if not paper.get("figures"):
            raise ValueError(f"Missing figures: {paper_id}")
        if not paper.get("video_doi"):
            raise ValueError(f"Missing video collection DOI: {paper_id}")
        if not (paper.get("doi") or paper.get("arxiv") or paper.get("authors") and paper.get("year")):
            raise ValueError(f"Missing publication or video credits: {paper_id}")
        paper["byline"] = ", ".join(" ".join(reversed(name.split(", ", 1)))
                                    for name in paper.get("authors", []))
        anchors = set()
        members = set()
        for figure in paper["figures"]:
            if not figure.get("label") or not figure.get("videos"):
                raise ValueError(f"Incomplete figure in {paper_id}")
            anchor = str(figure.get("id", figure["label"]))
            if anchor in anchors or not re.fullmatch(r"[a-zA-Z0-9_-]+", anchor):
                raise ValueError(f"Invalid or duplicate figure anchor: {anchor}")
            anchors.add(anchor)
            figure["anchor"] = anchor
            for key in figure["videos"]:
                if key not in videos:
                    raise ValueError(f"Unknown video {key} in {paper_id}")
                members.add(key)
                film = videos[key]
                ref = {"paper": paper_id, "figure": figure["label"], "anchor": anchor}
                film["references"].append(ref)
                if film.get("zenodo") == paper_id:
                    film.setdefault("source_ref", ref)
                if figure.get("players") and (
                    not film.get("stream") or not all(film.get("variant", {}).get(lang) for lang in ("en", "es"))
                    or film.get("alternate_of", key) not in figure["videos"]
                ):
                    raise ValueError(f"Missing stream, variant or primary in {paper_id} figure {anchor}")
            figure["cards"] = [key for key in figure["videos"] if not (
                videos[key].get("alternate_of") in figure["videos"]
            )]
        paper["count"] = len(members)
        if paper.get("cover") and paper["cover"] not in members:
            raise ValueError(f"Unknown publication cover in {paper_id}")
        for key, video in videos.items():
            if video.get("zenodo") == paper_id and key not in members:
                raise ValueError(f"Missing figure for {key} in {paper_id}")


def catalogue(root: Path, revision: str, repository: str):
    data = load(root / "docs/site/gallery.json")
    videos = index(data["videos"])
    papers = index(data["papers"])
    archives = load(root / "runs/archives.json")
    notebooks = load(root / "notebooks/legacy-archive.json")
    with (root / "runs/catalog.csv").open(encoding="utf-8") as stream:
        runs = {row["directory"]: row for row in csv.DictReader(stream)}
    originals = {
        path: checksum for checksum, path in (
            line.split("  ", 1) for line in (root / "runs/SHA256SUMS").read_text().splitlines()
        ) if path.startswith("galleries/Videos/")
    }
    cards = []
    for key, video in videos.items():
        for lang in ("en", "es"):
            if not video["title"].get(lang) or not video["summary"].get(lang):
                raise ValueError(f"Missing {lang} text for {key}")
        if not video["tags"] or not set(video["tags"]) <= data["categories"].keys():
            raise ValueError(f"Invalid categories for {key}")
        if not re.fullmatch(r"[0-9]+:[0-5][0-9]", video["duration"]):
            raise ValueError(f"Invalid video duration for {key}")
        if "original" in video and not video["original"].startswith("https://"):
            raise ValueError(f"Expected an HTTPS original for {key}")
        video.update(references=[], versions=[])
        if "alternate_of" not in video:
            cards.append(key)
        if "zenodo" in video:
            if any(field in video for field in ("legacy", "asset", "render", "campaign")):
                raise ValueError(f"Conflicting media sources for {key}")
            zenodo_source(video, papers)
        elif "legacy" in video:
            stem = video["legacy"]
            filename = stem + ".mp4"
            video.update(
                asset=f"media/{stem}", layout="panels", filename=filename,
                poster=f"media/{stem}.jpg", original=download("25803911", filename),
                checksum=originals[f"galleries/Videos/{filename}"],
            )
        else:
            video.setdefault("layout", "full")
            video["poster"] = video["asset"] + ".webp"
        if video["layout"] not in ("cube", "panels", "full", "external"):
            raise ValueError(f"Invalid video layout for {key}")
        assets = [video["poster"]]
        if "zenodo" not in video:
            assets.append(video["asset"] + ".mp4")
        video["thumb"] = video["poster"]
        if "render" in video:
            settings = video["render"]
            run = runs[video["campaign"]]
            fps = settings["fps"]
            if not isinstance(fps, int) or fps <= 0 or settings["arrows"] != bool(run["polarization"]):
                raise ValueError(f"Invalid presentation settings for {key}")
            # These classic campaigns all saved a snapshot every 0.5 code units.
            count = 2 * int(run["duration"]) + 1
            seconds = round(count / fps)
            video.update(archive_duration=video["duration"], duration=f"{seconds // 60}:{seconds % 60:02}",
                         asset=f"replots/{key}", poster=f"replots/{key}.webp",
                         thumb=f"replots/{key}-card.webp", layout="replot", frames=count)
            assets += [video["asset"] + ".mp4", video["poster"]]
        elif "legacy" in video and key in cards:
            video["thumb"] = "gallery/" + key + ".webp"
        for asset in [*assets, video["thumb"]]:
            if not re.fullmatch(r"(media|landing|gallery|replots)/[\w-]+\.(mp4|webp|jpg)", asset):
                raise ValueError(f"Invalid gallery asset: {asset}")
            if not (root / "docs/site" / asset).is_file():
                raise ValueError(f"Missing gallery asset: {asset}")
        if "campaign" in video:
            name = video["campaign"]
            entry = archives["campaigns"][name]
            video.update(parameters=runs[name], data_record=archives["record"],
                         data_zip=download(archives["record"], name + ".zip"),
                         mib=round(entry["bytes"] / 2**20, 1))
        if "legacy_notebook" in video:
            path = "notebooks/simulations/legacy/" + video["legacy_notebook"]
            if path not in notebooks["files"]:
                raise ValueError(f"Missing archived notebook: {path}")
            video.update(notebook_path=path, notebook_record=notebooks["record"],
                         notebook_mib=round(notebooks["bytes"] / 2**20),
                         notebook_zip=download(notebooks["record"], notebooks["filename"]))
        if "notebook" in video:
            path = video["notebook"]
            if not (root / path).is_file():
                raise ValueError(f"Missing project notebook: {path}")
            video["notebook_url"] = f"{repository}/blob/{quote(revision, safe='')}/{quote(path)}"
    for key, video in videos.items():
        if "alternate_of" in video:
            primary = video["alternate_of"]
            if (primary not in cards or not video.get("variant")
                    or video.get("zenodo") != videos[primary].get("zenodo")):
                raise ValueError(f"Missing variant label or unknown primary video for {key}: {primary}")
            videos[primary]["versions"].append(key)
            video["versions"].append(primary)
    connect_papers(papers, videos)
    categories = {key: title for key, title in data["categories"].items()
                  if any(key in videos[item]["tags"] for item in cards)}
    return {"videos": videos, "cards": cards, "categories": categories, "papers": papers}


def prepare_gallery(root, source, revision, repository, toctree):
    """Keep Sphinx search, reciprocal translations and deep links in sync."""
    gallery = catalogue(root, revision, repository)
    (source / "_gallery.json").write_text(json.dumps(gallery))
    pages = set()
    for lang, prefix, title in (("en", "", "Simulation gallery"), ("es", "es/", "Galería de simulaciones")):
        children = {}
        for key, video in gallery["videos"].items():
            children[f"gallery/{key}"] = f'# {video["title"][lang]}\n\n{video["summary"][lang]}\n'
        for key, paper in gallery["papers"].items():
            summary = paper.get("summary", {}).get(lang, "")
            children[f"gallery/papers/{key}"] = f'# {paper["title"]}\n\n{paper["byline"]}\n\n{summary}\n'
        for name, body in children.items():
            dest = source / prefix / (name + ".md")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(body, encoding="utf-8")
            pages.add(prefix + name)
        (source / prefix / "gallery.md").write_text(
            "# " + title + "\n" + toctree(title, list(children)), encoding="utf-8"
        )
    return pages
