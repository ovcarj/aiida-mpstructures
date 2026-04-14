"""WorkChain: fetch a single material structure from the Materials Project."""

from __future__ import annotations

from aiida.engine import WorkChain
from aiida.orm import Dict, Str, StructureData

from aiida_mpstructures.calculations.fetch_lowest_ehull import (
    fetch_lowest_ehull_structure,
)


class FetchMpStructureWorkChain(WorkChain):
    """Fetch the lowest-energy-above-hull structure for a given formula.

    Inputs
    ------
    formula : Str
        Chemical formula (e.g. ``"InAs"``).
    api_key : Str
        Materials Project API key.

    Outputs
    -------
    structure : StructureData
    selection_metadata : Dict
    all_candidates : Dict

    Exit codes
    ----------
    400 : NO_CANDIDATES
        No candidates were found for the given formula.
    401 : API_FAILURE
        The Materials Project API call failed (auth error, network, …).
    402 : INVALID_RESPONSE
        The API returned data that could not be parsed / selected.
    """

    @classmethod
    def define(cls, spec):
        super().define(spec)

        # --- inputs ---
        spec.input("formula", valid_type=Str, help="Chemical formula to query.")
        spec.input("api_key", valid_type=Str, help="Materials Project API key.")

        # --- outputs ---
        spec.output("structure", valid_type=StructureData)
        spec.output("selection_metadata", valid_type=Dict)
        spec.output("all_candidates", valid_type=Dict)

        # --- outline ---
        spec.outline(
            cls.fetch,
            cls.results,
        )

        # --- exit codes ---
        spec.exit_code(400, "NO_CANDIDATES", "No candidates found for the formula.")
        spec.exit_code(401, "API_FAILURE", "Materials Project API call failed.")
        spec.exit_code(402, "INVALID_RESPONSE", "API response could not be processed.")

    def fetch(self):
        """Call the calcfunction that queries Materials Project.

        calcfunctions must be called directly (not submitted); AiiDA still
        records them in the provenance graph automatically.
        """
        try:
            result = fetch_lowest_ehull_structure(
                formula=self.inputs.formula,
                api_key=self.inputs.api_key,
            )
        except ValueError as exc:
            msg = str(exc).lower()
            if "no candidates" in msg:
                return self.exit_codes.NO_CANDIDATES
            if "authentication" in msg or "api key" in msg or "401" in msg:
                return self.exit_codes.API_FAILURE
            return self.exit_codes.INVALID_RESPONSE

        self.ctx.structure = result["structure"]
        self.ctx.selection_metadata = result["selection_metadata"]
        self.ctx.all_candidates = result["all_candidates"]

    def results(self):
        """Expose the calcfunction outputs as WorkChain outputs."""
        self.out("structure", self.ctx.structure)
        self.out("selection_metadata", self.ctx.selection_metadata)
        self.out("all_candidates", self.ctx.all_candidates)
