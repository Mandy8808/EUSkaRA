#!/usr/bin/env python3
"""Build the bilingual website from canonical Markdown without editing it.

Relative links inside docs become web links; source/notebook links go to GitHub.
PDFs are bundled as downloads. No package imports or notebook execution occur.
"""
from __future__ import annotations

import argparse
import json
from html.parser import HTMLParser
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import quote, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "https://github.com/Mandy8808/EUSkaRA"
LINK = re.compile(r'(!?\[[^\]]*\]\()([^\s)]+)(\))')

GROUPS = [
    ("Get started", "Primeros pasos", ["installation", "quickstart", "workflows", "gallery", "archive"]),
    ("Scientific pipelines", "Pipelines científicos", ["stationary-solutions/index", "spectral-stability/index", "temporal-evolution/index", "analysis"]),
    ("Understand the code", "Comprender el código", ["code-guide/index", "code-guide/backgrounds", "code-guide/spectral", "code-guide/evolution", "architecture", "package-structure"]),
    ("Extend EUSkaRA", "Extender EUSkaRA", ["code-guide/extensions", "code-guide/tutorials/new-model", "code-guide/tutorials/new-integrator", "code-guide/tutorials/new-gravity-boundary", "code-guide/tutorials/new-absorber-profile", "development", "api-policy", "migration"]),
    ("Theory and reference", "Teoría y referencia", ["theory/conventions", "theory/background-solutions", "theory/spectral-method", "api", "reference-api", "selective-output", "radial-averages", "output-planning", "visualization", "website", "gallery-publications"]),
]


def transform(text: str, original: Path, root: Path, source: Path, revision: str) -> str:
    """Adapt only prose, leaving fenced executable examples byte-for-byte intact."""
    def replace_link(match):
        prefix, target, suffix = match.groups()
        parts = urlsplit(target)
        if parts.scheme or parts.netloc or not parts.path:
            return match.group(0)
        resolved = (original.parent / unquote(parts.path)).resolve()
        docs = root / "docs"
        fragment = f"#{parts.fragment}" if parts.fragment else ""
        if resolved.is_relative_to(docs) and resolved.suffix == ".md":
            local = os.path.relpath(resolved, original.parent)
            local = str(Path(local).with_suffix(".html"))
            return f"{prefix}{local}{fragment}{suffix}"
        if resolved.suffix.lower() in {".pdf", ".png", ".jpg", ".jpeg", ".svg", ".webp"} and resolved.is_file():
            if resolved.suffix.lower() == ".pdf" and not resolved.read_bytes().startswith(b"%PDF-"):
                raise ValueError(f"PDF is a Git LFS pointer or invalid: {resolved}")
            relative = resolved.relative_to(root)
            dest = source / "_static" / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(resolved, dest)
            local = os.path.relpath(dest, source / original.relative_to(docs).parent)
            return f"{prefix}{local}{fragment}{suffix}"
        relative = resolved.relative_to(root)
        kind = "tree" if resolved.is_dir() else "blob"
        url = f"{REPOSITORY}/{kind}/{quote(revision, safe='')}/{quote(relative.as_posix())}{fragment}"
        return f"{prefix}{url}{suffix}"

    lines = []
    prose = []

    def flush():
        lines.append(LINK.sub(replace_link, "".join(prose)))
        prose.clear()

    fence = None
    for line in text.splitlines(keepends=True):
        marker = re.match(r"^\s*(`{3,}|~{3,})", line)
        if marker:
            flush()
            token = marker.group(1)
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence):
                fence = None
            lines.append(line)
        elif fence is not None:
            lines.append(line)
        else:
            prose.append(line)
    flush()
    return "".join(lines)


def toctree(caption: str, pages: list[str]) -> str:
    return "\n```{toctree}\n:hidden:\n:maxdepth: 1\n:caption: " + caption + "\n\n" + "\n".join(pages) + "\n```\n"


