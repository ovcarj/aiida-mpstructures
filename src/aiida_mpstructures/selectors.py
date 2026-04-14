"""Selection logic — pure Python, no HTTP, no AiiDA.

All functions are deterministic and stateless.
"""

from __future__ import annotations

from typing import Any


class SelectorError(Exception):
    """Base class for selector errors."""


class NoCandidatesError(SelectorError):
    """Raised when the candidate list is empty."""


class MissingFieldError(SelectorError):
    """Raised when a required field is absent or None on a candidate."""


def select_lowest_energy_above_hull(
    candidates: list[dict[str, Any]],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Select the candidate with the lowest ``energy_above_hull``.

    Parameters
    ----------
    candidates:
        Non-empty list of candidate dicts.  Each must contain at least
        ``energy_above_hull`` (float) and ``material_id`` (str).

    Returns
    -------
    selected:
        The chosen candidate dict.
    ranked:
        All candidates sorted ascending by (energy_above_hull, material_id).

    Raises
    ------
    NoCandidatesError
        If *candidates* is empty.
    MissingFieldError
        If any candidate is missing ``energy_above_hull`` or ``material_id``.
    """
    if not candidates:
        raise NoCandidatesError("Candidate list is empty.")

    for i, c in enumerate(candidates):
        if c.get("energy_above_hull") is None:
            raise MissingFieldError(
                f"Candidate {i} is missing 'energy_above_hull'."
            )
        if c.get("material_id") is None:
            raise MissingFieldError(
                f"Candidate {i} is missing 'material_id'."
            )

    ranked = sorted(
        candidates,
        key=lambda c: (float(c["energy_above_hull"]), str(c["material_id"])),
    )
    return ranked[0], ranked
