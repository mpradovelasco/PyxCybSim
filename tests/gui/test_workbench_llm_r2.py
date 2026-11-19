"""RDX-2-R2 complete user flows; isolated state and offline providers only."""
import json
import socket
import statistics
import time
from dataclasses import replace

import pytest
from test_workbench_llm_budgeting import install_luna, policy
from test_workbench_llm_chat import memory_bytes
from test_workbench_llm_execution import setup, until, widget
from test_workbench_llm_workflows import qt as qt

from core.llm import contracts as c

pytestmark = [pytest.mark.sandbox, pytest.mark.usefixtures("llm_evidence_date")]


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def denied(*args, **kwargs):
        pytest.fail('Unexpected real network')
    monkeypatch.setattr(socket.socket, 'connect', denied)
    monkeypatch.setattr(socket.socket, 'connect_ex', denied)


def test_conversation_controls_are_usable_without_settings(qt, tmp_path):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    panel.resize(720, 840)
    panel.show()
    ui = panel.execution
    try:
        qt.processEvents()
        assert ui.tabs.currentIndex() == 0
        for name in ('profile', 'model', 'intent', 'output_preset', 'output_mode', 'selection_envelope'):
            assert getattr(ui, name).isVisible(), name
        QTest.keyClick(ui.output_mode, Qt.Key.Key_Down)
        assert ui.output_mode.currentIndex() == 1
        ui.question.setPlainText('Use the automatic length without a capacity declaration')
        QTest.mouseClick(ui.normal_send_button, Qt.MouseButton.LeftButton)
        until(qt, lambda: len(ui.conversation.turns) == 2, timeout=10)
        assert ui.conversation.turns[-1].status == 'completed'
        assert calls[-1][1]['max_output_tokens'] <= 800
        assert ui.tabs.currentIndex() == 0
    finally:
        panel.close()