def prepare(root: Path, source: Path, revision: str) -> None:
    docs = root / "docs"
    for folder in ("media", "landing", "gallery", "replots"):
        shutil.copytree(docs / "site" / folder, source / "_static" / folder)
    for original in sorted(docs.rglob("*.md")):
        if original.is_relative_to(docs / "site"):
            continue
        relative = original.relative_to(docs)
        dest = source / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        text = transform(original.read_text(), original, root, source, revision)
        if relative.as_posix() in ("index.md", "es/index.md"):
            # Keep the full Markdown index in Furo, beside the project landing page.
            other = "../" if relative.parts[0] == "es" else "es/"
            guide = text.replace(f"]({other}index.html)", f"]({other}documentation.html)")
            dest.with_name("documentation.md").write_text(guide)
            text = "# EUSkaRA\n"
        if original.name == "archive.md":
            label = "Galería de simulaciones" if relative.parts[0] == "es" else "Simulation gallery"
            text = text.replace('<a id="videos"></a>', f'[{label} →](gallery.html)\n\n<a id="videos"></a>')
            media = "../_static/media" if relative.parts[0] == "es" else "_static/media"
            player = (f'<video controls playsinline preload="none" poster="{media}/' + r'\1.jpg" '
                      + f'src="{media}/' + r'\1.mp4" class="archive-player"></video>')
            text = re.sub(r"<!-- preview:([a-zA-Z0-9_]+) -->", player, text)
        dest.write_text(text)
    for name in ("conf.py", "euskara.css"):
        dest = source / ("_static" if name.endswith(".css") else "") / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(docs / "site" / name, dest)
    shutil.copytree(docs / "site/templates", source / "_templates")
    from build_gallery import prepare_gallery
    from generate_api_reference import generate

    generate(root, source, revision, REPOSITORY)
    navigation = {}
    registered = {"index", "es/index", "documentation", "es/documentation"} | {
        p.relative_to(source).with_suffix("").as_posix()
        for p in source.rglob("api-reference/*.md")
    }
    registered.update(prepare_gallery(root, source, revision, REPOSITORY, toctree))
    for locale in ("en", "es"):
        prefix = "es/" if locale == "es" else ""
        index = source / prefix / "index.md"
        with index.open("a") as stream:
            stream.write(toctree("Documentación" if prefix else "Documentation", ["documentation"]))
            for en, es, pages in GROUPS:
                stream.write(toctree(es if locale == "es" else en, pages))
                registered.update(prefix + p for p in pages)
            if locale == "en":
                stream.write(toctree("Español", ["es/index"]))
    # Put secondary pages behind one expandable entry in each language.
    other = sorted(p.relative_to(source).with_suffix("").as_posix()
                   for p in source.rglob("*.md")
                   if p.relative_to(source).with_suffix("").as_posix() not in registered)
    for locale in ("en", "es"):
        prefix = "es/" if locale == "es" else ""
        pages = [p[len(prefix):] for p in other if p.startswith("es/") == (locale == "es")]
        title = "Referencias adicionales" if locale == "es" else "Additional references"
        content = "# " + title + "\n\n"
        content += "\n".join(f"- [{p}]({p}.html)" for p in pages) + "\n"
        content += toctree(title, pages)
        (source / prefix / "additional.md").write_text(content)
        with (source / prefix / "index.md").open("a") as stream:
            stream.write(toctree(title, ["additional"]))
        groups = [(es if locale == "es" else en, [prefix + p for p in pages])
                  for en, es, pages in GROUPS]
        groups.append((title, [prefix + "additional"]))
        navigation[locale] = [
            {"title": caption, "pages": [
                {"path": page, "title": re.search(r"^# (.+)$", (source / (page + ".md")).read_text(), re.M).group(1).replace("`", "")}
                for page in pages
            ]} for caption, pages in groups
        ]
    (source / "_navigation.json").write_text(json.dumps(navigation))


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = set()
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.targets.add(attrs["id"])
        if tag in {"a", "link"} and attrs.get("href"):
            self.links.append(attrs["href"])
        if tag == "video" and attrs.get("poster"):
            self.links.append(attrs["poster"])
        if tag in {"img", "script", "video"} and attrs.get("src"):
            self.links.append(attrs["src"])


def check_html(output: Path) -> list[str]:
    """Check built local destinations and fragments, including language switches."""
    pages = {}
    for path in output.rglob("*.html"):
        parser = Links()
        parser.feed(path.read_text())
        pages[path.resolve()] = parser
    errors = []
    for path, parser in pages.items():
        for href in parser.links:
            parts = urlsplit(href)
            if parts.scheme or parts.netloc:
                continue
            target = (path.parent / unquote(parts.path)).resolve() if parts.path else path
            if target.is_dir():
                target /= "index.html"
            if not target.is_file():
                errors.append(f"{path.relative_to(output.resolve())}: missing {href}")
            elif parts.fragment and target in pages and unquote(parts.fragment) not in pages[target].targets:
                errors.append(f"{path.relative_to(output.resolve())}: missing anchor {href}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "build/documentation/html")
    parser.add_argument("--revision", default=os.environ.get("READTHEDOCS_GIT_COMMIT_HASH", "main"),
                        help="GitHub revision for source links (default: main, or RTD commit)")
    args = parser.parse_args()
    output = args.output.resolve()
    with tempfile.TemporaryDirectory(prefix="euskara-docs-") as tmp:
        source = Path(tmp) / "source"
        source.mkdir()
        prepare(ROOT, source, args.revision)
        result = subprocess.run([sys.executable, "-m", "sphinx", "-b", "html", "-W", "--keep-going", "-E", str(source), str(output)])
        if result.returncode:
            return result.returncode
    errors = check_html(output)
    if errors:
        print("\n".join(errors))
        return 1
    print(f"Website built and local links checked: {output / 'index.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
