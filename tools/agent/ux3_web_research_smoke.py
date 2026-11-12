"""Launch the actual Workbench with synthetic research and model routes, offline."""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[2]
MARKER = "ux3-web-research-smoke-v1\n"
TITLE = "PyxCybSim Workbench · Offline Research Smoke"
PMID = "11237011"
WEB_INSTANCE = "https://search.example.org"
WEB_ENGINE = "duckduckgo"
PAGE = "https://docs.example.org/openmodelica/omc-api"
PDF = "https://docs.example.org/openmodelica/manual.pdf"


def emit(**row):
    print(json.dumps(row, ensure_ascii=True, sort_keys=True), flush=True)


def smoke_directory(path, reopen):
    if not path.is_absolute() or path.absolute() != path.resolve():
        raise ValueError("Use a resolved absolute state directory under the candidate's notes folder.")
    if not path.is_relative_to(ROOT / "notes") or path == ROOT / "notes":
        raise ValueError("The state directory must be a child of the candidate's notes folder.")
    marker = path / ".ux3-web-smoke"
    if reopen:
        if not marker.is_file() or marker.read_text(encoding="ascii") != MARKER:
            raise ValueError("Reopen requires a directory created by this launcher.")
    else:
        if path.exists() and (not path.is_dir() or any(path.iterdir())):
            raise ValueError("Use a new or empty state directory, or use --reopen for a smoke directory.")
        path.mkdir(parents=True, exist_ok=True)
        marker.write_text(MARKER, encoding="ascii")
    return path


