# Gravedad y absorción: comparación de cuatro simulaciones

[Catálogo](../README.md) · [Solvers gravitatorios](../../docs/temporal-evolution/gravity-solvers.md)

Estudio manual de seis solitones, siguiendo el análisis de
[absorbing_boundary_study](../absorbing_boundary_study/README.md). No modifica ese
estudio ni reutiliza sus directorios de resultados. Usa el kernel **ciencia**.
Las simulaciones físicas completas todavía no se han ejecutado.

## Notebooks

| Orden | Notebook | Potencial | Capa absorbente |
| --- | --- | --- | --- |
| 1 | [Periódico](01_periodic.ipynb) | Periódico | No |
| 2 | [Aislado](02_isolated.ipynb) | Aislado VGF | No |
| 3 | [Periódico + frontera](03_periodic_absorbing.ipynb) | Periódico | Polinómica |
| 4 | [Aislado + frontera](04_isolated_absorbing.ipynb) | Aislado VGF | Polinómica |
| 5 | [Comparación](05_compare.ipynb) | Los cuatro casos | — |

Los primeros cuatro pueden ejecutarse en cualquier orden, preferiblemente uno
por uno. La comparación requiere sus cuatro marcadores de finalización.
“Localizado” se interpreta como **aislado VGF**; “frontera” como capa absorbente.
El potencial aislado no cambia la periodicidad de las FFT cinéticas de la onda:
sin absorción, la materia todavía puede atravesar la caja y reaparecer al otro lado.

## Condiciones compartidas

`_gravity_study.py` conserva el montaje de seis perfiles escalares n=0 del archivo
confiable `profiles/profiles_const_lam_0_n_0_1.npz`, entrada cero. Se superponen
coherentemente en un componente con autointeracción nula, alpha=1, posiciones y
fases reproducibles, y velocidades hacia el centro. Las condiciones y el hash
del perfil se congelan en `study.json`; cambiar parámetros requiere otra carpeta.

| Parámetro | Valor exploratorio |
| --- | --- |
| Caja / resolución / dx | 80 / 160³ / 0,5 |
| Duración / factor de paso | 100 / 0,5 |
| Número de solitones / separación mínima | 6 / 10 |
| Radio de posiciones / tiempo balístico de encuentro | 14 / 40 |
| Semilla de posiciones / fases | 20261003 / 173 |
| Capa polinómica: ancho / intensidad / esquema | 8 / 1 / simétrico |
| Semiancho del cubo de observación | 22 |
| Apertura del núcleo / radio máximo de perfiles | 4 / 20 |
| Diagnósticos y planos / volúmenes complejos | 401 / 101 muestras |
| Backend gravitatorio | auto: pyFFTW si está disponible, NumPy si no |

La capa es idéntica en los dos casos con absorción. Solo se varían las condiciones
gravitatorias y la activación de esa capa. Los valores son exploratorios; no
aseguran convergencia, formación de un halo ni resolución del núcleo final.

La carpeta predeterminada es `runs/gravity_boundary_study/six_solitons_v1`.
Se puede cambiar con `EUSKERA_GRAVITY_STUDY`, igual en los cinco notebooks.
Configura `EUSKERA_PROJECT_ROOT` si ejecutas fuera del repositorio. Revisa los
valores de `DEFAULTS` antes de empezar y reinicia el kernel si editas el helper.
No se sobrescriben casos con datos. Los logs muestran también el avance en vivo;
la preparación de VGF ocurre antes de la barra de integración.

## Recursos y datos

Cada caso guarda HDF5 mediante la API pública `euskera.evolve`: masa, energía,
momento, planos de densidad xy/xz/yz y volúmenes de psi para reconstruir densidad
y corriente. Los casos absorbentes añaden el historial de masa retirada.
`study_case.json` se escribe únicamente después de completar la evolución.

Estimaciones actuales por caso: **6,404 GiB finales y 14,088 GiB de pico en disco**.
Los arrays de trabajo estimados ocupan 0,550/0,672 GiB para periódico sin/con capa,
y 10,316/10,438 GiB para VGF sin/con capa. FFT, Python y modelos añaden memoria.
El kernel VGF se prepara en 4N y usa planes persistentes en 2N.

Los cuatro resultados suman unos 25,6 GiB; conservar tres mientras se consolida
el cuarto requiere unos 33,3 GiB antes de figuras y vídeos. Deja margen adicional.
Los límites configurados son 12 GiB de salida por caso y 16 GiB de memoria estimada;
no representan memoria disponible detectada ni un tope exacto de RAM. Consulta
la estimación en cada notebook antes de ejecutar. No corras los cuatro a la vez.

## Comparación

El notebook 05 comprueba la identidad del estudio, las configuraciones efectivas,
los hashes de psi inicial y los tiempos guardados. Lee un volumen a la vez para
los análisis volumétricos. Produce y guarda:

- Masa restante, absorbida y balance; cambio de energía respecto al valor inicial
  de cada caso y cambio de momento.
- Flujos entrantes y salientes por caras del cubo interior y residual de continuidad.
- Perfiles angulares y promedios temporales, masa en una apertura fija, máximo de
  densidad y desplazamiento del pico.
- Vídeos sincronizados de cuatro columnas para xy, xz y yz, con escala común.
  HTML se muestra y exporta; MP4 es opcional y requiere ffmpeg.
- CSV y NPZ reducidos en `comparison/`.

La energía inicial absoluta puede diferir entre los potenciales. Un absorbedor
retira energía y momento sin un registro exacto de esas cantidades retiradas;
solo se lleva un balance de masa. El flujo interior puede mezclar infall,
reflexión y reentrada. Una apertura fija no sigue al núcleo si se desplaza.
El notebook no concluye estabilidad ni relajación sin pruebas de convergencia.

## Verificación pequeña

Para verificar el flujo, establece `EUSKERA_GRAVITY_STUDY_SMOKE=1` y un directorio
nuevo explícito con `EUSKERA_GRAVITY_STUDY`. Los notebooks usarán 16³, duración
0,02 y cinco muestras. Este modo conserva las seis condiciones iniciales, pero
**no tiene resolución ni duración para estudiar su física**. No mezcles sus
resultados con los predeterminados. Los notebooks se entregan sin outputs.


Verificado el 2026-10-04 en `ciencia`: se ejecutaron todas las celdas de los
cinco notebooks mediante IPython en modo pequeño, incluyendo cuatro evoluciones,
análisis, figuras y tres vídeos HTML. Los campos iniciales y calendarios
coincidieron. Los resultados de esta prueba se guardaron fuera del repositorio;
no constituyen resultados del experimento físico completo.
