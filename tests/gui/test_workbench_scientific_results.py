"""C3 result evidence through the shared Workbench preparation and consent."""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from core.llm.assistance import AssistanceError
from core.models_mo.external_exports import export_external_outcomes
from core.scenarios.experiment_specs import run_experiment_spec, run_experiment_spec_file
from experiments.tutorial.fake_first.external_experimentspec_single_run_demo import run_fake_demo
from gui.pyxcybsim_workbench.services.result_artifact_service import (
    extract_experiment_result_tables,
)
from gui.pyxcybsim_workbench.services.scientific_file_context import scientific_file_summary
from gui.pyxcybsim_workbench.viewmodels.llm_assist import LlmQuestionInput
from tests.gui.test_workbench_llm_attachment_recovery import no_network as no_network
from tests.gui.test_workbench_llm_context_preview import prepare
from tests.gui.test_workbench_llm_execution import qt as qt
from tests.gui.test_workbench_llm_execution import setup, until, widget
from tests.gui.test_workbench_result_artifacts import INTERNAL_DATASET_SPEC

pytestmark = [pytest.mark.sandbox, pytest.mark.usefixtures("no_network")]
NATIVE_SPEC = Path(__file__).resolve().parents[2] / "experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec"


def test_historical_and_fake_first_files_are_independently_captured(tmp_path):
    adapter, calls = setup(tmp_path)
    history = tmp_path / "historic.csv"
    history.write_text("TIME,CONCENTRATION\n0,1\n1,4\n2,2\n", encoding="utf-8")
    observation = adapter.attachment(history)
    assert "TIME, CONCENTRATION" in scientific_file_summary(observation)
    assert "origin unavailable" in scientific_file_summary(observation)

    fixture = run_fake_demo()
    bundle = tmp_path / "external"
    outcome = fixture.outcome
    # The export bridge expects values under the selected public variable names.
    values = {item.name: outcome.values[item.external_name] for item in outcome.variables}
    export_external_outcomes((replace(outcome, values=values),), bundle)
    table = adapter.attachment(bundle / "external_long.csv")
    record_file = bundle / "external_metadata.json"
    record = adapter.attachment(record_file)
    inputs = LlmQuestionInput("Which comparisons are supported?", attachments=(observation, table, record))
    prepared = adapter.prepare(inputs)
    entries = {entry.role: entry for entry in prepared.shared.composition.entries}
    external = entries["scientific_result_record"]
    variable = fixture.outcome.variables[0]
    assert f"{variable.name} → {variable.external_name}" in external.locator
    assert fixture.outcome.backend_name in external.locator and "fake-first (recorded)" in external.locator
    assert "Association with a separate table is unverified" in external.locator
    assert external.text == record.text and record.raw_hash in external.locator
    assert any(entry.text == observation.text and entry.role == "scientific_result_file"
               for entry in prepared.shared.composition.entries)
    assert not calls
    updated = json.loads(record.text)
    updated["outcomes"][0]["variables"][0]["external_name"] = "changed-mapping"
    record_file.write_text(json.dumps(updated), encoding="utf-8")
    with pytest.raises(AssistanceError, match="attachment_changed_select_again"):
        adapter.ensure_source_current(prepared)

    updated["outcomes"][0]["provenance"].pop("fake_first")
    record_file.write_text(json.dumps(updated), encoding="utf-8")
    summary = scientific_file_summary(adapter.attachment(record_file))
    assert "real-runtime verification unavailable" in summary and "fake-first (recorded)" not in summary


def test_csv_excerpt_coverage_does_not_invent_columns(tmp_path):
    adapter, calls = setup(tmp_path)
    path = tmp_path / "historical.tsv"
    path.write_text("TIME\tAMOUNT\n0\t15\n1\t23\n", encoding="utf-8")
    selection = adapter.attachment(path, start=12, end=17)
    prepared = adapter.prepare(LlmQuestionInput("Explain the excerpt", attachments=(selection,)))
    entry, = prepared.shared.composition.entries
    assert entry.truncated and entry.text == selection.text
    assert "Selected text excerpt" in entry.locator and "column headings" not in entry.locator
    assert not calls


def test_dataset_declaration_preserves_observations_and_time_units():
    from gui.pyxcybsim_workbench.services.scientific_result_context import capture_experiment_result

    spec = INTERNAL_DATASET_SPEC.replace('    Ac = state:Ac unit=mg label="Central amount"\n', "")
    run = run_experiment_spec(spec)
    table, = extract_experiment_result_tables(run)
    captured = capture_experiment_result(run, table)
    declared = captured.with_declared_unit("µg/L")
    assert "Declared variables: Cp (mg/L)" in declared.summary
    assert "milligram / liter" in declared.summary
    assert "User-supplied value unit (unverified): µg/L" in declared.summary
    assert "Unit conflict" in declared.summary and declared.key != captured.key
    assert declared.text.split("Table (CSV)\n")[1] == captured.text.split("Table (CSV)\n")[1]


