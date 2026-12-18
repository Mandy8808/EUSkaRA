"""Check local Markdown targets and GitHub-hosted Mermaid links without a network."""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r'(?<!!)\[[^\]]+\]\(([^)\s]+)(?:\s+[\'\"][^)]*)?\)')
MERMAID = re.compile(r'^```mermaid[^\n]*\n(.*?)^```\s*$', re.MULTILINE | re.DOTALL)
CLICK = re.compile(r'^\s*click\s+\S+\s+(?:href\s+)?[\'\"]([^\'\"]+)[\'\"]', re.MULTILINE)
REPOSITORY = '/Mandy8808/EUSkaRA/'


def check_links(root: Path) -> list[str]:
    errors: list[str] = []
    for markdown in sorted(root.rglob('*.md')):
        if any(part in {'.git', '.venv'} for part in markdown.relative_to(root).parts):
            continue
        source = markdown.read_text(encoding='utf-8')
        targets = [(target, False) for target in LINK.findall(source)]
        targets.extend((target, True) for diagram in MERMAID.findall(source)
                       for target in CLICK.findall(diagram))
        for target, diagram_link in targets:
            parsed = urlsplit(target)
            label = f'{markdown.relative_to(root)}: {target}'
            if diagram_link and not (parsed.scheme == 'https' and parsed.netloc):
                errors.append(label + ' (Mermaid links need absolute HTTPS URLs)')
                continue
            if parsed.netloc == 'github.com' and parsed.path.startswith(REPOSITORY):
                # Resolve this repository's main-branch URLs locally, so Mermaid
                # targets are checked before the new documentation is published.
                suffix = parsed.path[len(REPOSITORY):]
                match = re.fullmatch(r'(?:blob|tree)/main/(.+)', suffix)
                if match is None:
                    continue  # Tags, commits, issues and other GitHub pages.
                path = root / unquote(match.group(1))
            elif parsed.scheme or parsed.netloc:
                continue
            else:
                path = markdown.parent / unquote(parsed.path) if parsed.path else markdown
            if not path.exists():
                errors.append(label)
    return errors


def main() -> int:
    errors = check_links(ROOT)
    if errors:
        print('Broken Markdown links:')
        print('\n'.join(errors))
        return 1
    print('Markdown and Mermaid file targets: OK')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
