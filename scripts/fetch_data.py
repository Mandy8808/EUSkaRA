"""Check or fetch selected EUSkaRA inputs from a Git checkout, using only the standard library."""
import argparse
import csv
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
PROFILES = "profiles/*.npz"
ANALYSIS = "notebooks/analysis/0*.ipynb"
TEMPLATES = "notebooks/simulations/*/*.ipynb"
GROUPS = {
    "workflow": ("notebooks/workflows/00_complete_scientific_workflow.ipynb",),
    "profiles": (PROFILES,),
    "soliton": ("profiles/profiles_const_lam_0_n_0_1.npz",
                "notebooks/simulations/scalar/soliton_lambda_0.ipynb"),
    "analysis": (ANALYSIS,),
    "tests": (PROFILES, ANALYSIS, TEMPLATES, "notebooks/spectral/*.ipynb",
              "notebooks/gravity_boundary_study/0[1-4]*.ipynb",
              "notebooks/analysis/legacy/soliton_frequency.ipynb",
              "notebooks/momentum_study/*.ipynb"),
    "archive": (TEMPLATES, "notebooks/simulations/legacy/*/*.ipynb",
                "notebooks/frontal_collisions/*.ipynb"),
    "notebooks": (PROFILES, "notebooks/workflows/*.ipynb", "notebooks/didactics/*.ipynb",
                  "notebooks/backgrounds/*.ipynb", "notebooks/spectral/*.ipynb",
                  "notebooks/angular_momentum_study/*.ipynb"),
}


def pointer_size(path):
    """Return original bytes for a standard LFS pointer. Never parse binary payloads."""
    if path.stat().st_size > 1024:
        return None
    content = path.read_bytes()
    if not content.startswith(b"version https://git-lfs.github.com/spec/v1"):
        return None
    match = re.fullmatch(rb"version https://git-lfs\.github\.com/spec/v1\r?\n"
                         rb"oid sha256:[0-9a-f]{64}\r?\nsize ([0-9]+)\s*", content)
    if not match:
        raise ValueError(f"Malformed Git LFS pointer: {path}")
    return int(match[1])


def inputs(root, groups, campaign=None):
    """Limit downloads to tracked paths, including at most one named historical run."""
    patterns = {pattern for group in groups for pattern in GROUPS[group]}
    if campaign is not None:
        with (root / "runs/catalog.csv").open(newline="", encoding="utf-8") as file:
            names = {row["directory"] for row in csv.DictReader(file)}
        if campaign not in names or not re.fullmatch(r"[a-zA-Z0-9_-]+", campaign):
            raise ValueError("Choose a directory from runs/catalog.csv: " + ", ".join(sorted(names)))
        patterns.add(f"runs/{campaign}/*.npz")
    if not patterns:
        raise ValueError("Choose at least one group or --campaign DIRECTORY")
    raw = subprocess.check_output(
        ["git", "ls-files", "-z", "--", *(":(glob)" + p for p in sorted(patterns))],
        cwd=root,
    )
    paths = [root / name for name in raw.decode().split("\0") if name]
    if not paths or (campaign and not any(p.parent == root / "runs" / campaign for p in paths)):
        raise ValueError("No matching tracked inputs. Check the checkout and campaign name.")
    return paths


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("groups", nargs="*", metavar="GROUP",
                        help="One or more of " + ", ".join(GROUPS))
    parser.add_argument("--campaign", metavar="DIRECTORY", help="Directory from runs/catalog.csv")
    parser.add_argument("--check", action="store_true", help="Report pending inputs without downloading")
    args = parser.parse_args(argv)
    for group in args.groups:
        if group not in GROUPS:
            parser.error(f"Unknown group {group!r}. Choose from {', '.join(GROUPS)}")
    try:
        paths = inputs(ROOT, args.groups, args.campaign)
        pending = {p.relative_to(ROOT).as_posix(): size for p in paths
                   if (size := pointer_size(p)) is not None}
        print(f"{len(paths)} tracked inputs, {len(pending)} Git LFS pointers "
              f"({sum(pending.values()) / 2**20:.2f} MiB of data).", flush=True)
        if not pending:
            return 0
        if args.check:
            print("Run the same command without --check to fetch the pending inputs.")
            return 1
        if any(not re.fullmatch(r"[a-zA-Z0-9_./-]+", path) for path in pending):
            raise ValueError("Expected literal input filenames without Git LFS pattern characters")
        subprocess.run(["git", "lfs", "pull", "--include=" + ",".join(pending), "--exclude="],
                       cwd=ROOT, check=True)
        for path in pending:
            if pointer_size(ROOT / path) is not None:
                raise ValueError(f"Still a Git LFS pointer after pull: {path}")
        print("Selected inputs are available.")
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"Cannot prepare inputs: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
