"""AiiDA calcfunction: fetch the lowest-energy-above-hull structure from MP.

All provenance is tracked automatically by AiiDA via the calcfunction decorator.
"""

from __future__ import annotations

from aiida.engine import calcfunction
from aiida.orm import Dict, Str, StructureData

from aiida_mpstructures.client import MPClientError, fetch_candidates
from aiida_mpstructures.converters import (
    build_all_candidates_dict,
    build_selection_metadata,
    structure_to_structuredata,
)
from aiida_mpstructures.selectors import (
    NoCandidatesError,
    select_lowest_energy_above_hull,
)


@calcfunction
def fetch_lowest_ehull_structure(
    formula: Str,
    api_key: Str,
) -> dict:
    """Fetch the Materials Project structure with the lowest energy above hull.

    This function is an AiiDA *calcfunction*, so all inputs and outputs are
    stored in the provenance graph automatically.

    Parameters
    ----------
    formula:
        AiiDA ``Str`` node holding the chemical formula (e.g. ``"InAs"``).
    api_key:
        AiiDA ``Str`` node holding the Materials Project API key.

    Returns
    -------
    dict
        Mapping of output port names to AiiDA data nodes:
        - ``structure``: :class:`~aiida.orm.StructureData`
        - ``selection_metadata``: :class:`~aiida.orm.Dict`
        - ``all_candidates``: :class:`~aiida.orm.Dict`

    Raises
    ------
    ValueError
        If no candidates are found or the API call fails.
    """
    formula_str = formula.value
    api_key_str = api_key.value

    # 1. Fetch from Materials Project
    try:
        candidates = fetch_candidates(formula_str, api_key_str)
    except MPClientError as exc:
        raise ValueError(f"Materials Project query failed: {exc}") from exc

    # 2. Select best candidate
    try:
        selected, ranked = select_lowest_energy_above_hull(candidates)
    except NoCandidatesError as exc:
        raise ValueError(f"No candidates found for formula '{formula_str}'.") from exc

    # 3. Convert and build outputs
    structure_data = structure_to_structuredata(selected["structure"])
    metadata = build_selection_metadata(selected, ranked, formula_str)
    all_candidates = build_all_candidates_dict(ranked)

    return {
        "structure": structure_data,
        "selection_metadata": Dict(metadata),
        "all_candidates": Dict(all_candidates),
    }
