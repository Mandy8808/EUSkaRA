<a id="new-gravity-boundary"></a>

# Añadir una frontera gravitatoria

[English](../../../code-guide/tutorials/new-gravity-boundary.md) · **Español**

[Guía de extensión](../extensions.md) · [Guía de código](../index.md)

Construye un solver pequeño de Poisson por diferencias finitas centradas en
celdas, con Dirichlet homogéneo en las caras de la caja. Una transformada seno
resuelve el operador discreto. Es otra frontera gravitatoria, distinta de
periódica o VGF aislada; no aproxima espacio abierto/aislado ni cambia la frontera
periódica de Fourier de la onda.

<a id="implementation-files"></a>

## 1. Implementar el contrato del solver

Una implementación permanente iría en `euskera/evolution/gravity/dirichlet.py`.
El constructor acepta `(grid, backend, threads)`; `solve(rho)` recibe densidad
total real finita `(N,N,N)` y devuelve un potencial float64 propio de igual forma.
[Implementación](../../../../euskera/evolution/gravity/base.py) define el contrato. Precalcula autovalores en la instancia y valida cada
entrada. Este ejemplo usa transformadas SciPy, declara backend NumPy y rechaza
una selección explícita de pyFFTW.

<a id="discrete-boundary"></a>

## 2. Respetar la frontera centrada en celdas

Con paso `h=L/N`, los centros están a media celda de las paredes. Valores ghost
impares `phi[-1]=-phi[0]` y `phi[N]=-phi[N-1]` imponen cero en las caras. DST-II
diagonaliza este stencil con autovalores 1D `-4*sin(pi*m/(2*N))**2/h**2`,
`m=1,...,N`. Suma los autovalores de los tres ejes y resuelve
`laplacian(phi)=4*pi*rho`. No impongas cero en los primeros/últimos centros ni
elimines un modo cero como en el solver periódico. `Upotential` sigue añadiendo
el potencial externo central.

<a id="registration-and-pipeline"></a>

## 3. Registrar y ejecutar ambas rutas

Registra `("dirichlet", "dst_fd")` en `gravity/factory.py:SOLVERS` y selecciona
ambas cadenas explícitamente con `potential_boundary` y `potential_solver`.
La validación actual de `EvolutionConfig` consulta esa fábrica. Para admitir
`auto`, añade también el mapping frontera-método en `validate_selection`.
El registro temporal del ejemplo restaura la fábrica al terminar. Los integradores
conservativo y absorbente consumen el mismo contrato. Amortiguar la onda e imponer
valores de potencial en las paredes son decisiones independientes.

<a id="acceptance-and-resources"></a>

## 4. Comprobar significado y recursos

El ejemplo comprueba residuos con un stencil ghost independiente, convergencia
de segundo orden hacia un modo seno continuo, escala lineal, propiedad de arrays
y potencial/densidad guardados en ambas rutas. Comprueba nombres registrados de
frontera y método. Antes de distribuir, revisa `io/planning.py`: su reserva extra
de gravedad contempla VGF aislado, no cualquier solver nuevo. Mide/precalcula una
estimación de memoria adecuada, prueba entradas inválidas y backends admitidos,
y documenta la elección física de las paredes. Estas pruebas de Poisson no
certifican convergencia de toda la evolución acoplada.

<a id="complete-executable-example"></a>

## Ejemplo ejecutable completo

Ejecuta el bloque completo en un proceso nuevo desde la raíz del repositorio. El registro temporal y la salida se restauran/eliminan al terminar.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import numpy as np
from scipy.fft import dstn, idstn
import euskera as eu
from euskera.evolution.gravity import GravityGrid, build_potential_solver
from euskera.evolution.gravity.factory import SOLVERS