def test_readonly_task_preserves_crlf_without_ownership_or_settings(qt, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog
    from test_workbench_llm_execution import FakeProvider
    from test_workbench_llm_workflows import structured

    from core.llm.providers.base import LLMResponse
    from gui.pyxcybsim_workbench.services.llm_assist_service import (
        SourceFreshness,
        workflow_source_freshness,
    )

    adapter, calls = setup(tmp_path)
    source = '# inert source\r\nx = 1\r\n'
    path = adapter.project / 'read_only.py'
    path.write_bytes(source.encode())
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            return LLMResponse(structured(candidate=None), kwargs['model'], {})
    adapter.service._route_factory = lambda route: Provider(route, calls)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        ui.intent.setCurrentText('Explain')
        ui.workflow_format.setCurrentText("Prompt-only JSON")
        monkeypatch.setattr(QFileDialog, 'getOpenFileName', lambda *a, **k: (str(path), ''))
        ui.choose_artifact()
        ui.question.setPlainText('Explain this inert source')
        assert ui.inputs().mode is c.Mode.STANDARD and not ui.user_owned.isChecked()
        ui.normal_send_button.click()
        until(qt, lambda: len(ui.conversation.turns) == 2, timeout=10)
        assert ui.conversation.turns[-1].status == 'completed', ui.notice.text()
        assert json.loads(calls[0]['user'])['context'][0]['text'] == source
        outcome = next(card.workflow for card in ui._session_cards if card.workflow is not None)
        assert outcome.result.candidate is None and not outcome.result.validation
        assert workflow_source_freshness(outcome) is SourceFreshness.CURRENT
        assert path.read_bytes() == source.encode() and ui.tabs.currentIndex() == 0
    finally:
        panel.close()


def test_auto_manual_and_custom_response_limits_are_applied(qt, tmp_path):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        for index, mode, expected in ((2, 0, 4096), (3, 1, 800), (1, 0, 2048)):
            ui.output_preset.setCurrentIndex(index)
            ui.output_mode.setCurrentIndex(mode)
            ui.question.setPlainText(f'Response configuration {index}/{mode}')
            count = len(calls)
            QTest.mouseClick(ui.normal_send_button, Qt.MouseButton.LeftButton)
            until(qt, lambda count=count: len(ui.conversation.turns) == 2 * (count + 1), timeout=10)
            assert calls[-1][1]['max_output_tokens'] == expected
            assert ui.tabs.currentIndex() == 0
        ui.output_preset.setCurrentIndex(4)
        assert ui.tabs.currentIndex() == 0 and ui.output.isVisible()
        ui.output.setValue(3000)
        ui.navigate(0)
        ui.question.setPlainText('Custom explicit maximum')
        ui.normal_send_button.click()
        until(qt, lambda: len(ui.conversation.turns) == 8, timeout=10)
        assert calls[-1][1]['max_output_tokens'] == 3000
        assert not ui._capacity_declarations
    finally:
        panel.close()


@pytest.mark.parametrize('code', ['provider_configuration_invalid', 'credential_missing', 'provider_sdk_unavailable', 'incomplete'])
def test_normal_failure_recovery_preserves_draft_and_has_no_retry(qt, tmp_path, code):
    from test_workbench_llm_execution import FakeProvider

    from core.llm.providers.base import IncompleteGeneration, ProviderDiagnostic

    adapter, calls = setup(tmp_path)
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            calls.append(kwargs)
            if code == 'incomplete':
                raise IncompleteGeneration(reason='max_output_tokens',
                    usage=c.Usage(output_tokens=800, reasoning_tokens=700), visible_text='Partial prose')
            raise ProviderDiagnostic(code)
    adapter.service._route_factory = lambda route: Provider(route, calls)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        ui.question.setPlainText('Recover this question')
        ui.normal_send_button.click()
        until(qt, lambda: len(ui.conversation.turns) == 2, timeout=10)
        assert len(calls) == 1 and ui.conversation.turns[-1].status != 'completed'
        assert ui.notice.isVisible() and ui.tabs.currentIndex() == 0
        if code == 'incomplete':
            assert '800' in ui.notice.text() and '700' in ui.notice.text() and 'subset' in ui.notice.text()
        else:
            assert 'Diagnostic:' not in ui.notice.text(), ui.notice.text()
        ui.restore_draft_button.click()
        assert ui.question.toPlainText() == 'Recover this question'
        assert not ui.timer.isActive()
    finally:
        panel.close()


def test_cancel_during_request_keeps_new_draft_and_rejects_late_answer(qt, tmp_path):
    import threading

    from test_workbench_llm_execution import FakeProvider

    adapter, calls = setup(tmp_path)
    entered, release = threading.Event(), threading.Event()
    class Provider(FakeProvider):
        def generate(self, **kwargs):
            entered.set()
            assert release.wait(5)
            return super().generate(**kwargs)
    adapter.service._route_factory = lambda route: Provider(route, calls)
    panel = widget(adapter)
    ui = panel.execution
    try:
        ui.question.setPlainText('Original request')
        ui.normal_send_button.click()
        until(qt, entered.is_set)
        ui.question.setPlainText('New draft')
        ui.cancel_button.click()
        release.set()
        until(qt, lambda: not ui.property('execution_active'))
        assert ui.question.toPlainText() == 'New draft'
        assert all(turn.status != 'completed' for turn in ui.conversation.turns if turn.role == 'assistant')
        assert 'cancel' in ui.status.text().lower() and not ui.timer.isActive()
    finally:
        release.set()
        panel.close()


def test_capacity_dialog_binds_session_model_without_reverting_it(qt, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QDialog, QSpinBox

    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    ui = panel.execution
    try:
        ui.model.setEditText('session-model')
        ui.question.setPlainText('Preserve draft')
        def accept(dialog):
            for spin in dialog.findChildren(QSpinBox):
                spin.setValue(100_000)
            return QDialog.DialogCode.Accepted
        monkeypatch.setattr(QDialog, 'exec', accept)
        ui.declare_capacity()
        assert ui.selected_model_id() == 'session-model'
        ui.prepare_button.click()
        until(qt, lambda: not ui.property('execution_active'))
        assert ui.prepared is not None, ui.status.text()
        route = ui.prepared.preview.routes[0]
        assert route.model.requested == 'session-model'
        assert ui._capacity_declarations[0].route_hash == c.contract_hash(route)
        assert ui.prepared.preview.budget_assessment.routes[0].capacity_provenance == 'DECLARED'
        assert not calls and ui.question.toPlainText() == 'Preserve draft'
    finally:
        panel.close()


@pytest.mark.parametrize('floating', [False, True])
def test_conversation_native_layout_and_secondary_return(qt, tmp_path, monkeypatch, floating):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from test_workbench_llm_ux1 import workbench

    window, _, calls = workbench(tmp_path, monkeypatch)
    window.resize(1300, 900)
    window.show()
    window._toggle_assistant(True)
    dock = window._assistant_dock
    dock.setFloating(floating)
    if floating:
        dock.resize(480, 800)
    else:
        window.resizeDocks([dock], [480], Qt.Orientation.Horizontal)
    ui = window._llm_assist_panel.execution
    try:
        qt.processEvents()
        for control in (ui.model, ui.intent, ui.effort, ui.output_preset, ui.output_mode,
                        ui.selection_envelope, ui.question, ui.normal_send_button):
            assert control.isVisible()
            assert control.width() > 30 and control.width() <= ui.width()
        QTest.mouseClick(ui.question.viewport(), Qt.MouseButton.LeftButton)
        QTest.keyClicks(ui.question, 'Draft from keyboard')
        for index in (1, 3, 4, 2, 0):
            ui.navigate(index)
            until(qt, lambda: not ui.property('execution_active'))
        assert ui.question.toPlainText() == 'Draft from keyboard'
        assert ui.question.height() >= 50 and ui.session.height() >= 100
        capture = tmp_path / f'conversation-{floating}.png'
        assert dock.grab().save(str(capture))
        print('R2_NATIVE_LAYOUT=' + json.dumps(dict(qpa=qt.platformName(), floating=floating,
            dpi=ui.logicalDpiY(), dpr=ui.devicePixelRatioF(), viewport=[ui.width(), ui.height()], capture=str(capture))))
        assert not calls and not ui.timer.isActive() and not ui.activity_timer.isActive()
    finally:
        window.close()


def test_installed_adapter_metadata_alias_can_select_effort(qt, tmp_path):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    adapter, calls = setup(tmp_path)
    install_luna(adapter)
    profile, _ = adapter.service.state.selected_profile('luna')
    adapter.service.state.put(replace(profile, generation=replace(profile.generation,
        provider=replace(profile.generation.provider, version='1'))))
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        ui.profile.setCurrentText('luna')
        assert ui.effort.isVisible()
        QTest.keyClick(ui.effort, Qt.Key.Key_Down)
        assert ui.inputs().reasoning_effort == 'none'
        ui.question.setPlainText('Explain the supplied question')
        ui.normal_send_button.click()
        until(qt, lambda: ui._consent_prepared is not None, timeout=10)
        assert not calls
        ui.consent_accept.click()
        until(qt, lambda: len(ui.conversation.turns) == 2, timeout=10)
        assert calls[-1][1]['reasoning_effort'] == 'none'
        assert ui.tabs.currentIndex() == 0
    finally:
        panel.close()


@pytest.mark.parametrize('suffix', ['.py', '.modelspec', '.experimentspec'])
def test_whole_scientific_attachment_normal_send(qt, tmp_path, monkeypatch, suffix):
    import ast
    from pathlib import Path

    from PySide6.QtWidgets import QFileDialog

    adapter, calls = setup(tmp_path)
    source = 'x = 1\r\n'
    if suffix != '.py':
        # Reuse existing valid synthetic declarations as literals; never import their model/runtime.
        filename, name = ('test_model_spec_parser_linear.py', 'COMPLETE_LINEAR_SPEC') if suffix == '.modelspec' else (
            'test_experiment_spec_validator.py', 'VALID_SPEC_TEXT')
        tree = ast.parse((Path(__file__).parents[1] / filename).read_text(encoding='utf-8'))
        source = next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == name for target in node.targets)).replace('\n', '\r\n')
    source += '# inert scientific source α, mg/h\r\n' * 1200
    assert 12000 < len(source) < 96000
    path = adapter.project / ('synthetic' + suffix)
    path.write_bytes(source.encode('utf-8'))
    before = path.read_bytes()
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        monkeypatch.setattr(QFileDialog, 'getOpenFileNames', lambda *a, **k: ([str(path)], ''))
        ui.choose_attachment()
        until(qt, lambda: not ui.property('execution_active'), timeout=10)
        assert len(ui._attachments) == 1, ui.notice.text()
        assert ui._attachments[0].text == source
        ui.question.setPlainText('Discuss this text; do not execute it')
        ui.normal_send_button.click()
        until(qt, lambda: len(ui.conversation.turns) == 2, timeout=12)
        assert json.loads(calls[-1][1]['user'])['context'][0]['text'] == source
        assert path.read_bytes() == before
        assert ui.tabs.currentIndex() == 0
    finally:
        panel.close()


