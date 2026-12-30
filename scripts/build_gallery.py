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


def connect_papers(papers, videos):
    """One paper can reference several videos per figure and vice versa."""
    for paper_id, paper in papers.items():
        if not (paper.get("doi") or paper.get("arxiv")) or not paper.get("figures"):
            raise ValueError(f"Missing publication reference or figures: {paper_id}")
        if not paper.get("video_doi"):
            raise ValueError(f"Missing video collection DOI: {paper_id}")
        anchors = set()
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
                videos[key]["references"].append({"paper": paper_id, "figure": figure["label"], "anchor": anchor})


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
        if "legacy" in video:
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
        if video["layout"] not in ("cube", "panels", "full"):
            raise ValueError(f"Invalid video layout for {key}")
        assets = [video["asset"] + ".mp4", video["poster"]]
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
            if primary not in cards or not video.get("variant"):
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
            children[f"gallery/papers/{key}"] = f'# {paper["title"]}\n'
        for name, body in children.items():
            dest = source / prefix / (name + ".md")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(body, encoding="utf-8")
            pages.add(prefix + name)
        (source / prefix / "gallery.md").write_text(
            "# " + title + "\n" + toctree(title, list(children)), encoding="utf-8"
        )
    return pages
