"""PROCA-BOSON MODEL FOR EUSkaRA SIMULATIONS"""

import numpy as np
from ._radial import amplitude as _amplitude, kernel_options as _kernel_options
import numexpr as ne

from ._initialization import allocate_wavefunction as _allocate_wavefunction
from ._initialization import create_grid_and_wavefunction as _create_grid_and_wavefunction
from ._initialization import validate_radial_parameter_shapes as _validate_radial_parameter_shapes

from numba import njit, prange, set_num_threads

try:
    import pyfftw
    pyfftwOpt = True
except ImportError:
    pyfftwOpt = False  


from euskara.tools import tools as to
###################################################################################################

# PROCA-BOSON MODEL =====================
class proca_Model():
    """ 
    Class used for modeling solitons
    """
    
    # Class attribute
    pyfftwOpt = pyfftwOpt  # Store FFTW availability as a class attribute
    
    def __init__(self, parameters_mod):
        self.parameters_mod = parameters_mod
    
    def validate_parameters(self, field_components):
        """Validate contribution-vector and component lengths for this model."""
        _validate_radial_parameter_shapes(self.parameters_mod, field_components)
    
    def initialize_wavefunction(self, resol, field_components=None):
        """Allocate a zero complex128 field using this model's selected backend."""
        zeros = pyfftw.zeros_aligned if self.pyfftwOpt else np.zeros
        return _allocate_wavefunction(resol, field_components, zeros=zeros)

    def add_proca_boson(self, psi, coord, field_components, parameters_simulation, *,
                       radial_interpolation="linear", radial_extrapolation="error"):
        """Computes the initial proca-star profiles and updates psi."""
        self.validate_parameters(field_components)

        Boverlap, Plim, rmax, resol, lambda_value, num_threads = parameters_simulation
        set_num_threads(num_threads)
        
        if lambda_value != 0:
            print("WARNING: Alpha values are fixed to 1 due to scaling constraints.")
            self.parameters_mod["alphas"] = [[1.0]] * len(self.parameters_mod["alphas"])
        
        if Boverlap and Plim >= rmax:
            raise ValueError(f"Plim ({Plim}) must be less than rmax ({rmax}).")
        
        if Boverlap and to.overlap(self.parameters_mod["positions"], rmax=rmax, warn=0):
            print("WARNING: Significant proca-soliton overlap detected.")
        
        funct = self.initialize_wavefunction(resol)
        
        # Evalueate the Psi function over the grid      
        # Zip the configuration parameters
        conf_names = ["positions", "velocities", "phases", "alphas", "dr", "polarization"]
        conf_data = zip(*(self.parameters_mod[name] for name in conf_names))
        
        # Zip the component parameters with configuration parameters
        glob_data = zip(self.parameters_mod["profiles"], self.parameters_mod["betas"], conf_data)
        
        for comp_profiles, beta_values, conf in glob_data:
            position, velocity, phase, alpha, dr, polarization = conf
            # Polarization vector
            xarray, yarray, zarray = coord
            er = compute_polarization_vec(polarization[0], xarray, yarray, zarray, position)

            # Loop over vector components
            for i in range(field_components):
                param = (float(beta_values[i]), float(phase[0]), position, float(alpha[0]), i)
                psi[i] = build_proca(
                    funct, psi[i], comp_profiles[i], coord, velocity, param, er[i],
                    Plim=Plim, delta_x=float(dr[0]),
                    radial_interpolation=radial_interpolation,
                    radial_extrapolation=radial_extrapolation,
                )
        return psi
    
    def apply(self, field_components, parameters_simulation, grid_data=None, psi=None):
        """Initialize a Proca field or add it to an existing wave on its grid."""

        if (psi is None) != (grid_data is None):
            raise ValueError("psi and grid arrays must be both provided or both None")

        build_grid = psi is None

        # Grid generation
        if build_grid:
            grid_data, psi = _create_grid_and_wavefunction(
                parameters_simulation["resol"],
                parameters_simulation.get("gridlength", 1.0),
                field_components, self.initialize_wavefunction,
            )
        xarray, yarray, zarray, distarray = grid_data
        
        # Apply Soliton
        # Puting the soliton profiles on Psi
        coord = grid_data[:3]
        sim_params = [parameters_simulation["Boverlap"], parameters_simulation["Plim"], parameters_simulation["rmax"],
                      parameters_simulation["resol"], parameters_simulation["lambda_value"], parameters_simulation["num_threads"]
                    ]
        
        psi = self.add_proca_boson(
            psi, coord, field_components, sim_params,
            radial_interpolation=parameters_simulation.get("radial_interpolation", "linear"),
            radial_extrapolation=parameters_simulation.get("radial_extrapolation", "error"),
        )
        
        # Set the number of threads for parallel execution
        ne.set_num_threads(parameters_simulation["num_threads"])
        
        # Compute the density profile for every component   
        rho_i = ne.evaluate("real(psi * conj(psi))") # ("real(abs(psi)**2)")
        
        return grid_data, psi, rho_i

########### Auxiliary Functions Outside of the class)