def test_complete_prepare_latency_observation(qt, tmp_path):
    """Matched incoming/final full UI path, distinct from assess_budget timing."""
    from PySide6.QtCore import QTimer
    from PySide6.QtTest import QTest

    adapter, calls = setup(tmp_path)
    panel = widget(adapter)
    panel.resize(720, 840)
    panel.show()
    ui = panel.execution
    ui._capacity_declarations = policy(adapter).declarations
    ui.refresh_models()
    ui.selection_envelope.setCurrentIndex(1)
    path = adapter.project / 'latency.py'
    samples = []
    memory_before = memory_bytes()
    try:
        for source, context in [('x' * 96000, 'y' * 32000), ('😀' * 96000, 'α' * 32000), ('#"\\\n' * 16000, 'z' * 32000)]:
            path.write_bytes(source.encode('utf-8'))  # Match declared fixture bytes; no Windows newline expansion.
            ui.target.setText(str(path))
            ui.context.setPlainText(context)
            ui.question.setPlainText('Review supplied text')
            ticks = []
            timer = QTimer()
            timer.setInterval(5)
            timer.timeout.connect(lambda ticks=ticks: ticks.append(time.perf_counter()))
            QTest.qWait(30)
            start = time.perf_counter()
            ticks.append(start)
            timer.start()
            ui.prepare_button.click()
            dispatch = 1000 * (time.perf_counter() - start)
            until(qt, lambda: not ui.property('execution_active'), timeout=20)
            timer.stop()
            ticks.append(time.perf_counter())
            assert ui.prepared is not None, ui.status.text()
            gaps = [1000 * (b - a) for a, b in zip(ticks[:-1], ticks[1:], strict=True)]
            samples.append(dict(total_ms=1000 * (time.perf_counter() - start), dispatch_ms=dispatch,
                max_gap_ms=max(gaps), p95_gap_ms=sorted(gaps)[int(.95 * (len(gaps) - 1))],
                event_count=len(gaps), source_chars=len(source), context_chars=len(context)))
            assert not ui.timer.isActive() and not ui.activity_timer.isActive()
        print('R2_FULL_PREPARE=' + json.dumps(dict(qpa=qt.platformName(), dpi=panel.logicalDpiY(),
            dpr=panel.devicePixelRatioF(), viewport=[panel.width(), panel.height()], samples=samples,
            median_ms=statistics.median(s['total_ms'] for s in samples), memory_before=memory_before,
            memory_after=memory_bytes())))
        assert not calls
    finally:
        panel.close()


