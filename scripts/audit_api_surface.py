"""Inventory API definitions, re-exports and static repository references.

This is a dated review snapshot, not a declaration that every importable name is
stable. No package imports, notebook execution or simulation data reads occur.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter, defaultdict
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "api-inventory.md"
DATE = "2026-12-30"

# Editorial classification of the existing API; no runtime exports change.
PUBLIC = {
    "euskara.evolution.evolve.evolve",
    "euskara.evolution.config.EvolutionConfig",
    "euskara.io.config.OutputConfig",
    "euskara.observables.config.DiagnosticsConfig",
    "euskara.models.models.Models",
    "euskara.core.grids.RealGrid", "euskara.core.grids.KGrid",
    "euskara.observables.background_conserv_quant.massVal",
    "euskara.io.planning.ResourceEstimate", "euskara.io.planning.estimate_resources",
    "euskara.io.selected_output.read_output",
    "euskara.io.reading.available_outputs", "euskara.io.reading.read_run_parameters",
    "euskara.io.reading.read_grid", "euskara.io.reading.align_outputs",
    "euskara.observables.radial.angular_average", "euskara.observables.radial.temporal_average",
    "euskara.spectral.analysis.classify_modes",
} | {f"euskara.io.schedule.{name}" for name in ("All", "Last", "TimeRange", "Final", "SaveRule")}

# Documented direct-module scientific/analysis entry points, even without a
# package-level re-export. Methods follow the classification of their class.
ADVANCED_DIRECT = {
    "euskara.io.analysis.discover_runs", "euskara.io.analysis.select_run",
    "euskara.io.analysis.iter_output",
    "euskara.visualization.postprocessing.plot_remnant",
    "euskara.io.analysis.mass_history",
    "euskara.observables.background_conserv_quant.energEng",
    "euskara.observables.background_conserv_quant.Tf",
    "euskara.observables.background_conserv_quant.Ff",
    "euskara.observables.background_conserv_quant.EnFuncion",
    "euskara.evolution.preparation.time_plan.TimePlan",
    "euskara.io.save_data.JoinFilesInOneHDF5",
}
INTERNAL_MODULES = {
    "euskara.evolution.preparation.configuration",
    "euskara.evolution.preparation.initial_conditions",
    "euskara.evolution.preparation.gravity", "euskara.evolution.preparation.absorption",
    "euskara.evolution.preparation.output",
}
PROPOSALS = {}
for name in ("initsoliton_kernel", "initell_kernel", "initproca_kernel"):
    mod = {"initsoliton_kernel": "soliton_model", "initell_kernel": "ell_model", "initproca_kernel": "proca_model"}[name]
    PROPOSALS[f"euskara.models.{mod}.{name}"] = "Keep current advanced export; consider internal status only after downstream review"

MODULE_ROLES = {
    "core.grids": "Spatial/Fourier coordinate construction",
    "models.models": "Model composition and compatibility schema/constructor access",
    "models.registry": "Central initial-model definitions, schemas and scientific constraints",
    "models.validation": "Initial-model validation before allocation",
    "evolution.evolve": "Simulation coordinator",
    "evolution.config": "Validated evolution settings",
    "evolution.fft_backend": "FFT backend selection, plan creation and reusable transforms",
    "evolution.diagnostics": "Compute synchronized sample diagnostics",
    "evolution.output": "Write samples and finalize successful output",
    "evolution.potential": "Combine component density, self-gravity and central potential",
    "evolution.absorber": "Prepare/apply damping and account for removed mass",
    "io.analysis": "Saved-run discovery, bounded-memory iteration and mass history",
    "io.reading": "Discover outputs, read metadata/grid and align saved samples",
    "io.save_data": "Snapshot writers, diagnostic encoding and archive consolidation",
    "io.selected_output": "Selective-stream scheduling and common reading",
    "io.planning": "Estimate resources, check budgets and reserve output",
    "io.provenance": "Persist run metadata and optional input profile copies",
    "io.consolidation": "Recoverable archive consolidation",
    "io.absorption": "Incremental absorbed-mass ledger",
    "io.schedule": "Sampling selections and output rules",
    "io.config": "Validated output settings",
    "postprocessing.profiles": "Streaming radial profiles and enclosed particle numbers",
    "postprocessing.core": "Core apertures and particle budgets",
    "postprocessing.stability": "Windowed core and halo diagnostics",
    "postprocessing.remnants": "Equilibrium templates and remnant identification",
    "postprocessing.potential": "Potential zero for equilibrium carriers",
    "postprocessing.workflow": "Saved-run characterization and export",
    "postprocessing.frequencies": "Spectra and sidebands",
    "postprocessing.matching": "Radial background comparisons",
    "postprocessing.modes": "Perturbation growth",
    "observables.angular_momentum": "Orbital, spin and total angular momentum",
    "observables.radial": "Angular and physical-time averaging",
    "observables.config": "Validated diagnostic selection",
    "observables.absorption_validation": "Advisory absorber checks and thresholds",
    "observables.background_conserv_quant": "Radial mass, energy and functional quantities",
    "observables.simulation_conserv_quant": "3D mass, energy, momentum and field probes",
    "tools.tools": "Time planning, parameter updates, overlap and console helpers",
}


def module_name(path):
    parts = path.relative_to(ROOT).with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def literal_all(tree):
    names = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
            names = list(ast.literal_eval(node.value))
        elif isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name) and node.target.id == "__all__":
            names = (names or []) + list(ast.literal_eval(node.value))
    return names


def from_module(node, module, is_package):
    if not node.level:
        return node.module or ""
    package = module if is_package else module.rpartition(".")[0]
    base = package.split(".")
    base = base[:len(base) - node.level + 1]
    return ".".join(base + ([node.module] if node.module else []))


def inspect_sources():
    modules = {}
    definitions = {}
    duplicates = defaultdict(list)
    for path in sorted((ROOT / "euskara").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        mod = module_name(path)
        bindings = {}
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                key = f"{mod}.{node.name}"
                if node.name.startswith("_"):
                    continue
                duplicates[key].append(node.lineno)
                definitions[key] = (path, node)
                bindings[node.name] = key
        modules[mod] = dict(path=path, tree=tree, bindings=bindings, exports=literal_all(tree), ready=False)

    def bindings_for(mod):
        info = modules[mod]
        if info["ready"]:
            return info["bindings"]
        info["ready"] = True
        for node in info["tree"].body:
            if isinstance(node, ast.ImportFrom):
                source = from_module(node, mod, info["path"].name == "__init__.py")
                for alias in node.names:
                    if alias.name == "*" and source in modules:
                        other = bindings_for(source)
                        allowed = modules[source]["exports"]
                        for name, target in other.items():
                            if not name.startswith("_") and (allowed is None or name in allowed):
                                info["bindings"][name] = target
                    elif alias.name != "*":
                        info["bindings"][alias.asname or alias.name] = f"{source}.{alias.name}"
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    info["bindings"][alias.asname or alias.name.split(".")[0]] = alias.name if alias.asname else alias.name.split(".")[0]
        return info["bindings"]

    for mod in modules:
        bindings_for(mod)

    def resolve(target):
        seen = set()
        while target not in definitions and target not in seen:
            seen.add(target)
            parts = target.split(".")
            changed = False
            for index in range(len(parts)-1, 0, -1):
                mod = ".".join(parts[:index])
                if mod in modules:
                    bound = modules[mod]["bindings"].get(parts[index])
                    if bound:
                        replacement = ".".join([bound] + parts[index+1:])
                        if replacement != target:
                            target = replacement
                            changed = True
                            break
            if not changed:
                break
        return target

    exports = defaultdict(set)
    # Re-export inventory concerns package entry points. Direct implementation
    # paths are listed independently, so an unexported helper is not 'public'
    # merely because its module has no __all__.
    for mod, info in modules.items():
        if info["path"].name != "__init__.py":
            continue
        allowed = info["exports"]
        for name, target in info["bindings"].items():
            if name.startswith("_") or (allowed is not None and name not in allowed):
                continue
            canonical = resolve(target)
            if canonical in definitions:
                exports[canonical].add(f"{mod}.{name}")
    return modules, definitions, exports, duplicates, resolve


def references(modules, definitions, resolve):
    refs = defaultdict(lambda: defaultdict(set))
    skipped = []
    paths = list((ROOT / "euskara").rglob("*.py")) + list((ROOT / "tests").rglob("*.py"))
    paths += list((ROOT / "notebooks").rglob("*.py")) + list((ROOT / "notebooks").rglob("*.ipynb"))
    for path in sorted(paths):
        if path.name == "__init__.py":
            continue  # Exports are not evidence of actual consumers.
        if path.suffix == ".ipynb":
            import json
            try:
                notebook = json.loads(path.read_text(encoding="utf-8"))
            except ValueError:
                skipped.append(path.relative_to(ROOT).as_posix())
                continue
            sources = [(f"cell {i}", "".join(c["source"])) for i, c in enumerate(notebook["cells"]) if c["cell_type"] == "code"]
        else:
            sources = [("", path.read_text(encoding="utf-8"))]
        mod = module_name(path) if path.is_relative_to(ROOT / "euskara") else ""
        bindings = dict(modules[mod]["bindings"]) if mod in modules else {}
        for cell, source in sources:
            # Keep source line numbers, but ignore IPython-only syntax.
            source = "\n".join("" if line.lstrip().startswith(("%", "!")) else line for line in source.splitlines())
            try:
                tree = ast.parse(source)
            except SyntaxError:
                skipped.append(f"{path.relative_to(ROOT).as_posix()} {cell}".strip())
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom):
                    package = from_module(node, mod, False) if node.level else node.module or ""
                    for alias in node.names:
                        if alias.name == "*" and package in modules:
                            allowed = modules[package]["exports"]
                            for name, target in modules[package]["bindings"].items():
                                if not name.startswith("_") and (allowed is None or name in allowed):
                                    bindings[name] = target
                        else:
                            bindings[alias.asname or alias.name] = f"{package}.{alias.name}"
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        bindings[alias.asname or alias.name.split(".")[0]] = alias.name if alias.asname else alias.name.split(".")[0]
            for node in ast.walk(tree):
                parts = []
                current = node
                while isinstance(current, ast.Attribute):
                    parts.insert(0, current.attr)
                    current = current.value
                if isinstance(current, ast.Name) and isinstance(node, (ast.Name, ast.Attribute)):
                    target = bindings.get(current.id)
                    if target:
                        canonical = resolve(".".join([target]+parts))
                        if canonical in definitions:
                            if definitions[canonical][0] == path:
                                continue  # Report cross-file consumers, not local self-use.
                            category = ("package" if path.is_relative_to(ROOT / "euskara") else
                                        "tests" if path.is_relative_to(ROOT / "tests") else
                                        "archive" if "legacy" in path.relative_to(ROOT).parts else "notebooks")
                            where = f"{path.relative_to(ROOT).as_posix()} {cell}".strip()
                            refs[canonical][category].add(where)
    return refs, sorted(set(skipped))


def classify(key, exports):
    module = key.rpartition(".")[0]
    if key in PUBLIC:
        return "Public"
    if module in INTERNAL_MODULES or key == "euskara.evolution.preparation.time_plan.prepare_time_plan":
        return "Internal"
    if exports.get(key) or key in ADVANCED_DIRECT:
        return "Advanced"
    return "Internal"


def role(key, node):
    module = key.rpartition(".")[0].removeprefix("euskara.")
    first = (ast.get_docstring(node) or "").split("\n")[0].strip()
    if first:
        return re.sub(r"\s+", " ", first).replace("|", "/").replace("`", "")[:150]
    if module in MODULE_ROLES:
        return MODULE_ROLES[module]
    if module.startswith("models."):
        return "Initial field construction for this model family"
    if module.startswith("backgrounds."):
        return "Radial solution construction and boundary correction"
    if module.startswith("spectral."):
        return "Spectral discretization, assembly or classification"
    if module.startswith("visualization."):
        return "Scientific plotting or plot configuration"
    if module.startswith("evolution.preparation."):
        return "Prepare named data for the simulation coordinator"
    return "Numerical support for this module; see source contract"


def render():
    modules, definitions, exports, duplicates, resolve = inspect_sources()
    refs, skipped = references(modules, definitions, resolve)
    unknown = (PUBLIC | ADVANCED_DIRECT | set(PROPOSALS)) - definitions.keys()
    if unknown:
        raise ValueError(f"Classification contains missing definitions: {sorted(unknown)}")
    counts = Counter(classify(k, exports) for k in definitions)
    lines = ["# API definition and consumer inventory", "",
             "<!-- Generated by python scripts/audit_api_surface.py; editorial classifications live in that script. -->", "",
             f"Review date: {DATE}. This snapshot accompanies the [API policy](api-policy.md).", "",
             f"Covers {len(modules)} Python modules and {len(definitions)} distinct top-level function/class definitions "
             f"with names not starting with an underscore: {counts['Public']} Public, {counts['Advanced']} Advanced, "
             f"{counts['Internal']} Internal. Classes include their methods; constants and namespace objects are excluded.", "",
             "A source name is counted once even if re-exported through multiple packages. An earlier definition "
             "shadowed by the same name is noted separately. Package-level exports are recognized from literal "
             "`__all__` assignments/updates and imports. Every package declares its exports explicitly. "
             "Private definitions and third-party imports are excluded.", "",
             "Consumer counts are distinct cross-file source locations (a notebook cell counts as one location), "
             "including references through imported aliases. Re-export files and same-file self-use are excluded. "
             "These are static name references, not a runtime call graph or proof of scientific execution. "
             "Notebook imports are carried across cells in stored order without executing them. "
             "Dynamic imports, name rebinding and arbitrary metaprogramming are not resolved. "
             "A zero count cannot establish that downstream users do not exist.", "",
             "Package exports describe what is accessible today. Classification describes recommended use; an "
             "Internal classification of an already exported service does not silently remove or deprecate it. "
             "Proposals are future decisions, not active deprecation warnings.", "",
             f"Skipped notebook files/cells during consumer parsing: {len(skipped)}.", "",
             "## Exports by package", "",
             "Declared names include functions/classes, namespace modules, metadata and constants. "
             "Level counts include only the reviewed EUSkaRA function/class bindings. A definition "
             "re-exported by two packages is counted in each package's row. Internal exports "
             "remain available for existing coordination; prefer the documented Public or Advanced routes.", "",
             "| Package | Declared names | Public | Advanced | Internal |",
             "| --- | --- | --- | --- | --- |"]
    package_levels = defaultdict(Counter)
    for key, paths in exports.items():
        for path in paths:
            package_levels[path.rpartition('.')[0]][classify(key, exports)] += 1
    for name, info in sorted(modules.items()):
        if info['path'].name != '__init__.py':
            continue
        if info['exports'] is None:
            raise ValueError(f'Package requires explicit __all__: {name}')
        count = package_levels[name]
        path = info['path'].relative_to(ROOT).as_posix()
        lines.append(f"| [{name}](../{path}) | {len(info['exports'])} | "
                     f"{count['Public']} | {count['Advanced']} | {count['Internal']} |")
    lines.append('')
    if skipped:
        lines += [f"- `{path}`" for path in skipped] + [""]
    current = None
    for key, (path, node) in sorted(definitions.items()):
        module, name = key.rsplit(".", 1)
        if module != current:
            lines += ["", f"## `{module}`", "",
                      f"[Implementation](../{path.relative_to(ROOT).as_posix()})", "",
                      "| Definition | Level / responsibility | Existing package exports | Consumers: package / notebooks / tests / archive | Decision |", "| --- | --- | --- | --- | --- |"]
            current = module
        exp = ", ".join(f"`{e}`" for e in sorted(exports.get(key, []))) or "Direct module path only"
        usage = " / ".join(str(len(refs[key][c])) for c in ("package", "notebooks", "tests", "archive"))
        decision = PROPOSALS.get(key, "Retain public contract" if key in PUBLIC else
                                 "Retain for specialist use" if classify(key, exports) == "Advanced" else "Keep implementation detail; no direct-use guarantee")
        if len(duplicates[key]) > 1:
            decision += "; duplicate definitions at lines " + ", ".join(map(str, duplicates[key]))
        lines.append(f"| [`{name}`](../{path.relative_to(ROOT).as_posix()}#L{node.lineno}) | **{classify(key, exports)}** — {role(key, node)} | {exp} | {usage} | {decision} |")
        locations = []
        for category in ("package", "notebooks", "tests", "archive"):
            values = sorted(refs[key][category])
            if values:
                location = values[0]
                file, _, cell = location.partition(" cell ")
                label = file + (f" cell {cell}" if cell else "")
                target = ("https://doi.org/10.5281/zenodo.25804041" if category == "archive"
                          else f"../{file}")
                locations.append(f"{category}: [{label}]({target})" + (f" (+{len(values)-1})" if len(values)>1 else ""))
        if locations:
            lines.append(f"| Consumer examples | {'; '.join(locations)} | | | |")
    lines += ["", "## Module aliases and non-callable surfaces", "",
              "See the [compatibility matrix](api-policy.md#compatibility-matrix) for supported re-exports, "
              "configuration arguments and class methods, file schemas, stream aliases and backend flags. "
              "`__version__` is version metadata. Root namespace exports (`backgrounds`, `spectral`, `core`, "
              "`evolution`, `io`, `observables`, `postprocessing`, `visualization`) are navigation entry points.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check without modifying the inventory")
    args = parser.parse_args()
    expected = render()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != expected:
            print("docs/api-inventory.md is out of date; regenerate with scripts/audit_api_surface.py")
            return 1
        print("API inventory: current")
    else:
        OUTPUT.write_text(expected, encoding="utf-8")
        print("Generated docs/api-inventory.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
