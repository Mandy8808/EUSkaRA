# Colisiones frontales de dos solitones

Ejecuta con el entorno `ciencia` los cuatro primeros notebooks, en orden, y después `05_compare.ipynb`:

| Notebook | Potencial gravitatorio | Pared |
| --- | --- | --- |
| `01_periodic.ipynb` | Periódico | Sin absorción |
| `02_isolated.ipynb` | Aislado (VGF) | Sin absorción |
| `03_periodic_absorbing.ipynb` | Periódico | Tanh |
| `04_isolated_absorbing.ipynb` | Aislado (VGF) | Tanh |
| `05_compare.ipynb` | Comparación de los cuatro | Diagnósticos y vídeos |

## Experimento compartido

Edita `DEFAULTS` en `_collision.py` **antes de ejecutar los cuatro casos**:

- `star_type='boson'`: dos estrellas de bosones, ejemplo predeterminado.
- `star_type='proca'`: dos estrellas vectoriales con la misma polarización constante.
- `star_type='mixed'`: bosón a la izquierda y Proca a la derecha, en sectores independientes acoplados por gravedad (cuatro componentes).
- `polarization`: `linear_x`, `linear_y`, `linear_z` o `circular`. El perfil radial n=0 usado aquí es adecuado para polarización constante; la polarización radial necesita su propio fondo y no se ofrece en este estudio.
- `RELATIVE_PHASE` en la celda de configuración de cada notebook: cualquier número real finito en radianes, por ejemplo `0.`, `np.pi/2`, `np.pi`, `3*np.pi/2` o `0.7`. Usa el mismo valor en los cuatro casos. La estrella izquierda tiene fase 0 y la derecha esta fase, con el convenio inicial `exp(i*(v·x + fase))`.
- `separation=24.`: centros en (-12,0,0) y (12,0,0).
- `speed=0.3`: velocidades (+0.3,0,0) y (-0.3,0,0), masas nominales iguales y parámetro de impacto cero. El tiempo balístico de encuentro es 40; la gravedad lo modifica.
- `wall_width=8.`, `strength=1.`: misma pared tanh en los dos casos absorbentes, con integración simétrica.

En el caso mixto no hay interferencia coherente entre el escalar y el vector: cambiar su fase relativa no cambia la densidad total inicial ni debe cambiar los observables invariantes de fase. Para estudiar interferencia utiliza bosón–bosón o Proca–Proca con polarizaciones no ortogonales.

La pared es `wavedm_tanh`: Γ = strength × suma de las contribuciones tanh de las seis caras; el campo se amortigua con exp(-Γ Δt). `wall_width` es la escala de transición, no un soporte compacto: quedan colas pequeñas dentro de la caja.

La gravedad aislada cambia la solución de Poisson; la evolución cinética sigue usando FFT periódicas. Las simulaciones sin absorción pueden mostrar reentrada por los bordes.

## Datos y comparación

Por defecto se guarda en `runs/frontal_collisions/boson_phase0_v1`. Cambia `EUSKARA_FRONTAL_COLLISIONS` a una carpeta nueva para cada fase/tipo/configuración y usa la misma carpeta en los cinco notebooks. El manifiesto impide mezclar experimentos y las simulaciones no sobrescriben resultados existentes. Las cuatro condiciones iniciales y los calendarios se verifican antes de comparar.

Se guardan diagnósticos, planos xy/xz/yz de densidad y volúmenes complejos espaciados. El último notebook produce figuras y CSV de masa restante/absorbida, balance de masa, energía, momento, flujos, masa central y perfiles radiales, además de vídeos 2D sincronizados con escala de color común. Exporta HTML y MP4 si está disponible ffmpeg, bajo `comparison/`.

Con pared, la conservación se evalúa mediante M(t) + M_absorbida(t); la energía y el momento pueden cambiar físicamente por absorción. No hay contabilidad equivalente de energía retirada. Los perfiles radiales son promedios de una colisión inicialmente no esférica.

Los parámetros son exploratorios y requieren estudio de convergencia. Revisa la estimación de recursos de cada notebook: los campos vectoriales y mixtos y el solver VGF necesitan más memoria y almacenamiento; ajusta resolución, frecuencia de volúmenes y límites de recursos conjuntamente.

Para una comprobación pequeña del flujo, establece `EUSKARA_FRONTAL_COLLISIONS_SMOKE=1` y una carpeta de salida explícita. Este modo reduce la malla y duración y no representa la colisión física completa. Los notebooks pueden conservar resultados de ejecuciones anteriores; sus salidas no demuestran convergencia ni sustituyen la comprobación de configuración y manifiestos. Las pruebas estáticas comprueban que el código compila y que no hay errores guardados, sin ejecutar las simulaciones ni borrar resultados.