def test_attachment_to_consent_full_user_latency(qt, tmp_path, monkeypatch):
    """Includes attachment read/inspection, preparation and consent presentation."""
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QFileDialog

    adapter, calls = setup(tmp_path, remote=True)
    panel = widget(adapter)
    panel.resize(480, 840)
    panel.show()
    ui = panel.execution
    path = adapter.project / 'full_read.py'
    source = '#' + '😀' * 95999
    path.write_bytes(source.encode('utf-8'))
    monkeypatch.setattr(QFileDialog, 'getOpenFileNames', lambda *a, **k: ([str(path)], ''))
    samples = []
    memory_before = memory_bytes()
    try:
        for iteration in range(5):
            ui._attachments = ()
            ui.update_context_status()
            ui.context.setPlainText('α' * 32000)
            ui.question.setPlainText(f'Explain the exact text {iteration}')
            ticks = [time.perf_counter()]
            timer = QTimer()
            timer.setInterval(5)
            timer.timeout.connect(lambda ticks=ticks: ticks.append(time.perf_counter()))
            timer.start()
            ui.choose_attachment()
            until(qt, lambda: not ui.property('execution_active'), timeout=10)
            attached = time.perf_counter()
            assert ui._attachments[0].text == source
            ui.normal_send_button.click()
            until(qt, lambda: ui._consent_prepared is not None, timeout=10)
            ticks.append(time.perf_counter())
            timer.stop()
            gaps = [1000 * (b - a) for a, b in zip(ticks[:-1], ticks[1:], strict=True)]
            samples.append(dict(attach_ms=1000 * (attached - ticks[0]),
                send_to_consent_ms=1000 * (ticks[-1] - attached), total_ms=1000 * (ticks[-1] - ticks[0]),
                max_event_gap_ms=max(gaps), p95_event_gap_ms=sorted(gaps)[int(.95 * (len(gaps) - 1))]))
            assert ui.tabs.currentIndex() == 0 and not calls
            assert not ui.timer.isActive() and not ui.activity_timer.isActive()
            ui.decline_remote()
        assert not ui._capacity_declarations
        print('R2_ATTACH_SEND=' + json.dumps(dict(qpa=qt.platformName(), dpi=panel.logicalDpiY(),
            dpr=panel.devicePixelRatioF(), viewport=[panel.width(), panel.height()], samples=samples,
            median_ms=statistics.median(s['total_ms'] for s in samples),
            p95_ms=sorted(s['total_ms'] for s in samples)[-1], memory_before=memory_before, memory_after=memory_bytes())))
        # Broad responsiveness ceiling, distinct from the lower-level benchmark.
        assert max(s['total_ms'] for s in samples) < 2000
        assert max(s['max_event_gap_ms'] for s in samples) < 500
    finally:
        panel.close()


