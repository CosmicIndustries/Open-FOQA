"""The analyzer reads runs only from one folder, the FDLAS data folder (owner's decision on
PR #1, 2026-12-17). These tests check that nothing outside it can be opened."""
import json
from pathlib import Path

import pytest

from fdlas.__main__ import main
from fdlas.synthetic import Scenario, generate
from fdlas.telemetry import TelemetryError, data_dir, load_jsonl, resolve_in_data_dir


def _write_run(path: Path):
    path.write_text("\n".join(json.dumps(r) for r in generate(Scenario(seed=3))))


@pytest.fixture
def folders(tmp_path, monkeypatch):
    inside = tmp_path / "data"
    outside = tmp_path / "elsewhere"
    inside.mkdir()
    outside.mkdir()
    _write_run(inside / "run.jsonl")
    _write_run(outside / "run.jsonl")
    monkeypatch.setenv("FDLAS_DATA_DIR", str(inside))
    return inside, outside


def test_default_folder_is_the_addon_export_folder(monkeypatch, tmp_path):
    monkeypatch.delenv("FDLAS_DATA_DIR", raising=False)
    monkeypatch.setenv("FG_HOME", str(tmp_path))
    assert data_dir() == (tmp_path / "Export" / "fdlas").resolve()
    monkeypatch.delenv("FG_HOME")
    assert data_dir() == (Path.home() / ".fgfs" / "Export" / "fdlas").resolve()


def test_reads_inside_by_bare_name_and_full_path(folders):
    inside, _ = folders
    assert len(load_jsonl("run.jsonl")) == len(load_jsonl(inside / "run.jsonl")) > 0


@pytest.mark.parametrize("name", ["../elsewhere/run.jsonl", "ELSEWHERE_ABS"])
def test_refuses_paths_outside(folders, name):
    _, outside = folders
    if name == "ELSEWHERE_ABS":
        name = str(outside / "run.jsonl")
    with pytest.raises(TelemetryError, match="outside the FDLAS data folder"):
        load_jsonl(name)


def test_refuses_symlink_that_leaves_the_folder(folders):
    inside, outside = folders
    (inside / "link.jsonl").symlink_to(outside / "run.jsonl")
    with pytest.raises(TelemetryError, match="outside"):
        load_jsonl("link.jsonl")


def test_refuses_a_sibling_folder_with_the_same_prefix(folders, tmp_path):
    sibling = tmp_path / "data-other"
    sibling.mkdir()
    _write_run(sibling / "run.jsonl")
    with pytest.raises(TelemetryError):
        load_jsonl(sibling / "run.jsonl")


def test_history_folder_must_be_inside(folders):
    inside, outside = folders
    assert resolve_in_data_dir(".") == inside.resolve()
    with pytest.raises(TelemetryError):
        resolve_in_data_dir(outside)


def test_cli_refuses_outside_run_and_history(folders, capsys):
    inside, outside = folders
    assert main(["validate", str(outside / "run.jsonl")]) == 2
    assert "outside the FDLAS data folder" in capsys.readouterr().err
    assert main(["analyze", "run.jsonl", "--history", str(outside)]) == 2
    assert main(["analyze", "run.jsonl", "--history", "."]) == 0
    assert main(["validate", "run.jsonl"]) == 0
