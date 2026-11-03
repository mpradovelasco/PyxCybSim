"""Nonblocking one-shot jobs; no Qt objects cross the execution boundary."""
from __future__ import annotations

from queue import Empty, Queue
from threading import Thread

from core.llm.assistance import AssistanceError, AssistanceService
from core.llm.client import CancellationToken
from core.llm.compaction import CompactionError
from core.llm.prompts import PromptError
from core.llm.rag import EvidenceError
from core.llm.state import StateError


class LlmExecutionWorker:
    """The owning widget polls a queue; abandoned jobs never signal widgets."""

    def __init__(self, operation):
        self.token = CancellationToken()
        self._results = Queue(maxsize=1)
        self._operation = operation

    def start(self):
        Thread(target=self._run, name="workbench-llm", daemon=True).start()

    def _run(self):
        try:
            result = (True, self._operation(self.token))
        except (AssistanceError, CompactionError, EvidenceError, PromptError, StateError) as exc:
            result = (False, str(exc))
        except Exception:
            result = (False, "workbench_assistance_failed")
        if not self.token.cancelled:
            self._results.put_nowait(result)

    def poll(self):
        try:
            return self._results.get_nowait()
        except Empty:
            return None

    def cancel(self):
        AssistanceService.cancel(self.token)
