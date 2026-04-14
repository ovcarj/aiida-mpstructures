"""Materials Project API client layer.

Returns plain Python data only — no AiiDA types, no selection logic.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


class MPClientError(Exception):
    """Raised for any error originating in the client layer."""


class MPAuthError(MPClientError):
    """Raised when the API key is missing or invalid."""


class MPQueryError(MPClientError):
    """Raised when the API call fails for a network / server reason."""


# Fields fetched from the Materials Project API
_FIELDS = ["material_id", "formula_pretty", "energy_above_hull", "structure"]


def fetch_candidates(formula: str, api_key: str) -> list[dict[str, Any]]:
    """Query the Materials Project for all materials matching *formula*.

    Parameters
    ----------
    formula:
        Chemical formula to search, e.g. ``"InAs"`` or ``"GaAs"``.
    api_key:
        Materials Project API key.

    Returns
    -------
    list[dict]
        Each dict has keys: ``material_id``, ``formula_pretty``,
        ``energy_above_hull``, ``structure`` (a :class:`pymatgen.core.Structure`).

    Raises
    ------
    MPAuthError
        If the API key is missing or rejected.
    MPQueryError
        If the query fails for any other reason.
    """
    if not api_key:
        raise MPAuthError("API key must not be empty.")

    try:
        from mp_api.client import MPRester
    except ImportError as exc:
        raise MPClientError(
            "mp-api is not installed. Run: pip install mp-api"
        ) from exc

    logger.debug("Querying Materials Project for formula=%r", formula)

    try:
        with MPRester(api_key) as mpr:
            docs = mpr.materials.summary.search(
                formula=formula,
                fields=_FIELDS,
            )
    except Exception as exc:
        # Classify auth errors vs. generic query errors
        exc_str = str(exc).lower()
        if "api key" in exc_str or "unauthorized" in exc_str or "401" in exc_str:
            raise MPAuthError(f"Authentication failed: {exc}") from exc
        raise MPQueryError(f"Materials Project query failed: {exc}") from exc

    candidates = []
    for doc in docs:
        try:
            candidates.append(
                {
                    "material_id": str(doc.material_id),
                    "formula_pretty": str(doc.formula_pretty),
                    "energy_above_hull": float(doc.energy_above_hull),
                    "structure": doc.structure,  # pymatgen Structure
                }
            )
        except (AttributeError, TypeError, ValueError) as exc:
            logger.warning("Skipping malformed document: %s", exc)

    logger.debug("Found %d candidate(s) for formula=%r", len(candidates), formula)
    return candidates
