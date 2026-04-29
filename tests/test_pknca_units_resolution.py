import sys
from types import SimpleNamespace

import pandas as pd
import pytest

pytestmark = [
    pytest.mark.sandbox,
    pytest.mark.integration,
]

sys.path.insert(0, '/mnt/data/testpkg')

from core.models_r.pknca_wrapper import (
    ConcentrationColumns,
    ConcentrationTableSpec,
    DoseColumns,
    DoseTableSpec,
    NCARequest,
    NCAValidationError,
    PKNCAClient,
    UnitsSpec,
)


def _client_without_init() -> PKNCAClient:
    return PKNCAClient.__new__(PKNCAClient)


def _exported(time='h', dose='mg', amount='mg', rate='mg / h'):
    return SimpleNamespace(
        time_unit=time,
        dose_unit=dose,
        amount_unit=amount,
        rate_unit=rate,
        duration_unit=time,
    )


def _basic_request(*, dose_df=None, units=None, exported=None, from_pkmetrics=False):
    conc_df = pd.DataFrame({"ID": ["s1"], "TIME": [0.0], "CONC": [1.0]})
    return NCARequest(
        conc=ConcentrationTableSpec(
            conc_df,
            ConcentrationColumns(subject="ID", time="TIME", value="CONC"),
        ),
        dose=None if dose_df is None else DoseTableSpec(
            dose_df,
            DoseColumns(subject="ID", time="TIME", value="DOSE", rate="RATE", duration="DUR"),
        ),
        units=units,
        exported_dose_units=exported,
        from_pyxcybsim_tables=from_pkmetrics,
    )


def test_resolve_effective_units_pyxcybsim_derives_and_preserves_concu():
    client = _client_without_init()
    dose_df = pd.DataFrame({"ID": ["s1"], "TIME": [0.0], "DOSE": [100.0], "RATE": [0.0], "DUR": [0.0]})
    request = _basic_request(
        dose_df=dose_df,
        units=UnitsSpec(concu="mg/L"),
        exported=_exported(),
        from_pkmetrics=True,
    )
    resolved = client._resolve_effective_units_spec(request)
    assert resolved.source == "PyxCybSim"
    assert resolved.units is not None
    assert resolved.units.concu == "mg/L"
    assert resolved.units.timeu == "h"
    assert resolved.units.doseu == "mg"
    assert resolved.units.amountu == "mg"


def test_resolve_effective_units_pyxcybsim_detects_contradiction():
    client = _client_without_init()
    dose_df = pd.DataFrame({"ID": ["s1"], "TIME": [0.0], "DOSE": [100.0], "RATE": [0.0], "DUR": [0.0]})
    request = _basic_request(
        dose_df=dose_df,
        units=UnitsSpec(doseu="ug"),
        exported=_exported(),
        from_pkmetrics=True,
    )
    with pytest.raises(NCAValidationError, match="contradicts"):
        client._resolve_effective_units_spec(request)


def test_resolve_effective_units_pyxcybsim_requires_unambiguous_dose_units():
    client = _client_without_init()
    dose_df = pd.DataFrame({"ID": ["s1"], "TIME": [0.0], "DOSE": [100.0], "RATE": [0.0], "DUR": [0.0]})
    request = _basic_request(
        dose_df=dose_df,
        units=None,
        exported=None,
        from_pkmetrics=True,
    )
    with pytest.raises(NCAValidationError, match="could not be determined"):
        client._resolve_effective_units_spec(request)


def test_request_from_pyxcybsim_tables_carries_exported_dose_units_and_marks_origin():
    client = _client_without_init()
    client._import_pyxcybsim_datasets_module = lambda: SimpleNamespace(  # type: ignore[attr-defined]
        derive_exported_dose_units=lambda dose_spec=None, df_dose=None: _exported(
            time='h', dose='mg', amount='mg', rate='mg / h'
        )
    )
    tables = {
        "conc": pd.DataFrame({"ID": ["s1"], "TIME": [0.0], "CONC": [1.0]}),
        "dose": pd.DataFrame({
            "ID": ["s1"],
            "TIME": [0.0],
            "DOSE": [100.0],
            "RATE": [0.0],
            "DUR": [0.0],
            "TIME_UNIT": ["h"],
            "DOSE_UNIT": ["mg"],
            "RATE_UNIT": ["mg / h"],
            "DUR_UNIT": ["h"],
        }),
    }
    req = client.request_from_pyxcybsim_tables(tables, dose_spec=object())
    assert req.from_pyxcybsim_tables is True
    assert req.exported_dose_units is not None
    assert req.exported_dose_units.time_unit == "h"
    assert req.exported_dose_units.dose_unit == "mg"

