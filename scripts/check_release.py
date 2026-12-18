"""Verify release identity without importing the numerical package (Python >=3.10)."""
import ast
from pathlib import Path
import re


def check_release(root):
    project = (root / "pyproject.toml").read_text().split("[project]\n", 1)[1]
    project = project.split("\n[", 1)[0]
    version = re.search(r'^version = "([^"]+)"$', project, re.MULTILINE).group(1)
    module = ast.parse((root / "euskara/__init__.py").read_text())
    runtime_version = next(
        ast.literal_eval(node.value)
        for node in module.body
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "__version__"
                for target in node.targets)
    )
    citation = (root / "CITATION.cff").read_text()
    citation_version = re.search(r'^version: "([^"]+)"$', citation, re.MULTILINE).group(1)
    if runtime_version != version or citation_version != version:
        raise ValueError("Package, runtime and citation versions disagree")
    if not re.search(rf'^## {re.escape(version)}(?:\s|$)',
                     (root / "CHANGELOG.md").read_text(), re.MULTILINE):
        raise ValueError(f"No changelog entry for {version}")
    print(f"Release identity: {version} (package, runtime, citation, changelog)")
    return version


if __name__ == "__main__":
    check_release(Path(__file__).resolve().parents[1])
