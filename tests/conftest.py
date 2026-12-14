"""Isolated working directories for tests that rebuild historical artifacts."""

from pathlib import Path
import shutil

import pytest


@pytest.fixture
def archive_workspace(tmp_path, monkeypatch):
    """Supply frozen inputs, never the developer's credentials or output paths."""
    root = Path(__file__).resolve().parents[1]
    work = tmp_path / "workspace"
    base = Path("experiments/provider_aware_research")
    for folder in (
        "data_inputs/gaprev_mini_panel_databento_intraday_probe_20260521",
        "dollarbar_transform_preregistration_20260521",
        "execution_outputs/XMOM-EARNINGS-SINGLE-PROBE-001",
    ):
        shutil.copytree(root / base / folder, work / base / folder)
    for variable in ("INTRINIO_API_KEY", "NASDAQ_DATA_LINK_API_KEY", "QUANDL_API_KEY", "ESTIMIZE_API_KEY"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.chdir(work)
    return work
