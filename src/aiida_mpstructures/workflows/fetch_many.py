"""WorkChain: batch-fetch structures for multiple formulas."""

from __future__ import annotations

from aiida.engine import WorkChain, ToContext, if_
from aiida.orm import Dict, List, Str, StructureData

from aiida_mpstructures.workflows.fetch_one import FetchMpStructureWorkChain


class FetchMpStructuresWorkChain(WorkChain):
    """Fetch lowest-energy-above-hull structures for a list of formulas.

    Runs one :class:`FetchMpStructureWorkChain` per formula.
    Continues on partial failure and records per-item errors.

    Inputs
    ------
    formulas : List
        Python list of formula strings (e.g. ``["InAs", "GaAs"]``).
    api_key : Str
        Materials Project API key.

    Outputs
    -------
    results : Dict
        Mapping of formula → result dict with keys:
        - ``ok`` (bool)
        - ``exit_code`` (int | None)
        - ``exit_message`` (str | None)
        - ``material_id`` (str | None)
        - ``energy_above_hull`` (float | None)

    Per-formula structure outputs are exposed in the ``structures`` namespace:
        structures.<formula_safe> : StructureData  (only for successful fetches)

    Exit codes
    ----------
    410 : ALL_FAILED
        Every formula failed; no structures were retrieved.
    """

    @classmethod
    def define(cls, spec):
        super().define(spec)

        spec.input("formulas", valid_type=List, help="List of formula strings.")
        spec.input("api_key", valid_type=Str, help="Materials Project API key.")

        spec.output("results", valid_type=Dict)
        spec.output_namespace(
            "structures",
            valid_type=StructureData,
            dynamic=True,
            required=False,
        )

        spec.outline(
            cls.launch,
            cls.collect,
        )

        spec.exit_code(410, "ALL_FAILED", "All formula lookups failed.")

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _safe_label(formula: str) -> str:
        """Return a valid AiiDA namespace label for *formula*.

        Replaces characters that are invalid in node link labels.
        """
        return formula.replace(" ", "_").replace("-", "_")

    # ------------------------------------------------------------------
    # outline steps
    # ------------------------------------------------------------------

    def launch(self):
        """Submit one child WorkChain per formula."""
        formulas = self.inputs.formulas.get_list()
        children = {}
        for formula in formulas:
            label = self._safe_label(formula)
            future = self.submit(
                FetchMpStructureWorkChain,
                formula=Str(formula),
                api_key=self.inputs.api_key,
            )
            children[label] = future
        return ToContext(**children)

    def collect(self):
        """Gather results; continue regardless of per-item failures."""
        formulas = self.inputs.formulas.get_list()
        summary = {}
        n_ok = 0

        for formula in formulas:
            label = self._safe_label(formula)
            child = self.ctx[label]

            if child.is_finished_ok:
                n_ok += 1
                meta = child.outputs.selection_metadata.get_dict()
                summary[formula] = {
                    "ok": True,
                    "exit_code": None,
                    "exit_message": None,
                    "material_id": meta.get("selected_material_id"),
                    "energy_above_hull": meta.get("selected_energy_above_hull"),
                }
                self.out(f"structures.{label}", child.outputs.structure)
            else:
                summary[formula] = {
                    "ok": False,
                    "exit_code": child.exit_status,
                    "exit_message": child.exit_message,
                    "material_id": None,
                    "energy_above_hull": None,
                }

        self.out("results", Dict(summary))

        if n_ok == 0:
            return self.exit_codes.ALL_FAILED
