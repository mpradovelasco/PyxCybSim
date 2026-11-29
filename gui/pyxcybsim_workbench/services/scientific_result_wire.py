"""Data-only transport for materialized Workbench experiment results."""

from dataclasses import asdict, dataclass
from collections.abc import Mapping
import json
from math import isfinite
from pathlib import Path
import re
from types import SimpleNamespace

from ..viewmodels.diagnostics import DiagnosticStage, WorkbenchDiagnostic


MAX_REPLY = 16 * 1024 * 1024
_MAX_TABLE_CELLS = 1_000_000
_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]{0,511}")
_DTYPES = frozenset({
    "object", "bool", "boolean", "str", "string",
    "int8", "int16", "int32", "int64", "uint8", "uint16", "uint32", "uint64",
    "Int8", "Int16", "Int32", "Int64", "UInt8", "UInt16", "UInt32", "UInt64",
    "float16", "float32", "float64", "Float32", "Float64",
})


def _invalid():
    raise ValueError("Invalid or unsupported isolated experiment result.")


def _fields(value, *fields):
    if type(value) is not dict or value.keys() != set(fields):
        _invalid()
    return value


def _text(value, *, limit=8192, optional=False):
    if value is None and optional:
        return None
    if type(value) is not str or len(value) > limit or "\0" in value:
        _invalid()
    return value


def _integer(value, maximum, *, minimum=0):
    if type(value) is not int or not minimum <= value <= maximum:
        _invalid()
    return value


def _name(value):
    if type(value) is not str or not _NAME.fullmatch(value):
        _invalid()
    return value


def _pairs(entries):
    result = dict(entries)
    if len(result) != len(entries):
        _invalid()
    return result


