"""Legacy compatibility golden cases: no real SDK/server/widget construction."""
import inspect
from types import SimpleNamespace as NS
import threading

import pytest

from core.llm import ai_helper as legacy
from core.llm.client import LLMClient

pytestmark = pytest.mark.sandbox


class Stream:
    def __init__(self, items):
        self.items = iter(items)
        self.closed = False

    def __iter__(self):
        return self

    def __next__(self):
        return NS(choices=[NS(delta=NS(content=next(self.items)), text="unused")])

    def close(self):
        self.closed = True


class SDK:
    def __init__(self):
        self.calls = []
        self.streams = []
        self.chat = NS(completions=NS(create=self.create))
        self.completions = NS(create=self.create)
        self.models = NS(list=lambda: NS(data=[NS(id="llama-3"), NS(id="gemma")]))

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if kwargs.get("stream"):
            stream = Stream(["Hello ", "world"])
            self.streams.append(stream)
            return stream
        return NS(choices=[NS(message=NS(content="Typer and pyjama remain words"), text="Gemma answer")])


def navigator(model="llama-3"):
    ai = legacy.AINavigator(model=model)
    ai.client = SDK()
    return ai


def test_public_names_and_parameter_order_preserved():
    names = ["AINavigator", "get_ai_instance", "switch_model", "reload_instance", "chat_widget", "chat_widget_resizable"]
    assert all(hasattr(legacy, name) for name in names)
    signatures = {
        "chat": ["self", "message", "system", "temperature", "max_tokens", "remember"],
        "chat_stream": ["self", "message", "system", "temperature", "stop_flag", "remember"],
        "code": ["self", "description", "language", "explain"],
        "code_with_progress": ["self", "description", "language", "explain"],
        "chat_with_progress": ["self", "message", "system", "remember"],
        "explain": ["self", "code", "detail"], "review": ["self", "code"], "debug": ["self", "error", "code"],
        "list_models": ["self"], "reset_conversation": ["self"], "show_history": ["self"],
    }
    for name, parameters in signatures.items():
        assert list(inspect.signature(getattr(legacy.AINavigator, name)).parameters) == parameters
    assert inspect.signature(legacy.AINavigator.chat).parameters["remember"].default is True
    assert inspect.signature(legacy.AINavigator).parameters["port"].default == 8080


def test_construct_select_switch_lazy_and_preserve_history(monkeypatch):
    monkeypatch.setattr(legacy, "_ai_instance", None)
    ai = legacy.get_ai_instance(8081)
    assert ai._client is None and ai.model is None
    ai.conversation_history = [{"role": "user", "content": "retained"}]
    switched = legacy.switch_model(8082)
    assert switched is legacy.get_ai_instance()
    assert switched._client is None
    assert switched.conversation_history == ai.conversation_history
    assert switched.conversation_history is not ai.conversation_history


def test_explicit_discovery_and_model_selection():
    ai = navigator(None)
    assert ai.list_models() == ["llama-3", "gemma"]
    ai.chat("question")
    assert ai.model == "llama-3" and ai.is_llama3
    assert ai.client.calls[0]["model"] == "llama-3"


def test_chat_routes_through_l1_and_golden_history(monkeypatch):
    ai = navigator()
    calls, original = [], LLMClient.ask
    def capture(self, *args, **kwargs):
        assert self.cfg.profile is None and self.cfg.use_cache is False
        calls.append(self)
        return original(self, *args, **kwargs)
    monkeypatch.setattr(LLMClient, "ask", capture)
    ai.chat("one", system="system")
    ai.chat("two", system="system")
    assert len(calls) == 2
    assert ai.client.calls[1]["messages"] == [
        {"role": "system", "content": "system"}, {"role": "user", "content": "one"},
        {"role": "assistant", "content": "Typer and pyjama remain words"}, {"role": "user", "content": "two"}]
    assert len(ai.conversation_history) == 4
    ai.chat("private", remember=False)
    assert len(ai.client.calls[-1]["messages"]) == 2
    assert len(ai.conversation_history) == 4
    ai.reset_conversation()
    assert ai.conversation_history == []


def test_stream_includes_history_in_order_and_closes():
    ai = navigator()
    ai.chat("prior", system="system")
    output = list(ai.chat_stream("next", system="system"))
    assert output == ["Hello ", "world"]
    assert [m["role"] for m in ai.client.calls[-1]["messages"]] == ["system", "user", "assistant", "user"]
    assert ai.conversation_history[-1] == {"role": "assistant", "content": "Hello world"}
    assert ai.client.streams[-1].closed


@pytest.mark.parametrize("action", ["cancel", "close", "reset"])
def test_stream_partial_never_commits_history(action):
    ai = navigator()
    flag = threading.Event()
    stream = ai.chat_stream("next", stop_flag=flag)
    assert next(stream) == "Hello "
    if action == "cancel":
        flag.set()
        assert list(stream) == []
    elif action == "reset":
        ai.reset_conversation()
        assert list(stream) == []
    else:
        stream.close()
    assert ai.conversation_history == []
    assert ai.client.streams[-1].closed


def test_pre_cancelled_stream_has_no_provider_call():
    ai = navigator()
    flag = threading.Event()
    flag.set()
    assert list(ai.chat_stream("not sent", stop_flag=flag)) == []
    assert ai.client.calls == []


@pytest.mark.parametrize("text,expected", [
    ("Typer pyjama User: final words", "Typer pyjama User: final words"),
    ("return useful_value", "return useful_value"),
    ("print('<end_of_turn>')", "print('<end_of_turn>')"),
    ("answer<end_of_turn>", "answer"),
    ("line\n\n\nnext", "line\n\n\nnext"),
])
def test_non_destructive_cleanup_golden(text, expected):
    assert navigator()._clean_response(text) == expected


def test_gemma_prompt_and_stop_tokens_golden():
    ai = navigator("gemma")
    ai.chat("question", system="policy", remember=False)
    assert ai.client.calls[-1]["prompt"] == "<start_of_turn>user\npolicy\n\nquestion<end_of_turn>\n<start_of_turn>model\n"
    assert ai._get_stop_tokens() == ["<end_of_turn>", "<start_of_turn>"]


def test_magic_registration_does_not_import_optional_ipython_when_absent(monkeypatch):
    import sys
    if "IPython" not in sys.modules:
        legacy._register_ipython_magics()
        assert "IPython" not in sys.modules
    else:
        # Existing test runner import is not initiated by the helper.
        before = set(sys.modules)
        monkeypatch.setattr(sys.modules["IPython"], "get_ipython", lambda: None)
        legacy._register_ipython_magics()
        assert set(sys.modules) == before
