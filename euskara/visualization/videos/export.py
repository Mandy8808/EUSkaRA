"""Shared Matplotlib animation preview and export helpers."""
from pathlib import Path
from tempfile import TemporaryDirectory

from IPython.display import HTML
from matplotlib import animation


def _html(anim):
    return HTML(anim.to_jshtml())


def _save(make_animation, filename, fps, *, overwrite=False, dpi=None):
    target = Path(filename).expanduser()
    if target.suffix.lower() not in (".html", ".mp4"):
        raise ValueError("Choose an .html or .mp4 filename")
    if target.exists() and not overwrite:
        raise FileExistsError(target)
    mp4 = target.suffix.lower() == ".mp4"
    if mp4 and not animation.writers.is_available("ffmpeg"):
        raise RuntimeError("MP4 needs FFmpeg with libx264 on PATH. Use .html for a short preview.")
    target.parent.mkdir(parents=True, exist_ok=True)
    # Publish only a complete file, including when overwriting an earlier movie.
    with TemporaryDirectory(dir=target.parent) as tmp, make_animation() as anim:
        output = Path(tmp) / target.name
        if mp4:
            writer = animation.FFMpegWriter(fps=fps, codec="libx264",
                extra_args=["-pix_fmt", "yuv420p", "-crf", "18"])
            anim.save(str(output), writer=writer, dpi=dpi)
        else:
            output.write_text(anim.to_jshtml(fps=fps), encoding="utf-8")
        output.replace(target)
    return target
