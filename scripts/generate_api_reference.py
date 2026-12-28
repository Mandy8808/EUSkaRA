"""Render the audited public API from Python syntax, without importing EUSkaRA.

Pages live only in Sphinx's temporary source tree. The inventory owns the public
symbol list; source annotations, defaults and docstrings own the reference text.
"""
from __future__ import annotations

import ast
from pathlib import Path
from urllib.parse import quote

from audit_api_surface import PUBLIC, classify, inspect_sources

# Curated documentation coverage, independent of exports and stability levels.
# Each group links back to a maintained bilingual walkthrough.
REFERENCE_GROUPS = {
    "backgrounds": ("Radial backgrounds", "Fondos radiales", "code-guide/backgrounds", (
        "euskara.backgrounds.solvers.shooting.shooting",
        "euskara.backgrounds.solvers.fitting.fitting",
        "euskara.backgrounds.solvers.collocation.collocation",
        "euskara.backgrounds.solvers.ell_boson.ell_boson",
        "euskara.backgrounds.solvers.ell_boson.normalize_ell_boson",
        "euskara.backgrounds.solvers.result.BackgroundResult",
        "euskara.backgrounds.initial_data.RadialProfile",
        "euskara.backgrounds.initial_data.load_profile",
        "euskara.backgrounds.solvers.MultFreq_solveG2",
        "euskara.backgrounds.fitting.fitting",
        "euskara.backgrounds.profiles.profilesFromSolut")),
    "spectral": ("Spectral analysis", "Análisis espectral", "code-guide/spectral", (
        "euskara.spectral.ell_boson.ell_boson_channels",
        "euskara.spectral.ell_boson.ell_boson_spectrum",
        "euskara.spectral.ell_boson.EllBosonSpectrum",
        "euskara.spectral.proca.ProcaBackground",
        "euskara.spectral.multifrequency.MultifrequencyBackground",
        "euskara.spectral.eigensolver.spectrum", "euskara.spectral.eigensolver.LamJval",
        "euskara.spectral.analysis.match_eigenvalues", "euskara.spectral.modes.mode_report",
        "euskara.spectral.modes.extract_mode", "euskara.spectral.modes.compare_mode_reports")),
    "models": ("Initial-model contract", "Contrato de modelos iniciales", "code-guide/tutorials/new-model", (
        "euskara.models.registry.ModelDefinition",)),
    "gravity": ("Gravitational boundaries", "Fronteras gravitatorias", "code-guide/tutorials/new-gravity-boundary", (
        "euskara.evolution.gravity.base.GravityGrid",
        "euskara.evolution.gravity.base.PotentialSolver",
        "euskara.evolution.gravity.factory.build_potential_solver")),
    "integrators": ("Time integration", "Integración temporal", "code-guide/tutorials/new-integrator", (
        "euskara.evolution.integrators.dispatcher.run_evolution",
        "euskara.evolution.integrators.pkp.PKP",
        "euskara.evolution.integrators.absorbing.evolve",
        "euskara.evolution.integrators.absorbing.absorbing_step",
        "euskara.evolution.integrators.state.EvolutionState",
        "euskara.evolution.integrators.grids.EvolutionGrids",
        "euskara.evolution.integrators.parameters.IntegratorParameters",
        "euskara.evolution.preparation.time_plan.TimePlan")),
    "angular-momentum": ("Angular momentum", "Momento angular", "temporal-evolution/index", (
        "euskara.observables.angular_momentum.Li",
        "euskara.observables.angular_momentum.Si",
        "euskara.observables.angular_momentum.Ji")),
    "functionals": ("Radial energy functionals", "Funcionales de energía radial", "theory/background-solutions", (
        "euskara.observables.background_conserv_quant.energEng",
        "euskara.observables.background_conserv_quant.Tf",
        "euskara.observables.background_conserv_quant.Ff",
        "euskara.observables.background_conserv_quant.EnFuncion")),
}
ADVANCED_REFERENCE = {name: group for group, (_, _, _, names) in REFERENCE_GROUPS.items() for name in names}


def validate_reference(definitions):
    """Fail a build on missing definitions or undocumented curated entries."""
    for name in PUBLIC | ADVANCED_REFERENCE.keys():
        if name not in definitions:
            raise ValueError(f"Unknown reference entry: {name}")
        if not ast.get_docstring(definitions[name][1]):
            raise ValueError(f"Missing reference docstring: {name}")


