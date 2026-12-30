"""Check bundled inputs or restore a campaign or historical notebooks from Zenodo or local ZIPs."""
import argparse
import csv
from pathlib import Path
import re
import subprocess
import sys
from zipfile import BadZipFile

if __package__:
    from . import campaign_archive
else:
    import campaign_archive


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
              "notebooks/momentum_study/*.ipynb"),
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
                        help="One or more of " + ", ".join(GROUPS) + ", archive (12 legacy notebooks)")
    parser.add_argument("--campaign", metavar="DIRECTORY", help="Directory from runs/catalog.csv")
    parser.add_argument("--check", action="store_true", help="Report pending inputs without downloading")
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--from-dir", type=Path, help="Directory containing <campaign>.zip or historical-notebooks.zip")
    sources.add_argument("--zenodo", action="store_true", help="Use the pinned Zenodo record")
    sources.add_argument("--record", help="Zenodo version record ID. The pinned checksums still apply.")
    args = parser.parse_args(argv)
    external = args.from_dir is not None or args.zenodo or args.record is not None
    if external and not ((args.campaign and not args.groups)
                         or (not args.campaign and args.groups == ["archive"])):
        parser.error("Choose either --campaign DIRECTORY or archive for ZIP restoration")
    for group in args.groups:
        if group not in GROUPS and group != "archive":
            parser.error(f"Unknown group {group!r}. Choose from {', '.join(GROUPS)}, archive")
    try:
        groups = list(dict.fromkeys(args.groups))
        archive_pending = 0
        if "archive" in groups:
            archive_pending = campaign_archive.restore_notebooks(
                ROOT, directory=args.from_dir, check=args.check, record=args.record)
            groups.remove("archive")
            if not groups and not args.campaign:
                return archive_pending
        manifest = ROOT / "runs/archives.json"
        campaign = args.campaign
        campaign_pending = 0
        if campaign and (external or manifest.is_file()):
            _, expected, record = campaign_archive.inventory(ROOT, campaign)
            if external or record or args.check:
                campaign_pending = campaign_archive.restore(
                    ROOT, campaign, directory=args.from_dir, check=args.check, record=args.record)
                if not groups:
                    return max(archive_pending, campaign_pending)
                campaign = None
            else:
                campaign_archive.pending_files(ROOT, expected)
        paths = inputs(ROOT, groups, campaign)
        pending = {p.relative_to(ROOT).as_posix(): size for p in paths
                   if (size := pointer_size(p)) is not None}
        print(f"{len(paths)} tracked inputs, {len(pending)} Git LFS pointers "
              f"({sum(pending.values()) / 2**20:.2f} MiB of data).", flush=True)
        if not pending:
            return max(archive_pending, campaign_pending)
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
        if campaign and manifest.is_file():
            return campaign_archive.restore(ROOT, campaign, check=True)
        print("Selected inputs are available.")
    except (OSError, ValueError, BadZipFile, subprocess.CalledProcessError) as exc:
        print(f"Cannot prepare inputs: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