# Wavefunction builder
# ========================
def build_proca(funct, psi, radial_profile,
                  grid, velocity, param, er,
                  Plim=5.6, delta_x=1e-5, t0=0,
                  radial_interpolation="linear", radial_extrapolation="error"):
    """
    Wavefunction builder
    
    Parameters:
    - psi: Configuration Wavefunction.
    - funct: wave function
    - radial_interpolation: "linear" or "left" on signed amplitudes.
    - radial_extrapolation: "error" or explicit "zero" beyond the table.
    - radial_profile: One-dimensional sampled amplitudes (sequence or NumPy array).
    - grid: Tuple containing (xarray, yarray, zarray).
    - velocity: Tuple (velx, vely, velz).
    - param: Tuple (beta, phase, positionCen, alpha, comp); the center accepts a sequence or array.
    - er: Polarization array for the selected component.
    - Plim: Cutoff in scaled radial coordinates (default: 5.6).
    
    Returns:
    - psi: Wavefunction.
    """
    
    beta, phase, positionCen, alpha, comp = param 
    # Keep Python sequences at the API boundary, not inside compiled kernels.
    positionCen = np.asarray(positionCen)
    radial_profile = np.asarray(radial_profile)
    xarray, yarray, zarray = grid
    velx, vely, velz = velocity

    # Radial + angular kernel
    funct = initproca_kernel(
        funct, xarray, yarray, zarray, positionCen, radial_profile, er,
        Plim=Plim, alpha=alpha, delta_x=delta_x,
        radial_interpolation=radial_interpolation,
        radial_extrapolation=radial_extrapolation,
    )
    
    ####### Impart velocity to solitons in Galilean invariant way
    funct = ne.evaluate("exp(1j*(alpha*beta*t0 + velx*xarray + vely*yarray + velz*zarray - 0.5*(velx*velx + vely*vely + velz*velz)*t0 + phase)) * funct")
    psi = ne.evaluate("psi + funct")
    
    return psi

# Polarization vector
# ===========================
def compute_polarization_vec(polarization, xarray, yarray, zarray, position):
    nx, ny, nz = xarray.shape[0], yarray.shape[1], zarray.shape[2]
    er = np.zeros((3, nx, ny, nz), dtype=np.complex128)

    if polarization == "radial":
        dx = xarray - position[0]  # (Nx,1,1)
        dy = yarray - position[1]  # (1,Ny,1)
        dz = zarray - position[2]  # (1,1,Nz)
        
        r = np.sqrt(dx*dx + dy*dy + dz*dz)
        r_safe = np.where(r == 0, 1.0, r)

        er[0] = dx / r_safe
        er[1] = dy / r_safe
        er[2] = dz / r_safe

    elif polarization == "circular":
        er[0] = 1/np.sqrt(2)
        er[1] = 1j/np.sqrt(2)  # -1j/np.sqrt(2) for right circular polarization (-)
        er[2] = 0
    
    elif polarization == "linear_x":
        er[0] = 1.0
    elif polarization == "linear_y":
        er[1] = 1.0
    elif polarization == "linear_z":
        er[2] = 1.0
    else:
        raise ValueError("The polarization will be: 'radial', 'circular', 'linear_x', 'linear_y', or 'linear_z' ")

    return er

# Numba Kernel (radial + angular combined)
# ===========================================
@njit(parallel=True, fastmath=True)
def initproca_kernel(funct, xarray, yarray, zarray, position,
                   radial_profile, er,
                   Plim=5.6, alpha=1., delta_x=1e-5,
                   radial_interpolation="linear", radial_extrapolation="error"):
    """
    Initializes a soliton profile in a 3D grid using Numba optimization.

    Parameters:
    - funct: 3D NumPy array to store the soliton function values.
    - xarray, yarray, zarray: 3D NumPy arrays representing spatial coordinates.
    - position: NumPy array (x, y, z) indicating the soliton center.
    - radial_interpolation: "linear" or "left" on signed amplitudes.
    - radial_extrapolation: "error" or explicit "zero" beyond the table.
    - radial_profile: One-dimensional NumPy array of uniformly sampled amplitudes.
    - Plim: Cutoff in the scaled radial coordinate (default 5.6).
    - alpha: Amplitude/radius scaling factor (default 1.0); None disables scaling.
    - delta_x: Radial sample spacing (default 1e-5).

    Returns:
    - Updated `funct` array with soliton values.
    """

    linear = _kernel_options(len(radial_profile), delta_x, Plim,
                             radial_interpolation, radial_extrapolation)
    rmax_sq = Plim * Plim
    inv_delta = 1.0 / delta_x

    nx, ny, nz = funct.shape

    for i in prange(nx):
        dx = xarray[i, 0, 0] - position[0]
        for j in range(ny):
            dy = yarray[0, j, 0] - position[1]
            for k in range(nz):
                dz = zarray[0, 0, k] - position[2]

                dist_sq = dx*dx + dy*dy + dz*dz  # Squared distance
                scaled_dist_sq = alpha * dist_sq if alpha is not None else dist_sq

                if scaled_dist_sq <= rmax_sq:
                    r = np.sqrt(scaled_dist_sq)
                    value = _amplitude(radial_profile, r * inv_delta, linear)
                    funct[i, j, k] = (alpha * value if alpha is not None else value) * er[i, j, k]
                else:
                    funct[i, j, k] = 0.0

    return funct