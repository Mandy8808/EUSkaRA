"""Architecture and compatibility checks for the canonical package layout."""

import ast
import importlib
from pathlib import Path

import euskara.backgrounds as canonical


def test_background_canonical_modules_export_public_symbols():
    for module_name in (
        "systems",
        "shooting",
        "solvers",
        "asymptotics",
        "profiles",
        "fitting",
    ):
        module = importlib.import_module(f"euskara.backgrounds.{module_name}")
        assert module.__all__
        assert all(hasattr(module, name) for name in module.__all__)


def test_background_import_graph_has_no_cycles():
    root = Path(__file__).parents[1] / "euskara" / "backgrounds"
    graph = {}
    for path in root.glob("*.py"):
        module = f"euskara.backgrounds.{path.stem}"
        tree = ast.parse(path.read_text())
        deps = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level:
                target = node.module or ""
                if target in {"systems", "shooting", "solvers", "asymptotics", "profiles", "fitting"}:
                    deps.add(f"euskara.backgrounds.{target}")
        graph[module] = deps

    visiting, visited = set(), set()

    def visit(module):
        if module in visiting:
            raise AssertionError(f"cycle detected at {module}")
        if module in visited:
            return
        visiting.add(module)
        for dependency in graph.get(module, ()):
            visit(dependency)
        visiting.remove(module)
        visited.add(module)

    for module in graph:
        visit(module)
