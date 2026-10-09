"""Convenience imports for general and advanced scientific workflows.

The root retains existing scientific entry points. Use the owning namespaces
and docs/api-policy.md to distinguish general use from specialist interfaces;
membership in __all__ alone does not establish a Public support level.
"""

__version__ = "1.2.0rc1"

# Main evolution routines
from .evolution.evolve import evolve
from .evolution.integrators.pkp import PKP
from .core.grids import RealGrid, KGrid, meshgrid
from .evolution.potential import Upotential
from .observables.simulation_conserv_quant import Conserv, Npar, Energ, centpotetE, selfinterCondensateE, selfinterFieldE, kintE, Pi
from .observables.frequency import main_frequency, frequMet1, frequMet2

# Video visualization
from .visualization.video_make import Visualization

# Canonical radial density integral
from .observables.background_conserv_quant import massVal

# Tools
from .tools.tools import update_simulation_parameters, dtime, overlap, overlap_check, progressbar

# Data saving
from .io.save_data import data_Objgenerator, fdata_save, nameData, JoinFilesInOneZip, StoreSolution

# Plot configurations
from .visualization.configuration import general, FigParam, LineParam, axesParam, labelParam, legendParam, fontParam
from .visualization.plot_tools import colorBar_and_normaliz, colored_line
from .visualization.simulation_plots import ShowPlaneProf, PlaneProf, Plot3DCorrProf, imagshow2D
from .visualization.background_plots import plotUsingPerf, plotUsingDiscSol, plotUsingSol, plotPerf

# Models
from .models.models import Models, update_parameters, dict_type, solitonProf
from .models.soliton_model import Soli_Model, build_soliton, initsoliton_kernel
from .models.ell_model import ell_Model, build_ell, compute_sph_harm_grid, initell_kernel
from .models.gaussiana_model import Gaussiana_Model, build_1d_gaussian, add_gaussian
from .models.proca_model import proca_Model, build_proca, compute_polarization_vec, initproca_kernel

# Workflow-oriented canonical namespaces.
from . import backgrounds, core, evolution, io, observables, spectral, visualization
from .evolution.config import EvolutionConfig
from .io.config import OutputConfig
from .observables.config import DiagnosticsConfig

# Define available imports
__all__ = [
    "__version__",
    # Core evolution routines
    'evolve', 'PKP',
    'RealGrid', 'KGrid', 'meshgrid',
    'Upotential',
    'Conserv', 'Npar', 'Energ', 'centpotetE', 'selfinterCondensateE', 'selfinterFieldE', 'kintE', 'Pi',
    'main_frequency', 'frequMet1', 'frequMet2',
    
    # Video visualization
    'Visualization',
    
    # Tools and radial mass
    'update_simulation_parameters', 'dtime', 'overlap', 'overlap_check', 'progressbar', 'massVal',
    
    # Data saving
    'data_Objgenerator', 'fdata_save', 'nameData', 'JoinFilesInOneZip', 'StoreSolution',
    
    # Plotting
    'general', 'FigParam', 'LineParam', 'axesParam', 'labelParam', 'legendParam', 'fontParam',
    'colorBar_and_normaliz', 'ShowPlaneProf', 'PlaneProf', 'Plot3DCorrProf', 'imagshow2D', 'colored_line',
    'plotUsingPerf', 'plotUsingDiscSol', 'plotUsingSol', 'plotPerf',
    
    # main
    'Models', 'update_parameters', 'dict_type', 'solitonProf',
    
    # soliton
    'Soli_Model', 'build_soliton', 'initsoliton_kernel',

    # ell_boson
    'ell_Model', 'build_ell', 'compute_sph_harm_grid', 'initell_kernel', 
    
    # guassiana
    'Gaussiana_Model', 'build_1d_gaussian', 'add_gaussian',
    
    # proca
    'proca_Model', 'build_proca', 'compute_polarization_vec', 'initproca_kernel',

    # Workflow namespaces
    'backgrounds', 'spectral',
    'core', 'evolution', 'io', 'observables',
    'visualization',
    'EvolutionConfig', 'OutputConfig', 'DiagnosticsConfig',
]
from euskera.io.schedule import All, Last, TimeRange, Final, SaveRule
from euskera.io.selected_output import read_output
__all__ += ["All", "Last", "TimeRange", "Final", "SaveRule", "read_output"]

from .observables.radial import angular_average, temporal_average
__all__ += ["angular_average", "temporal_average"]

from euskera.io.planning import ResourceEstimate, estimate_resources
__all__ += ["ResourceEstimate", "estimate_resources"]

from euskera.io.reading import available_outputs, read_run_parameters, read_grid
__all__ += ["available_outputs", "read_run_parameters", "read_grid"]

from euskera.io.reading import align_outputs
__all__ += ["align_outputs"]
