<a id="mathematical-conventions-and-the-pdf-manual"></a>

# Convenciones matemáticas y manual PDF

[English](../../theory/conventions.md) · **Español**

El [manual matemático en español](../../../references/EUSkaRA_manual.pdf), con
[fuente LaTeX versionada](../../../references/euskara_manual.tex), explica las
ecuaciones implementadas. La [guía de código](../code-guide/index.md) contiene
ejemplos, contratos y extensión. La [derivación SP original](../../../references/SP_system.pdf)
es lectura complementaria en inglés.

<a id="keep-the-three-conventions-distinct"></a>

## Distinguir las tres convenciones

| Pipeline | Convención | Implementación |
| --- | --- | --- |
| Evolución | `i*dpsi/dt=(-Laplacian/2+phi+lambda_value*rho/2)*psi`, `rho=sum(abs(psi)**2)` | [Integradores](../../../euskara/evolution/integrators/pkp.py) |
| Fondos radiales | `f` reducida, `s=r**gamma*f` física, `u=E-phi_B` efectivo, acoplamiento `LambT` | [Sistemas](../../../euskara/backgrounds/systems.py) |
| Perturbaciones espectrales | `lambda_n`, `lambda_s` independientes, polarización y sector angular; exponente `Lambda=i*mu` | [Operadores](../../../euskara/spectral/operators.py), [autovalores](../../../euskara/spectral/eigensolver.py) |

En espacio libre, `Laplacian(phi_self)=4*pi*rho`. La prescripción periódica usa
`4*pi*(rho-mean(rho))` y potencial medio cero. VGF cambia la frontera gravitatoria;
la FFT cinética conserva la caja periódica.

Para el sector radial compatible dependiente de densidad y la escala de notebooks:

```text
r_E      = r_B / sqrt(2)
psi_E    = r_B**gamma * f_B / sqrt(2*pi)
phi_E    = E_B - u_B
E_E      = E_B
lambda_E = 4*pi*LambT
M_E      = M_B / (2*pi*sqrt(2)**3)
```

Para el número total de partículas, $N_E=N_B/(4\pi\sqrt{2})$. El factor incluye
el cambio de amplitud al cuadrado y el del volumen. Para fijar $N_E$ en un
[multiplete ℓ-bosón](../workflows/background-fitting.md#ell-boson-backgrounds),
pasa $N_B=4\pi\sqrt{2}\,N_E$ a `total_particles`.

Reconstruye la estructura angular del modelo antes de usar un perfil reducido.
Esta conversión no implementa toda la interacción vectorial en evolución.
El manual deriva la escala general de longitud y distingue escala continua,
consulta de tabla, truncamiento, colas omitidas y cuadratura discreta.

`massVal` recibe densidad sin otro cuadrado. `Npar` recibe amplitud. `energEng`
estima frecuencia del fondo, no energía total de un campo arbitrario. Convertir
a unidades físicas exige normalización y escala de longitud explícitas; la API
no adjunta unidades.

<a id="checks-behind-the-correspondence"></a>

## Comprobaciones de la correspondencia

- [Convenciones](../../../tests/test_theory_conventions.py): sustitución de derivadas
  ODE reales en ecuaciones estacionaria y Poisson transformadas con distintos
  acoplamientos, componentes y escalas; masa con reconstrucción `gamma=1`.
- [Fase](../../../tests/test_evolution_phase_convention.py): soluciones analíticas y
  ambos backends FFT en `ciencia`.
- [Masa](../../../tests/test_radial_mass.py): contrato de densidad e integrales analíticas.
- [Regresiones científicas](../../../tests/test_scientific_regressions.py) y
  [numéricas espectrales](../../../tests/test_spectral_numerics.py): energía,
  momento, ensamblaje, diferenciación y residuos.

Comprueban coeficientes y casos pequeños. La convergencia física exige variar
resolución, dominio, paso y fronteras. Consulta [auditoría (ES)](../../reports/documentation-code-audit-2026-10-07.md)
y [generación PDF](../../../references/README.es.md).