class CellCenteredDirichlet:
    """Second-order finite-difference Poisson with zero values at the box faces."""
    def __init__(self, grid, backend="numpy", threads=1):
        if backend not in ("auto", "numpy"):
            raise ValueError("This teaching solver supports only the numpy backend")
        self.grid, self.backend = grid, "numpy"
        self.method, self.boundary = "dst_fd", "dirichlet"
        n = grid.resolution
        eigenvalues = -4 * np.sin(np.pi * np.arange(1, n+1)/(2*n))**2 / grid.spacing**2
        self.eigenvalues = (eigenvalues[:, None, None] + eigenvalues[None, :, None]
                            + eigenvalues[None, None, :])

    def solve(self, rho):
        rho = np.asarray(rho)
        if (rho.shape != self.grid.shape or np.iscomplexobj(rho)
                or not np.isfinite(rho).all()):
            raise ValueError("Expected a finite real total density on the solver grid")
        coefficients = dstn(rho.astype(np.float64), type=2, norm="ortho")
        return idstn(4*np.pi*coefficients/self.eigenvalues, type=2, norm="ortho")


def discrete_laplacian(phi, spacing):
    # Odd ghost values put zero potential halfway between ghost/interior centers.
    result = np.zeros_like(phi)
    for axis in range(3):
        padding = [(0, 0)] * 3
        padding[axis] = (1, 1)
        padded = np.pad(phi, padding, mode="symmetric")
        first, last = [slice(None)]*3, [slice(None)]*3
        first[axis], last[axis] = 0, -1
        padded[tuple(first)] *= -1
        padded[tuple(last)] *= -1
        result += np.diff(padded, n=2, axis=axis)/spacing**2
    return result


with patch.dict(SOLVERS, {("dirichlet", "dst_fd"): CellCenteredDirichlet}):
    errors = []
    for n in (8, 16, 32):
        grid = GravityGrid(n, 4.)
        solver = build_potential_solver(grid, boundary="dirichlet", method="dst_fd", backend="numpy")
        axis = (np.arange(n)+.5)*grid.spacing
        mode = np.sin(np.pi*axis/grid.length)
        rho = mode[:, None, None]*mode[None, :, None]*mode[None, None, :]
        phi = solver.solve(rho)
        # Independent stencil residual tests the actual discrete boundary condition.
        np.testing.assert_allclose(discrete_laplacian(phi, grid.spacing), 4*np.pi*rho, atol=1e-10)
        exact_continuous = -4*np.pi*rho/(3*(np.pi/grid.length)**2)
        errors.append(np.max(np.abs(phi-exact_continuous)))
        saved = phi.copy()
        second = solver.solve(2*rho)
        np.testing.assert_array_equal(phi, saved)
        assert not np.shares_memory(phi, second)
        np.testing.assert_allclose(second, 2*phi)
    assert errors[0]/errors[1] > 3.5 and errors[1]/errors[2] > 3.5

    models = {"gaussian_function": [dict(positions_gaussiana=[0., 0., 0.],
                                        sigma=[.5, .5, .5], amplitude=1.)]}
    with TemporaryDirectory() as directory:
        for absorption in (False, True):
            address = str(Path(directory)/str(absorption))
            eu.evolve(models, evolution_config=eu.EvolutionConfig(
                resol=8, gridlength=4., tmax=.02,
                potential_boundary="dirichlet", potential_solver="dst_fd", potential_backend="numpy",
                absorber_enabled=absorption, absorber_width=1., absorber_strength=.2,
                absorber_min_width_cells=None),
                output_config=eu.OutputConfig(address=address, save_number=2,
                    rules=[eu.SaveRule("volume", ["phi", "rho"], selection=eu.Final())]),
                diagnostics_config=eu.DiagnosticsConfig(Numb_Part=False, Energ=False))
            phi = eu.read_output(address, "volume_phi")["data"][-1]
            rho = eu.read_output(address, "volume_rho")["data"][-1]
            np.testing.assert_allclose(discrete_laplacian(phi, .5), 4*np.pi*rho, atol=1e-10)
            metadata = json.loads((Path(address)/"run_metadata.json").read_text())
            assert "dst_fd" in json.dumps(metadata) and "dirichlet" in json.dumps(metadata)
print("Gravity: boundary stencil, order, ownership and both evolution routes passed.")
```

Consulta los [contratos de referencia API](../../reference-api.md#advanced-gravity) para firmas, formas y limitaciones de estas funciones.
