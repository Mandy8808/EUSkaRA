"""CONSERVATION QUANTITIES CALCULATION FOR EUSkaRA SIMULATIONS"""

import numpy as np
import numexpr as ne

from .angular_momentum import _angular, _momenta

# Check if pyFFTW is available
try:
    import pyfftw
    pyfftwOpt = True
except ImportError:
    pyfftw = None
    pyfftwOpt = False

########################################################################################################################
def Conserv(data, comp_conserv, simulation_parameters,
            obj2=None, methodEnerg=1, pyfftwOpt=False,
            max_pos=None):
    """
    Compute synchronized diagnostics in the order of the enabled flags.

    Ji is a mapping with three real vectors. Its orbital part uses the
    center of the simulation box. Direct callers with three scalar fields
    must specify field_representation="scalar" in simulation_parameters.
    """
    psi, rho, phisp, distarray, karray2, kvec = data
    # Preserve sparse grid shapes so each frequency vector acts on its own axis.

    # Parameters
    resol = simulation_parameters["resol"]
    gridlength = simulation_parameters["gridlength"]
    num_threads = simulation_parameters["num_threads"]
    ne.set_num_threads(num_threads)

    # FFT object initialization
    if obj2 is None:
        if pyfftwOpt:
            fft_psi = pyfftw.builders.fftn(psi, axes=(1, 2, 3), threads=num_threads)
            ifft_funct = pyfftw.builders.ifftn(psi, axes=(1, 2, 3), threads=num_threads)
        else:
            fft_psi = lambda psi: np.fft.fftn(psi, axes=(1, 2, 3))
            ifft_funct = lambda psi: np.fft.ifftn(psi, axes=(1, 2, 3))

        obj2 = [fft_psi, ifft_funct]

    Vcell = (gridlength / float(resol))**3  # volumen element

    # Reuse the derivatives when Pi and Ji are requested in either order.
    if comp_conserv.get("Ji", False):
        linear, angular = _angular(psi, gridlength,
                                   simulation_parameters.get("field_representation", "auto"),
                                   (0., 0., 0.), kvec, obj2)
    result = []
    for name, enabled in comp_conserv.items():
        if not enabled:
            continue
        if name == "Numb_Part":
            result.append(Npar(psi, Vcell))
        elif name == "Energ":
            result.append(Energ(rho, psi, phisp, Vcell, distarray, karray2, kvec,
                                obj2, simulation_parameters, method=methodEnerg))
        elif name == "Pi":
            result.append(linear if comp_conserv.get("Ji") else Pi(psi, kvec, Vcell, obj2))
        elif name == "Ji":
            result.append(angular)
        elif name == "Frequency":
            result.append(psiData(psi, max_pos))
    return np.array(result, dtype=object)

########### Particle Number
################################################################################

def Npar(psi, Vcell):
    """
    Estimate 'number of particles' or total norm from discretized wavefunction.

    Parameters:
    - psi: list of arrays, each representing a wavefunction component over a 3D grid

    Returns:
    - List of total 'mass' or norm for each component: ∫ |ψ|² dV
    """
    mass_comp = []
    for comp in psi:
        comp = np.array(comp)
        mass = Vcell * np.sum(np.abs(comp)**2)
        mass_comp.append(mass)

    return [sum(mass_comp), mass_comp]

########### Total Energy
################################################################################
def Energ(rho, psi, phisp, Vcell, distarray,
          karray2, kvec, obj, simulation_parameters, method=1):
    """
    Compute the total energy of the system, including:
    - Gravitational potential energy
    - Self-interaction energy (condensate & field)
    - Kinetic energy

    Parameters:
    - rho: Density array
    - psi: Wavefunction array
    - phisp: Scalar potential
    - Vcell: Volume element
    - distarray: Distance array for potential calculations
    - karray2: Squared wavenumber array
    - kvec: Wavenumber components
    - obj: FFT and IFFT objects
    - simulation_parameters: Dictionary containing physical parameters
    - method: Method choice for kinetic energy computation

    Returns:
    - Total energy (float)
    """
    # Compute energy contributions
    contributions = [
        centpotetE(rho, distarray, simulation_parameters),
        selfinterCondensateE(rho, phisp, distarray, simulation_parameters),
        selfinterFieldE(rho, simulation_parameters),
        kintE(psi, karray2, obj, kvec=kvec, method=method)
    ]

    # Compute total energy
    TotEnerg = Vcell * np.sum(contributions)

    return TotEnerg


