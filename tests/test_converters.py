"""Unit tests for the converter layer."""

from __future__ import annotations

import pytest


# ---------------------------------------------------------------------------
# build_selection_metadata
# ---------------------------------------------------------------------------

def test_build_selection_metadata_keys():
    from aiida_mpstructures.converters import build_selection_metadata

    selected = {"material_id": "mp-20305", "energy_above_hull": 0.0, "formula_pretty": "InAs"}
    ranked = [selected, {"material_id": "mp-99", "energy_above_hull": 0.05, "formula_pretty": "InAs"}]

    meta = build_selection_metadata(selected, ranked, "InAs")

    assert meta["formula"] == "InAs"
    assert meta["policy"] == "min_energy_above_hull"
    assert meta["selected_material_id"] == "mp-20305"
    assert meta["selected_energy_above_hull"] == 0.0
    assert meta["n_candidates"] == 2
    assert len(meta["ranking"]) == 2
    assert meta["ranking"][0]["rank"] == 1
    assert "timestamp" in meta


def test_build_selection_metadata_custom_policy():
    from aiida_mpstructures.converters import build_selection_metadata

    selected = {"material_id": "mp-1", "energy_above_hull": 0.0, "formula_pretty": "X"}
    meta = build_selection_metadata(selected, [selected], "X", policy="custom_policy")
    assert meta["policy"] == "custom_policy"


# ---------------------------------------------------------------------------
# build_all_candidates_dict
# ---------------------------------------------------------------------------

def test_build_all_candidates_dict():
    from aiida_mpstructures.converters import build_all_candidates_dict

    ranked = [
        {"material_id": "mp-1", "formula_pretty": "InAs", "energy_above_hull": 0.0, "structure": object()},
        {"material_id": "mp-2", "formula_pretty": "InAs", "energy_above_hull": 0.05, "structure": object()},
    ]

    result = build_all_candidates_dict(ranked)
    assert "candidates" in result
    assert len(result["candidates"]) == 2
    # structure objects must NOT appear in the dict
    for c in result["candidates"]:
        assert "structure" not in c
    assert result["candidates"][0]["material_id"] == "mp-1"


# ---------------------------------------------------------------------------
# structure_to_structuredata — requires AiiDA environment
# ---------------------------------------------------------------------------

def test_structure_to_structuredata(aiida_profile_clean):
    """Requires a live (test) AiiDA profile."""
    from pymatgen.core import Lattice, Structure

    from aiida_mpstructures.converters import structure_to_structuredata
    from aiida.orm import StructureData

    lattice = Lattice.cubic(5.87)
    pmg = Structure(lattice, ["In", "As"], [[0, 0, 0], [0.25, 0.25, 0.25]])

    sd = structure_to_structuredata(pmg)
    assert isinstance(sd, StructureData)
    # Basic sanity: two sites
    assert len(sd.sites) == 2