class OfflineFixtures:
    def __init__(self):
        self.counts = Counter()

    def call(self, operation, destination, **details):
        self.counts[operation] += 1
        emit(event="fixture", operation=operation, destination=destination,
             count=self.counts[operation], **details)

    def get(self, url, limits, *, cancelled, before_send, on_response):
        from core.llm.research import ResearchError
        from core.llm.research_europe_pmc import HOST, PATH, REST_PATH
        from core.llm.research_http import HTTPPayload
        from core.llm.research_providers import MARGINALIA_HOST, MARGINALIA_PATH, PUBMED_HOST

        parsed = urlsplit(url)
        query = parse_qs(parsed.query)
        if cancelled():
            raise ResearchError("research_cancelled")
        if parsed.hostname == HOST and parsed.path == PATH:
            operation = "Europe PMC search" if query["resultType"] == ["lite"] else "Europe PMC record"
            term = query["query"][0]
            ids = [term.split()[0].split(":")[1]] if term.startswith("EXT_ID:") else [PMID, "654321"]
            records = [dict(source="MED", id=pmid, pmid=pmid, title=f"Synthetic PBPK record {pmid}",
                doi="10.1234/fixture", authorString="Example AB; Sample CD", pubYear="2001",
                pmcid="PMC1234567" if pmid == PMID else None, isOpenAccess="Y" if pmid == PMID else "N",
                inEPMC="Y" if pmid == PMID else "N",
                abstractText="The synthetic result was a 20 percent reduction in model error.") for pmid in ids]
            value = json.dumps({"hitCount": len(records), "resultList": {
                "result": records[:limits.results]}}).encode()
        elif parsed.hostname == HOST and parsed.path == f"{REST_PATH}/PMC1234567/fullTextXML":
            operation = "Europe PMC XML"
            value = (ROOT / "tests" / "fixtures" / "epmc_oa_article.xml").read_bytes()
        elif parsed.hostname == PUBMED_HOST and parsed.path == "/entrez/eutils/esearch.fcgi":
            operation = "PubMed search"
            value = json.dumps({"esearchresult": {"count": "1", "idlist": [PMID]}}).encode()
        elif parsed.hostname == PUBMED_HOST and parsed.path == "/entrez/eutils/efetch.fcgi":
            operation = "PubMed abstract"
            pmid = query["id"][0]
            value = (f"<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>{pmid}</PMID>"
                "<Article><ArticleTitle>Synthetic PubMed record</ArticleTitle><Abstract><AbstractText>"
                "The synthetic result was a 20 percent reduction in model error."
                "</AbstractText></Abstract><AuthorList><Author><LastName>Example</LastName>"
                "</Author></AuthorList></Article></MedlineCitation></PubmedArticle></PubmedArticleSet>").encode()
        elif parsed.hostname == MARGINALIA_HOST and parsed.path == MARGINALIA_PATH:
            operation = "Marginalia search"
            value = json.dumps({"query": query["query"][0], "license": "CC-BY-NC-SA 4.0", "results": [
                {"url": PAGE, "title": "OpenModelica API · HTML fixture", "description": "Search snippet only"},
                {"url": PDF, "title": "OpenModelica manual · PDF fixture", "description": "PDF link only",
                 "format": "pdf"},
            ][:limits.results]}).encode()
        elif parsed.hostname == urlsplit(WEB_INSTANCE).hostname and parsed.path == "/search":
            if query.get("engines") != [WEB_ENGINE] or query.get("format") != ["json"]:
                raise ResearchError("research_searxng_engine_mismatch")
            operation = "SearXNG search"
            value = json.dumps({"results": [
                {"url": PAGE, "title": "OpenModelica API · HTML fixture", "content": "Search snippet only",
                 "engine": WEB_ENGINE, "engines": [WEB_ENGINE]},
                {"url": PDF, "title": "OpenModelica manual · PDF fixture", "content": "PDF link only",
                 "engine": WEB_ENGINE, "engines": [WEB_ENGINE]},
            ]}).encode()
        elif url == PAGE:
            operation = "Public HTML"
            value = HTTPPayload(b"<title>OpenModelica API</title><main><h1>Python API</h1>"
                b"<script>fetch('https://unexpected.invalid')</script><p>Use OMCSessionZMQ to open a fixture "
                b"session and call getVersion.</p><img src='https://unexpected.invalid/pixel'></main>", "text/html")
        elif url == PDF:
            operation = "Public PDF"
            value = HTTPPayload((ROOT / "tests" / "fixtures" / "research_manual.pdf").read_bytes(), "application/pdf")
        else:
            emit(event="blocked_fixture_url", host=parsed.hostname, path=parsed.path)
            raise ResearchError("research_destination_not_permitted")
        before_send()
        self.call(operation, parsed.hostname, path=parsed.path)
        on_response()
        return value

    def backend(self, settings, channel, document_url):
        from core.llm.research import ResearchChannel, ResearchError
        from core.llm.research_documents import PublicDocument
        from core.llm.research_europe_pmc import EuropePMC
        from core.llm.research_providers import Marginalia, PubMed, SearXNG

        if document_url is not None:
            return PublicDocument(document_url, fixture=self)
        if channel is ResearchChannel.WEB:
            if settings.general_backend == "marginalia":
                return Marginalia(results=settings.max_results, fixture=self)
            if settings.general_backend != "searxng":
                raise ResearchError("research_general_backend_unavailable")
            return SearXNG(settings.searxng_instance, settings.searxng_engine, results=settings.max_results,
                           language=settings.search_language, fixture=self)
        backend = PubMed if settings.scholarly_backend == "pubmed" else EuropePMC
        return backend(results=settings.max_results, fixture=self)


class FixtureModel:
    def __init__(self, route, fixtures):
        self.route_identity = route
        self.fixtures = fixtures

    def generate(self, **kwargs):
        from core.llm.providers.base import LLMResponse

        items = json.loads(kwargs["user"]).get("context", ())
        evidence = [item["handle"] for item in items if item["handle"].startswith("research:")]
        self.fixtures.call("Generation", self.route_identity.runtime.endpoint, research_sources=len(evidence))
        if evidence:
            answer = "Synthetic answer based on the attached source. " + " ".join(
                f"[{handle}]" for handle in evidence)
        else:
            answer = "Synthetic follow-up answer. No source was attached to this request."
        return LLMResponse(answer, kwargs["model"], {})