def _pack(value):
    from numpy import generic
    from pandas import NA

    if value is NA:
        return {"$missing": "NA"}
    if isinstance(value, generic):
        value = value.item()
    if type(value) is float and not isfinite(value):
        return {"$float": str(value)}
    if isinstance(value, Mapping):
        if any(type(key) is not str or key.startswith("$") for key in value):
            _invalid()
        return {key: _pack(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return {"$tuple": [_pack(item) for item in value]}
    if isinstance(value, list):
        return [_pack(item) for item in value]
    if value is None or type(value) in (str, bool, int, float):
        return value
    _invalid()


def _unpack(value, depth=0):
    if depth >= 20:
        _invalid()
    if type(value) is list:
        return [_unpack(item, depth + 1) for item in value]
    if type(value) is dict:
        if value.keys() == {"$float"} and value["$float"] in ("nan", "inf", "-inf"):
            return float(value["$float"])
        if value == {"$missing": "NA"}:
            from pandas import NA
            return NA
        if value.keys() == {"$tuple"} and type(value["$tuple"]) is list:
            return tuple(_unpack(item, depth + 1) for item in value["$tuple"])
        if any(key.startswith("$") or len(key) > 256 or "\0" in key for key in value):
            _invalid()
        return {key: _unpack(item, depth + 1) for key, item in value.items()}
    if value is None or type(value) is bool:
        return value
    if type(value) is int and -(1 << 63) <= value < 1 << 64:
        return value
    if type(value) is float and isfinite(value):
        return value
    if type(value) is str:
        return _text(value, limit=65_536)
    _invalid()


def dump_reply(value):
    data = json.dumps(_pack(value), allow_nan=False, separators=(",", ":")).encode("ascii")
    if len(data) > MAX_REPLY:
        raise ValueError("Isolated experiment result exceeds the transport limit.")
    return data


def load_reply(data):
    if not 0 < len(data) <= MAX_REPLY:
        _invalid()
    try:
        return _unpack(json.loads(data.decode("ascii"), object_pairs_hook=_pairs))
    except (UnicodeError, RecursionError, OverflowError) as exc:
        raise ValueError("Invalid isolated experiment response.") from exc


def encode_table_page(table, offset, limit):
    """Describe a bounded slice of a decoded experiment table without rounding values."""
    rows = table.iloc[offset:offset + limit]
    next_offset = offset + len(rows)
    return {"columns": list(rows.columns), "rows": _pack(rows.to_numpy(dtype=object).tolist()),
            "offset": offset, "next_offset": next_offset if next_offset < len(table) else None,
            "row_count": len(table)}


def encode_diagnostics(items):
    return [dict(asdict(item), stage=item.stage.value) for item in items]


def decode_diagnostics(items, source: Path):
    if type(items) is not list or len(items) > 256:
        _invalid()
    result = []
    for item in items:
        _fields(item, "severity", "message", "stage", "section", "code", "hint", "source_name",
                "line", "column", "raw_type")
        fields = {key: _text(item[key], optional=True) for key in ("section", "code", "hint", "raw_type")}
        location = _text(item["source_name"], optional=True)
        fields["source_name"] = str(source) if location else None
        for key in ("line", "column"):
            fields[key] = None if item[key] is None else _integer(item[key], 10_000_000, minimum=1)
        if item["severity"] not in ("error", "warning", "info"):
            _invalid()
        result.append(WorkbenchDiagnostic(item["severity"], _text(item["message"]),
                                         DiagnosticStage(item["stage"]), **fields))
    return tuple(result)


def _table_to_data(frame):
    from pandas import RangeIndex

    index = frame.index
    return {
        "index": [index.start, index.stop, index.step] if isinstance(index, RangeIndex) else index.tolist(),
        "index_dtype": "range" if isinstance(index, RangeIndex) else str(index.dtype),
        "index_name": index.name,
        "columns": list(frame.columns), "columns_name": frame.columns.name,
        "dtypes": [str(dtype) for dtype in frame.dtypes],
        "rows": list(frame.itertuples(index=False, name=None)), "attrs": frame.attrs,
    }


def _table_from_data(value):
    import pandas as pd

    _fields(value, "index", "index_dtype", "index_name", "columns", "columns_name", "dtypes", "rows", "attrs")
    columns, dtypes, rows, index = (value[key] for key in ("columns", "dtypes", "rows", "index"))
    if (not all(type(sequence) is list for sequence in (columns, dtypes, rows, index))
            or len(columns) > 512 or len(rows) * max(1, len(columns)) > _MAX_TABLE_CELLS
            or len(columns) != len(dtypes)
            or any(type(col) is not str or not col or len(col) > 256 for col in columns)
            or len(set(columns)) != len(columns)
            or any(type(dtype) is not str or dtype not in _DTYPES for dtype in dtypes)
            or any(type(row) is not tuple or len(row) != len(columns) for row in rows)
            or type(value["attrs"]) is not dict):
        _invalid()
    index_name = _text(value["index_name"], limit=256, optional=True)
    columns_name = _text(value["columns_name"], limit=256, optional=True)
    index_dtype = _text(value["index_dtype"], limit=32)
    if index_dtype == "range":
        if len(index) != 3 or any(type(item) is not int or abs(item) >= 1 << 63 for item in index) or not index[2]:
            _invalid()
        row_index = pd.RangeIndex(*index, name=index_name)
    else:
        if index_dtype not in _DTYPES or len(index) != len(rows):
            _invalid()
        row_index = pd.Index(index, dtype=index_dtype, name=index_name)
    if len(row_index) != len(rows):
        _invalid()
    frame = pd.DataFrame({
        col: pd.Series([row[i] for row in rows], dtype=dtypes[i])
        for i, col in enumerate(columns)
    }, index=pd.RangeIndex(len(rows)))
    frame.index = row_index
    frame.columns.name = columns_name
    frame.attrs = value["attrs"]
    return frame


@dataclass(frozen=True)
class MaterializedExperiment:
    """Host-owned presentation of a completed run. It carries no executable plan."""

    spec: object
    lowered: object
    provenance: dict
    outcome_count: int
    materialized_case_count: int
    dataset_artifacts: dict
    metric_artifacts: dict
    summary_artifacts: dict
    datasets: dict
    metrics: dict


def encode_result(run):
    return {
        "provenance": run.provenance,
        "outcome_count": len(run.outcomes),
        "materialized_case_count": len(run.materialized_cases),
        "model": run.lowered.model_contract.model_name,
        "dataset_specs": [
            {"name": ds.name, "sample_time_unit": ds.sample_time_unit,
             "variables": [[v.name, v.target_unit] for v in ds.variables]}
            for ds in run.lowered.dataset_specs
        ],
        "datasets": {
            key: {"name": item.name, "kind": item.kind, "metadata": item.provenance,
                  "tables": {name: _table_to_data(table) for name, table in item.tables.items()}}
            for key, item in run.dataset_artifacts.items()
        },
        "metrics": _encode_single_table_artifacts(run.metric_artifacts),
        "summaries": _encode_single_table_artifacts(run.summary_artifacts),
    }


def _encode_single_table_artifacts(artifacts):
    return {
        key: {"name": item.name, "kind": item.kind, "metadata": item.metadata,
              "tables": {"data": _table_to_data(item.data)}}
        for key, item in artifacts.items()
    }


def _artifacts(values, artifact_type, *, datasets=False):
    if type(values) is not dict or len(values) > 128:
        _invalid()
    result = {}
    for key, item in values.items():
        _fields(item, "name", "kind", "metadata", "tables")
        if (_name(key) != _name(item["name"]) or type(item["metadata"]) is not dict
                or type(item["tables"]) is not dict or not 1 <= len(item["tables"]) <= 16):
            _invalid()
        tables = {_name(name): _table_from_data(table) for name, table in item["tables"].items()}
        if not datasets and tables.keys() != {"data"}:
            _invalid()
        result[key] = artifact_type(key, _name(item["kind"]), tables if datasets else tables["data"],
                                    item["metadata"])
    return result


def _check_metric_context(metadata):
    _text(metadata.get("calculation_method"), optional=True)
    _text(metadata.get("unit"), optional=True)
    groups = metadata.get("group_by", ())
    if type(groups) not in (tuple, list) or any(type(group) is not str for group in groups):
        _invalid()
    options = metadata.get("effective_options", {})
    if type(options) is not dict:
        _invalid()
    for key in ("variable", "time_col", "value_col"):
        _text(options.get(key), optional=True)
    reference = metadata.get("source_reference")
    if reference is not None:
        if type(reference) is not dict:
            _invalid()
        _text(reference.get("dataset_name"))


def decode_result(value, spec):
    from core.scenarios.experiment_specs.datasets import ExperimentDatasetArtifact
    from core.scenarios.experiment_specs.metrics import ExperimentMetricArtifact
    from core.scenarios.experiment_specs.summaries import ExperimentSummaryArtifact

    _fields(value, "provenance", "outcome_count", "materialized_case_count", "model", "dataset_specs",
            "datasets", "metrics", "summaries")
    if (type(value["provenance"]) is not dict or type(value["dataset_specs"]) is not list
            or len(value["dataset_specs"]) > 128):
        _invalid()
    dataset_specs = []
    for item in value["dataset_specs"]:
        _fields(item, "name", "sample_time_unit", "variables")
        if type(item["variables"]) is not list or len(item["variables"]) > 512:
            _invalid()
        variables = []
        for pair in item["variables"]:
            if type(pair) is not list or len(pair) != 2:
                _invalid()
            variables.append(SimpleNamespace(name=_text(pair[0]), target_unit=_text(pair[1], optional=True)))
        dataset_specs.append(SimpleNamespace(name=_name(item["name"]), variables=tuple(variables),
                                             sample_time_unit=_text(item["sample_time_unit"])))
    datasets = _artifacts(value["datasets"], ExperimentDatasetArtifact, datasets=True)
    metrics = _artifacts(value["metrics"], ExperimentMetricArtifact)
    summaries = _artifacts(value["summaries"], ExperimentSummaryArtifact)
    if (tuple(datasets) != tuple(item.name for item in spec.datasets)
            or tuple(metrics) != tuple(item.name for item in spec.metrics)
            or tuple(summaries) != tuple(item.name for item in spec.summaries)):
        _invalid()
    for item in metrics.values():
        _check_metric_context(item.metadata)
    provenance = dict(value["provenance"], source_name=spec.source_name)
    _text(provenance.get("execution_backend"), optional=True)
    return MaterializedExperiment(
        spec, SimpleNamespace(model_contract=SimpleNamespace(model_name=_text(value["model"], optional=True)),
                              dataset_specs=tuple(dataset_specs)),
        provenance, _integer(value["outcome_count"], 10_000_000),
        _integer(value["materialized_case_count"], 10_000_000), datasets, metrics, summaries,
        {key: item.tables["data"] for key, item in datasets.items() if item.kind == "long"},
        {key: item.data for key, item in metrics.items()},
    )
