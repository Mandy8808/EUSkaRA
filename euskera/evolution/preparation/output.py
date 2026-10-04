"""Prepare output scheduling separately from writer creation."""

from dataclasses import dataclass

from euskera.io import save_data as sv
from euskera.io.selected_output import OutputSchedule
from .configuration import ResolvedConfiguration
from .initial_conditions import InitialConditions


@dataclass
class PreparedOutput:
    """Validated scheduling choice; constructing this object creates no files.

    schedule equivale a output_schedule. None selecciona los escritores
    tradicionales definidos por data_save; un calendario usa las reglas nuevas.
    El coordinador llama initialize_writers solo dentro de reserve_output,
    despues de validar los campos y escribir los metadatos. El guardado de
    muestras y el cierre siguen perteneciendo al flujo existente.
    """

    config: ResolvedConfiguration
    schedule: OutputSchedule | None

    def initialize_writers(self, initial: InitialConditions) -> dict:
        """Create legacy writers or prepare scheduled axes after reservation.

        Devuelve data_save_obj para los integradores. Con reglas, los escritores
        pertenecen al calendario y este diccionario queda vacio.
        """
        if self.schedule is not None:
            self.schedule.prepare([
                initial.x[:, 0, 0], initial.y[0, :, 0], initial.z[0, 0, :],
            ])
            return {}
        output = self.config.output
        return sv.data_Objgenerator(
            output["data_save"], output["address"], output["format"],
            comp_conserv=self.config.diagnostics,
            cleanup_policy=output["cleanup_policy"],
            consolidation_batch_size=output["consolidation_batch_size"],
        )


def prepare_output(config: ResolvedConfiguration) -> PreparedOutput:
    """Validate the schedule without opening writers or saving samples."""
    schedule = (OutputSchedule(config.output_config, config.evolution["tmax"],
                               config.diagnostics)
                if config.output_config.rules is not None else None)
    return PreparedOutput(config=config, schedule=schedule)
