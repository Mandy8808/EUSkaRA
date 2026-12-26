"""Common radial-table contract for the three 3D initializers."""

import math

from numba.extending import register_jitable


# Allow a few floating-point operations in r/dr, never a missing radial bin.
_RTOL = 8.0 * math.ulp(1.0)


@register_jitable
def validate_sampling(interpolation, extrapolation):
    if interpolation != "linear" and interpolation != "left":
        raise ValueError("radial_interpolation must be 'linear' or 'left'")
    if extrapolation != "error" and extrapolation != "zero":
        raise ValueError("radial_extrapolation must be 'error' or 'zero'")


@register_jitable
def _short(size, dr, cutoff):
    # Both the table and Plim use sqrt(alpha)*|x-x0|, already in evolution units.
    return (size - 1) * dr < cutoff * (1.0 - _RTOL)


def check_coverage(profiles, dr, settings, prefix):
    """Report the exact object and component before allocating the simulation."""
    if settings.get("radial_extrapolation", "error") == "zero":
        return
    cutoff = settings["Plim"]
    for i, table in enumerate(profiles):
        if _short(len(table), float(dr), cutoff):
            raise ValueError(
                f"{prefix}.profiles[{i}] ends at r={(len(table)-1)*float(dr):.16g} "
                f"(dr={dr}), below Plim={cutoff} in scaled radius. "
                "Extend the profile before sampling, reduce Plim or explicitly "
                "set radial_extrapolation='zero' to truncate the field."
            )


@register_jitable
def kernel_options(size, dr, cutoff, interpolation, extrapolation):
    """Guard direct kernel callers too. Resolve strings outside the grid loop."""
    validate_sampling(interpolation, extrapolation)
    if size < 2 or not math.isfinite(dr) or dr <= 0 or not math.isfinite(cutoff) or cutoff <= 0:
        raise ValueError("Require at least two radial samples and positive finite dr and Plim")
    if extrapolation == "error" and _short(size, dr, cutoff):
        raise ValueError("Radial profile ends below Plim. Extend it or set radial_extrapolation='zero'")
    return interpolation == "linear"


@register_jitable(inline="always")
def amplitude(table, u, linear):
    """Sample a signed amplitude at fractional table index u >= 0."""
    last = len(table) - 1
    if u >= last:
        # Never extrapolate a nonzero endpoint. Only roundoff can reach this
        # branch beyond support in 'error' mode.
        return float(table[last]) if u <= last * (1.0 + _RTOL) else 0.0
    j = int(u)
    if not linear:
        return float(table[j])
    weight = u - j
    return (1.0 - weight) * float(table[j]) + weight * float(table[j + 1])