def fields(node):
    """Return dataclass constructor fields, excluding init=False fields."""
    for item in node.body:
        if not isinstance(item, ast.AnnAssign) or not isinstance(item.target, ast.Name):
            continue
        value = item.value
        factory = None
        if isinstance(value, ast.Call) and ast.unparse(value.func) == "field":
            keywords = {kw.arg: kw.value for kw in value.keywords}
            if "init" in keywords and ast.literal_eval(keywords["init"]) is False:
                continue
            factory = keywords.get("default_factory")
            value = keywords.get("default")
        yield item.target.id, ast.unparse(item.annotation), value, factory


def signature(node):
    """Extract a function or constructor signature, including dataclass defaults."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        arguments = ast.unparse(node.args)
        # Only methods lose the receiver, at their call site below.
        returns = " -> " + ast.unparse(node.returns) if node.returns else ""
        return f"({arguments}){returns}"
    constructor = next((n for n in node.body if isinstance(n, ast.FunctionDef) and n.name == "__init__"), None)
    if constructor:
        return method_signature(constructor).split(" -> ")[0]
    if any(ast.unparse(d).split("(")[0] == "dataclass" for d in node.decorator_list):
        parts = []
        for name, annotation, value, factory in fields(node):
            default = " = <factory>" if factory is not None else " = " + ast.unparse(value) if value is not None else ""
            parts.append(f"{name}: {annotation}{default}")
        return "(" + ", ".join(parts) + ")"
    return "()"


def method_signature(node):
    import copy

    node = copy.deepcopy(node)
    static = any(ast.unparse(d) == "staticmethod" for d in node.decorator_list)
    if not static:
        args = node.args.posonlyargs or node.args.args
        if args and args[0].arg in {"self", "cls"}:
            args.pop(0)
    return signature(node)


def docstring(node):
    """Convert the source's Google/NumPy sections into Sphinx field lists."""
    from sphinx.ext.napoleon.docstring import GoogleDocstring, NumpyDocstring

    text = ast.get_docstring(node) or ""
    # Existing sources use both styles; each converter ignores the other style.
    return str(NumpyDocstring(str(GoogleDocstring(text))))


def directive(kind, name, sig, text, *, translated=False, options=()):
    lines = [f".. py:{kind}:: {name}{sig}"]
    if translated:
        lines.append("   :no-index:")
    lines.extend("   :" + opt + ":" for opt in options)
    lines.append("")
    lines.extend("   " + line if line else "" for line in text.splitlines())
    return "```{eval-rst}\n" + "\n".join(lines) + "\n```\n"


