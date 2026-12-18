"""Project rules enforced as code (docs/ci_plan.md). Standard library only.

Runs in CI (the ``rules`` job) and as a pre-commit hook. It checks what git tracks (the index),
so a file that is staged but not yet committed is checked too.

Rules:
    1. No data files in git.
    2. No tracked file over 1 MB (except an explicit allowlist).
    3. No hard-coded special cases (literal event/mission/case IDs) in ``src/``.
    4. No held-out access outside the two files allowed to touch it.
    5. Notebooks ran top to bottom, without errors.
(Rule 6, lockfile in sync, is the separate ``lock`` CI job: it needs uv.)

Usage:
    python tools/check_rules.py [--root PATH]

Exit code 0 when every rule passes, 1 otherwise. Each violation names the file (and line, where
there is one) and the rule it breaks.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

# --- Rule settings -------------------------------------------------------------------------------

DATA_EXTENSIONS = frozenset(
    {".csv", ".parquet", ".feather", ".h5", ".npz", ".pkl", ".zip", ".tle", ".omm"}
)
DATA_DIRS = ("data/", "results/")
DATA_DIR_EXCEPTIONS = ("results/reference/",)
FIXTURE_DIR = "tests/fixtures/"

MAX_FILE_BYTES = 1_000_000
LARGE_FILE_ALLOWLIST: frozenset[str] = frozenset()

ID_NAMES = r"(?:event_id|mission_id|case_id)"
LITERAL = r"""(?:-?\d|['"])"""
SPECIAL_CASE_PATTERNS = (
    # event_id == 12, mission_id != "a"
    re.compile(rf"\b{ID_NAMES}\b\s*(?:==|!=)\s*{LITERAL}"),
    # 12 == event_id
    re.compile(rf"""(?:\d|['"])\s*(?:==|!=)\s*\b{ID_NAMES}\b"""),
    # event_id in (1, 2), mission_id not in ["a"]
    re.compile(rf"\b{ID_NAMES}\b\s+(?:not\s+)?in\s*[\[\(\{{]\s*{LITERAL}"),
    # df["event_id"].isin([1, 2])
    re.compile(rf"\.isin\(\s*[\[\(\{{]\s*{LITERAL}"),
)

# Names that identify held-out data. Phase 2 must use these split names (or update this list).
HELDOUT_MARKERS = ("test_data.csv", "heldout_official", "heldout_missions")
HELDOUT_ALLOWED = frozenset(
    {
        "scripts/heldout_run.py",
        "src/conjopt/data/splits.py",
        "tools/check_rules.py",  # defines the markers
    }
)
CODE_EXTENSIONS = frozenset(
    {".py", ".ipynb", ".yml", ".yaml", ".toml", ".cfg", ".ini", ".sh", ".ps1"}
)


@dataclass(frozen=True)
class Violation:
    """One broken rule in one file."""

    rule: str
    path: str
    message: str
    line: int | None = None

    def __str__(self) -> str:
        where = f"{self.path}:{self.line}" if self.line is not None else self.path
        return f"[{self.rule}] {where}: {self.message}"


# --- Reading what git tracks ---------------------------------------------------------------------


def tracked_files(root: Path) -> dict[str, int]:
    """Return {path: size in bytes} for every file in the git index under ``root``.

    Sizes come from the indexed blobs, so they reflect what would be committed.
    """
    listing = subprocess.run(
        ["git", "ls-files", "-s", "-z"], cwd=root, capture_output=True, check=True
    ).stdout.decode("utf-8")
    entries: list[tuple[str, str]] = []
    for record in filter(None, listing.split("\0")):
        meta, path = record.split("\t", 1)
        mode, blob, _stage = meta.split()
        if mode == "160000":  # submodule
            continue
        entries.append((path, blob))
    if not entries:
        return {}
    batch = subprocess.run(
        ["git", "cat-file", "--batch-check=%(objectsize)"],
        cwd=root,
        input="\n".join(blob for _, blob in entries).encode(),
        capture_output=True,
        check=True,
    ).stdout.decode()
    sizes = [int(s) for s in batch.split()]
    return {path: size for (path, _), size in zip(entries, sizes, strict=True)}


def read_text(root: Path, path: str) -> str | None:
    """Read a tracked file from the working tree; None if missing or not UTF-8 text."""
    try:
        return (root / path).read_text(encoding="utf-8")
    except (FileNotFoundError, UnicodeDecodeError):
        return None


# --- Rules ---------------------------------------------------------------------------------------


def check_no_data_files(files: dict[str, int]) -> list[Violation]:
    """Rule 1: nothing under data/ or results/ (except results/reference/), no data extensions."""
    found = []
    for path in files:
        in_data_dir = path.startswith(DATA_DIRS) and not path.startswith(DATA_DIR_EXCEPTIONS)
        if in_data_dir:
            found.append(Violation("no-data", path, "files under data/ or results/ stay local"))
        elif PurePosixPath(path).suffix.lower() in DATA_EXTENSIONS and not path.startswith(
            FIXTURE_DIR
        ):
            found.append(
                Violation("no-data", path, "data file type outside tests/fixtures/ is not allowed")
            )
    return found


def check_no_large_files(files: dict[str, int]) -> list[Violation]:
    """Rule 2: no tracked file over 1 MB unless allowlisted."""
    return [
        Violation("no-large-files", path, f"{size:,} bytes is over the {MAX_FILE_BYTES:,} limit")
        for path, size in files.items()
        if size > MAX_FILE_BYTES and path not in LARGE_FILE_ALLOWLIST
    ]


def check_no_special_cases(root: Path, files: dict[str, int]) -> list[Violation]:
    """Rule 3: no comparisons against literal event/mission/case IDs in src/."""
    found = []
    for path in files:
        if not (path.startswith("src/") and path.endswith(".py")):
            continue
        text = read_text(root, path)
        if text is None:
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            code = line.split("#", 1)[0]
            if any(pattern.search(code) for pattern in SPECIAL_CASE_PATTERNS):
                found.append(
                    Violation(
                        "no-special-cases",
                        path,
                        f"hard-coded ID comparison: {line.strip()}",
                        number,
                    )
                )
    return found


def check_no_heldout_access(root: Path, files: dict[str, int]) -> list[Violation]:
    """Rule 4: only the allowed files may name the held-out data."""
    found = []
    for path in files:
        if path in HELDOUT_ALLOWED or PurePosixPath(path).suffix.lower() not in CODE_EXTENSIONS:
            continue
        text = read_text(root, path)
        if text is None:
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            for marker in HELDOUT_MARKERS:
                if marker in line:
                    found.append(
                        Violation(
                            "no-heldout-access",
                            path,
                            f"names held-out data ({marker!r}); only "
                            + ", ".join(sorted(HELDOUT_ALLOWED - {"tools/check_rules.py"}))
                            + " may",
                            number,
                        )
                    )
    return found


def check_notebooks_ran_in_order(root: Path, files: dict[str, int]) -> list[Violation]:
    """Rule 5: code cells executed 1..n in order, and no error outputs."""
    found = []
    for path in files:
        if not path.endswith(".ipynb"):
            continue
        text = read_text(root, path)
        try:
            notebook = json.loads(text) if text is not None else None
        except json.JSONDecodeError:
            notebook = None
        if not isinstance(notebook, dict):
            found.append(Violation("notebook-order", path, "not a readable notebook"))
            continue
        code_cells = [
            cell
            for cell in notebook.get("cells", [])
            if cell.get("cell_type") == "code" and "".join(cell.get("source", [])).strip()
        ]
        counts = [cell.get("execution_count") for cell in code_cells]
        expected = list(range(1, len(code_cells) + 1))
        if counts != expected:
            found.append(
                Violation(
                    "notebook-order",
                    path,
                    f"execution counts {counts} are not {expected}; restart and run all",
                )
            )
        for index, cell in enumerate(code_cells, start=1):
            if any(out.get("output_type") == "error" for out in cell.get("outputs", [])):
                found.append(
                    Violation("notebook-order", path, f"code cell {index} has an error output")
                )
    return found


def run_all(root: Path) -> list[Violation]:
    """Run every rule against the git index under ``root``."""
    files = tracked_files(root)
    return [
        *check_no_data_files(files),
        *check_no_large_files(files),
        *check_no_special_cases(root, files),
        *check_no_heldout_access(root, files),
        *check_notebooks_ran_in_order(root, files),
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the project rules (docs/ci_plan.md).")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="repository root")
    args = parser.parse_args(argv)

    violations = run_all(args.root)
    for violation in violations:
        print(violation)
    if violations:
        print(f"\n{len(violations)} rule violation(s). See docs/ci_plan.md.")
        return 1
    print("All project rules pass.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
