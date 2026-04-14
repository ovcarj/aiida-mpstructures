"""Workflow-level tests for FetchMpStructureWorkChain."""

from __future__ import annotations

import pytest
from unittest.mock import MagicMock, patch

from aiida.orm import Dict, Str, StructureData


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _make_structure_data():
    """Return a minimal AiiDA StructureData (zinc-blende InAs)."""
    from pymatgen.core import Lattice, Structure

    lattice = Lattice.cubic(5.87)
    pmg = Structure(lattice, ["In", "As"], [[0, 0, 0], [0.25, 0.25, 0.25]])

    from aiida_mpstructures.converters import structure_to_structuredata
    return structure_to_structuredata(pmg)


# ---------------------------------------------------------------------------
# tests
# ---------------------------------------------------------------------------

def test_fetch_one_success(aiida_profile_clean, mocker):
    """Happy-path: calcfunction returns valid outputs."""
    from aiida.engine import run_get_node
    from aiida_mpstructures.workflows.fetch_one import FetchMpStructureWorkChain

    structure = _make_structure_data()
    meta = Dict({
        "formula": "InAs",
        "policy": "min_energy_above_hull",
        "selected_material_id": "mp-20305",
        "selected_energy_above_hull": 0.0,
        "n_candidates": 1,
        "ranking": [{"rank": 1, "material_id": "mp-20305", "formula_pretty": "InAs", "energy_above_hull": 0.0}],
        "timestamp": "2026-01-01T00:00:00Z",
    })
    all_cands = Dict({"candidates": [{"material_id": "mp-20305", "formula_pretty": "InAs", "energy_above_hull": 0.0}]})

    fake_calc_result = {
        "structure": structure,
        "selection_metadata": meta,
        "all_candidates": all_cands,
    }

    mocker.patch(
        "aiida_mpstructures.workflows.fetch_one.fetch_lowest_ehull_structure",
        return_value=fake_calc_result,
    )

    result, node = run_get_node(
        FetchMpStructureWorkChain,
        formula=Str("InAs"),
        api_key=Str("fake-key"),
    )

    assert node.is_finished_ok
    assert isinstance(result["structure"], StructureData)
    assert result["selection_metadata"]["selected_material_id"] == "mp-20305"


def test_fetch_one_no_candidates_exit_code(aiida_profile_clean, mocker):
    """When calcfunction raises ValueError('No candidates'), WorkChain should exit 400."""
    from aiida.engine import run_get_node
    from aiida_mpstructures.workflows.fetch_one import FetchMpStructureWorkChain

    mocker.patch(
        "aiida_mpstructures.workflows.fetch_one.fetch_lowest_ehull_structure",
        side_effect=ValueError("No candidates found for formula 'XYZ'."),
    )

    _, node = run_get_node(
        FetchMpStructureWorkChain,
        formula=Str("XYZ"),
        api_key=Str("fake-key"),
    )

    assert not node.is_finished_ok
    assert node.exit_status in (400, 402)  # NO_CANDIDATES or INVALID_RESPONSE
