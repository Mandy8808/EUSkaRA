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
            '[Source\nimplementation](../euskera/example.py#L12)\n'
            '```python\nexample = "[link](../example.md)"\n```\n')
    result = website.transform(text, original, tmp_path, source, "v1/feature")
    assert '[English](index.html#start)' in result
    assert 'blob/v1%2Ffeature/euskera/example.py#L12' in result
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
