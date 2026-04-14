"""Unit tests for the client layer."""

from __future__ import annotations

import pytest

from aiida_mpstructures.client import (
    MPAuthError,
    MPClientError,
    MPQueryError,
    fetch_candidates,
)


# ---------------------------------------------------------------------------
# helpers / fixtures
# ---------------------------------------------------------------------------

class _FakeDoc:
    def __init__(self, material_id, formula_pretty, energy_above_hull, structure):
        self.material_id = material_id
        self.formula_pretty = formula_pretty
        self.energy_above_hull = energy_above_hull
        self.structure = structure


class _FakeStructure:
    pass


def _make_doc(mid, formula, ehull, structure=None):
    return _FakeDoc(mid, formula, ehull, structure or _FakeStructure())


# ---------------------------------------------------------------------------
# tests
# ---------------------------------------------------------------------------

def test_empty_api_key_raises_auth_error():
    with pytest.raises(MPAuthError):
        fetch_candidates("InAs", api_key="")


def test_fetch_candidates_success(mocker):
    mock_docs = [
        _make_doc("mp-20305", "InAs", 0.0),
        _make_doc("mp-12345", "InAs", 0.05),
    ]

    mock_mpr = mocker.MagicMock()
    mock_mpr.__enter__ = mocker.MagicMock(return_value=mock_mpr)
    mock_mpr.__exit__ = mocker.MagicMock(return_value=False)
    mock_mpr.materials.summary.search.return_value = mock_docs

    mocker.patch("aiida_mpstructures.client.MPRester", return_value=mock_mpr)

    result = fetch_candidates("InAs", api_key="fake-key")

    assert len(result) == 2
    assert result[0]["material_id"] == "mp-20305"
    assert result[0]["energy_above_hull"] == 0.0
    assert result[1]["material_id"] == "mp-12345"


def test_fetch_candidates_skips_malformed_doc(mocker):
    """A doc missing energy_above_hull should be skipped with a warning."""
    bad_doc = mocker.MagicMock()
    # Accessing .energy_above_hull will raise AttributeError via float()
    type(bad_doc).energy_above_hull = mocker.PropertyMock(side_effect=AttributeError)

    mock_mpr = mocker.MagicMock()
    mock_mpr.__enter__ = mocker.MagicMock(return_value=mock_mpr)
    mock_mpr.__exit__ = mocker.MagicMock(return_value=False)
    mock_mpr.materials.summary.search.return_value = [bad_doc]

    mocker.patch("aiida_mpstructures.client.MPRester", return_value=mock_mpr)

    result = fetch_candidates("InAs", api_key="fake-key")
    assert result == []


def test_fetch_candidates_query_error_wraps_exception(mocker):
    mock_mpr = mocker.MagicMock()
    mock_mpr.__enter__ = mocker.MagicMock(return_value=mock_mpr)
    mock_mpr.__exit__ = mocker.MagicMock(return_value=False)
    mock_mpr.materials.summary.search.side_effect = RuntimeError("network timeout")

    mocker.patch("aiida_mpstructures.client.MPRester", return_value=mock_mpr)

    with pytest.raises(MPQueryError, match="network timeout"):
        fetch_candidates("InAs", api_key="fake-key")


def test_fetch_candidates_auth_error(mocker):
    mock_mpr = mocker.MagicMock()
    mock_mpr.__enter__ = mocker.MagicMock(return_value=mock_mpr)
    mock_mpr.__exit__ = mocker.MagicMock(return_value=False)
    mock_mpr.materials.summary.search.side_effect = RuntimeError("Invalid API key 401")

    mocker.patch("aiida_mpstructures.client.MPRester", return_value=mock_mpr)

    with pytest.raises(MPAuthError):
        fetch_candidates("InAs", api_key="bad-key")
