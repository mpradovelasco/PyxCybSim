"""Follow-up #4 (G1): one canonical, project-aware model resolver for `.experimentspec`."""

from __future__ import annotations

import importlib
import json
import subprocess
import sys
import tempfile
import types
from pathlib import Path

import pytest

import models.models_py
from core.config import paths as config_paths
from core.config.project_context import (
    ProjectContext,
    owning_project_root,
    project_context_for_source,
)
from core.scenarios.experiment_specs import (
    ExperimentSpecParseError,
    ExperimentSpecValidationError,
    lower_experiment_spec,
    parse_experiment_spec,
    parse_experiment_spec_file,
    run_experiment_spec_file,
    validate_experiment_spec_model_bound,
)
from core.scenarios.experiment_specs.model_resolution import (
    PROJECT_MODULE_PREFIX,
    ModelResolutionError,
    ModelResolutionFailure,
    ModelResolutionKind,
    resolve_experiment_model_module,
    resolve_model_module,
)
from core.scenarios.experiment_specs.scaffolds.notebook import write_notebook_from_runner
from core.scenarios.experiment_specs.scaffolds.runner import write_experiment_runner

pytestmark = pytest.mark.sandbox

REPO_ROOT = Path(__file__).resolve().parents[1]
SHIPPED_MODELS = REPO_ROOT / "models" / "models_py"

SPEC_TEMPLATE = """\
EXPERIMENT: ProjectModelCase
VERSION: 1.0

MODEL:
module: {module}
factory: make_model
variant: extended

UNITS:
time: h
amount: mg
input: mg/h
concentration: mg/L

TIME:
start = 0 h
end = 1 h
dt = 1 h

INITIAL:
Ac = 0 mg
Ap = 0 mg
Adep = 0 mg

INPUT_OPTIONS:
bolus_mode = state_jump

REGIMENS:
REGIMEN iv:
  bolus(time=0 h, cmt=Ac, amt=10 mg, tag=iv)

STUDY:
cohort nominal:
  arms:
    arm IV:
      regimen = iv

EXECUTION:
engine = lin
backend = serial
group_by = regimen
compile_inputs_from = dose_events
return_params = true
"""


def _make_project(root: Path) -> Path:
    marker = root / ".pyxcybsim" / "config.json"
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text("{}\n", encoding="utf-8")
    (root / "experiments").mkdir(exist_ok=True)
    (root / "models" / "models_py").mkdir(parents=True, exist_ok=True)
    return root