def test_native_table_and_metric_are_frozen_with_scoped_declaration(qt, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QInputDialog

    from gui.pyxcybsim_workbench.services.scientific_result_context import capture_experiment_result

    run = run_experiment_spec_file(NATIVE_SPEC)
    tables = extract_experiment_result_tables(run)
    observations = next(table for table in tables if table.artifact_name == "observations")
    metric = next(table for table in tables if table.artifact_name == "cmax_cp")
    dataset = capture_experiment_result(run, observations, source_path=NATIVE_SPEC)
    result = capture_experiment_result(run, metric, source_path=NATIVE_SPEC)
    assert all(value in dataset.text for value in (run.spec.name, "Cp", "Ac", "mg/L", "24")), dataset.text
    assert "cmax_cp" in result.text and "mg/L" in result.text
    assert "maximum" in result.text.lower()
    assert not dataset.can_declare_unit and result.can_declare_unit

    adapter, calls = setup(tmp_path, remote=True)
    panel = widget(adapter)
    panel.resize(480, 730)
    panel.show()
    ui = panel.execution
    try:
        panel.add_scientific_result(result)
        ui.question.setPlainText("What does this result measure, and what remains uncertain?")
        first = prepare(qt, ui)
        text = ui.prepared_context_text.toPlainText()
        assert first.preview.preview_hash in text and result.text.replace("\r\n", "\n").strip() in text
        assert "not yet sent" in ui.prepared_context_status.text().lower()
        serialized = json.loads(json.loads(first.preview.serialized_messages)["user"])["context"]
        context = next(entry for entry in serialized if entry["role"] == "scientific_result")
        assert context["text"] == result.text and context["handle"] == result.key
        assert not calls

        declaration = result.with_declared_unit("µg/L")
        assert result.key != declaration.key and "µg/L" not in result.text
        assert "µg/L" in declaration.text and "mg/L" in declaration.text
        assert "conflict" in declaration.text.lower()
        monkeypatch.setattr(QInputDialog, "getText", lambda *args, **kwargs: ("µg/L", True))
        ui.tabs.setCurrentWidget(ui.sources_page)
        ui.sources_page.declare_result_unit.click()
        assert ui.prepared is None and not ui.preview.toPlainText()
        assert "conflict" in ui.sources_page.result_summary.toPlainText().lower()
        updated = prepare(qt, ui)
        assert updated.inputs.scientific_results == (declaration,)
        assert updated.preview.preview_hash != first.preview.preview_hash

        ui.chat_button.click()
        ui.normal_send_button.click()
        until(qt, lambda: not ui.property("execution_active"))
        assert ui.consent_decline.isVisible() and not calls
        ui.consent_decline.click()
        assert ui.prepared is None and "remains uncertain" in ui.question.toPlainText()
        assert not calls
    finally:
        panel.close()


def test_attach_dataset_focuses_its_source_receipt(qt, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog

    adapter, calls = setup(tmp_path)
    first_path = tmp_path / "profiles" / "results.tsv"
    latest_path = tmp_path / "historical" / "results.tsv"
    first_path.parent.mkdir()
    latest_path.parent.mkdir()
    first_path.write_text("TIME\tAMOUNT\n0\t15\n", encoding="utf-8")
    latest_path.write_text("TIME\tCONCENTRATION\n0\t23\n", encoding="utf-8")
    paths = iter((first_path, latest_path))
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *args, **kwargs: ([str(next(paths))], ""))
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    page = ui.sources_page
    try:
        ui.tabs.setCurrentWidget(page)
        page.attach_dataset.click()
        until(qt, lambda: not ui.property("execution_active"))
        assert "results.tsv" in page.result_choices.currentText()
        assert "profiles" in page.result_choices.currentText()
        ui.question.setPlainText("What evidence is available?")
        prepare(qt, ui)
        ui.tabs.setCurrentWidget(page)
        page.attach_dataset.click()
        until(qt, lambda: not ui.property("execution_active"))
        assert ui.prepared is None and not ui.preview.toPlainText()
        assert page.result_choices.count() == 2
        assert "results.tsv" in page.result_choices.currentText()
        assert "historical" in page.result_choices.currentText()
        assert page.result_choices.itemText(0) != page.result_choices.itemText(1)
        assert "TIME, CONCENTRATION" in page.result_summary.toPlainText()
        assert not calls
    finally:
        panel.close()


def test_reselecting_identical_monitor_result_after_budget_change_keeps_declaration(qt, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QInputDialog, QPushButton, QTabWidget

    from gui.pyxcybsim_workbench.services.experiment_execution_service import (
        run_internal_experiment_spec,
    )
    from gui.pyxcybsim_workbench.viewmodels.execution import ExperimentExecutionRequest
    from gui.pyxcybsim_workbench.widgets.monitor_workspace import (
        create_monitor_workspace,
        populate_monitor_with_execution_result,
    )

    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    page = ui.sources_page
    monitor = create_monitor_workspace(on_result_selected=ui.add_monitor_result)
    try:
        run = run_internal_experiment_spec(ExperimentExecutionRequest(NATIVE_SPEC))
        assert run.ok, run.message
        populate_monitor_with_execution_result(monitor, run)
        metrics = monitor.findChild(QTabWidget, "monitor_metrics_table_tabs")
        index = next(i for i in range(metrics.count()) if metrics.tabText(i).startswith("cmax_cp:"))
        add = metrics.widget(index).findChild(QPushButton, "monitor_add_assistant_result")

        ui.selection_envelope.setCurrentIndex(0)  # Compact
        add.click()
        until(qt, lambda: not ui.property("execution_active"))
        monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: ("µg/L", True))
        page.declare_result_unit.click()
        declared = page.result_choices.currentData()
        assert declared.declared_unit == "µg/L"

        ui.selection_envelope.setCurrentIndex(1)  # Full files
        add.click()
        until(qt, lambda: not ui.property("execution_active"))
        assert page.result_choices.count() == 1
        assert page.result_choices.currentData().key == declared.key
        assert "User-supplied value unit (unverified): µg/L" in page.result_summary.toPlainText()

        ui.question.setPlainText("How was this maximum measured?")
        prepared = prepare(qt, ui)
        result_entries = [item for item in prepared.preview.context.items if item.role == "scientific_result"]
        assert [item.handle for item in result_entries] == [declared.key]
        assert "User-supplied value unit (unverified): µg/L" in ui.prepared_context_text.toPlainText()
        assert not calls
    finally:
        monitor.close()
        panel.close()


@pytest.mark.parametrize("remove_all", [False, True], ids=["single", "all"])
def test_removing_scientific_attachments_updates_sources_and_revokes_consent(qt, tmp_path, monkeypatch, remove_all):
    from PySide6.QtWidgets import QFileDialog, QInputDialog

    adapter, calls = setup(tmp_path, remote=True)
    path = tmp_path / "historical.csv"
    companion = tmp_path / "observations.tsv"
    path.write_text("TIME,VALUE\n0,1\n", encoding="utf-8")
    companion.write_text("TIME\tVALUE\n0\t2\n", encoding="utf-8")
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *a, **k: ([str(path), str(companion)], ""))
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    page = ui.sources_page
    try:
        ui.tabs.setCurrentWidget(page)
        page.attach_dataset.click()
        until(qt, lambda: not ui.property("execution_active"))
        assert page.result_choices.count() == 2

        draft = "What observations do the selected files contain?"
        ui.question.setPlainText(draft)
        previous = prepare(qt, ui)
        assert all(name in ui.prepared_context_text.toPlainText() for name in (path.name, companion.name))
        ui.chat_button.click()
        ui.normal_send_button.click()
        until(qt, lambda: ui._consent_prepared is previous)
        assert ui.consent_decline.isVisible()

        if remove_all:
            monkeypatch.setattr(QInputDialog, "getItem", lambda *a, **k: ("All attachments", True))
            ui.remove_attachment()
        else:
            menu_action = next(action for action in ui.attachment_menu.actions()
                               if action.text().startswith(f"Remove {path.name} ·"))
            menu_action.trigger()

        assert ui.prepared is None and ui._consent_prepared is None
        assert not ui.consent_decline.isVisible() and not ui.prepared_context_exact.isEnabled()
        assert previous.preview.preview_hash not in ui.prepared_context_text.toPlainText()
        assert not ui.preview.toPlainText()
        assert ui.question.toPlainText() == draft and not calls
        assert page.result_choices.count() == (0 if remove_all else 1)
        if remove_all:
            assert page.result_summary.toPlainText() == "" and ui.source_context_bar.isHidden()
        else:
            assert companion.name in page.result_choices.currentText()

        current = prepare(qt, ui)
        names = [Path(item.resolved_path).name for item in current.inputs.attachments]
        assert names == ([] if remove_all else [companion.name])
        preview_text = ui.prepared_context_text.toPlainText()
        assert path.name not in preview_text
        assert (companion.name in preview_text) is (not remove_all)
        assert not calls
    finally:
        panel.close()
