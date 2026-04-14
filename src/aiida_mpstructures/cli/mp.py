"""CLI commands: verdi mp fetch / fetch-many."""

from __future__ import annotations

import sys

import click
from aiida.cmdline.params import options as aiida_options
from aiida.cmdline.utils import decorators, echo


@click.group("mp")
def mp():
    """Commands for querying the Materials Project via AiiDA."""


# ---------------------------------------------------------------------------
# verdi mp fetch
# ---------------------------------------------------------------------------

@mp.command("fetch")
@click.argument("formula")
@click.option(
    "--api-key",
    envvar="MP_API_KEY",
    required=True,
    help="Materials Project API key (or set MP_API_KEY env var).",
)
@click.option(
    "--daemon/--no-daemon",
    default=True,
    show_default=True,
    help="Submit to daemon (default) or run inline.",
)
@decorators.with_dbenv()
def fetch(formula, api_key, daemon):
    """Fetch the lowest-energy-above-hull structure for FORMULA.

    Example: verdi mp fetch InAs
    """
    from aiida.engine import run, submit
    from aiida.orm import Str

    from aiida_mpstructures.workflows.fetch_one import FetchMpStructureWorkChain

    inputs = {
        "formula": Str(formula),
        "api_key": Str(api_key),
    }

    if daemon:
        node = submit(FetchMpStructureWorkChain, **inputs)
        echo.echo_success(f"Submitted FetchMpStructureWorkChain <pk={node.pk}>")
        echo.echo_info(f"Monitor with: verdi process status {node.pk}")
    else:
        echo.echo_info(f"Running inline for formula '{formula}' …")
        result, node = run.get_node(FetchMpStructureWorkChain, **inputs)
        if node.is_finished_ok:
            meta = node.outputs.selection_metadata.get_dict()
            echo.echo_success(
                f"Selected: {meta['selected_material_id']} "
                f"(E_hull={meta['selected_energy_above_hull']:.4f} eV/atom)"
            )
            echo.echo_info(f"StructureData pk={node.outputs.structure.pk}")
        else:
            echo.echo_error(
                f"WorkChain failed: [{node.exit_status}] {node.exit_message}"
            )
            sys.exit(node.exit_status)


# ---------------------------------------------------------------------------
# verdi mp fetch-many
# ---------------------------------------------------------------------------

@mp.command("fetch-many")
@click.argument("formulas", nargs=-1, required=True)
@click.option(
    "--api-key",
    envvar="MP_API_KEY",
    required=True,
    help="Materials Project API key (or set MP_API_KEY env var).",
)
@click.option(
    "--daemon/--no-daemon",
    default=True,
    show_default=True,
    help="Submit to daemon (default) or run inline.",
)
@decorators.with_dbenv()
def fetch_many(formulas, api_key, daemon):
    """Fetch structures for multiple FORMULAS.

    Example: verdi mp fetch-many InAs GaAs AlAs
    """
    from aiida.engine import run, submit
    from aiida.orm import List, Str

    from aiida_mpstructures.workflows.fetch_many import FetchMpStructuresWorkChain

    inputs = {
        "formulas": List(list(formulas)),
        "api_key": Str(api_key),
    }

    if daemon:
        node = submit(FetchMpStructuresWorkChain, **inputs)
        echo.echo_success(
            f"Submitted FetchMpStructuresWorkChain <pk={node.pk}> "
            f"for {len(formulas)} formula(s)."
        )
        echo.echo_info(f"Monitor with: verdi process status {node.pk}")
    else:
        echo.echo_info(f"Running inline for {len(formulas)} formula(s) …")
        result, node = run.get_node(FetchMpStructuresWorkChain, **inputs)
        summary = node.outputs.results.get_dict()
        for formula, info in summary.items():
            if info["ok"]:
                echo.echo_success(
                    f"  {formula}: {info['material_id']} "
                    f"(E_hull={info['energy_above_hull']:.4f} eV/atom)"
                )
            else:
                echo.echo_error(
                    f"  {formula}: FAILED [{info['exit_code']}] {info['exit_message']}"
                )
        if node.exit_status:
            sys.exit(node.exit_status)
