"""Execute the complete Python example in each pipeline guide, without copies."""

from pathlib import Path
import argparse
import os
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
GUIDES = ("backgrounds", "spectral", "evolution")
PYTHON_FENCE = re.compile(r"^```python\s*\n(.*?)^```\s*$", re.MULTILINE | re.DOTALL)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--language', choices=('en', 'es', 'all'), default='all',
                        help='Guide edition to execute (default: both).')
    args = parser.parse_args()
    languages = ('en', 'es') if args.language == 'all' else (args.language,)
    env = dict(os.environ, MPLBACKEND="Agg")
    for language, name in ((language, name) for language in languages for name in GUIDES):
        directory = ROOT / 'docs' / ('es' if language == 'es' else '')
        path = directory / "code-guide" / f"{name}.md"
        examples = PYTHON_FENCE.findall(path.read_text(encoding="utf-8"))
        if len(examples) != 1:
            raise ValueError(f"{path}: expected exactly one complete Python example")
        print(f"Running {path.relative_to(ROOT)}", flush=True)
        # Separate interpreters prevent one example's imports/settings from
        # making another pass accidentally. Tracebacks identify the source page.
        source = "exec(compile(" + repr(examples[0]) + ", " + repr(str(path)) + ", 'exec'))"
        result = subprocess.run([sys.executable, "-c", source], cwd=ROOT,
                                env=env, timeout=120, check=False)
        if result.returncode:
            return result.returncode
    print(f"All {len(languages)*len(GUIDES)} code-guide examples passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
