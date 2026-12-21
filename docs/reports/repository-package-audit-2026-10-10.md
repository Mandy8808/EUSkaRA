# Revisión del repositorio, paquete y pendientes

Fecha: 10 de octubre de 2026. Base local y remota: `95cfef0f0bf1cf3b0f671cd28c6b4b8d2df5ceb1`.
Versión declarada: `1.2.0rc1`. Informe posterior a la
[auditoría anterior](documentation-code-audit-2026-10-07.md).

## Dictamen y alcance

La limpieza y documentación anteriores siguen siendo útiles y verificables. La
CI del commit publicado está completamente correcta, y el paquete se construye
e instala. Esta revisión encuentra dos fallos adicionales reproducibles en el
pipeline de fondos y un requisito mínimo de dependencia ausente. Recomiendo
corregirlos antes de preparar otra versión. No hace falta reescribir el paquete.

Se inventariaron los 81 módulos Python, 196 definiciones superiores, exportaciones,
dependencias y contratos; se revisaron de forma dirigida los coordinadores de los
tres pipelines, modelos, FFT, gravedad, diagnósticos, lectores, consolidación,
generación documental y distribución. Se consultaron GitHub, las ramas, etiquetas,
releases, incidencias, PR y CI. Esto no es una certificación matemática línea por
línea de las 8.804 líneas del paquete, ni una nueva ejecución de los estudios de
investigación o una auditoría exhaustiva de seguridad de todo el historial Git.

Se conservaron cinco archivos locales del intento anterior de publicar Pages:
`.github/workflows/ci.yml`, `CHANGELOG.md`, `README.md`, `docs/website.md` y su
edición española. Este paso solo añade el informe; no modifica algoritmos,
visibilidad, incidencias, etiquetas ni configuración remota.

## Evidencia de validación

| Comprobación | Resultado |
| --- | --- |
| Suite completa en `ciencia`, con pyFFTW y `-W error` | 615 pruebas correctas; sin omisiones ni advertencias sin comprobar |
| Suite completa en `.venv`, sin pyFFTW y `-W error` | 568 correctas, 47 omisiones por ausencia de pyFFTW |
| Ejemplos ejecutables de guías, EN y ES | 14 correctos en `ciencia` |
| Navegación/documentación | 41 pares EN/ES conectados; enlaces, secciones, ejemplos y ecuaciones coinciden |
| Web Sphinx/MyST | Construcción correcta sin advertencias; destinos y anclas HTML locales válidos |
| Inventario API y mapa del paquete | Actuales |
| Distribución local | Wheel y sdist construidos; contenido y avisos de licencia correctos |
| Wheel instalado fuera del checkout | 42 pruebas analíticas/gravedad correctas con `-W error` |
| Sdist instalado fuera del checkout | Las mismas 42 pruebas correctas con `-W error` |
| CI remota del commit base | Correcta: Python 3.10–3.14, notebooks, documentación y distribución |

Entornos: `ciencia` usa Python 3.12.13, NumPy 2.4.6, SciPy 1.18.0 y
pyFFTW 0.15.1; `.venv` usa Python 3.13.13, NumPy 2.5.3 y SciPy 1.18.1.
Las pruebas de instalación comparten las dependencias numéricas de `ciencia`,
pero importan el paquete desde el entorno temporal instalado, fuera del checkout.
No son una validación de todas las versiones antiguas de las dependencias.