### Energy Contributions
################################################################################
def centpotetE(rho, distarray, simulation_parameters):
    """
    Compute the gravitational potential energy density.
    """
    # parameters used
    cmass = simulation_parameters["cmass"]

    if cmass == 0:
        return 0.0

    radio = np.where(distarray == 0, np.inf, distarray)
    dens_centE = ne.evaluate("real((-cmass / radio) * rho)",
                             local_dict={"cmass": cmass, "radio": radio, "rho": rho,},)
    return np.sum(dens_centE, dtype=np.float64)


def selfinterCondensateE(rho, phisp, distarray, simulation_parameters):
    """
    Compute self-gravitational energy before multiplication by Vcell.

    phisp contains both self-gravitational and central potentials.
    Subtract half the central contribution to isolate
    0.5 * sum(rho * phi_self).
    """
    # Compute the energy density associated with the self-interaction
    dens_Eup = ne.evaluate("real(0.5 * phisp * rho)")  # phisp contains both (the central and psi) contributions
    dens_Eup = np.sum(dens_Eup, dtype=np.float64)

    dens_centE = centpotetE(rho, distarray, simulation_parameters)

    return dens_Eup - 0.5 * dens_centE


def selfinterFieldE(rho, simulation_parameters):
    """
    Compute the self-interaction energy due to the field.
    """
    # Retrieve lambda_value from the simulation parameters
    lambda_value = simulation_parameters["lambda_value"]

    # Calculate energy density associated with the field self-interaction
    dens_lambd = ne.evaluate("0.25 * lambda_value * rho**2",
                            local_dict={"lambda_value": lambda_value, "rho": rho})

    # Return the sum of energy densities
    return np.sum(dens_lambd, dtype=np.float64)

def kintE(psi, karray2, obj, kvec=None, method=1):
    """Compute kinetic energy summed over fields and grid, before Vcell."""
    fft_psi, ifft_funct = obj

    if method == 1:
        funct = fft_psi(psi)
        funct = ne.evaluate("karray2 * funct")
        funct = ifft_funct(funct)

        dens_Ekin_i = ne.evaluate("real(0.5 * conj(psi) * funct)")
        dens_Ekin = np.sum(dens_Ekin_i, axis=0)
    elif method == 2:
        if kvec is None:
            raise ValueError("method=2 requires kvec.")

        # Preserve the spectrum when FFTW reuses its internal buffers.
        funct = np.copy(fft_psi(psi))
        dens_Ekin_i = np.zeros(psi.shape, dtype=np.float64)

        for i in range(3):
            coef = ifft_funct(kvec[i] * funct)
            dens_Ekin_i += np.abs(coef)**2

        dens_Ekin = 0.5 * np.sum(dens_Ekin_i, axis=0)
    else:
        raise ValueError("method must be 1 or 2.")

    return np.sum(dens_Ekin)

########################################

def Pi(psi, kvec, Vcell, obj):
    """
    Compute the total linear momentum along each spatial axis.

    Evaluates P_j = Vcell * sum(Re[conj(psi) * (-i ∂_j psi)]) over
    all field components and grid points. Spatial derivatives use
    Fourier transforms with periodic boundary conditions.

    Parameters
    ----------
    psi : ndarray, shape (n_components, Nx, Ny, Nz)
        Complex wavefunction for each field component.
    kvec : sequence of three ndarrays
        Angular wavenumber grids (kx, ky, kz), broadcastable to the
        spatial grid. Preserve their axis-specific shapes, typically
        (Nx, 1, 1), (1, Ny, 1), and (1, 1, Nz).
    Vcell : float
        Volume of one spatial grid cell.
    obj : sequence of two callables
        Forward and inverse FFT functions, acting on spatial axes
        only. The inverse must include the usual normalization.

    Returns
    -------
    list of float
        Total momentum [Px, Py, Pz], summed over all components.
    """
    return _momenta(psi, kvec, Vcell, obj)[0]

########################################
def psiData(psi, max_pos):
    data_comp = [comp[ind[0], ind[1], ind[2]] for ind, comp in zip(max_pos, psi)]
    return data_comp
