"""Optional plots for a completed remnant analysis."""


def plot_remnant(result):
    """Return a Matplotlib figure. The caller owns and closes it."""
    import numpy as np
    import matplotlib.pyplot as plt

    p, core, eq = result["profiles"], result["core"], result["equilibrium"]
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.7), constrained_layout=True)
    (profile, comparison), (history, shape) = axes
    blue, amber, green = "#21578a", "#b45117", "#067566"
    t = p["time"]
    radius, mean, std = p["radius"], p["mean_density"], p["density_std"]
    if "shell_radius" in p:
        from ..observables.radial import temporal_average
        radius = temporal_average(p["shell_radius"], t)
    profile.fill_between(radius, np.maximum(0, mean-std), mean+std, color=blue, alpha=.17)
    profile.plot(radius, mean, color=blue, label="Time average")
    if eq is not None:
        profile.plot(eq["radius"], eq["model_density"], "--", color=amber,
                     label=f"Best density fit ({eq['name']})")
        for row in result["comparison"][:8]:
            comparison.plot(eq["radius"], row["pointwise_error"], label=row["name"])
        comparison.axhline(eq["tolerance"], color="0.35", ls=":", lw=1.3, label="Tolerance")
        comparison.legend(frameon=False, fontsize=8, ncol=2)
        comparison.set_yscale("symlog", linthresh=eq["tolerance"]/2)
        comparison.set(xlabel="Radius", ylabel="Relative density residual",
                       title="Equilibrium comparison")
    else:
        comparison.plot(t, p["peak_density"], color=amber, label="Peak")
        comparison.plot(t, p["central_density"], color=blue, label="Centre")
        comparison.set(xlabel="Time", ylabel="Density", title="Density diagnostics")
        comparison.legend(frameon=False)
    if core is not None:
        profile.axvline(core["core_radius"], ls=":", color=green, label="Core radius")
        for region, color in zip(("core", "halo", "exterior"), (blue, amber, green)):
            history.plot(t, core[region+"_fraction"], label=region.capitalize(), color=color)
        history.set(ylabel="Fraction of box particle number", title="Particle budget", ylim=(-.03, 1.03))
        shape.plot(t, result["stability"]["delta_core"], color=blue)
        shape.set(ylabel=r"$\delta_{\rm core}$", title="Core profile fluctuations")
    else:
        history.plot(t, p["box_mass"], color=blue, label="Box")
        history.plot(t, p["enclosed_mass"][:, -1], color=amber, label="Aperture")
        history.set(ylabel="Particle number", title="Unresolved core radius")
        shape.plot(t, p["rms_radius"], color=green)
        shape.set(ylabel="RMS radius", title="Full aperture")
    history.legend(frameon=False, ncol=3, fontsize=9)
    profile.legend(frameon=False, fontsize=9)
    profile.set(xlabel="Radius", ylabel="Density", title="Mean density and temporal scatter")
    for ax in (history, shape):
        ax.set_xlabel("Time")
    for ax in axes.flat:
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=.2)
    return fig
