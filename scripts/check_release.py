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
    if re.search(r'^\s*(?:-\s*)?(?:family-names|given-names):\s*"_"', citation, re.MULTILINE):
        raise ValueError("Replace placeholder names in the software citation")
    authors = re.findall(r'family-names: "([^"]+)"\s+given-names: "([^"]+)"', citation)
    if not authors or [f"{given} {family}" for family, given in authors] != re.findall(
            r'\{name = "([^"]+)"\}', project):
        raise ValueError("Package and citation authors disagree")
    if 'license = "MIT AND BSD-3-Clause"' not in project or "license:\n  - MIT\n  - BSD-3-Clause" not in citation:
        raise ValueError("Package and citation licenses disagree")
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
