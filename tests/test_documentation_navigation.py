"""Catch documentation drift before examples and language navigation break."""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('documentation_checker', ROOT / 'scripts/check_documentation.py')
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


def test_repository_bilingual_documentation_is_connected():
    assert checker.check_documentation(ROOT) == []


@pytest.fixture
def documentation(tmp_path):
    docs = tmp_path / 'docs'
    (docs / 'es').mkdir(parents=True)
    manifest = {'paired_pages': ['index.md', 'guide.md'], 'shared_references': [],
                'specialized_originals': [], 'manuals': {}}
    for locale in ('en', 'es'):
        prefix = '' if locale == 'en' else 'es/'
        other = 'es/' if locale == 'en' else '../'
        (docs / prefix / 'index.md').write_text(
            f'# Home\n[Language]({other}index.md)\n[Guide](guide.md#contract)\n')
        (docs / prefix / 'guide.md').write_text(
            f'# Guide\n[Language]({other}guide.md)\n## Contract\n```python\nx = 1\n```\n')
        source = f'manual_{locale}.tex'
        pdf = f'manual_{locale}.pdf'
        (tmp_path / source).write_text('\\begin{equation}i\\partial_t\\psi=H\\psi\\end{equation}')
        (tmp_path / pdf).touch()  # Only existence is in this check's scope.
        manifest['manuals'][locale] = {'source': source, 'pdf': pdf}
    (docs / 'languages.json').write_text(json.dumps(manifest))
    return tmp_path


def test_small_paired_documentation_is_connected(documentation):
    assert checker.check_documentation(documentation) == []


def test_missing_translation_is_rejected(documentation):
    (documentation / 'docs/es/guide.md').unlink()
    errors = checker.check_documentation(documentation)
    assert any('Missing es edition' in e for e in errors)


def test_section_link_is_checked(documentation):
    path = documentation / 'docs/es/guide.md'
    path.write_text(path.read_text().replace('## Contract', '## Changed'))
    assert any('missing section' in e for e in checker.check_documentation(documentation))


def test_unlinked_guide_is_rejected_even_with_language_selector(documentation):
    for prefix in ('', 'es/'):
        path = documentation / 'docs' / prefix / 'index.md'
        path.write_text(path.read_text().replace('[Guide](guide.md#contract)', ''))
    assert any('Unreachable' in e for e in checker.check_documentation(documentation))


def test_executable_example_drift_is_rejected(documentation):
    path = documentation / 'docs/es/guide.md'
    path.write_text(path.read_text().replace('x = 1', 'x = 2'))
    assert any('Executable examples differ' in e for e in checker.check_documentation(documentation))


def test_manual_equation_drift_is_rejected(documentation):
    path = documentation / 'manual_es.tex'
    path.write_text(path.read_text().replace('=H', '=-H'))
    assert any('equation environments differ' in e for e in checker.check_documentation(documentation))


def test_english_anchor_alias_survives_translated_heading(documentation):
    path = documentation / 'docs/es/guide.md'
    path.write_text(path.read_text().replace('## Contract', '<a id="contract"></a>\n## Contrato'))
    assert checker.check_documentation(documentation) == []
