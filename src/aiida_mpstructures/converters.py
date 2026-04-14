"""Converters — pymatgen ↔ AiiDA types.

No API calls.  Minimal logic; no selection.
"""

from __future__ import annotations

import datetime
from typing import Any


def structure_to_structuredata(pmg_structure: Any):
    """Convert a pymatgen :class:`~pymatgen.core.Structure` to AiiDA ``StructureData``.

    Parameters
    ----------
    pmg_structure:
        A :class:`pymatgen.core.Structure` instance.

    Returns
    -------
    aiida.orm.StructureData
    """
    from aiida.orm import StructureData

    return StructureData(pymatgen=pmg_structure)


def build_selection_metadata(
    selected: dict[str, Any],
    ranked: list[dict[str, Any]],
    formula: str,
    policy: str = "min_energy_above_hull",
) -> dict[str, Any]:
    """Build the provenance metadata dictionary.

    Parameters
    ----------
    selected:
        The winning candidate dict (plain Python).
    ranked:
        All candidates, sorted ascending.
    formula:
        Input formula string.
    policy:
        Selection policy name stored for reproducibility.

    Returns
    -------
    dict
        Serialisable dict suitable for ``aiida.orm.Dict``.
    """
    return {
        "formula": formula,
        "policy": policy,
        "selected_material_id": selected["material_id"],
        "selected_energy_above_hull": selected["energy_above_hull"],
        "n_candidates": len(ranked),
        "ranking": [
            {
                "rank": i + 1,
                "material_id": c["material_id"],
                "formula_pretty": c["formula_pretty"],
                "energy_above_hull": c["energy_above_hull"],
            }
            for i, c in enumerate(ranked)
        ],
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
    }


def build_all_candidates_dict(
    ranked: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build a serialisable dict of all candidates (without structure objects).

    Parameters
    ----------
    ranked:
        All candidates, sorted ascending by energy_above_hull.

    Returns
    -------
    dict
        Suitable for ``aiida.orm.Dict``.
    """
    return {
        "candidates": [
            {
                "material_id": c["material_id"],
                "formula_pretty": c["formula_pretty"],
                "energy_above_hull": c["energy_above_hull"],
            }
            for c in ranked
        ]
    }