def _write_model(path: Path, *, clearance: float) -> Path:
    """A valid LTI model module: the shipped depot model with its own CL default."""

    source = (SHIPPED_MODELS / "two_comp_depot.py").read_text(encoding="utf-8")
    assert "CL: Any = (1.2 * (ureg.L / ureg.h))" in source
    source = source.replace(
        "CL: Any = (1.2 * (ureg.L / ureg.h))", f"CL: Any = ({clearance} * (ureg.L / ureg.h))"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8", newline="\n")
    return path


def _write_spec(project: Path, module: str, *, name: str = "case") -> Path:
    spec = project / "experiments" / f"{name}.experimentspec"
    spec.write_text(SPEC_TEMPLATE.format(module=module), encoding="utf-8", newline="\n")
    return spec


def _clearance(module: types.ModuleType) -> float:
    return float(module.make_model().params.CL.magnitude)


def _import_state() -> tuple[list[str], list[str], set[str]]:
    return (
        list(sys.path),
        list(models.models_py.__path__),
        {name for name in sys.modules if name.startswith("models.models_py.")},
    )


# -- shipped models resolve exactly as before -------------------------------------------


def _tracked_internal_specs() -> list[Path]:
    """Every tracked internal spec the current parser accepts (archived 0.x ones do not)."""

    specs = []
    for path in sorted(REPO_ROOT.glob("experiments/**/*.experimentspec")):
        try:
            spec = parse_experiment_spec_file(path)
        except ExperimentSpecParseError:
            continue
        if spec.model is not None:
            specs.append(path)
    return specs


def test_every_tracked_spec_resolves_the_shipped_module_it_resolved_before() -> None:
    specs = _tracked_internal_specs()
    assert len(specs) >= 6
    for path in specs:
        spec = parse_experiment_spec_file(path)
        resolved = resolve_experiment_model_module(spec)
        assert resolved.resolution.kind is ModelResolutionKind.IMPORTABLE, path
        assert resolved.module is importlib.import_module(spec.model.module), path
        assert resolved.resolution.path == str(Path(resolved.module.__file__).resolve())
        assert Path(resolved.resolution.path).is_relative_to(SHIPPED_MODELS)
        assert resolved.resolution.project_root == str(REPO_ROOT)
        assert resolved.resolution.project_marker in {"pyproject.toml", ".pyxcybsim/config.json"}


def test_a_spec_without_source_resolves_by_import_only() -> None:
    spec = parse_experiment_spec(SPEC_TEMPLATE.format(module="models.models_py.two_comp_depot"))
    resolved = resolve_experiment_model_module(spec)
    assert resolved.resolution.kind is ModelResolutionKind.IMPORTABLE
    assert resolved.resolution.project_root is None
    assert resolved.module is importlib.import_module("models.models_py.two_comp_depot")


# -- a project-local model resolves identically on every route ---------------------------


def test_project_model_is_loaded_by_path_without_changing_import_state(tmp_path: Path) -> None:
    project = _make_project(tmp_path / "proj")
    model_file = _write_model(project / "models" / "models_py" / "proj_depot.py", clearance=7.5)
    spec = parse_experiment_spec_file(_write_spec(project, "models.models_py.proj_depot"))
    before = _import_state()

    resolved = resolve_experiment_model_module(spec)

    assert resolved.resolution.kind is ModelResolutionKind.PROJECT
    assert resolved.resolution.path == str(model_file.resolve())
    assert resolved.resolution.project_root == str(project.resolve())
    assert resolved.resolution.project_marker == ".pyxcybsim/config.json"
    assert resolved.module.__name__.startswith(PROJECT_MODULE_PREFIX)
    assert _clearance(resolved.module) == 7.5
    assert _import_state() == before
    assert "models.models_py.proj_depot" not in sys.modules
    assert not list(project.rglob("__pycache__"))


def test_validation_lowering_and_execution_bind_the_same_project_model(tmp_path: Path) -> None:
    project = _make_project(tmp_path / "proj")
    model_file = _write_model(project / "models" / "models_py" / "proj_depot.py", clearance=7.5)
    spec_path = _write_spec(project, "models.models_py.proj_depot")
    spec = parse_experiment_spec_file(spec_path)

    report = validate_experiment_spec_model_bound(spec)
    assert report.ok, [issue.message for issue in report.errors]
    assert report.contract.resolution.kind is ModelResolutionKind.PROJECT
    assert report.contract.resolution.path == str(model_file.resolve())

    lowered = lower_experiment_spec(spec)
    assert lowered.provenance["model_resolution"]["kind"] == "project"
    assert lowered.provenance["model_resolution"]["path"] == str(model_file.resolve())
    assert float(lowered.model.params.CL.magnitude) == 7.5

    result = run_experiment_spec_file(spec_path)
    assert result.outcomes
    assert result.lowered.provenance["model_resolution"]["path"] == str(model_file.resolve())


_PROBE = """\
import json, sys
from pathlib import Path
mode, target = sys.argv[1], Path(sys.argv[2])
if mode == "runner":
    import importlib.util
    spec = importlib.util.spec_from_file_location("probe_runner", target)
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    result = runner.run()
else:
    namespace = {"__name__": "__main__"}
    cells = json.loads(target.read_text(encoding="utf-8"))["cells"]
    for cell in cells:
        if cell["cell_type"] != "code":
            continue
        exec(compile("".join(cell["source"]), "<cell>", "exec"), namespace)
        if "result" in namespace:
            break
    result = namespace["result"]
print("RESOLUTION=" + json.dumps(result.lowered.provenance["model_resolution"]))
print("CL=" + str(float(result.lowered.model.params.CL.magnitude)))
"""


def _probe(tmp_path: Path, mode: str, target: Path, *, cwd: Path) -> dict[str, object]:
    probe = tmp_path / "probe.py"
    probe.write_text(_PROBE, encoding="utf-8")
    completed = subprocess.run(
        [sys.executable, str(probe), mode, str(target)],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    lines = dict(
        line.split("=", 1)
        for line in completed.stdout.splitlines()
        if line.startswith(("RESOLUTION=", "CL="))
    )
    return {"resolution": json.loads(lines["RESOLUTION"]), "cl": float(lines["CL"])}


def test_generated_runner_and_notebook_resolve_the_same_project_model(tmp_path: Path) -> None:
    project = _make_project(tmp_path / "proj")
    model_file = _write_model(project / "models" / "models_py" / "proj_depot.py", clearance=7.5)
    spec_path = _write_spec(project, "models.models_py.proj_depot")
    runner = write_experiment_runner(spec_path)
    notebook = write_notebook_from_runner(runner)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()

    in_process = lower_experiment_spec(parse_experiment_spec_file(spec_path)).provenance
    # The runner from an unrelated cwd; the notebook from its own folder, as a kernel runs it.
    from_runner = _probe(tmp_path, "runner", runner, cwd=elsewhere)
    from_notebook = _probe(tmp_path, "notebook", notebook, cwd=notebook.parent)

    expected = dict(in_process["model_resolution"])
    assert expected["path"] == str(model_file.resolve())
    assert from_runner["resolution"] == expected
    assert from_notebook["resolution"] == expected
    assert from_runner["cl"] == from_notebook["cl"] == 7.5


# -- collision and shadowing ------------------------------------------------------------


def test_project_copy_of_a_shipped_model_is_rejected_as_ambiguous(tmp_path: Path) -> None:
    project = _make_project(tmp_path / "proj")
    copy = _write_model(project / "models" / "models_py" / "two_comp_depot.py", clearance=1.2)
    spec = parse_experiment_spec_file(_write_spec(project, "models.models_py.two_comp_depot"))

    with pytest.raises(ModelResolutionError) as caught:
        resolve_experiment_model_module(spec)
    assert caught.value.failure is ModelResolutionFailure.AMBIGUOUS
    message = str(caught.value)
    assert str(copy.resolve()) in message
    assert str((SHIPPED_MODELS / "two_comp_depot.py").resolve()) in message

    report = validate_experiment_spec_model_bound(spec)
    assert not report.ok
    assert any("ambiguous" in issue.message for issue in report.errors)
    with pytest.raises(ExperimentSpecValidationError) as lowering:
        lower_experiment_spec(spec, validate=False)
    assert any("ambiguous" in item.message for item in lowering.value.diagnostics)


def test_project_file_colliding_with_any_importable_module_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    library = tmp_path / "site"
    _write_model(library / "labmodels_f4" / "depot.py", clearance=2.0)
    (library / "labmodels_f4" / "__init__.py").write_text("", encoding="utf-8")
    monkeypatch.syspath_prepend(str(library))
    project = _make_project(tmp_path / "proj")
    _write_model(project / "labmodels_f4" / "depot.py", clearance=3.0)

    context = project_context_for_source(_write_spec(project, "labmodels_f4.depot"))
    with pytest.raises(ModelResolutionError) as caught:
        resolve_model_module("labmodels_f4.depot", context=context)
    assert caught.value.failure is ModelResolutionFailure.AMBIGUOUS
    assert str((library / "labmodels_f4" / "depot.py").resolve()) in str(caught.value)


def test_project_file_colliding_with_a_module_without_a_file_is_rejected(tmp_path: Path) -> None:
    """Review round 7: a built-in, frozen or namespace module is importable too."""

    project = _make_project(tmp_path / "proj")
    _write_model(project / "sys.py", clearance=1.0)
    context = project_context_for_source(_write_spec(project, "sys"))
    with pytest.raises(ModelResolutionError) as caught:
        resolve_model_module("sys", context=context)
    assert caught.value.failure is ModelResolutionFailure.AMBIGUOUS
    assert "has no file" in str(caught.value)


def test_shipped_model_hidden_on_the_import_path_is_rejected(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    impostor = types.ModuleType("models.models_py.two_comp_depot")
    impostor.__file__ = str(tmp_path / "impostor" / "two_comp_depot.py")
    monkeypatch.setitem(sys.modules, "models.models_py.two_comp_depot", impostor)

    with pytest.raises(ModelResolutionError) as caught:
        resolve_model_module("models.models_py.two_comp_depot", context=None)
    assert caught.value.failure is ModelResolutionFailure.SHADOWED


def test_checkout_is_its_own_project_so_its_models_are_not_ambiguous() -> None:
    context = project_context_for_source(REPO_ROOT / "experiments" / "any.experimentspec")
    assert context is not None and context.root == REPO_ROOT
    resolved = resolve_model_module("models.models_py.two_comp_depot", context=context)
    assert resolved.resolution.kind is ModelResolutionKind.IMPORTABLE
    assert resolved.module is importlib.import_module("models.models_py.two_comp_depot")


# -- isolation between projects and edits -----------------------------------------------


def test_two_projects_with_the_same_model_identity_stay_separate(tmp_path: Path) -> None:
    first = _make_project(tmp_path / "first")
    second = _make_project(tmp_path / "second")
    _write_model(first / "models" / "models_py" / "shared_name.py", clearance=4.0)
    _write_model(second / "models" / "models_py" / "shared_name.py", clearance=9.0)
    first_spec = parse_experiment_spec_file(_write_spec(first, "models.models_py.shared_name"))
    second_spec = parse_experiment_spec_file(_write_spec(second, "models.models_py.shared_name"))
    before = _import_state()

    a = resolve_experiment_model_module(first_spec)
    b = resolve_experiment_model_module(second_spec)
    a_again = resolve_experiment_model_module(first_spec)

    assert (_clearance(a.module), _clearance(b.module)) == (4.0, 9.0)
    assert a.module is not b.module
    assert a_again.module is a.module
    assert a.resolution.project_root != b.resolution.project_root
    assert _import_state() == before


def test_an_edited_project_model_is_executed_again(tmp_path: Path) -> None:
    project = _make_project(tmp_path / "proj")
    model_file = _write_model(project / "models" / "models_py" / "proj_depot.py", clearance=5.0)
    spec = parse_experiment_spec_file(_write_spec(project, "models.models_py.proj_depot"))
    first = resolve_experiment_model_module(spec)
    _write_model(model_file, clearance=6.0)
    second = resolve_experiment_model_module(spec)
    assert (_clearance(first.module), _clearance(second.module)) == (5.0, 6.0)


# -- missing models ---------------------------------------------------------------------


def test_missing_model_names_declaration_project_and_searched_path(tmp_path: Path) -> None:
    project = _make_project(tmp_path / "proj")
    spec = parse_experiment_spec_file(_write_spec(project, "models.models_py.not_there"))
    report = validate_experiment_spec_model_bound(spec)
    assert not report.ok
    message = " ".join(issue.message for issue in report.errors)
    assert "'models.models_py.not_there'" in message
    assert "not an importable module" in message
    assert str(project.resolve() / "models/models_py/not_there.py") in message
    assert "nearest folder containing .pyxcybsim/config.json" in message


@pytest.mark.parametrize("declared", ["..\\outside", "a..b", "models/models_py/x", "", "{escape}"])
def test_a_malformed_declaration_never_becomes_a_path(tmp_path: Path, declared: str) -> None:
    """Review round 1: a non-dotted name must not escape the project (validation may be bypassed)."""

    # An absolute, dot-free path outside the project, so the name is one "component".
    scratch = Path(tempfile.mkdtemp(prefix="pyxcybsimevil"))
    outside = _write_model(scratch / "evil.py", clearance=6.6)
    if "." in str(outside.with_suffix("")):
        pytest.skip("the system temporary folder path contains a dot")
    declared = declared.format(escape=str(outside.with_suffix("")))
    project = _make_project(tmp_path / "proj")
    context = project_context_for_source(project / "experiments" / "case.experimentspec")
    with pytest.raises(ModelResolutionError) as caught:
        resolve_model_module(declared, context=context)
    assert caught.value.failure is ModelResolutionFailure.IMPORT_FAILED
    assert "not a valid dotted Python module path" in str(caught.value)


def test_missing_model_without_source_says_there_is_no_project_context() -> None:
    spec = parse_experiment_spec(SPEC_TEMPLATE.format(module="models.models_py.not_there"))
    with pytest.raises(ModelResolutionError) as caught:
        resolve_experiment_model_module(spec)
    assert caught.value.failure is ModelResolutionFailure.MISSING
    assert "no project context" in str(caught.value)


# -- project context derivation ---------------------------------------------------------


def test_project_context_is_the_nearest_marked_ancestor_and_ignores_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = _make_project(tmp_path / "proj")
    spec = _write_spec(project, "models.models_py.x")
    monkeypatch.chdir(tmp_path)
    first = project_context_for_source(spec)
    monkeypatch.chdir(project / "experiments")
    second = project_context_for_source(spec)
    assert first == second == ProjectContext(project.resolve(), spec.resolve(), ".pyxcybsim/config.json")


def test_a_spec_parsed_by_relative_path_keeps_its_project_after_cwd_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Review round 4: the project is fixed when the file is read, not when it is used."""

    project = _make_project(tmp_path / "proj")
    model_file = _write_model(project / "models" / "models_py" / "proj_depot.py", clearance=7.5)
    _write_spec(project, "models.models_py.proj_depot")
    monkeypatch.chdir(project)
    spec = parse_experiment_spec_file(Path("experiments") / "case.experimentspec")
    assert spec.source_name == str(Path("experiments") / "case.experimentspec")  # unchanged

    monkeypatch.chdir(tmp_path)
    resolved = resolve_experiment_model_module(spec)
    assert resolved.resolution.kind is ModelResolutionKind.PROJECT
    assert resolved.resolution.path == str(model_file.resolve())
    assert lower_experiment_spec(spec).provenance["model_resolution"]["path"] == str(
        model_file.resolve()
    )


def test_unmarked_folder_is_its_own_project() -> None:
    with tempfile.TemporaryDirectory() as scratch:
        folder = Path(scratch).resolve() / "plain"
        folder.mkdir()
        if owning_project_root(folder)[1] is not None:
            pytest.skip("the system temporary folder lies inside a marked project")
        context = project_context_for_source(folder / "case.experimentspec")
        assert context is not None
        assert (context.root, context.marker) == (folder, None)
        assert "no .pyxcybsim/config.json or pyproject.toml" in context.derivation


def test_the_installation_is_never_a_project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    install = _make_project(tmp_path / "install")
    monkeypatch.setattr(config_paths, "installation_root", lambda: install.resolve())
    assert project_context_for_source(install / "experiments" / "case.experimentspec") is None
    assert project_context_for_source(None) is None