def make_service(root, fixtures, *, seed):
    from core.llm import contracts as c
    from core.llm.assistance import AssistanceService
    from core.llm.config import LLMConfig
    from core.llm.providers.base import capabilities
    from core.llm.state import StateLocations, StateStore

    project = root / "project"
    project.mkdir(exist_ok=True)
    state = StateStore(StateLocations.resolve(user_root=root / "user", project_root=project,
                                              installation_root=root / "unused-installation"))
    if seed:
        routes = (
            ("fixture-local", c.ProfileKind.LOCAL, c.RuntimeIdentity(
                "fixture-local", "1", "http://127.0.0.1:11434", c.Locality.LOCAL, "offline fixture", True)),
            ("fixture-remote", c.ProfileKind.CLOUD, c.RuntimeIdentity(
                "fixture-remote", "1", "https://model.example.org", c.Locality.REMOTE,
                "offline fixture", remote_tls_verified=True)),
        )
        for name, kind, runtime in routes:
            route = c.RouteIdentity(c.Operation.GENERATION, c.ProviderIdentity("local", "1", "chat/completions"),
                                   runtime, c.ModelIdentity(name), capabilities("local"))
            state.put(c.ResolvedProfile(name, "1", kind, route, None,
                                        allow_remote_egress=kind is c.ProfileKind.CLOUD))
        user = state.read(c.StateOwner.USER)
        user["defaults"]["profile"] = "fixture-local"
        user["privacy"]["allow_remote"] = True
        state.save(c.StateOwner.USER, user)

    def deny_credential(_reference):
        emit(event="blocked_credential_access")
        raise AssertionError("Credential resolution is disabled in the offline smoke.")

    return project, AssistanceService(state=state,
        config=LLMConfig(use_cache=False, use_embed_cache=False, max_retries=0),
        route_factory=lambda route: FixtureModel(route, fixtures), credential_resolver=deny_credential,
        research_backend_factory=fixtures.backend)


