"""Unit tests for the selector layer."""

from __future__ import annotations

import pytest

from aiida_mpstructures.selectors import (
    MissingFieldError,
    NoCandidatesError,
    select_lowest_energy_above_hull,
)


def _c(mid, ehull, formula="X"):
    return {"material_id": mid, "formula_pretty": formula, "energy_above_hull": ehull}


# ---------------------------------------------------------------------------
# basic correctness
# ---------------------------------------------------------------------------

def test_single_candidate_is_selected():
    cands = [_c("mp-1", 0.0)]
    selected, ranked = select_lowest_energy_above_hull(cands)
    assert selected["material_id"] == "mp-1"
    assert len(ranked) == 1


def test_selects_lowest_ehull():
    cands = [_c("mp-2", 0.05), _c("mp-1", 0.0), _c("mp-3", 0.1)]
    selected, ranked = select_lowest_energy_above_hull(cands)
    assert selected["material_id"] == "mp-1"
    assert selected["energy_above_hull"] == 0.0


def test_ranked_order_ascending():
    cands = [_c("mp-3", 0.1), _c("mp-1", 0.0), _c("mp-2", 0.05)]
    _, ranked = select_lowest_energy_above_hull(cands)
    ehulls = [c["energy_above_hull"] for c in ranked]
    assert ehulls == sorted(ehulls)


# ---------------------------------------------------------------------------
# tie-breaking: same energy → sort by material_id lexicographically
# ---------------------------------------------------------------------------

def test_tie_break_by_material_id():
    cands = [_c("mp-999", 0.0), _c("mp-100", 0.0), _c("mp-200", 0.0)]
    selected, ranked = select_lowest_energy_above_hull(cands)
    # lexicographic: "mp-100" < "mp-200" < "mp-999"
    assert selected["material_id"] == "mp-100"
    assert [c["material_id"] for c in ranked] == ["mp-100", "mp-200", "mp-999"]


def test_tie_break_is_deterministic():
    cands = [_c("mp-B", 0.0), _c("mp-A", 0.0)]
    s1, _ = select_lowest_energy_above_hull(cands)
    s2, _ = select_lowest_energy_above_hull(list(reversed(cands)))
    assert s1["material_id"] == s2["material_id"] == "mp-A"


# ---------------------------------------------------------------------------
# error cases
# ---------------------------------------------------------------------------

def test_empty_candidates_raises():
    with pytest.raises(NoCandidatesError):
        select_lowest_energy_above_hull([])


def test_missing_energy_raises():
    cands = [{"material_id": "mp-1", "formula_pretty": "X", "energy_above_hull": None}]
    with pytest.raises(MissingFieldError, match="energy_above_hull"):
        select_lowest_energy_above_hull(cands)


def test_missing_material_id_raises():
    cands = [{"material_id": None, "formula_pretty": "X", "energy_above_hull": 0.0}]
    with pytest.raises(MissingFieldError, match="material_id"):
        select_lowest_energy_above_hull(cands)