def test_refresh_select_effort_and_send_through_sdk(qt, tmp_path, monkeypatch):
    import httpx
    from openai import OpenAI
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QMessageBox

    from core.llm.providers.openai_provider import OpenAIProvider

    adapter, _ = setup(tmp_path)
    install_luna(adapter)
    calls = []
    def respond(request):
        calls.append((request.method, str(request.url), request.content))
        if request.method == 'GET':
            return httpx.Response(200, json={'object': 'list', 'data': [dict(id=name, created=0,
                object='model', owned_by='fixture') for name in ('gpt-6-luna', 'unqualified-model')]})
        return httpx.Response(200, json=dict(id='fixture', object='response', created_at=0,
            model='gpt-6-luna', status='completed', output=[dict(type='message', id='message',
                role='assistant', status='completed', content=[dict(type='output_text',
                    text='A complete synthetic answer.', annotations=[])])]))
    def factory(route):
        provider = OpenAIProvider(client=OpenAI(api_key='fixture', max_retries=0,
            http_client=httpx.Client(transport=httpx.MockTransport(respond), trust_env=False)))
        provider.route_identity = route
        return provider
    adapter.service._route_factory = factory
    before = adapter.service.state.export(c.StateOwner.USER)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        ui.profile.setCurrentText('luna')
        ui.question.setPlainText('Private draft must not appear in a model listing')
        assert not calls
        monkeypatch.setattr(QMessageBox, 'question', lambda *a, **k: QMessageBox.StandardButton.No)
        ui.manage_profiles()
        editor = ui.profile_editor
        editor.profiles.setCurrentRow(next(i for i in range(editor.profiles.count()) if editor.profiles.item(i).text() == 'luna'))
        QTest.mouseClick(editor.favorite_refresh, Qt.MouseButton.LeftButton)
        assert not calls and ui.question.toPlainText().startswith('Private draft')
        monkeypatch.setattr(QMessageBox, 'question', lambda *a, **k: QMessageBox.StandardButton.Yes)
        QTest.mouseClick(editor.favorite_refresh, Qt.MouseButton.LeftButton)
        until(qt, lambda: editor._worker is None, timeout=10)
        assert calls == [('GET', 'https://api.openai.com/v1/models', b'')]
        assert 'models listed' in editor.favorite_status.text()
        editor.reject()
        qt.processEvents()
        index = next(i for i in range(ui.model.count()) if ui.model.itemText(i) == 'gpt-6-luna')
        ui.model.setCurrentIndex(index)
        ui.effort.setCurrentText('high')
        ui.normal_send_button.click()
        until(qt, lambda: ui._consent_prepared is not None, timeout=10)
        assert len(calls) == 1
        ui.consent_accept.click()
        until(qt, lambda: len(ui.conversation.turns) == 2, timeout=10)
        payload = json.loads(calls[1][2])
        assert payload['reasoning'] == {'effort': 'high'} and payload['store'] is False
        assert payload['model'] == 'gpt-6-luna' and payload['max_output_tokens'] == 800
        assert ui.conversation.turns[-1].text == 'A complete synthetic answer.'
        ui.question.setPlainText('Follow-up without automatic history')
        ui.normal_send_button.click()
        until(qt, lambda: ui._consent_prepared is not None, timeout=10)
        assert not ui._consent_prepared.inputs.history
        ui.consent_accept.click()
        ui.question.setPlainText('Next draft while working')
        until(qt, lambda: len(ui.conversation.turns) == 4, timeout=10)
        assert ui.question.toPlainText() == 'Next draft while working'
        assert adapter.service.state.export(c.StateOwner.USER) == before
        assert ui.tabs.currentIndex() == 0
    finally:
        panel.close()


