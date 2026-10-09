# Referencia API desde el código

[English](../reference-api.md) · **Español**

La web genera una ficha para cada una de las 23 entradas públicas seleccionadas
en el [inventario API](../api-inventory.md). Cada ficha incluye la firma del código,
anotaciones, valores predeterminados, docstrings, importaciones disponibles y un
enlace a la implementación. Las clases incluyen sus métodos públicos y, en las
dataclasses, los campos del constructor.

Usa la [guía práctica API](api.md) para aprender a llamar a Euskera, las
[guías de los pipelines](code-guide/index.md) para comprender el flujo y los
[tutoriales de extensión](code-guide/extensions.md) para añadir capacidades. La
referencia generada complementa estas explicaciones. Los símbolos avanzados e
internos permanecen en el inventario y sus guías correspondientes; esto no implica
que toda función importable sea una API pública estable.

La referencia se crea al [construir la web](website.md). Se analiza el código Python
sin importar Euskera ni ejecutar cálculos numéricos. Cambiar una firma pública o
un docstring actualiza su ficha en la siguiente construcción. Los docstrings del
código se mantienen en inglés y se comparten entre las dos ediciones; la navegación
y las explicaciones introductorias están en inglés y español.

En GitHub puedes consultar el [inventario API](../api-inventory.md) y los archivos
fuente enlazados. Las fichas generadas están disponibles en la edición web.
