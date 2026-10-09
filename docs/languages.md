# Documentation languages and navigation

**English** · [Español](es/languages.md)

Start in [English](index.md) or [Spanish](es/index.md). Each maintained guide has
a reciprocal language selector. Spanish headings retain stable English anchor
aliases so API and extension links reach the intended section.

The bilingual scope covers current user/developer guides, all three pipeline
walkthroughs, their theory/method pages and both mathematical manual editions.
The generated API inventory and package map remain shared English references:
their identifiers and source links have one generator. Historical reports,
specialized gravity/absorber studies and notebook sources retain their original
language, labeled explicitly in Spanish navigation. This does not claim
translations of every historical artifact or source docstring.

The [theory catalogue](../references/README.md) links PDFs and sources;
[code guide](code-guide/index.md), contracts and examples; [API policy](api-policy.md),
compatibility; [extensions](code-guide/extensions.md), implementation and consumers.

## Updating both languages

`languages.json` records paired pages, shared references, specialized originals
and manuals. Update both versions together. Keep Python/shell examples identical;
translate prose and diagrams without translating identifiers. Preserve equation
environments in both manuals. Edit explanations in both sources, rebuild and
visually inspect both PDFs.

```bash
python scripts/check_documentation.py
conda run -n ciencia python scripts/run_code_guide.py --language all
python scripts/build_theory.py
```

The first check verifies local links, Markdown anchors, reciprocal selectors,
reachability, example parity and manual equation/source-link parity. It does not
contact external websites or prove translation quality or mathematical correctness.
See [development](development.md) and [audit history](reports/documentation-code-audit-2026-10-07.md).
