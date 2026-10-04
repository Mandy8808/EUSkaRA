"""Resolve legacy and typed configuration before numerical preparation.

Equivalencias con los nombres de la interfaz anterior:
- simulation_parameters / simulation_parameters_update -> EvolutionConfig
- salva_data / salva_data_update -> OutputConfig
- comp_conserv / comp_conserv_update -> DiagnosticsConfig

Orden: defaults -> update antiguo -> entrada nueva -> validar.
Un dict nuevo modifica solo sus claves; una instancia aporta todos sus campos,
incluidos los defaults. La entrada nueva tiene prioridad. Los diccionarios
resultantes se conservan para los consumidores existentes.
"""

from dataclasses import dataclass
from typing import Any

from euskera.evolution.config import EvolutionConfig
from euskera.io.config import OutputConfig
from euskera.observables.config import DiagnosticsConfig
from euskera.tools import tools as to


@dataclass
class ResolvedConfiguration:
    """Named settings consumed by evolution and the output scheduler.

    output conserva la seleccion exacta de data_save del diccionario recibido.
    output_config conserva las reglas validadas para OutputSchedule.
    """

    evolution: dict[str, Any]
    output: dict[str, Any]
    diagnostics: dict[str, bool]
    output_config: OutputConfig


def _resolve_evolution(simulation_parameters_update, evolution_config):
    """Combine and validate numerical evolution settings."""
    # EvolutionConfig define los defaults de simulation_parameters.
    simulation_parameters = EvolutionConfig().to_dict()

    if simulation_parameters_update:  # updating the default simulation parameters
        simulation_parameters = to.update_simulation_parameters(simulation_parameters_update,
                                     simulation_parameters)
    # Dictionaries update only supplied keys; instances supply a complete config.
    # The new interface takes priority over legacy updates.
    if evolution_config is not None:
        if isinstance(evolution_config, dict):
            simulation_parameters.update(evolution_config)
        elif isinstance(evolution_config, EvolutionConfig):
            simulation_parameters.update(evolution_config.to_dict())
        else:
            raise TypeError("evolution_config must be a dict or an EvolutionConfig")

    # Validate the merged configuration before preparing the simulation.
    simulation_parameters = EvolutionConfig.from_legacy(simulation_parameters).to_dict()

    return simulation_parameters


def _resolve_output(salva_data_update, output_config):
    """Resolve output settings while preserving explicit data_save selections."""
    # OutputConfig define los defaults del antiguo diccionario salva_data.
    salva_data = OutputConfig().to_dict()
    if salva_data_update:
        salva_data = to.update_simulation_parameters(salva_data_update, salva_data)

    # Partial dictionaries override supplied keys; instances supply all settings.
    if output_config is not None:
        if isinstance(output_config, dict):
            salva_data.update(output_config)
        elif isinstance(output_config, OutputConfig):
            salva_data.update(output_config.to_dict())
        else:
            raise TypeError("output_config must be a dict or an OutputConfig")

    output_validated = OutputConfig.from_legacy(salva_data)
    # data_save es una seleccion completa: si aparece en un update, reemplaza
    # la seleccion anterior. Si se omite, se conserva la seleccion previa.
    # El constructor de OutputConfig completa defaults en data_save; restauramos
    # aqui la seleccion del diccionario para no activar salidas no solicitadas.
    # Las instancias recibidas ya contienen los defaults de su constructor.
    requested_data_save = dict(salva_data["data_save"])
    salva_data = output_validated.to_dict()
    salva_data["data_save"] = requested_data_save

    return salva_data, output_validated


def _resolve_diagnostics(comp_conserv_update, diagnostics_config):
    """Combine and validate diagnostic flags."""
    # DiagnosticsConfig define los defaults de las banderas comp_conserv.
    comp_conserv = DiagnosticsConfig().to_dict()
    if comp_conserv_update:
        comp_conserv = to.update_simulation_parameters(comp_conserv_update, comp_conserv)

    # Partial dictionaries override supplied keys; instances supply all settings.
    if diagnostics_config is not None:
        if isinstance(diagnostics_config, dict):
            comp_conserv.update(diagnostics_config)
        elif isinstance(diagnostics_config, DiagnosticsConfig):
            comp_conserv.update(diagnostics_config.to_dict())
        else:
            raise TypeError("diagnostics_config must be a dict or a DiagnosticsConfig")

    comp_conserv = DiagnosticsConfig.from_legacy(comp_conserv).to_dict()

    return comp_conserv


def resolve_configuration(*, simulation_parameters_update=None,
                          evolution_config=None, salva_data_update=None,
                          output_config=None, comp_conserv_update=None,
                          diagnostics_config=None) -> ResolvedConfiguration:
    """Resolve both input interfaces without preparing grids or writing files."""
    evolution = _resolve_evolution(simulation_parameters_update, evolution_config)
    output, validated_output = _resolve_output(salva_data_update, output_config)
    diagnostics = _resolve_diagnostics(comp_conserv_update, diagnostics_config)
    return ResolvedConfiguration(
        evolution=evolution, output=output, diagnostics=diagnostics,
        output_config=validated_output,
    )
