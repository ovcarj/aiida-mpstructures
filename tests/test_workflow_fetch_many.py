"""Workflow-level tests for FetchMpStructuresWorkChain (batch)."""

from __future__ import annotations

import pytest
from aiida.orm import Dict, List, Str, StructureData


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _make_structure_data():
    from pymatgen.core import Lattice, Structure
    from aiida_mpstructures.converters import structure_to_structuredata

    lattice = Lattice.cubic(5.87)
    pmg = Structure(lattice, ["In", "As"], [[0, 0, 0], [0.25, 0.25, 0.25]])
    return structure_to_structuredata(pmg)


def _good_outputs(mid="mp-20305", formula="InAs"):
    structure = _make_structure_data()
    meta = Dict({
        "formula": formula,
        "policy": "min_energy_above_hull",
        "selected_material_id": mid,
        "selected_energy_above_hull": 0.0,
        "n_candidates": 1,
        "ranking": [],
        "timestamp": "2026-01-01T00:00:00Z",
    })
    all_cands = Dict({"candidates": []})
    return {"structure": structure, "selection_metadata": meta, "all_candidates": all_cands}


# ---------------------------------------------------------------------------
# tests
# ---------------------------------------------------------------------------

def test_batch_all_success(aiida_profile_clean, mocker):
    """All formulas succeed; results dict has ok=True entries."""
    from aiida.engine import run_get_node
    from aiida_mpstructures.workflows.fetch_many import FetchMpStructuresWorkChain

    call_count = {"n": 0}
    formulas = ["InAs", "GaAs"]

    def fake_child(**kwargs):
        formula_val = kwargs["formula"].value
        return _good_outputs(formula=formula_val)

    mocker.patch(
        "aiida_mpstructures.workflows.fetch_many.FetchMpStructureWorkChain",
        side_effect=fake_child,
    )

    result, node = run_get_node(
        FetchMpStructuresWorkChain,
        formulas=List(formulas),
        api_key=Str("fake-key"),
    )

    assert node.is_finished_ok
    summary = result["results"].get_dict()
    for f in formulas:
        assert summary[f]["ok"] is True


def test_batch_partial_failure_continues(aiida_profile_clean, mocker):
    """One success + one failure → not ALL_FAILED; results record both."""
    from aiida.engine import run_get_node
    from aiida_mpstructures.workflows.fetch_many import FetchMpStructuresWorkChain

    good_outputs = _good_outputs(formula="InAs")

    call_idx = {"n": 0}

    def fake_child(**kwargs):
        call_idx["n"] += 1
        if call_idx["n"] == 1:
            return good_outputs
        raise ValueError("No candidates found for formula 'BadFormula'.")

    mocker.patch(
        "aiida_mpstructures.workflows.fetch_many.FetchMpStructureWorkChain",
        side_effect=fake_child,
    )

    result, node = run_get_node(
        FetchMpStructuresWorkChain,
        formulas=List(["InAs", "BadFormula"]),
        api_key=Str("fake-key"),
    )

    summary = result["results"].get_dict()
    assert summary["InAs"]["ok"] is True
    assert summary["BadFormula"]["ok"] is False
    # Not ALL_FAILED (exit 410) because one succeeded
    assert node.exit_status != 410


def test_batch_all_fail_returns_410(aiida_profile_clean, mocker):
    """All formulas fail → exit code 410 ALL_FAILED."""
    from aiida.engine import run_get_node
    from aiida_mpstructures.workflows.fetch_many import FetchMpStructuresWorkChain

    mocker.patch(
        "aiida_mpstructures.workflows.fetch_many.FetchMpStructureWorkChain",
        side_effect=ValueError("fail"),
    )

    _, node = run_get_node(
        FetchMpStructuresWorkChain,
        formulas=List(["BadA", "BadB"]),
        api_key=Str("fake-key"),
    )

    assert node.exit_status == 410
