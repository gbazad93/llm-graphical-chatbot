"""LLMHelper tests. The OpenAI client is always a mock."""

from types import SimpleNamespace
from unittest.mock import MagicMock

import openai
import pytest

from llm_helper import LLMHelper, MissingAPIKeyError


@pytest.fixture
def fake_create(monkeypatch):
    """Replace the module-level chat client before any helper method runs."""
    create = MagicMock()
    chat = MagicMock()
    chat.completions.create = create
    monkeypatch.setattr(openai, "chat", chat)
    return create


def test_missing_api_key_raises_and_does_not_call_client(monkeypatch, fake_create):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    with pytest.raises(MissingAPIKeyError, match="OPENAI_API_KEY"):
        LLMHelper()

    fake_create.assert_not_called()


def test_ask_llm_returns_mocked_text_and_forwards_model_data_and_question(
    monkeypatch, fake_create
):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-not-real")
    fake_create.return_value = SimpleNamespace(
        choices=[
            SimpleNamespace(message=SimpleNamespace(content="  mocked completion  "))
        ]
    )
    data = "sku,qty\nA,2"
    question = "Which sku has quantity 2?"
    helper = LLMHelper(model="gpt-4o")

    assert helper.ask_llm(data, question) == "mocked completion"

    fake_create.assert_called_once()
    kwargs = fake_create.call_args.kwargs
    assert kwargs["model"] == "gpt-4o"
    user_message = kwargs["messages"][1]["content"]
    assert f"Data:\n{data}\n\nQuestion: {question}\n\n" in user_message


def test_ask_llm_wraps_client_exception(monkeypatch, fake_create):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-not-real")
    fake_create.side_effect = RuntimeError("connection reset")
    helper = LLMHelper()

    with pytest.raises(Exception) as exc_info:
        helper.ask_llm("sku,qty\nA,2", "Which sku has quantity 2?")

    assert type(exc_info.value) is Exception
    assert str(exc_info.value) == "Error communicating with OpenAI API: connection reset"


def test_format_markdown_to_html_converts_bold_heading_and_bullets(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-not-real")
    helper = LLMHelper()

    html = helper.format_markdown_to_html(
        "### Findings\n\nRevenue is **up**.\n- North region\n- South region\n"
    )

    assert "<b>up</b>" in html
    assert "<h3" in html and ">Findings</h3>" in html
    assert "<ul" in html and "</ul>" in html
    assert html.count("<li") == 2
    assert ">North region</li>" in html
    assert ">South region</li>" in html
