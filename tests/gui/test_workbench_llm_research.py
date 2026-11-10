"""Offscreen Workbench research controls and independent Send consent."""
import json
import threading
from dataclasses import replace
from urllib.parse import parse_qs, urlsplit

import pytest
from test_workbench_llm_execution import preview, qt, setup, until, widget  # noqa: F401

from core.llm import contracts as c
from core.llm.providers.base import LLMResponse
from core.llm.research import GRANT_SECONDS, ResearchStatus
from core.llm.research_europe_pmc import ARTICLE, EuropePMC

pytestmark = pytest.mark.sandbox
TARGET_PMID = "11237011"
TARGET_QUERY = f"EXT_ID:{TARGET_PMID} AND SRC:MED"
TARGET_ARTICLE = f"{ARTICLE}MED/{TARGET_PMID}"


class FakeLiterature:
    def __init__(self, pause=None):
        self.pause = pause
        self.calls = []
        self.empty = False
        self.abstract_unavailable = False

    def get(self, url, limits, *, cancelled, before_send, on_response):
        before_send()
        query = parse_qs(urlsplit(url).query)
        self.calls.append(query)
        if self.pause:
            self.pause()
        on_response()
        target = dict(source="MED", id=TARGET_PMID, pmid=TARGET_PMID, title="<b>Fixture &amp; inference</b>",
                      pmcid="PMC1234567", doi="10.1234/fixture", authorString="Example AB", pubYear="2001")
        records = [target]
        if query["query"] != [TARGET_QUERY]:
            records.append(dict(source="MED", id="654321", title="Second record"))
        if query["resultType"] == ["core"]:
            target["journalInfo"] = {"journal": {"title": "Fixture Journal"}}
            if not self.abstract_unavailable:
                target["abstractText"] = ("<p>Limited evidence.</p>"
                    '<script>secret tag</script><img src="https://fixture.invalid/pixel">')
        if self.empty:
            records = []
        return json.dumps({"hitCount": len(records), "resultList": {"result": records}}).encode()


def open_research(ui, qapp):
    ui.research_button.click()
    qapp.processEvents()
    assert ui.tabs.currentWidget() is ui.research_page
    return ui.research_page


def run_research(page, ui, qapp):
    page.send.click()
    until(qapp, lambda: not ui.property("execution_active"))


@pytest.mark.parametrize(("blocker", "notice"), [
    ("user", "Your user settings disallow remote operations"),
    ("project", "This project disallows remote operations"),
    ("profile", "Profile fixture disallows remote operations"),
])
def test_blocked_research_identifies_permission_and_offers_local_recovery(qt, tmp_path, blocker, notice):  # noqa: F811
    adapter, generated = setup(tmp_path, remote=blocker != "profile")
    state = adapter.service.state
    user = state.read(c.StateOwner.USER)
    user["privacy"]["allow_remote"] = blocker != "user"
    state.save(c.StateOwner.USER, user)
    if blocker == "project":
        project = state.read(c.StateOwner.PROJECT)
        project["context_policy"]["allow_remote"] = False
        state.save(c.StateOwner.PROJECT, project)
    if blocker == "profile":
        profile, _ = state.selected_profile()
        state.put(replace(profile, profile_id="allowed", allow_remote_egress=True))

    fixture = FakeLiterature()
    adapter.service._research_backend = EuropePMC(fixture=fixture)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        page = open_research(ui, qt)
        page.enabled.click()
        page.query.setText(TARGET_QUERY)
        page.search.click()
        assert page.status.text().startswith("Search blocked.") and notice in page.status.text()
        assert page.permission_fix.isVisible() and not page.send.isVisible()
        assert not page.session().receipts and not fixture.calls and not generated
        page.permission_fix.click()
        if blocker == "profile":
            assert ui.profile.isVisible()
            ui.profile.setCurrentText("allowed")
            ui.navigate(0)
            page = open_research(ui, qt)
            assert not page.permission_fix.isVisible() and page.query.text() == TARGET_QUERY
            assert "Assistant profile changed" in page.status.text()
            page.search.click()
            assert page.send.isVisible() and TARGET_QUERY in page.preview.toPlainText()
        else:
            assert ui.profile_editor.isVisible()
            if blocker == "user":
                ui.profile_editor.user_remote.setChecked(True)
                ui.profile_editor.save_button.click()
                assert state.read(c.StateOwner.USER)["privacy"]["allow_remote"]
                assert not page.permission_fix.isVisible() and page.query.text() == TARGET_QUERY
            ui.profile_editor.close()
            if blocker == "user":
                page.search.click()
                assert page.send.isVisible() and TARGET_QUERY in page.preview.toPlainText()
        assert not fixture.calls and not generated
    finally:
        panel.close()