def check_fixtures(service):
    """Check fixture dispatch through the shared native service in offscreen probe mode."""
    from core.llm.ipython import NativeAssistant
    from core.llm.research import ResearchStatus
    from core.llm.research_settings import ResearchSettings

    assistant = NativeAssistant(service)

    def dispatch(question, *, source=None):
        preview = assistant.prepare_research_request(question, source=source, review_disabled=True)
        grant = assistant.research.grant_status
        if grant is None or not grant.matches(preview):
            grant = assistant.research.grant_public(explicit=True, preview=preview, allow_selected_documents=True)
        approval = assistant.research.authorize(preview, explicit=True, expected_grant_id=grant.grant_id)
        return assistant.research.execute(preview, approval)

    abstract = dispatch(f"Get the abstract of PMID {PMID}")
    if abstract.receipt.status is not ResearchStatus.COMPLETED or not abstract.sources[0].excerpt:
        raise RuntimeError(f"Europe PMC fixture did not return its abstract: {abstract.receipt.diagnostic}")
    prepared = assistant.prepare_research_answer("What was the principal result?", abstract.sources)
    answer = assistant.execute(prepared, assistant.authorize(prepared, explicit_action=True))
    if answer.research_citations != abstract.sources:
        raise RuntimeError("Generation fixture did not cite the selected source.")
    service.state.set_research_settings(ResearchSettings(general_backend="marginalia", scholarly_backend="pubmed"))
    try:
        record = dispatch(f"Get the abstract of PMID {PMID}")
        if record.receipt.status is not ResearchStatus.COMPLETED:
            raise RuntimeError(f"PubMed fixture did not complete: {record.receipt.diagnostic}")
        search = dispatch("Search the web for OpenModelica Scripting API")
        if len(search.sources) != 2:
            raise RuntimeError(f"General-search fixture did not complete: {search.receipt.diagnostic}")
        for result in search.sources:
            capture = dispatch("Read this page", source=result)
            if capture.receipt.status is not ResearchStatus.COMPLETED:
                raise RuntimeError(f"Document fixture did not complete: {capture.receipt.diagnostic}")
        if not capture.sources[0].sections or assistant.research.grant_status.remaining != 2:
            raise RuntimeError("Expected page-level PDF text and one shared research request budget.")
    finally:
        service.state.set_research_settings(ResearchSettings())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", type=Path, required=True, help="Absolute disposable path under candidate notes.")
    parser.add_argument("--reopen", action="store_true", help="Reopen a prior smoke directory and verify saved settings.")
    parser.add_argument("--check", action="store_true", help="Create and close the Workbench offscreen as a launch probe.")
    args = parser.parse_args()
    if sys.platform != "win32" and not args.check:
        parser.error("Interactive smoke requires native Windows.")
    try:
        root = smoke_directory(args.state_dir, args.reopen)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    os.environ["QT_QPA_PLATFORM"] = "offscreen" if args.check else "windows"
    os.environ["LOCALAPPDATA"] = str(root / "local-app-data")
    os.environ["APPDATA"] = str(root / "app-data")

    def deny_network(event, _args):
        if event.startswith("socket.") and event != "socket.gethostname":
            emit(event="blocked_network", operation=event)
            raise PermissionError("Network sockets are disabled in the offline smoke.")

    sys.addaudithook(deny_network)

    import PySide6
    from PySide6.QtCore import QSettings
    from PySide6.QtGui import QAction, QDesktopServices

    import core
    from gui.pyxcybsim_workbench import main_window
    from gui.pyxcybsim_workbench.app import create_application, create_workbench_window

    if not Path(core.__file__).resolve().is_relative_to(ROOT):
        parser.error("This interpreter is not installed editable from the candidate worktree.")
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    for scope in (QSettings.Scope.UserScope, QSettings.Scope.SystemScope):
        QSettings.setPath(QSettings.Format.IniFormat, scope, str(root / "qt"))
    fixtures = OfflineFixtures()
    project, service = make_service(root, fixtures, seed=not args.reopen)
    app = create_application([TITLE])
    platform = app.platformName()
    if platform != os.environ["QT_QPA_PLATFORM"]:
        raise RuntimeError(f"Unexpected Qt platform: {platform}")
    research = service.state.research_settings()
    emit(event="start", python=sys.executable, core=core.__file__, qt=PySide6.__version__,
         pid=os.getpid(), platform=platform, state_dir=str(root), reopened=args.reopen,
         device_pixel_ratio=app.primaryScreen().devicePixelRatio(),
         logical_dpi=app.primaryScreen().logicalDotsPerInch(),
         scholarly_backend=research.scholarly_backend, general_backend=research.general_backend)

    def block_browser(_url):
        emit(event="blocked_external_browser")
        return False

    with (patch.object(main_window, "_layout_settings", lambda: QSettings(
            str(root / "layout.ini"), QSettings.Format.IniFormat)),
          patch("gui.pyxcybsim_workbench.services.llm_assist_service.create_assistance_service",
                lambda _project: service),
          patch.object(QDesktopServices, "openUrl", block_browser)):
        window = create_workbench_window(project_root=project)
        window.setWindowTitle(TITLE)
        window.show()
        action = window.findChild(QAction, "action_llm_assist")
        if not action.isChecked():
            action.trigger()
        app.processEvents()
        if window._llm_assist_panel is None:
            raise RuntimeError("The Workbench Assistant did not open.")
        if args.check:
            if not args.reopen:
                check_fixtures(service)
            window.close()
            result = 0
        else:
            result = app.exec()
        emit(event="finish", counts=dict(fixtures.counts), exit_code=result)
        return result


if __name__ == "__main__":
    raise SystemExit(main())