def generate(root: Path, source: Path, revision: str, repository: str) -> None:
    _, definitions, exports, _, _ = inspect_sources()
    validate_reference(definitions)
    for locale in ("en", "es"):
        translated = locale == "es"
        prefix = "es/" if translated else ""
        folder = source / prefix / "api-reference"
        folder.mkdir(parents=True, exist_ok=True)
        rows = []
        advanced_rows = {group: [] for group in REFERENCE_GROUPS}
        pages = []
        for name in sorted(PUBLIC | ADVANCED_REFERENCE.keys()):
            path, node = definitions[name]
            slug = name
            pages.append("api-reference/" + slug)
            short = name.rsplit(".", 1)[1]
            row = f"- [{short}](api-reference/{slug}.html) — `{name.rsplit('.', 1)[0]}`"
            if name in ADVANCED_REFERENCE:
                advanced_rows[ADVANCED_REFERENCE[name]].append(row)
            else:
                rows.append(row)
            url = f"{repository}/blob/{quote(revision, safe='')}/{quote(path.relative_to(root).as_posix())}#L{node.lineno}"
            back = "Volver al índice API" if translated else "Back to the API index"
            code = "Ver implementación" if translated else "View implementation"
            content = f"# {short}\n\n[{back}](../reference-api.html) · [{code}]({url})\n\n"
            content += ("Firma y documentación extraídas del código. Los docstrings originales están en inglés.\n\n" if translated
                        else "Signature and documentation extracted from the source code.\n\n")
            level = classify(name, exports)
            content += ("Nivel del inventario: " if translated else "Inventory level: ") + f"**{level}**.\n\n"
            if name in ADVANCED_REFERENCE:
                group = ADVANCED_REFERENCE[name]
                title_en, title_es, guide, _ = REFERENCE_GROUPS[group]
                title = title_es if translated else title_en
                content += f"[{title}](../reference-api.html#advanced-{group}) · "
                content += (f"[Guía y ejemplos](../{guide}.html).\n\n" if translated else f"[Walkthrough and examples](../{guide}.html).\n\n")
                content += ("Referencia especializada; no cambia el nivel de estabilidad ni añade un selector de producción.\n\n" if translated else "Specialist reference; this does not change stability levels or add a production selector.\n\n")
                if name in {"euskara.backgrounds.solvers.MultFreq_solveG2", "euskara.backgrounds.fitting.fitting"}:
                    issue = "R1" if name.endswith("MultFreq_solveG2") else "R2"
                    content += (f"**{issue}** · Caso de regresión documentado en la " if translated else f"**{issue}** · Regression case documented in the ")
                    content += "[auditoría](../../reports/repository-package-audit-2026-10-10.html).\n\n" if translated else "[audit](../reports/repository-package-audit-2026-10-10.html).\n\n"
            aliases = sorted(exports[name])
            if aliases:
                content += ("Importaciones disponibles: " if translated else "Available imports: ") + ", ".join(f"`{a}`" for a in aliases) + ".\n\n"
            kind = "class" if isinstance(node, ast.ClassDef) else "function"
            content += directive(kind, name, signature(node), docstring(node), translated=translated)
            if kind == "class":
                if any(ast.unparse(d).split("(")[0] == "dataclass" for d in node.decorator_list):
                    content += "\n" + ("## Campos del constructor\n\n" if translated else "## Constructor fields\n\n")
                    content += "| " + ("Campo | Tipo | Valor predeterminado" if translated else "Field | Type | Default") + " |\n| --- | --- | --- |\n"
                    has_factory = False
                    for field, annotation, value, factory in fields(node):
                        default = (f"factory: {ast.unparse(factory)}" if factory is not None else ast.unparse(value) if value is not None else "required")
                        annotation = annotation.replace("|", r"\|")
                        default = default.replace("|", r"\|")
                        content += f"| `{field}` | `{annotation}` | `{default}` |\n"
                        has_factory |= factory is not None
                    if has_factory:
                        content += ("\n`<factory>` crea un valor nuevo para cada instancia; no es un argumento que debas pasar.\n" if translated else "\n`<factory>` creates a fresh value for each instance; it is not an argument to pass.\n")
                methods_heading = False
                for method in node.body:
                    if isinstance(method, ast.FunctionDef) and (not method.name.startswith("_") or method.name == "__init__"):
                        if not methods_heading:
                            content += "\n## " + ("Métodos y propiedades" if translated else "Methods and properties") + "\n\n"
                            methods_heading = True
                        if method.name == "__init__":
                            if ast.get_docstring(method):
                                content += "\n" + directive("method", name + ".__init__", method_signature(method), docstring(method), translated=translated)
                            continue
                        options = [ast.unparse(d) for d in method.decorator_list if ast.unparse(d) in {"classmethod", "staticmethod"}]
                        is_property = any(ast.unparse(d) == "property" for d in method.decorator_list)
                        member_kind = "attribute" if is_property else "method"
                        member_signature = "" if is_property else method_signature(method)
                        content += "\n" + directive(member_kind, name + "." + method.name, member_signature, docstring(method), translated=translated, options=options)
            content += "\n" + ("Consulta las [guías prácticas](../api.html) y los [tutoriales de extensión](../code-guide/extensions.html).\n" if translated
                                   else "See the [practical guide](../api.html) and [extension tutorials](../code-guide/extensions.html).\n")
            (folder / (slug + ".md")).write_text(content)
        index = source / prefix / "reference-api.md"
        index_text = index.read_text()
        for group in REFERENCE_GROUPS:
            marker = f"<!-- api-reference:{group} -->"
            if index_text.count(marker) != 1:
                raise ValueError(f"Expected one advanced reference marker: {group}/{locale}")
            index_text = index_text.replace(marker, "\n".join(advanced_rows[group]))
        index.write_text(index_text)
        with index.open("a") as stream:
            stream.write("\n## " + ("Fichas generadas" if translated else "Generated reference") + "\n\n" + "\n".join(rows) + "\n")
            stream.write("\n```{toctree}\n:hidden:\n\n" + "\n".join(pages) + "\n```\n")
