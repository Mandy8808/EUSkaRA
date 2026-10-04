# Notebooks de Euskera

Los notebooks se organizan por etapa del trabajo y tipo de modelo.

| Carpeta | Contenido |
| --- | --- |
| [didactics](didactics/README.md) | Simulaciones con Euskera para contrastar Kepler, interferencia y dispersión gaussiana. |
| [workflows](workflows/README.md) | Ejemplos breves que generan y analizan sus propios datos. |
| [backgrounds](backgrounds/) | Construcción de perfiles iniciales. |
| [simulations/scalar](simulations/scalar/) | Gaussianas, solitones, halos y sus combinaciones. |
| [simulations/vector](simulations/vector/) | Proca, multifrecuencia y colisiones de campos vectoriales. |
| [simulations/multicomponent](simulations/multicomponent/) | ℓ-bosón. |
| [gravity_boundary_study](gravity_boundary_study/README.md) | Four cases: periodic/isolated VGF gravity, without/with absorption, and comparison. |
| [absorbing_boundary_study](absorbing_boundary_study/README.md) | Estudio de seis solitones: control periódico, tanh, polinómico y comparación. |
| [analysis](analysis/) | Frecuencias y visualización de simulaciones guardadas. |
| [spectral](spectral/) | Estabilidad espectral de perfiles de fondo. |

Para aprender los conceptos físicos, empieza por los [ejercicios didácticos](didactics/README.md).

## Por dónde empezar

1. Ejecuta [gaussian_simulation](workflows/gaussian_simulation.ipynb) para recorrer una simulación completa.
2. Consulta [background_profile](workflows/background_profile.ipynb) y el [índice de perfiles](backgrounds/profile.ipynb) antes de construir un perfil propio.
3. Elige una simulación y revisa los archivos que carga desde `profiles/`.
4. Analiza los datos generados con los notebooks de `analysis/`, o un perfil de fondo con los de `spectral/`.

## Catálogo

### Flujos completos

- [Perfil de fondo](workflows/background_profile.ipynb).
- [Simulación gaussiana](workflows/gaussian_simulation.ipynb).
- [Visualización de datos generados](workflows/visualize_generated_data.ipynb).
- [Guardado selectivo](workflows/selective_output.ipynb).

### Perfiles iniciales

- [Índice](backgrounds/profile.ipynb).
- [Polarización lineal](backgrounds/profile_linear.ipynb).
- [Polarización radial](backgrounds/profile_radial.ipynb).
- [Multifrecuencia](backgrounds/profile_multifrequency.ipynb).
- [Autointeracción](backgrounds/profile_self_interaction.ipynb).

### Simulaciones

- [Gaussiana](simulations/scalar/gaussian.ipynb).
- [Solitón sin autointeracción](simulations/scalar/soliton_lambda_0.ipynb).
- [Solitón y gaussiana](simulations/scalar/soliton_gaussian.ipynb).
- [Halo de solitones](simulations/scalar/soliton_halo.ipynb).
- [Proca lineal](simulations/vector/proca_linear.ipynb).
- [Proca circular](simulations/vector/proca_circular.ipynb).
- [Proca radial](simulations/vector/proca_radial.ipynb).
- [Multifrecuencia](simulations/vector/multifrequency.ipynb).
- [Colisión de Proca radial y lineal](simulations/vector/collision_proca_radial_linear.ipynb).
- [ℓ-bosón](simulations/multicomponent/ell_boson.ipynb).

### Análisis y estabilidad

- [Frecuencia del solitón](analysis/03_frequency_analysis.ipynb).
- [Visualización de simulaciones](analysis/05_visualization_and_videos.ipynb).
- [Estabilidad de Proca](spectral/proca.ipynb).
- [Estabilidad de Proca radial](spectral/proca_radial.ipynb).
- [Estabilidad multifrecuencia](spectral/proca_multifrequency.ipynb).

## Rutas y resultados

Instala el proyecto desde su raíz con `python -m pip install -e ".[notebooks]"`.
Abre los notebooks dentro de este repositorio. Las celdas de preparación localizan
la raíz sin depender de la profundidad de la carpeta; para los flujos ejecutados
fuera del repositorio se puede establecer `EUSKERA_PROJECT_ROOT`.

Los perfiles de referencia permanecen en [`profiles/`](../profiles/). Los notebooks
de construcción de perfiles mantienen allí su destino de guardado para conservar
su conexión con los ejemplos que los cargan.

Los experimentos didácticos guardan nuevas simulaciones en `runs/didactics/<notebook>/`,
con una carpeta distinta en cada ejecución; también aceptan `EUSKERA_EXAMPLE_OUTPUT`.

Los datos de referencia están en [`runs/`](../runs/README.md), en la raíz del proyecto.
Las simulaciones nuevas guardan sus resultados en `runs/local/` para no sobrescribirlos.
Los notebooks de simulación analizan la ruta efectiva de su configuración, también
cuando termina en `_selective`. Los flujos completos usan `runs/workflows/<notebook>/`
o `EUSKERA_EXAMPLE_OUTPUT`. Las salidas nuevas están excluidas de Git; los archivos
de referencia conservan excepciones explícitas en `.gitignore`.

El análisis de frecuencia n=0 espera `runs/local/profile_soliton_n_0_selective/`;
regenera esa simulación primero o elige otra compatible con `EUSKERA_ANALYSIS_OUTPUT`.
La visualización empieza con el solitón n=1 de referencia y después muestra Proca
radial. Los promedios volumétricos se omiten si no hay densidades 3D.

Antes de ejecutar, revisa la estimación de disco y memoria. El límite de salida
predeterminado es 2 GiB y se rechazan directorios con resultados anteriores.
En modo selectivo, `VOLUME_SAMPLES=8` conserva ocho densidades 3D; ponlo a cero
para no guardar volúmenes. Consulta la [guía de recursos y lectura](../docs/output-planning.md).

Para verificar los cuatro flujos en kernels nuevos y directorios temporales:

```bash
python scripts/run_notebook_smoke.py
```

La reorganización sustituye la antigua carpeta de ejemplos por `notebooks/` y elimina los prefijos
`example_` de los nombres. Los cálculos y parámetros científicos se conservan.