CI verificada: [ejecución 37948339587](https://github.com/Mandy8808/EUSkaRA/actions/runs/37948339587).
Los fallos de una ejecución histórica anterior no siguen presentes en esta CI.

## Hallazgos que deben resolverse primero

### R1 — Alta: faltan eventos para el segundo campo en el shooting de tres campos

En [MultFreq_solveG2](../../euskara/backgrounds/solvers/__init__.py), los eventos del
campo y se añaden solo si `numFields == 2`. Con tres campos se añaden los de x y z,
pero se omiten los de y. El analizador espera dos eventos por cada campo activo.

Reproducción real, con integración corta y una iteración:

```python
from euskara.backgrounds import MultFreq_solveG2

MultFreq_solveG2(
    [0.1, 0, 0.2, 0, 0.3, 0, 0, 0, 0],
    3, [[-0.5, 0.5]] * 3, 0.05, klim=1,
)
```

Resultado: `IndexError: list index out of range`. Casos comparables de uno y dos
campos devuelven una tupla. Cuatro campos también fallan: la implementación de
eventos no escala con el número de campos admitido por las comprobaciones iniciales.
Con campos inactivos puede evitarse el error y aun así asociarse un evento al
componente equivocado; evitar la excepción no garantiza una selección correcta.

Acción: generar los eventos por componente, conservando su orden, o limitar
explícitamente el alcance admitido y completar todos los eventos de ese alcance.
Añadir pruebas de uno, dos y tres campos activos y del caso con un campo intermedio
inactivo. No usar el solver antiguo como sustitución automática: sus contratos y
heurísticas deben cotejarse antes.

### R2 — Alta: fitting puede aceptar una integración que no alcanzó el extremo

En [fitting](../../euskara/backgrounds/fitting.py#L70), se usa la última columna
de `sol.y` como condición de frontera sin comprobar `sol.success` ni que se haya
alcanzado el radio final. Una integración fallida puede parecer convergente en
un radio anterior. La suite actual cubre ajustes correctos, no esta ruta de fallo.

Reproducción independiente con un sistema de prueba y su sensibilidad:

```python
import numpy as np
from scipy.integrate import solve_ivp
from euskara.backgrounds import fitting

def rhs(r, y, arg):
    return np.array([y[0]**2, 2*y[0]*y[1]])

seed = np.array([2.0, 1.0])
trial = solve_ivp(
    rhs, [0.0, 1.0], seed, t_eval=np.linspace(0, 1, 100),
    args=(None,), rtol=1e-7, atol=1e-8,
)
assert not trial.success
assert trial.t[-1] < 1.0
result = fitting(
    rhs, seed, [True, False], [True, False],
    [trial.y[0, -1]], [False, True], [0.0, 1.0], klim=1,
)
```

Resultado auditado: la integración llega solo a `r=0.494949494949495`, pero
`fitting` devuelve `[2.0, 1.0]` por considerar satisfecha la frontera solicitada
en `r=1`. El sistema de prueba tiene una singularidad; se utiliza precisamente
para comprobar que una integración fallida sea rechazada, no como modelo físico.

Acción: verificar éxito, cobertura radial y finitud antes de formar residuos o
correcciones. Distinguir convergencia de agotamiento de iteraciones. Revisar la
misma política en los shooters y en
[profilesFromSolut](../../euskara/backgrounds/profiles.py#L65), cuya aceptación de
terminación prematura ya está documentada como limitación. Añadir regresiones de
fallo de integración y de agotamiento, conservando los casos válidos actuales.

### R3 — Media: falta el mínimo de SciPy que necesita el paquete

[pyproject.toml](../../pyproject.toml) y el wheel declaran `scipy` sin versión mínima.
[ell_model.py](../../euskara/models/ell_model.py#L11) importa `sph_harm_y`, incorporado
en [SciPy 1.15](https://docs.scipy.org/doc/scipy-1.15.1/release/1.15.0-notes.html#scipy-special-improvements).
El import se alcanza al importar el paquete, aunque el usuario no pida ell-boson.

Consecuencia inferida del contrato de dependencias: una instalación con SciPy
anterior puede satisfacer los metadatos y fallar al importar EUSkaRA. Las suites
locales y CI usan SciPy reciente, por lo que no validan ese mínimo. No se instaló
una versión antigua durante esta revisión.

Acción: declarar y probar un mínimo compatible —al menos 1.15 para este símbolo—,
revisar los mínimos de las demás dependencias y añadir una comprobación de la
combinación mínima soportada. Separar esos mínimos de un entorno fijado para
reproducir estudios; no fijar arbitrariamente todas las versiones del paquete.

## Publicación, documentación y mantenimiento

### R4 — Media: no subir el despliegue pendiente sin resolver Pages

GitHub confirma que el repositorio es privado, tiene solo la rama `main` y no
tiene Pages activo. La activación anterior recibió HTTP 422 porque el plan no
admite Pages para este repositorio privado. La decisión entre un repositorio
público documental, cambiar la visibilidad o usar un plan compatible sigue abierta.

El [trabajo local de despliegue](../../.github/workflows/ci.yml#L142) se ejecutaría
en cada push a `main` sin comprobar si Pages está habilitado. Si se publica así,
la CI podría fallar en despliegue aunque la documentación se construya correctamente.
Ese trabajo todavía no está en `origin/main`; la CI remota correcta corresponde
al flujo anterior, que solo guarda el HTML como artefacto.

Acción: elegir el destino antes de subirlo, o desactivar/condicionar explícitamente
el despliegue hasta que exista. Si se elige un repositorio documental separado,
revisar también los enlaces al código privado: publicar la documentación no da
a los lectores acceso a los enlaces privados de implementación.

### R5 — Media: falta cerrar la identidad de una versión publicable

La etiqueta `v1.2.0rc1` apunta a `700e91b938c736dc39ca5fa160ff490308d43e87`,
15 commits detrás de `main`, mientras que los metadatos siguen declarando
`1.2.0rc1`. No hay GitHub Releases. No se verificó publicación en otros índices.
[CITATION.cff](../../CITATION.cff#L7) mantiene nombres de autor `_`, decisión
previamente aplazada por el mantenedor.

Acción: después de corregir los fallos, elegir una nueva versión candidata o
final, completar la autoría y sincronizar metadatos/cita/changelog. Verificar CI
para ese commit y crear una nueva etiqueta/release sin mover silenciosamente la
etiqueta existente. Seguir [preparación de releases](../releasing.md).

### R6 — Mejora: la referencia automática no cubre aún las entradas avanzadas

Las 23 entradas clasificadas Public tienen docstrings y fichas EN/ES, con texto
fuente en inglés. El generador utiliza solamente `PUBLIC`, no las 124 definiciones
Advanced. Funciones esenciales de fondos, espectro e interfaces de extensión
siguen documentadas en guías y mapas, pero no tienen una ficha automática propia.
24 de las 196 definiciones superiores no tienen docstring; entre las entradas
avanzadas señaladas expresamente están `Tf`, `Ff` y `EnFuncion`.

Acción: añadir una sección avanzada curada para `MultFreq_solveG2`, `fitting`,
`profilesFromSolut`, `spectrum`, `LamJval`, registro de modelos, contrato de
gravedad e integradores. Completar formas, unidades, errores y convergencia antes
de ampliar indiscriminadamente el catálogo. Los tutoriales de extensión son
ejemplos ejecutables; no convierten por sí solos los integradores y perfiles
experimentales en nuevas opciones de producción.

### R7 — Mantenimiento: actualizar las tres incidencias abiertas

| Incidencia | Estado contrastado con el paquete | Siguiente acción sugerida |
| --- | --- | --- |
| [#4 Creation of a User Manual](https://github.com/Mandy8808/EUSkaRA/issues/4) | Hay guías bilingües, manuales matemáticos y web construible | Revisar aceptación del manual y registrar evidencia; no confundirlo con publicar la web |
| [#1 Conserved quantities](https://github.com/Mandy8808/EUSkaRA/issues/1) | Masa, energía y momento lineal tienen pruebas; `Ji=True` se rechaza porque momento angular no está implementado | Actualizar la incidencia y separar implementación de Ji de la investigación de deriva de momento |
| [#6 Add the ell-boson case](https://github.com/Mandy8808/EUSkaRA/issues/6) | Existe inicialización 3D ell-boson, pero la incidencia pide fondos para ell arbitrario y el sistema espectral ell-boson | Mantener abierto el alcance científico pendiente; no cerrarlo solo porque exista `ell_Model` |

No hay PR abiertas. `main` no está protegida; puede ser razonable exigir CI
antes de integrar futuras correcciones, según el flujo de trabajo del mantenedor.
No se modificó ninguna incidencia ni regla de protección.

### R8 — Investigación: convergencia y momento siguen siendo trabajo separado

La deriva de momento en estudios de varios solitones, el aliasing y la convergencia
espacial/temporal no quedan resueltos por una suite correcta. La gravedad aislada
no cambia automáticamente la frontera periódica de los FFT cinéticos. La
calibración del absorbedor sigue dependiendo de resolución e incidencia.

Acción: formular experimentos de convergencia y criterios físicos explícitos,
manteniendo estos pendientes en las notas de versión. No tratar resultados de
notebooks históricos como certificación de cualquier configuración nueva.

### R9 — Organización de datos: reducir el peso requiere una política de archivo

El checkout local ocupa aproximadamente 14 GiB en `.git`, 77 GiB en `runs/` y
967 MiB en notebooks. Los archivos actualmente versionados y materializados
incluyen aproximadamente 3,39 GiB de resultados en `runs/`, 0,94 GiB de notebooks
y 0,42 GiB de galerías. Estos conteos son tamaños locales, no cuotas remotas LFS;
no se deben sumar `.git` y el checkout como si fueran conjuntos independientes.

Acción: distinguir ejemplos mínimos, resultados publicados y experimentos locales;
considerar archivos de datos externos con manifiesto, hashes y procedencia. No
eliminar resultados ni reescribir el historial automáticamente. El wheel ya está
separado de estos datos y ocupa unos 140 KiB.

### R10 — Limpieza: quedan consolidaciones posibles, no borrados automáticos

`cheb` y `cheb2` contienen construcciones muy próximas de la misma matriz. Sin
embargo, `chevQuant` usa `cheb2` dentro del mismo módulo: su cero de consumidores
externos en el inventario no significa que no se utilice. El solver
`MultFreq_solveG2_vO` tiene un consumidor en el notebook de fondos multifrecuencia.

Acción: si se desea simplificar, comparar precisión y casos límite, unificar
implementaciones conservando las entradas soportadas y migrar consumidores antes
de retirar API. Mantener conversiones de configuración, lectores clásicos y
estimadores de frecuencia mientras no exista una migración científica completa.
No hay evidencia suficiente para otra eliminación masiva de compatibilidad.

## Orden de trabajo recomendado

1. Corregir R1 y R2 con regresiones que fallen antes de la corrección; declarar
   y verificar los mínimos de R3. No cambiar convenciones físicas durante esa tarea.
2. Resolver el destino web y cerrar R4 sin introducir fallos de despliegue en CI.
3. Ampliar la referencia avanzada y actualizar las incidencias con evidencia,
   manteniendo separados manual, implementación y validación física.
4. Preparar una nueva versión identificable cuando se decidan autoría y canal.
5. Abordar convergencia, archivo de datos y consolidaciones internas como trabajos
   específicos, con criterios de aceptación propios.

Los hallazgos R1 y R2 se reprodujeron fuera de la suite y siguen sin corregir en
esta revisión. Que las 615 pruebas existentes pasen no cubre esos casos nuevos.

## Seguimiento — implementación solicitada de R3 y R5

Se preparó `1.2.0rc2`, sin crear etiquetas ni publicar una release. Este
seguimiento actualiza el estado de R3/R5; los hallazgos anteriores conservan
la evidencia del checkout inicial. R1/R2 y el destino de Pages siguen pendientes.

- **R3:** `pyproject.toml` exige SciPy >=1.15 por `sph_harm_y` y NumPy >=1.26.1
  para leer los perfiles de referencia serializados con NumPy 2. La primera
  prueba con NumPy 1.23.5 produjo nueve fallos de lectura `numpy._core`, aunque
  satisfacía el mínimo de SciPy. Las
  [notas de NumPy 1.26.1](https://numpy.org/doc/stable/release/1.26.1-notes.html)
  documentan los módulos de compatibilidad necesarios. No se cambiaron perfiles
  ni algoritmos para ocultar esa incompatibilidad.
- Se añadieron [restricciones numéricas](../../requirements/minimum-numerical.txt)
  y dos trabajos de CI en Python 3.10 (con/sin pyFFTW). Las demás bibliotecas
  se resuelven normalmente; no se les atribuyen mínimos históricos no probados.
  Esta comprobación no es un entorno completo fijado para reproducir estudios.
- En macOS, los wheels PyPI de SciPy 1.15.0 y 1.15.1 fallaron al cargar
  `_spropack` (`__thread_bss`). La comprobación local usa SciPy 1.15.0 de
  conda-forge, NumPy 1.26.1 y Python 3.10.22; CI comprobará los wheels PyPI
  en Ubuntu. No se ha ejecutado todavía esa nueva CI remota.
- **R5:** versiones de proyecto, módulo y cita sincronizadas; changelog separado
  del despliegue Pages pendiente. Se añadieron verificación de identidad y tres
  regresiones que rechazan metadatos desactualizados; wheel y fuente comparan
  versiones y requisitos. La autoría permanece incompleta por petición expresa
  del mantenedor. Se conserva la etiqueta anterior; la candidata no se considera
  una publicación final mientras sigan R1/R2.

La [guía de instalación](../es/installation.md) y la
[guía de publicación](../es/releasing.md) explican estos cambios en ambas lenguas.

| Validación del seguimiento | Resultado local |
| --- | --- |
| Mínimos exactos, con pyFFTW 0.15.0 | 618 correctas |
| Mínimos exactos, sin pyFFTW | 571 correctas, 47 omisiones del backend opcional |
| `pip check` en el entorno de mínimos | Sin conflictos |
| Suite anterior en `ciencia`, `-W error` | 615 correctas; las tres nuevas regresiones de metadatos también pasan |
| Wheel / sdist instalados fuera del checkout | 42 correctas por distribución |
| Versiones, contenido y requisitos de los archivos | Coherentes |
| Documentación | 41 pares conectados; web construida y enlaces locales comprobados |

## Seguimiento — referencia avanzada de R6

Por petición del mantenedor, R1/R2 quedan pendientes. La referencia incorpora
21 entradas seleccionadas además de las 23 públicas: fondos, espectro, registro
de modelos, gravedad, integradores y funcionales radiales. No se convierte el
catálogo completo Advanced en API estable ni se cambian exportaciones: cada
ficha conserva su nivel Public/Advanced/Internal y enlaza implementación y guía.
`MODEL_DEFINITIONS` y `SOLVERS` se explican como registros en los tutoriales,
no como funciones ficticias. Las propiedades se presentan como atributos.

Se completaron contratos y docstrings, incluidos `Tf`, `Ff` y `EnFuncion`, y
se conectaron los tres pipelines y cuatro tutoriales con la selección EN/ES.
Los avisos R1/R2 son visibles en ambas fichas y en el índice; el muestreo
con terminación prematura también conserva su limitación documentada.

La comparación del árbol sintáctico de todos los módulos, excluyendo docstrings,
confirma que no cambió el código ejecutable del paquete. Las pruebas de referencia
comprueban firmas de dataclasses, fichas EN/ES, niveles, enlaces y avisos; la web
se construye con advertencias tratadas como errores y valida enlaces/anclas HTML.

## Preparación de subida — protección del despliegue pendiente

Antes de subir los cambios, se condicionaron la carga y el despliegue de Pages
a `EUSKARA_PAGES_ENABLED=true`. Sin esa variable, CI construye y conserva el HTML
como artefacto, pero omite publicar. Esto evita el fallo de despliegue descrito
en R4 sin cambiar la visibilidad ni intentar otra activación. El destino público
sigue pendiente; las guías EN/ES explican cómo activar el flujo cuando sea viable.
