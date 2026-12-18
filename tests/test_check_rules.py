"""Tests for tools/check_rules.py: each rule passes on a clean case and fails on a broken one.

Each test builds a throwaway git repository in a temporary folder, stages files and runs the
checker on it. Held-out marker strings come from the checker itself, so this file never names
held-out data directly (rule 4 would flag it).
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("check_rules", REPO_ROOT / "tools/check_rules.py")
assert _spec is not None and _spec.loader is not None
check_rules = importlib.util.module_from_spec(_spec)
sys.modules["check_rules"] = check_rules
_spec.loader.exec_module(check_rules)


def make_repo(tmp_path: Path, files: dict[str, str | bytes]) -> Path:
    """Create a git repo in ``tmp_path`` with ``files`` written and staged."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    for rel, content in files.items():
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            target.write_bytes(content)
        else:
            target.write_text(content, encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    return tmp_path


def rules_hit(root: Path) -> list[str]:
    return [v.rule for v in check_rules.run_all(root)]


def notebook(cells: list[dict]) -> str:
    return json.dumps({"cells": cells, "metadata": {}, "nbformat": 4, "nbformat_minor": 5})


def code_cell(count: int | None, outputs: list[dict] | None = None) -> dict:
    return {
        "cell_type": "code",
        "execution_count": count,
        "source": ["x = 1\n"],
        "outputs": outputs or [],
        "metadata": {},
    }


# --- The real repository -------------------------------------------------------------------------


def test_this_repository_passes() -> None:
    assert check_rules.run_all(REPO_ROOT) == []


def test_clean_repo_passes(tmp_path: Path) -> None:
    root = make_repo(tmp_path, {"README.md": "hi", "src/pkg/mod.py": "x = 1\n"})
    assert rules_hit(root) == []
    assert check_rules.main(["--root", str(root)]) == 0


# --- Rule 1: no data files -----------------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    ["data/raw/x.txt", "results/run.json", "notes/table.csv", "src/pkg/model.pkl", "cat.TLE"],
)
def test_data_files_fail(tmp_path: Path, path: str) -> None:
    assert rules_hit(make_repo(tmp_path, {path: "a,b\n1,2\n"})) == ["no-data"]


@pytest.mark.parametrize(
    "path", ["results/reference/out.json", "tests/fixtures/tiny.csv", "src/pkg/data/__init__.py"]
)
def test_allowed_data_like_paths_pass(tmp_path: Path, path: str) -> None:
    assert rules_hit(make_repo(tmp_path, {path: "x = 1\n"})) == []


# --- Rule 2: no large files ----------------------------------------------------------------------


def test_large_file_fails(tmp_path: Path) -> None:
    root = make_repo(tmp_path, {"big.bin": b"\0" * (check_rules.MAX_FILE_BYTES + 1)})
    assert rules_hit(root) == ["no-large-files"]


def test_file_at_limit_passes(tmp_path: Path) -> None:
    root = make_repo(tmp_path, {"ok.bin": b"\0" * check_rules.MAX_FILE_BYTES})
    assert rules_hit(root) == []


# --- Rule 3: no hard-coded special cases ---------------------------------------------------------


@pytest.mark.parametrize(
    "line",
    [
        "if event_id == 1234:",
        "if mission_id != 'a':",
        "if 7 == case_id:",
        "if event_id in (1, 2):",
        "if mission_id not in ['x']:",
        "rows = df[df['event_id'].isin([1, 2])]",
    ],
)
def test_special_case_fails(tmp_path: Path, line: str) -> None:
    root = make_repo(tmp_path, {"src/pkg/mod.py": f"x = 1\n{line}\n"})
    violations = check_rules.run_all(root)
    assert [v.rule for v in violations] == ["no-special-cases"]
    assert violations[0].line == 2


@pytest.mark.parametrize(
    "line",
    [
        "if event_id == other_id:",
        "mask = df['event_id'].isin(selected_ids)",
        "x = 1  # event_id == 5 in a comment is fine",
    ],
)
def test_non_literal_comparison_passes(tmp_path: Path, line: str) -> None:
    assert rules_hit(make_repo(tmp_path, {"src/pkg/mod.py": line + "\n"})) == []


def test_special_case_outside_src_passes(tmp_path: Path) -> None:
    assert rules_hit(make_repo(tmp_path, {"tests/test_x.py": "assert event_id == 3\n"})) == []


# --- Rule 4: no held-out access ------------------------------------------------------------------


@pytest.mark.parametrize("marker", check_rules.HELDOUT_MARKERS)
def test_heldout_reference_fails(tmp_path: Path, marker: str) -> None:
    root = make_repo(tmp_path, {"src/pkg/load.py": f"PATH = {marker!r}\n"})
    assert rules_hit(root) == ["no-heldout-access"]


@pytest.mark.parametrize("allowed", ["scripts/heldout_run.py", "src/conjopt/data/splits.py"])
def test_heldout_reference_in_allowed_file_passes(tmp_path: Path, allowed: str) -> None:
    marker = check_rules.HELDOUT_MARKERS[0]
    assert rules_hit(make_repo(tmp_path, {allowed: f"PATH = {marker!r}\n"})) == []


def test_heldout_mention_in_docs_passes(tmp_path: Path) -> None:
    marker = check_rules.HELDOUT_MARKERS[0]
    assert rules_hit(make_repo(tmp_path, {"docs/plan.md": f"We never open {marker}.\n"})) == []


# --- Rule 5: notebooks ran top to bottom ---------------------------------------------------------


def test_notebook_in_order_passes(tmp_path: Path) -> None:
    nb = notebook([code_cell(1), {"cell_type": "markdown", "source": ["# t"]}, code_cell(2)])
    assert rules_hit(make_repo(tmp_path, {"notebooks/a.ipynb": nb})) == []


@pytest.mark.parametrize("counts", [[2, 1], [1, 3], [1, None]])
def test_notebook_out_of_order_fails(tmp_path: Path, counts: list[int | None]) -> None:
    nb = notebook([code_cell(c) for c in counts])
    assert rules_hit(make_repo(tmp_path, {"notebooks/a.ipynb": nb})) == ["notebook-order"]


def test_notebook_error_output_fails(tmp_path: Path) -> None:
    nb = notebook([code_cell(1, [{"output_type": "error", "ename": "E", "evalue": ""}])])
    assert rules_hit(make_repo(tmp_path, {"notebooks/a.ipynb": nb})) == ["notebook-order"]


# --- Output --------------------------------------------------------------------------------------


def test_main_reports_file_line_and_fails(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    root = make_repo(tmp_path, {"src/pkg/mod.py": "if event_id == 1:\n    pass\n"})
    assert check_rules.main(["--root", str(root)]) == 1
    assert "[no-special-cases] src/pkg/mod.py:1:" in capsys.readouterr().out
