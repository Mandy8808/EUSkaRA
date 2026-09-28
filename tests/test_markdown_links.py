from pathlib import Path
import subprocess
import sys


def test_markdown_links():
    root = Path(__file__).parents[1]
    result = subprocess.run(
        [sys.executable, "scripts/check_markdown_links.py"],
        cwd=root,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr


# Import the checker without requiring scripts to be an installed package.
import importlib.util

spec = importlib.util.spec_from_file_location(
    "markdown_link_checker", Path(__file__).parents[1] / "scripts/check_markdown_links.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


def test_mermaid_relative_links_are_rejected_even_when_file_exists(tmp_path):
    (tmp_path / "guide.md").write_text("# Guide\n")
    (tmp_path / "map.md").write_text(
        '\n```mermaid\nflowchart TD\n    click A "guide.md" "Guide"\n```\n')
    errors = checker.check_links(tmp_path)
    assert len(errors) == 1
    assert "Mermaid links need absolute HTTPS URLs" in errors[0]


def test_mermaid_github_targets_are_checked_locally(tmp_path):
    diagram = tmp_path / "map.md"
    diagram.write_text(
        '```mermaid\nflowchart TD\n'
        '    click A href "https://github.com/Mandy8808/Euskera/blob/main/guide.md" "Guide"\n'
        '```\n')
    assert len(checker.check_links(tmp_path)) == 1
    (tmp_path / "guide.md").write_text("# Guide\n")
    assert checker.check_links(tmp_path) == []


def test_markdown_links_keep_relative_navigation(tmp_path):
    (tmp_path / "guide.md").write_text("# Guide\n")
    (tmp_path / "map.md").write_text(
        "[Guide](guide.md#guide) [Missing](missing.md) [External](https://example.org/)\n")
    assert checker.check_links(tmp_path) == ["map.md: missing.md"]
