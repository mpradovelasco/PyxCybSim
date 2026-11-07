"""Canonical-wrapper UX2-M-R benchmark with real isolated workers."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import patch

import psutil

import core
from core.llm.client import CancellationToken
from gui.pyxcybsim_workbench.widgets import assistant_rendering as f6
from gui.pyxcybsim_workbench.widgets import assistant_transcript as transcript
from tools.agent.ux2_m_r import svg_boundary

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FIXTURES = ROOT / "tests/fixtures"


@dataclass(frozen=True)
class Case:
    id: str
    tex: str
    display: bool
    start: int = -1
    end: int = -1

    def wire(self):
        return [self.tex, self.display]


def corpus():
    data = json.loads((FIXTURES / "assistant_math_architecture.json").read_text(encoding="utf-8"))
    documents = {}
    for item in data["documents"]:
        source = item.get("source")
        if source is None:
            path = FIXTURES / item["lines_file"]
            source = "\n".join(json.loads(path.read_text(encoding="utf-8")))
            assert hashlib.sha256(source.encode()).hexdigest() == item["source_sha256"]
        cases = [
            Case(f"{item['id']}/{index + 1}", tex, kind == "display", lo, hi)
            for index, (kind, lo, hi, tex) in enumerate(f6._window_parts(source, 0, len(source), direction=0))
            if kind in {"math", "display"}
        ]
        if len(cases) != item["count"] or any("keep_literal" in c.tex or "keep_fenced" in c.tex for c in cases):
            raise ValueError(f"unexpected extraction for {item['id']}")
        documents[item["id"]] = source, cases
    standalone = [Case(x["id"], x["tex"], True) for x in data["expressions"]]
    negative = [Case(x["id"], x["tex"], True) for x in data["negative"]]
    return documents, standalone, negative


def emit(label, facts):
    print(label, json.dumps(facts, ensure_ascii=True, separators=(",", ":")), flush=True)


class Worker:
    def __init__(self, bundle):
        self.bundle = bundle.resolve(strict=True)
        content = self.bundle.read_bytes()
        self.digest = hashlib.sha256(content).hexdigest()
        self.samples = []
        emit("BUNDLE", {"file": self.bundle.name, "sha256": self.digest, "bytes": len(content),
                        "gzip_bytes": len(gzip.compress(content, mtime=0))})

    def invoke(self, items, *, dpi=120, font_size=10, foreground="#20242a", mode="layout",
               repeat=1, deadline=None, cancellation=None, program=None):
        payload = dict(items=items, dpi=dpi, points=font_size, foreground=foreground, repeat=repeat)
        request = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        if cancellation is not None and cancellation.cancelled:
            return None, "math_cancelled"
        deadline = deadline if deadline is not None else time.monotonic() + f6.WORKER_TIMEOUT
        if deadline <= time.monotonic():
            return None, "math_timeout"
        argv = [sys.executable, "-I", str(program or HERE / "worker.py"),
                str(self.bundle), self.digest, mode]
        # Preserve Windows and Conda DLL resolution. Drop provider/API variables.
        approved = {"SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "PATH", "TEMP", "TMP", "QT_QPA_PLATFORM"}
        env = {key: value for key, value in os.environ.items() if key.upper() in approved}
        started = time.perf_counter()
        process = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                   cwd=HERE, env=env, creationflags=subprocess.CREATE_NO_WINDOW)
        spawned = time.perf_counter()
        stop = threading.Event()
        peaks = [0, 0]
        observed = {}

        def sample():
            while not stop.is_set():
                try:
                    root = psutil.Process(process.pid)
                    processes = [root, *root.children(recursive=True)]
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    return
                for child in processes:
                    try:
                        info = child.memory_info()
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        continue
                    peaks[0] = max(peaks[0], info.peak_wset)
                    peaks[1] = max(peaks[1], info.peak_pagefile)
                    observed.setdefault(child.pid, child)
                stop.wait(.006)

        sampler = threading.Thread(target=sample, daemon=True)
        sampler.start()
        try:
            output, failure = f6._read_worker_reply(process, request, deadline, cancellation)
        finally:
            stop.set()
            sampler.join(timeout=.1)
        arrived = time.perf_counter()
        descendants = [child for pid, child in observed.items() if pid != process.pid]
        _, alive = psutil.wait_procs(descendants, timeout=.25)
        surviving = [(child.pid, child.name()) for child in alive]
        if process.poll() is None or surviving:
            raise RuntimeError(f"worker lease survived exchange: {surviving}")
        validation_started = time.perf_counter()
        if failure is None:
            value = (f6._validate_worker_reply(output, len(items))
                     if mode == "raster" else json.loads(output))
        else:
            value = None
        self.samples.append(dict(start_ms=(spawned - started) * 1000,
                                 exchange_ms=(arrived - started) * 1000,
                                 descendant_check_ms=(validation_started - arrived) * 1000,
                                 validation_ms=(time.perf_counter() - validation_started) * 1000,
                                 request_bytes=len(request), wire_bytes=len(output or b""),
                                 child_peak_wset=peaks[0], child_peak_commit=peaks[1],
                                 child_exit=process.poll(), reason=failure))
        return value, failure

    def layout(self, cases):
        replies = []
        for start in range(0, len(cases), f6.MAX_EXPRESSIONS):
            batch = cases[start:start + f6.MAX_EXPRESSIONS]
            value, failure = self.invoke([case.wire() for case in batch], repeat=2)
            if failure:
                raise RuntimeError(f"layout worker failure {failure}")
            replies.append(value)
        return replies

    def typesetter(self, modes):
        def typeset(expressions, cancellation=None, *, foreground="#303030", dpi=96, font_size=12,
                    diagnostics=None, deadline=None):
            value, failure = self.invoke([[tex, modes[tex]] for tex in expressions],
                                         dpi=dpi, font_size=font_size, foreground=foreground,
                                         mode="raster", deadline=deadline, cancellation=cancellation)
            if cancellation is not None and cancellation.cancelled:
                failure = "math_cancelled"
            if failure:
                products, reasons = [None] * len(expressions), [failure] * len(expressions)
            else:
                products, reasons = value
            if diagnostics is not None:
                diagnostics.extend(reasons)
            return products
        return typeset


def coverage(assets, documents, standalone, negative):
    sets = {name: cases for name, (_, cases) in documents.items()}
    sets["extended"] = standalone
    sets["negative"] = negative
    sets["throughput-100"] = (sets["replay-33"] * 4)[:100]
    for backend in ("mathjax", "katex"):
        worker = Worker(assets / f"{backend}.bundle.js")
        for label, cases in sets.items():
            initial = len(worker.samples)
            replies = worker.layout(cases)
            reasons = [reason for reply in replies for reason in reply["diagnostics"]]
            if label == "negative":
                # \rule is legal syntax. Only the raster stage can reject its
                # dimensions. The HTML comparator is never projected.
                allowed = [case.id for case, reason in zip(cases, reasons, strict=True) if reason is None]
                assert allowed == ["raster-limit"], (backend, allowed)
            else:
                assert all(reason is None for reason in reasons), (backend, label, reasons)
            emit("LAYOUT", dict(backend=backend, group=label, count=len(cases),
                                success=reasons.count(None), rejections=[
                                    (case.id, reason) for case, reason in zip(cases, reasons, strict=True) if reason
                                ], stages=[reply["measure"] for reply in replies],
                                ipc=worker.samples[initial:]))


def wait(qt, condition):
    deadline = time.monotonic() + 22
    while time.monotonic() < deadline:
        qt.processEvents()
        if condition():
            return
        time.sleep(.004)
    raise TimeoutError("native reader did not settle")


def native(assets, documents, standalone, dpr, output):
    from PySide6.QtCore import Qt, QTimer, QUrl
    from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPalette, QTextDocument
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication

    app = QApplication([])
    app.setFont(QFont("Segoe UI", 10))
    assert app.platformName() == "windows"
    worker = Worker(assets / "mathjax.bundle.js")
    queue = ["laplace-22", "replay-33", "mixed-markdown"]
    if dpr == 1.25:
        # Exercise the production 64-slot and decoded-byte limits with a
        # 100-expression workload made from complete original spans.
        selected = (documents["replay-33"][1] * 4)[:100]
        source = "\n".join(
            (r"\[" + item.tex + r"\]") if item.display else (r"\(" + item.tex + r"\)")
            for item in selected
        )
        items = [Case(f"load-{i}", tex, kind == "display", lo, hi)
                 for i, (kind, lo, hi, tex) in enumerate(f6._window_parts(source, 0, len(source), direction=0))
                 if kind in {"math", "display"}]
        assert len(items) == 100
        documents["throughput-100"] = source, items
        queue.append("throughput-100")
        source = "\n".join(r"\[" + case.tex + r"\]" for case in standalone)
        cases = [Case(f"prior-{i}", tex, kind == "display", lo, hi)
                 for i, (kind, lo, hi, tex) in enumerate(f6._window_parts(source, 0, len(source), direction=0))
                 if kind in {"math", "display"}]
        assert len(cases) == len(standalone)
        documents["extended"] = source, cases
        queue.extend(("author-five", "extended"))

    for name in queue:
        original, cases = documents[name]
        modes = {}
        for case in cases:
            assert modes.setdefault(case.tex, case.display) == case.display
        view = transcript.create_transcript()
        view.resize(700, 620)
        if name == "replay-33" and dpr == 1.25:
            palette = view.palette()
            palette.setColor(QPalette.ColorRole.Text, QColor("#eeeeee"))
            palette.setColor(QPalette.ColorRole.Base, QColor("#202020"))
            view.setPalette(palette)
        view.show()
        assert abs(view.devicePixelRatioF() - dpr) < .01
        beats = []
        heartbeat = QTimer()
        heartbeat.setInterval(10)
        heartbeat.timeout.connect(lambda beats=beats: beats.append(time.perf_counter()))
        heartbeat.start()
        try:
            def ready(view=view):
                return (0 in view.rows and view.rows[0].stamp[1] and view.job is None
                        and not view.layout_timer.isActive())

            with patch.object(f6, "typeset", worker.typesetter(modes)):
                before = len(worker.samples)
                begin = time.perf_counter()
                view.append_turn(name, "assistant", original)
                wait(app, lambda view=view: 0 in view.rows and bool(view.rows[0].browser.toPlainText()))
                raw_ms = (time.perf_counter() - begin) * 1000
                wait(app, ready)
                preview_ms = (time.perf_counter() - begin) * 1000
                row = view.rows[0]
                preview = len(worker.samples) - before
                expansion_started = time.perf_counter()
                if row.more.isVisible():
                    row.more.click()
                    wait(app, ready)
                seen, pages, max_qt_bytes = [], [], 0
                previous_launches = before + preview
                for page in range(24):
                    answer = view.cache[row.stamp[0]]
                    count = len(worker.samples) - previous_launches
                    assert count <= f6._MAX_WINDOW_BATCHES
                    pages.append(dict(range=answer.reading_range, launches=count, diagnostics=answer.diagnostics))
                    previous_launches = len(worker.samples)
                    assert set(answer.diagnostics) <= {f6.DISPLAY_DEFERRED}, (name, page, answer.diagnostics, answer.math_fallback)
                    document = row.browser.document()
                    for key, _, width, height in answer.images:
                        resource = document.resource(QTextDocument.ResourceType.ImageResource, QUrl(key))
                        assert isinstance(resource, QImage) and (resource.width(), resource.height()) == (width, height)
                    max_qt_bytes = max(max_qt_bytes, row.browser._answer_image_bytes)
                    if name == "laplace-22":
                        blocks = [(case.start, case.end) for case in cases if case.display]
                        for span, (key, *_unused) in zip(answer.image_spans, answer.images, strict=True):
                            if span in blocks:
                                image = document.resource(QTextDocument.ResourceType.ImageResource, QUrl(key))
                                capture = QImage(image.width() + 20, image.height() + 20, QImage.Format.Format_RGB32)
                                capture.fill(row.browser.palette().color(QPalette.ColorRole.Base))
                                painter = QPainter(capture)
                                painter.drawImage(10, 10, image)
                                painter.end()
                                assert capture.save(str(output / f"laplace-block-{blocks.index(span) + 1}-{dpr}.png"))
                    seen.extend(answer.image_spans)
                    if answer.reading_range[1] == len(original):
                        break
                    position = row.browser.verticalScrollBar()
                    position.setValue(position.maximum())
                    QTest.keyClick(row.browser, Qt.Key.Key_PageDown)
                    wait(app, ready)
                    assert row._reading_range[1] > answer.reading_range[1]
                assert seen == [(case.start, case.end) for case in cases], (name, len(seen), len(cases))
                all_ms = (time.perf_counter() - begin) * 1000
                all_after_expansion_ms = (time.perf_counter() - expansion_started) * 1000
                assert view.copy_turn(0) == original == app.clipboard().text()
                launch_count = len(worker.samples) - before
                if name in {"laplace-22", "replay-33"}:
                    browser = row.browser
                    key = answer.images[min(len(answer.images) - 1, 1 if name == "laplace-22" else 21)][0]
                    cursor = browser.document().find("\ufffc")
                    while not cursor.isNull() and cursor.charFormat().toImageFormat().name() != key:
                        cursor = browser.document().find("\ufffc", cursor.selectionEnd())
                    assert not cursor.isNull()
                    browser.setTextCursor(cursor)
                    browser.ensureCursorVisible()
                    cursor.clearSelection()
                    browser.setTextCursor(cursor)
                    app.processEvents()
                    assert view.grab().save(str(output / f"{name}-{dpr}.png"))
                assert len(worker.samples) == before + launch_count
                reverse_pages = []
                if len(pages) > 1:
                    reverse_seen = set(answer.image_spans)
                    for _ in range(24):
                        if answer.reading_range[0] == 0:
                            break
                        row.browser.verticalScrollBar().setValue(0)
                        QTest.keyClick(row.browser, Qt.Key.Key_PageUp)
                        wait(app, ready)
                        previous = answer
                        answer = view.cache[row.stamp[0]]
                        assert answer.reading_range[0] < previous.reading_range[0]
                        assert set(answer.diagnostics) <= {f6.DISPLAY_DEFERRED}
                        reverse_pages.append(answer.reading_range)
                        reverse_seen.update(answer.image_spans)
                    assert reverse_seen == set(seen)
                emit("NATIVE", dict(name=name, dpr=dpr, logical_dpi=row.browser.logicalDpiY(),
                                    points=view.style_key()[4], images=len(seen), first_text_ms=raw_ms,
                                    first_preview_ms=preview_ms, all_ms=all_ms,
                                    all_after_expansion_ms=all_after_expansion_ms,
                                    preview_launches=preview, launches=launch_count, pages=pages,
                                    reverse_pages=reverse_pages, return_launches=len(worker.samples) - before - launch_count,
                                    peak_document_rgba=max_qt_bytes,
                                    largest_heartbeat_ms=max(
                                        ((b - a) * 1000 for a, b in zip(beats, beats[1:], strict=False)),
                                        default=0,
                                    ),
                                    ipc=worker.samples[before:]))
        finally:
            heartbeat.stop()
            view.clear()
            view.close()
            app.processEvents()


def negatives(assets, cases, output):
    worker = Worker(assets / "mathjax.bundle.js")
    value, failure = worker.invoke([case.wire() for case in cases] + [[r"C_p=\frac{A_c}{V_c}", False]],
                                   mode="raster")
    assert failure is None
    products, reasons = value
    assert not any(products[:-1]) and products[-1] and reasons[-1] is None
    assert reasons[[c.id for c in cases].index("raster-limit")] == "math_resource_limit"
    ns = 'xmlns="http://www.w3.org/2000/svg"'
    templates = [
        '<script>void(0)</script>', '<image href="https://example.invalid/x"/>',
        '<use href="#glyph"/>', '<foreignObject/>', '<g onclick="void(0)"/>',
        '<path d="M0 0L1"/>' , '<path d="M0 0L1 1" fill="url(#x)"/>',
        '<g transform="matrix(1 0 0 1 0 0)"/>', '<path d="M0 0L1e309 1"/>',
        '<g transform="scale(64)"><g transform="scale(64)"><path d="M0 0L1 1"/></g></g>',
        '<text>font fallback</text>', '<g><svg viewBox="0 0 -1 2"/></g>',
        '<path d="M0 0L1 1"/>' + '<g/>' * (svg_boundary.MAX_NODES + 1),
    ]
    attacks = [f'<svg {ns} viewBox="0 -1000 1000 1000">{part}</svg>' for part in templates]
    attacks.append(f'<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///probe">]><svg {ns} viewBox="0 -1000 1000 1000">&x;</svg>')
    for candidate in attacks:
        try:
            svg_boundary.prepare_svg(candidate, 120, 10, "#000000")
        except svg_boundary.SvgError:
            continue
        raise AssertionError("unsafe SVG was accepted")
    stub = output / "fault_worker.py"
    stub.write_text("import sys, time\nsys.stdin.buffer.read()\ntime.sleep(8)\n", encoding="utf-8")
    _, timeout = worker.invoke([["x", False]], deadline=time.monotonic() + .65, program=stub)
    token = CancellationToken()
    timer = threading.Timer(.18, token.cancel)
    timer.start()
    try:
        _, cancelled = worker.invoke([["x", False]], program=stub, cancellation=token)
    finally:
        timer.cancel()
        timer.join()
    stub.write_text("raise SystemExit(7)\n", encoding="utf-8")
    _, crash = worker.invoke([["x", False]], program=stub)
    assert (timeout, cancelled, crash) == ("math_timeout", "math_cancelled", "math_process_failed")
    emit("NEGATIVE", dict(rejections=list(zip((c.id for c in cases), reasons[:-1], strict=True)),
                          following_valid=True, invalid_svg_count=len(attacks), fault_outcomes=[timeout, cancelled, crash],
                          ipc=worker.samples))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("coverage", "native", "negative"))
    parser.add_argument("--assets", type=Path, default=ROOT / "notes/agent-runs/ux2mr-js")
    parser.add_argument("--dpr", type=float, default=1.25)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    # Conda can prepend a second node.exe after the outer shell filters PATH.
    # Apply this only inside the disposable benchmark process.
    directories = os.environ.get("PATH", "").split(os.pathsep)
    os.environ["PATH"] = os.pathsep.join(
        entry for entry in directories if not (Path(entry.strip('"')) / "node.exe").is_file()
    )
    assert shutil.which("node") is None
    assert Path.cwd().resolve() == ROOT and Path(core.__file__).resolve().is_relative_to(ROOT)
    emit("ENV", dict(python=sys.executable, base=sys.base_prefix, core=core.__file__, f6=f6.__file__,
                     node_on_path=shutil.which("node")))
    documents, standalone, negative = corpus()
    if args.mode == "coverage":
        coverage(args.assets, documents, standalone, negative)
    elif args.mode == "native":
        native(args.assets, documents, standalone, args.dpr, args.output)
    else:
        negatives(args.assets, negative, args.output)


if __name__ == "__main__":
    main()