def test_discovered_model_change_expires_consent_without_changing_destination(qt, tmp_path):
    from test_workbench_llm_execution import FakeProvider

    from core.llm.providers.base import ModelList

    adapter, calls = setup(tmp_path)
    listings = []
    class Provider(FakeProvider):
        def list_models(self, **kwargs):
            listings.append(kwargs)
            return ModelList(('different-model',))
    adapter.service._route_factory = lambda route: Provider(route, calls)
    panel = widget(adapter)
    ui = panel.execution
    try:
        ui.question.setPlainText('Keep draft')
        ui.prepare_button.click()
        until(qt, lambda: ui.prepared is not None)
        previous = ui.prepared
        ui.cancel()
        ui.manage_profiles()
        editor = ui.profile_editor
        editor.favorite_refresh.click()
        until(qt, lambda: editor._worker is None)
        from PySide6.QtCore import Qt
        item = next(editor.favorite_list.item(i) for i in range(editor.favorite_list.count())
            if editor.favorite_list.item(i).data(Qt.ItemDataRole.UserRole) == 'different-model')
        item.setCheckState(Qt.CheckState.Checked)
        editor.save()
        editor.reject()
        qt.processEvents()
        ui.model.setCurrentIndex(ui.model.findText('different-model'))
        assert ui.prepared is None and not ui.egress.isChecked()
        assert ui.question.toPlainText() == 'Keep draft'
        ui.normal_send_button.click()
        until(qt, lambda: len(ui.conversation.turns) == 2, timeout=10)
        assert calls[-1][1]['model'] == 'different-model'
        assert listings[0]['runtime'] == previous.preview.routes[0].runtime
        assert not ui.timer.isActive()
    finally:
        panel.close()


def test_oversize_error_offers_excerpt_and_failed_selection_blocks_send(qt, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog, QInputDialog

    adapter, calls = setup(tmp_path)
    path = adapter.project / 'large.py'
    source = '#' + 'x' * 100000
    path.write_text(source, encoding='utf-8')
    panel = widget(adapter)
    ui = panel.execution
    try:
        monkeypatch.setattr(QFileDialog, 'getOpenFileNames', lambda *a, **k: ([str(path)], ''))
        ui.question.setPlainText('Keep this question')
        ui.choose_attachment()
        until(qt, lambda: not ui.property('execution_active'))
        notice = ui.notice.text()
        assert 'large.py not included' in notice and 'Selection exceeds the file limit' in notice
        assert 'Choose Excerpt' in notice
        ui.normal_send_button.click()
        assert not calls and not ui._attachments and ui.question.toPlainText() == 'Keep this question'
        monkeypatch.setattr(QInputDialog, 'getText', lambda *a, **k: ('0:80000', True))
        ui.excerpt_button.click()
        until(qt, lambda: not ui.property('execution_active'))
        assert ui._attachments[0].text == source[:80000]
        assert 'explicit excerpt' in ui.context_status.toolTip()
        ui.normal_send_button.click()
        until(qt, lambda: len(ui.conversation.turns) == 2, timeout=10)
        selected = json.loads(calls[-1][1]['user'])['context'][0]
        assert selected['text'] == source[:80000] and selected['truncated']
    finally:
        panel.close()
