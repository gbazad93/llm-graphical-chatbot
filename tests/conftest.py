"""Test isolation: no real .env file, and Qt without a display."""

import os

import dotenv
import pytest
from PyQt6.QtWidgets import QApplication

# Must be set before the first QApplication. The worker tests are the only
# ones that construct Qt objects, and they run headless.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# A developer shell may already export a real key. Drop it so a test has to
# set a fake one itself, and so nothing here can authenticate to OpenAI.
os.environ.pop("OPENAI_API_KEY", None)


def _load_dotenv_disabled(*args, **kwargs):
    """Do not read a .env file. Tests set OPENAI_API_KEY with monkeypatch."""
    return False


# llm_helper calls load_dotenv at import. Replace it before that import so a
# key sitting in a local .env never enters the test process.
dotenv.load_dotenv = _load_dotenv_disabled


@pytest.fixture(scope="session")
def qapp():
    """One offscreen QApplication for the worker-signal tests."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app
