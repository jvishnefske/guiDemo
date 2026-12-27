"""Shared fixtures: a real offscreen QApplication and a stand-in web engine.

Qt widgets, menus, actions and the status bar are the real PySide2 classes, run
on the offscreen platform. QtWebEngine (Chromium) can't start on a headless CI
runner, so ``PySide2.QtWebEngineWidgets`` is replaced by a QWidget that records
what main.py asks it to load.
"""
import os
import sys
import types

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide2.QtWidgets import QApplication, QWidget  # noqa: E402


class RecordingWebView(QWidget):
    """QWebEngineView stand-in that remembers loads and reloads."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.loaded = []
        self.reloads = 0

    def load(self, url):
        self.loaded.append(url)

    def reload(self):
        self.reloads += 1


_web_engine = types.ModuleType("PySide2.QtWebEngineWidgets")
_web_engine.QWebEngineView = RecordingWebView
sys.modules["PySide2.QtWebEngineWidgets"] = _web_engine

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture
def window(qapp, tmp_path, monkeypatch):
    """A MainWindow built with the project directory as the working directory."""
    import main

    monkeypatch.chdir(tmp_path)
    win = main.MainWindow()
    yield win
    win.close()
    win.deleteLater()
    qapp.processEvents()
