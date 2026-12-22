"""AskWorker signal tests. ask_llm is stubbed, so OpenAI is never contacted."""

from unittest.mock import MagicMock

import openai

from workers import AskWorker


class StubHelper:
    """Stand-in for LLMHelper that records the one call AskWorker makes."""

    def __init__(self, result=None, error=None):
        self._result = result
        self._error = error
        self.calls = []

    def ask_llm(self, data, question):
        self.calls.append((data, question))
        if self._error is not None:
            raise self._error
        return self._result


def test_ask_worker_emits_succeeded(monkeypatch, qapp):
    create = MagicMock()
    chat = MagicMock()
    chat.completions.create = create
    monkeypatch.setattr(openai, "chat", chat)
    helper = StubHelper(result="mocked answer")
    worker = AskWorker(helper, "sku,qty\nA,2", "Which sku has quantity 2?")
    succeeded = []
    failed = []
    worker.succeeded.connect(succeeded.append)
    worker.failed.connect(failed.append)

    worker.run()

    assert succeeded == ["mocked answer"]
    assert failed == []
    assert helper.calls == [("sku,qty\nA,2", "Which sku has quantity 2?")]
    create.assert_not_called()


def test_ask_worker_emits_failed(monkeypatch, qapp):
    create = MagicMock()
    chat = MagicMock()
    chat.completions.create = create
    monkeypatch.setattr(openai, "chat", chat)
    error = "Error communicating with OpenAI API: connection reset"
    helper = StubHelper(error=Exception(error))
    worker = AskWorker(helper, "sku,qty\nA,2", "Which sku has quantity 2?")
    succeeded = []
    failed = []
    worker.succeeded.connect(succeeded.append)
    worker.failed.connect(failed.append)

    worker.run()

    assert failed == [error]
    assert succeeded == []
    create.assert_not_called()
