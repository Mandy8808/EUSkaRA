"""Check maintained bilingual guides, navigation, examples and manual equations."""

from collections import Counter
from pathlib import Path
import importlib.util
import json
import re
import unicodedata
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
FENCES = re.compile(r'^```([^\n]*)\n(.*?)^```\s*$', re.MULTILINE | re.DOTALL)
LINKS = re.compile(r'(?<!!)\[[^\]]+\]\(([^)\s]+)(?:\s+[\'\"][^)]*)?\)')
MATH = re.compile(r'\\begin\{(equation|align)\}(.*?)\\end\{\1\}', re.DOTALL)


def slug(title: str) -> str:
    title = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', title).lower().replace('`', '')
    return ''.join(c for c in title if c in '-_ ' or
                   unicodedata.category(c)[0] in 'LN').replace(' ', '-')


def anchors(source: str) -> set[str]:
    source = FENCES.sub('', source)
    found = set(re.findall(r'<a\s+(?:id|name)=[\'\"]([^\'\"]+)', source))
    counts: Counter[str] = Counter()
    for title in re.findall(r'^#{1,6}\s+(.+?)\s*#*\s*$', source, re.MULTILINE):
        name = slug(title)
        found.add(name if not counts[name] else f'{name}-{counts[name]}')
        counts[name] += 1
    return found


def local_targets(path: Path, source: str, root: Path):
    for target in LINKS.findall(FENCES.sub('', source)):
        parsed = urlsplit(target)
        if parsed.netloc == 'github.com':
            prefix = '/Mandy8808/Euskera/'
            if not parsed.path.startswith(prefix):
                continue
            match = re.fullmatch(r'(?:blob|tree)/main/(.+)', parsed.path[len(prefix):])
            if not match:
                continue
            destination = root / unquote(match[1])
        elif parsed.scheme or parsed.netloc:
            continue
        else:
            destination = path.parent / unquote(parsed.path) if parsed.path else path
        yield target, destination.resolve(), unquote(parsed.fragment)


def check_documentation(root: Path) -> list[str]:
    root = root.resolve()
    docs = root / 'docs'
    manifest = json.loads((docs / 'languages.json').read_text())
    pairs = manifest['paired_pages']
    errors: list[str] = []
    if len(pairs) != len(set(pairs)):
        errors.append('Duplicate paired-page entries')
    # All current root guides and pipeline/theory/method walkthroughs need pairs.
    expected = {p.relative_to(docs).as_posix() for p in docs.glob('*.md')}
    for directory in ('code-guide', 'theory', 'methods', 'workflows'):
        expected.update(p.relative_to(docs).as_posix()
                        for p in (docs / directory).rglob('*.md'))
    for directory in ('stationary-solutions', 'spectral-stability', 'temporal-evolution'):
        if (docs / directory / 'index.md').exists():
            expected.add(directory + '/index.md')
    expected.difference_update(manifest['shared_references'])
    if set(pairs) != expected:
        errors.append(f'Bilingual coverage differs: missing={sorted(expected-set(pairs))}, '
                      f'extra={sorted(set(pairs)-expected)}')
    texts: dict[Path, str] = {}
    by_language = {locale: set() for locale in ('en', 'es')}
    for rel in pairs:
        paths = {'en': docs / rel, 'es': docs / 'es' / rel}
        for locale, path in paths.items():
            if not path.is_file():
                errors.append(f'Missing {locale} edition: {path.relative_to(root)}')
                continue
            texts[path] = path.read_text()
            by_language[locale].add(path)
            counterpart = paths['es' if locale == 'en' else 'en'].resolve()
            destinations = {p for _, p, _ in local_targets(path, texts[path], root)}
            if counterpart not in destinations:
                errors.append(f'Missing reciprocal language link: {path.relative_to(root)}')
        if all(path in texts for path in paths.values()):
            examples = []
            for path in paths.values():
                examples.append([(lang.strip(), code.strip())
                                 for lang, code in FENCES.findall(texts[path])
                                 if lang.strip() in {'python', 'bash', 'sh'}])
            if examples[0] != examples[1]:
                errors.append(f'Executable examples differ between languages: {rel}')
    for rel in manifest['shared_references'] + manifest['specialized_originals']:
        if not (docs / rel).is_file():
            errors.append(f'Missing shared/original reference: {rel}')
    graph: dict[Path, set[Path]] = {}
    for path, source in texts.items():
        graph[path] = set()
        for target, destination, fragment in local_targets(path, source, root):
            if not destination.exists():
                errors.append(f'{path.relative_to(root)}: missing target {target}')
                continue
            graph[path].add(destination)
            if fragment and destination.suffix == '.md':
                if fragment not in anchors(destination.read_text()):
                    errors.append(f'{path.relative_to(root)}: missing section {target}')
    for locale, pages in by_language.items():
        entry = docs / ('es/index.md' if locale == 'es' else 'index.md')
        seen: set[Path] = set()
        queue = [entry]
        while queue:
            path = queue.pop()
            if path in seen or path not in pages:
                continue
            seen.add(path)
            queue.extend(graph.get(path, set()) & pages)
        for path in sorted(pages - seen):
            errors.append(f'Unreachable {locale} guide: {path.relative_to(root)}')
    manuals = manifest['manuals']
    sources = []
    for locale in ('en', 'es'):
        for kind in ('source', 'pdf'):
            path = root / manuals[locale][kind]
            if not path.is_file():
                errors.append(f'Missing {locale} manual {kind}: {path.relative_to(root)}')
        source = root / manuals[locale]['source']
        if source.is_file():
            sources.append(source.read_text())
    if len(sources) == 2:
        if MATH.findall(sources[0]) != MATH.findall(sources[1]):
            errors.append('Mathematical equation environments differ between manual editions')
        source_links = [re.findall(r'\\source\{([^}]+)\}\{([^}]+)\}', s) for s in sources]
        if source_links[0] != source_links[1]:
            errors.append('Implementation links differ between manual editions')
        for target, _ in source_links[0]:
            if not (root / target).is_file():
                errors.append(f'Missing manual implementation target: {target}')
    return errors


def main() -> int:
    # Reuse the repository-wide file/Mermaid checker without requiring a package.
    spec = importlib.util.spec_from_file_location('markdown_links', ROOT / 'scripts/check_markdown_links.py')
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    errors = checker.check_links(ROOT) + check_documentation(ROOT)
    if errors:
        print('\n'.join(errors))
        return 1
    manifest = json.loads((ROOT / 'docs/languages.json').read_text())
    print(f'Documentation: {len(manifest["paired_pages"])} EN/ES pairs reachable; '
          'links, sections, examples and manual equations agree.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
