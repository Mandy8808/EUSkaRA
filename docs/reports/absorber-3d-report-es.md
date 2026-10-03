[Evolución temporal (inglés)](../temporal-evolution/index.md) · [English version](absorber-3d-report.md)

# Ensayo 3D de las capas absorbentes

Revisión del 3 de octubre de 2026 de las salidas ejecutadas por el usuario. Las 12 simulaciones finalizaron; no se repitieron para esta revisión. El fallo anterior por el directorio vacío ya no describe el estado del ensayo.

**El ensayo está completo, pero los parámetros aún no están validados para todas las direcciones.**

- [Informe completo en español, PDF](../../output/pdf/absorber-3d-report-es.pdf) · [LaTeX editable](../../output/pdf/absorber-3d-report-es.tex).
- [Informe en inglés, PDF](../../output/pdf/absorber-3d-report.pdf) · [LaTeX editable](../../output/pdf/absorber-3d-report.tex).
- [Notebook del ensayo](../../notebooks/workflows/absorber_incidence_3d.ipynb).

## Configuración y geometría

Un paquete gaussiano libre, sin autogravedad ni autointeracción, se dirige hacia una cara, una arista, una esquina y una dirección oblicua. Cada dirección se compara sin absorción, con perfil polinómico y con tanh. La referencia es la solución analítica en espacio libre.

| Parámetro | Valor |
| --- | --- |
| Caja y malla | L = 40; 64³; dx = 0.625 |
| Paso temporal / intervalo de diagnósticos | 0.04 / 0.2 |
| Anchura del paquete / velocidad | 2 / 3 |
| Anchura de la capa / intensidad | 4 / 0.5 |
| Cubo de observación | valor absoluto de cada coordenada < 10 |
| Esquema / transformadas | simétrico / pyFFTW |
| Tiempos finales: cara, arista, esquina, oblicua | 12; 17; 20.8; 12.76 |

El PDF incluye el diagrama en español. El polinómico es exactamente nulo dentro del cubo de semianchura L/2 − w; tanh tiene colas no nulas hacia el interior. Igual anchura e intensidad no implica igual atenuación integrada. Las contribuciones de los tres ejes se suman.

## Resultados e interpretación

El retorno integra el exceso positivo de flujo entrante numérico respecto al analítico y lo divide por la masa inicial. Incluye reflexión, reentrada periódica y cruces repetidos; no es un coeficiente puro de reflexión.

| Dirección | Retorno control (%) | Retorno polinómico (%) | Retorno tanh (%) | Error tardío polinómico (%) | Error tardío tanh (%) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cara | 89.29 | 24.12 | 14.66 | 48.27 | 37.40 |
| Arista | 65.37 | 1.827 | 0.475 | 12.88 | 6.460 |
| Esquina | 48.28 | 0.0846 | 0.00823 | 2.640 | 0.7764 |
| Oblicua | 47.56 | 12.25 | 7.244 | 27.89 | 21.35 |

El error del campo es la raíz de la integral interior del error complejo al cuadrado, dividida por la masa total inicial. La tabla muestra el máximo tras la entrada nominal en la capa, con la misma ventana para todos los perfiles de cada dirección. No se normaliza con la masa interior instantánea.

Solo tanh hacia la esquina cumple ambos límites de revisión: retorno ≤ 0.1% y error del campo ≤ 1%. Todos los errores de balance son inferiores a 1.01e-13. La contabilidad correcta no garantiza una absorción suficiente. El mejor resultado de la esquina es coherente con las contribuciones de varios ejes y distintos tiempos de exposición; no valida las demás direcciones.

La capa ocupa 6.4 celdas, por debajo de las ocho recomendadas como aviso. Este conjunto no incluye refinamientos de malla, paso ni muestreo del flujo. El retorno hacia una cara y en dirección oblicua sigue siendo considerable. El ensayo libre tampoco demuestra que se preserve un núcleo autogravitante.

## Pasos para una simulación

1. Definir la región protegida y la duración necesaria. Elegir la caja dejando margen para movimiento, colas y radiación.
2. Empezar con el polinómico si se quiere excluir la absorción directa del núcleo. Mantener la región protegida dentro de L/2 − w en cada eje, con margen. Para tanh, evaluar la tasa en toda esa región.
3. Resolver y calibrar la capa. Ocho celdas son una orientación, no una garantía. Barrer anchura e intensidad con velocidades y longitudes de onda relevantes; comenzar por una cara y después otras direcciones.
4. Activar el esquema simétrico. Refinar por separado malla, paso y muestreo. Anchura 4 e intensidad 0.5 no son una recomendación final validada.
5. Comprobar el objeto autogravitante sin perturbar y emitiendo radiación, con controles equivalentes sin absorción y cajas mayores adecuadas. Comparar masa del núcleo, densidad central, fase y observables científicos. Eliminar masa exterior puede modificar la gravedad sin absorción directa del núcleo.
6. Guardar configuración, historias de masa y suficientes campos. Revisar conjuntamente masa restante y absorbida, retorno y errores interiores. Usar avisos configurables; pasar el balance no equivale a validación física.

La gravedad sigue siendo periódica. Resolver Poisson con fronteras aisladas es una tarea independiente.

## Enlaces y procedencia

La [guía de implementación](../temporal-evolution/absorbing-boundaries.md) explica qué se guarda y cómo funcionan los avisos. La [revisión conjunta](absorption-workflow-review.md) conecta este ensayo con convergencia y autogravedad; ambas páginas están en inglés.

Datos locales: `runs/workflows/absorber_incidence_3d/`, con configuración, plan, resumen, umbrales, avisos, historias y planos finales del campo complejo. Las ejecuciones generadas no tienen que existir en una copia limpia del repositorio; las tablas y los informes conservan el resumen revisado. Los perfiles proceden de [absorber.py](../../euskera/evolution/absorber.py).
