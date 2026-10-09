# API reference from source

**English** · [Español](es/reference-api.md)

The website generates a reference page for each of the 23 public entries selected
in the [API inventory](api-inventory.md). Each page includes the source signature,
annotations, defaults, docstrings, available imports and a link to the implementation.
Classes also include public methods and, for dataclasses, constructor fields.

Use the [practical API guide](api.md) to learn how to call Euskera, the
[pipeline guides](code-guide/index.md) to understand the flow, and the
[extension tutorials](code-guide/extensions.md) to add capabilities. The generated
reference complements these explanations. Advanced and internal symbols remain
in the inventory and their corresponding guides; this is not a promise that
every importable function is a stable public API.

The reference is created when [building the website](website.md). Python source
is parsed without importing Euskera or running numerical calculations. Editing a
public signature or docstring updates its page on the next build. Source
docstrings are maintained in English and shared between both language editions;
navigation and introductory explanations are available in English and Spanish.

On GitHub, consult the [API inventory](api-inventory.md) and the linked source
files. The generated symbol pages are available in the web edition.
