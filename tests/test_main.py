"""Tests for the guiDemo main window (design.md FR-001..FR-008)."""
import os
import signal

import pytest
from PySide2 import QtCore, QtGui

import main


def _project_root():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _actions(menu):
    return {a.text(): a for a in menu.actions()}


def test_index_html_is_a_canvas_page():
    with open(os.path.join(_project_root(), "index.html"), encoding="utf-8") as fh:
        html = fh.read().lower()
    assert "<canvas" in html


def test_window_title_geometry_and_visibility(window):
    # FR-001
    assert window.windowTitle() == "Web Browser"
    geom = window.geometry()
    assert (geom.width(), geom.height()) == (800, 600)
    assert window.isVisible()


def test_web_view_is_the_central_frame_content(window):
    # FR-002: the view fills the central widget with no margins.
    assert window.centralWidget() is window.main_frame
    layout = window.main_frame.layout()
    assert layout.indexOf(window.web_view) == 0
    assert layout.spacing() == 0
    margins = layout.contentsMargins()
    assert (margins.left(), margins.top(), margins.right(), margins.bottom()) == (0, 0, 0, 0)


def test_index_html_from_working_directory_is_loaded_on_start(window, tmp_path):
    # FR-003: the page comes from index.html in the current directory.
    assert window.web_view.reloads == 1
    url = window.web_view.loaded[-1]
    assert isinstance(url, QtCore.QUrl)
    assert url.isLocalFile()
    assert os.path.realpath(url.toLocalFile()) == os.path.realpath(str(tmp_path / "index.html"))


def test_file_menu_reload_and_exit_shortcuts(window):
    # FR-004, FR-005
    assert window.file_menu.title() == "&File"
    actions = _actions(window.file_menu)
    assert set(actions) == {"&Reload", "&Exit"}
    ctrl_r = QtGui.QKeySequence(QtCore.Qt.CTRL + QtCore.Qt.Key_R)
    ctrl_q = QtGui.QKeySequence(QtCore.Qt.CTRL + QtCore.Qt.Key_Q)
    assert actions["&Reload"].shortcut() == ctrl_r
    assert actions["&Exit"].shortcut() == ctrl_q


def test_reload_action_reloads_the_page(window):
    before = len(window.web_view.loaded)
    _actions(window.file_menu)["&Reload"].trigger()
    assert len(window.web_view.loaded) == before + 1
    assert window.web_view.reloads == 2


def test_exit_action_closes_the_window(window):
    _actions(window.file_menu)["&Exit"].trigger()
    assert not window.isVisible()


def test_about_dialog_shows_version_info(window, monkeypatch):
    # FR-006
    calls = []

    class RecordingMessageBox:
        @staticmethod
        def about(*args):
            calls.append(args)

    monkeypatch.setattr(main, "QMessageBox", RecordingMessageBox)
    assert window.help_menu.title() == "&Help"
    _actions(window.help_menu)["&About"].trigger()
    assert len(calls) == 1
    parent, title, text = calls[0]
    assert parent is window
    assert title == "About Web Browser"
    assert "<b>Web Browser</b> v1.0" in text
    assert QtCore.qVersion() in text
    assert main.sys.version in text


def test_status_bar_reports_ready(window):
    # FR-007
    assert window.status_bar is window.statusBar()
    assert window.status_bar.currentMessage() == "Ready"


def test_sigint_uses_default_handler(window):
    # FR-008: Ctrl-C in the terminal ends the program.
    assert signal.getsignal(signal.SIGINT) is signal.SIG_DFL


def test_main_runs_the_event_loop_and_exits_with_its_status(monkeypatch):
    events = []

    class FakeApp:
        def __init__(self, argv):
            events.append(("app", list(argv)))

        def exec_(self):
            events.append(("exec",))
            return 7

    monkeypatch.setattr(main, "QApplication", FakeApp)
    monkeypatch.setattr(main, "MainWindow", lambda: events.append(("window",)))
    monkeypatch.setattr(main.sys, "argv", ["main.py"])
    with pytest.raises(SystemExit) as exc:
        main.main()
    assert exc.value.code == 7
    assert events == [("app", ["main.py"]), ("window",), ("exec",)]