def test_search_retrieve_and_answer_use_distinct_permissions(qt, tmp_path, monkeypatch):  # noqa: F811
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QDesktopServices

    generated = []
    opened = []

    class Interpretation:
        def __init__(self, route):
            self.route_identity = route

        def generate(self, **kwargs):
            generated.append(kwargs)
            item, = json.loads(kwargs["user"])["context"]
            return LLMResponse("A limited inference [" + item["handle"] + "]\n\n```broken fence",
                               kwargs["model"], {})

    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: opened.append(url.toString()))
    adapter, _ = setup(tmp_path, remote=True, factory=Interpretation)
    fixture = FakeLiterature()
    adapter.service._research_backend = EuropePMC(fixture=fixture)
    panel = widget(adapter)
    panel.resize(560, 740)
    panel.show()
    ui = panel.execution
    try:
        page = open_research(ui, qt)
        assert not page.enabled.isChecked() and not page.search.isEnabled()
        page.enabled.click()
        page.query.setText("beta blockers & selectivity")
        page.search.click()
        assert "Exact GET https://www.ebi.ac.uk" in page.preview.toPlainText()
        assert "beta blockers & selectivity" in page.preview.toPlainText()
        assert not fixture.calls and not opened and not generated
        page.decline.click()
        assert not page.send.isVisible() and not fixture.calls
        page.search.click()
        run_research(page, ui, qt)
        assert fixture.calls[0]["query"] == ["beta blockers & selectivity"]
        assert page.results.count() == 2 and page.abstracts.count() == 0
        assert "discovered metadata" in page.excerpt.toPlainText().lower()
        page.retrieve.click()
        assert TARGET_ARTICLE in page.preview.toPlainText() and len(fixture.calls) == 1
        page.results.setCurrentRow(1)
        assert page._preview is None and not page.send.isVisible() and len(fixture.calls) == 1
        page.results.setCurrentRow(0)
        page.retrieve.click()
        run_research(page, ui, qt)
        assert page.abstracts.count() == 1 and len(fixture.calls) == 2
        assert fixture.calls[1]["query"] == [TARGET_QUERY]
        assert "Limited evidence." in page.excerpt.toPlainText()
        assert f"PMID {TARGET_PMID}" in page.excerpt.toPlainText()
        assert "Fixture Journal · 2001" in page.excerpt.toPlainText()
        assert "secret tag" not in page.excerpt.toPlainText()
        assert "pixel" not in page.excerpt.toPlainText()
        assert not opened
        page.open_source.click()
        assert opened == [TARGET_ARTICLE]
        page.abstracts.item(0).setCheckState(Qt.CheckState.Checked)
        page.answer.click()
        ui.question.setPlainText("What does the evidence establish?")
        prepared = preview(qt, ui)
        selected, = prepared.shared.research.sources
        assert selected.pmid == TARGET_PMID and selected.canonical_url == TARGET_ARTICLE
        preview_text = ui.preview.toPlainText()
        assert "Limited evidence." in preview_text and "Fixture Journal" in preview_text
        assert "Second record" not in preview_text
        assert len(fixture.calls) == 2 and not generated
        ui.confirm_and_send()
        assert "1 selected research abstracts" in ui.consent_summary.text()
        assert not generated
        ui.consent_accept.click()
        until(qt, lambda: not ui.property("execution_active"))
        assert len(generated) == 1 and len(fixture.calls) == 2
        context, = json.loads(generated[0]["user"])["context"]
        assert json.loads(context["text"])["pmid"] == TARGET_PMID
        assert "A limited inference" in ui.result.toPlainText()
        assert TARGET_ARTICLE in ui.result.toPlainText()
        turn = ui.session.model.turns[-1]
        assert turn.markdown == ui.conversation.turns[-1].text
        assert f"[research:PMID-{TARGET_PMID}]" in turn.markdown
        assert "Attributed research sources" in turn.research_attribution
        assert "Fixture & inference" in turn.research_attribution
        assert f"[research:PMID-{TARGET_PMID}]" in turn.research_attribution
        assert "Example AB" in turn.research_attribution and "PMCID PMC1234567" in turn.research_attribution
        assert not page.selection()
        answered = ui.conversation.conversation_id
        assert ui.clear_session(confirmed=True)
        assert not page.enabled.isChecked() and page.results.count() == page.abstracts.count() == 0
        ui.switch_session(ui.session_selector.findData(answered))
        assert ui.session.model.turns[-1].research_attribution == turn.research_attribution
        assert not page.enabled.isChecked() and not page.selection()
    finally:
        panel.close()


