"""Check an upstream Django release against CVE-2026-124827."""

import argparse
import ast
import os
import re
import tokenize
from importlib import metadata
from pathlib import Path


CVE = "CVE-2026-124827"
ADVISORY = "https://www.djangoproject.com/weblog/2026/dec/02/security-releases/"
FIXED_PATCH = {(5, 2): 20, (6, 0): 11, (6, 1): 4}
STABLE_VERSION = re.compile(r"([0-9]{1,9})\.([0-9]{1,9})(?:\.([0-9]{1,9}))?")
SKIP_DIRS = {"__pycache__", "build", "dist", "node_modules", "site-packages", "venv"}


def version_status(version):
    match = STABLE_VERSION.fullmatch(version)
    if match is None:
        return 2, f"UNKNOWN. Django {version!r} is outside the checker’s stable upstream version format."

    major, minor, patch = (int(part or "0") for part in match.groups())
    first_fixed_patch = FIXED_PATCH.get((major, minor))
    if first_fixed_patch is None:
        return 2, f"UNKNOWN. Django {major}.{minor} is outside the advisory’s three stable release series."

    fix = f"{major}.{minor}.{first_fixed_patch}"
    if patch < first_fixed_patch:
        return 1, f"AFFECTED VERSION. Django {version}. Upgrade to {fix} or later in a supported series."
    return 0, f"FIXED. Django {version} meets the {fix} minimum for this series."


def raster_references(project):
    """Collect source references and paths that could not be read or parsed."""
    references = []
    unreadable = []
    for folder, directories, filenames in os.walk(project, onerror=unreadable.append):
        root = Path(folder)
        directories[:] = sorted(
            name for name in directories
            if name not in SKIP_DIRS and not name.startswith(".")
            and not (root / name).is_symlink()
            and not (root / name / "pyvenv.cfg").is_file()
        )
        for name in sorted(filenames):
            path = root / name
            if path.suffix != ".py" or path.is_symlink() or not path.is_file():
                continue
            relative_path = path.relative_to(project)
            try:
                with tokenize.open(path) as source:
                    tree = ast.parse(source.read(), filename=str(relative_path))
            except (OSError, SyntaxError, UnicodeError) as error:
                unreadable.append(f"{relative_path} ({error})")
                continue

            lines = set()
            for node in ast.walk(tree):
                identifier = None
                if isinstance(node, ast.Name):
                    identifier = node.id
                elif isinstance(node, ast.Attribute):
                    identifier = node.attr
                elif isinstance(node, ast.alias):
                    identifier = node.name.rsplit(".", 1)[-1]
                if identifier == "RasterField":
                    lines.add(node.lineno)
            references.extend(f"{relative_path}:{line}" for line in sorted(lines))
    return references, unreadable


def main(argv=None):
    parser = argparse.ArgumentParser(description=f"Check Django for Django4Shell ({CVE}).")
    parser.add_argument("--django-version", help="Exact upstream version from a deployment or lockfile.")
    parser.add_argument("--project", type=Path, help="Local source directory to review for RasterField references.")
    args = parser.parse_args(argv)
    if args.project is not None and not args.project.is_dir():
        parser.error("--project must point to a local directory")

    version = args.django_version
    if version is None:
        try:
            version = metadata.version("Django")
        except metadata.PackageNotFoundError:
            print(f"{CVE} | UNKNOWN. Django metadata is missing. Use the deployment’s Python or pass --django-version.")
    status = 2
    if version is not None:
        status, result = version_status(version)
        print(f"{CVE} | {result}")
    print(f"Django advisory: {ADVISORY}")

    if args.project is not None:
        references, unreadable = raster_references(args.project)
        if references:
            print("Review these RasterField references for user-controlled input:")
            for reference in references:
                print(f"  {reference}")
        else:
            print("No RasterField references found in the Python files read.")
        for error in unreadable:
            print(f"Source review incomplete. Could not read or parse {error}")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