def test_pmid_discovery_and_missing_abstract_remain_separate_in_workbench(qt, tmp_path):  # noqa: F811
    adapter, generated = setup(tmp_path, remote=True)
    fixture = FakeLiterature()
    fixture.abstract_unavailable = True
    adapter.service._research_backend = EuropePMC(fixture=fixture)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        page = open_research(ui, qt)
        page.enabled.click()
        page.query.setText(TARGET_QUERY)
        page.search.click()
        assert "resultType=lite" in page.preview.toPlainText() and not fixture.calls
        run_research(page, ui, qt)
        assert page.results.count() == 1 and page.abstracts.count() == 0
        assert "Discovered Metadata" in page.excerpt.toPlainText()
        page.retrieve.click()
        assert "resultType=core" in page.preview.toPlainText() and len(fixture.calls) == 1
        run_research(page, ui, qt)
        assert "no abstract to select" in page.status.text()
        assert f"PMID {TARGET_PMID}" in page.excerpt.toPlainText()
        assert page.abstracts.count() == 0 and not page.answer.isEnabled()
        assert not generated and len(fixture.calls) == 2
    finally:
        panel.close()


def test_revoke_held_search_and_reset_grant_in_workbench(qt, tmp_path):  # noqa: F811
    adapter, _ = setup(tmp_path, remote=True)
    dispatched, release = threading.Event(), threading.Event()

    def pause():
        dispatched.set()
        assert release.wait(4)

    fixture = FakeLiterature(pause)
    adapter.service._research_backend = EuropePMC(fixture=fixture)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        page = open_research(ui, qt)
        page.enabled.click()
        page.query.setText("public ligand fixture")
        page.disclosure.setCurrentIndex(1)
        page.search.click()
        page.grant.click()
        assert "5 left" in page.permission.text()
        assert "Use permission" in page.send.text()
        page.send.click()
        assert dispatched.wait(3)
        page.revoke.click()
        assert "Session permission off" in page.permission.text()
        release.set()
        until(qt, lambda: not ui.property("execution_active"))
        assert page.results.count() == 0 and len(fixture.calls) == 1
        result, = page.session().receipts
        assert result.status is ResearchStatus.CANCELLED and result.attempted_at
        page.audit.click()
        assert ui.tabs.currentIndex() == 2
        assert ui.audit_details.currentWidget() is ui.audit_session
    finally:
        release.set()
        panel.close()


def test_expired_rendered_permission_cannot_become_one_operation_approval(qt, tmp_path):  # noqa: F811
    adapter, _ = setup(tmp_path, remote=True)
    fixture = FakeLiterature()
    adapter.service._research_backend = EuropePMC(fixture=fixture)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        page = open_research(ui, qt)
        ticks = [0.0]
        page.session()._clock = lambda: ticks[0]
        page.enabled.click()
        page.query.setText("public fixture")
        page.disclosure.setCurrentIndex(1)
        page.search.click()
        page.grant.click()
        assert "Use permission" in page.send.text()
        # Advance without processing the timer or re-rendering the button.
        ticks[0] += GRANT_SECONDS
        page.send.click()
        assert not fixture.calls and not ui.property("execution_active")
        assert page._preview is None and "expired" in page.status.text().lower()
    finally:
        panel.close()


def test_empty_search_clears_the_preceding_results(qt, tmp_path):  # noqa: F811
    adapter, _ = setup(tmp_path, remote=True)
    fixture = FakeLiterature()
    adapter.service._research_backend = EuropePMC(fixture=fixture)
    panel = widget(adapter)
    panel.show()
    ui = panel.execution
    try:
        page = open_research(ui, qt)
        page.enabled.click()
        page.query.setText("first")
        page.search.click()
        run_research(page, ui, qt)
        assert page.results.count() == 2
        fixture.empty = True
        page.query.setText("empty")
        page.search.click()
        run_research(page, ui, qt)
        assert "No matching records" in page.status.text()
        assert not page.results.count()
    finally:
        panel.close()
