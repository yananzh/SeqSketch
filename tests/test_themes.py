"""Theme switching, lazy widgets and persisted user preferences."""

import json

import pytest
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtGui import QContextMenuEvent, QPalette
from PyQt6.QtWidgets import QLabel, QMenu

from config.settings import Settings
from main_window import MainWindow
from utils.themes import theme_manager


@pytest.fixture
def set_system_scheme(qapp, monkeypatch):
    hints = qapp.styleHints()
    scheme = Qt.ColorScheme.Light
    monkeypatch.setattr(type(hints), "colorScheme", lambda self: scheme)

    def change(new_scheme):
        nonlocal scheme
        scheme = new_scheme
        hints.colorSchemeChanged.emit(scheme)
        qapp.processEvents()

    return change


@pytest.fixture
def theme_settings(qapp, monkeypatch, tmp_path, set_system_scheme):
    path = tmp_path / "config.json"
    monkeypatch.setattr("main_window.Settings", lambda: Settings(str(path)))
    theme_manager().apply("light")
    yield path
    theme_manager().apply("light")


def test_default_theme_follows_system_changes(qapp, theme_settings, set_system_scheme):
    set_system_scheme(Qt.ColorScheme.Dark)
    window = MainWindow(confirm_on_close=False)
    try:
        assert list(window.theme_actions) == ["light", "dark", "system"]
        assert window.current_theme == "system"
        assert window.theme_actions["system"].isChecked()
        assert qapp.palette().color(QPalette.ColorRole.Base).name() == "#171c24"

        window.open_complement_tab()
        editor = window.tabs.currentWidget().input_text
        editor.setPlainText("ATGC")
        assert "#171c24" in editor.styleSheet()

        set_system_scheme(Qt.ColorScheme.Light)
        assert window.theme_actions["system"].isChecked()
        assert qapp.palette().color(QPalette.ColorRole.Base).name() == "#ffffff"
        assert "#ffffff" in editor.styleSheet()
        assert editor.toPlainText() == "ATGC"
        assert not theme_settings.exists()
    finally:
        window.close()


@pytest.mark.parametrize(
    ("theme", "scheme", "background"),
    [("light", Qt.ColorScheme.Dark, "#ffffff"), ("dark", Qt.ColorScheme.Light, "#171c24")],
)
def test_explicit_theme_ignores_system_changes(
    qapp, theme_settings, set_system_scheme, theme, scheme, background
):
    window = MainWindow(confirm_on_close=False)
    try:
        window.theme_actions[theme].trigger()
        set_system_scheme(scheme)
        assert window.theme_actions[theme].isChecked()
        assert qapp.palette().color(QPalette.ColorRole.Base).name() == background
        assert Settings(str(theme_settings)).get("window.theme") == theme
    finally:
        window.close()


def test_menu_switch_preserves_sequence_and_restores_light(qapp, theme_settings):
    window = MainWindow(confirm_on_close=False)
    window.open_complement_tab()
    tab = window.tabs.currentWidget()
    tab.input_text.setPlainText(">example\nATGC")
    original = tab.input_text.styleSheet()
    window.theme_actions["dark"].trigger()

    assert window.current_theme == "dark"
    assert window.theme_actions["dark"].isChecked()
    assert not window.theme_actions["light"].isChecked()
    assert tab.input_text.toPlainText() == ">example\nATGC"
    assert "#171c24" in tab.input_text.styleSheet()
    assert qapp.palette().color(QPalette.ColorRole.Text).name() == "#e2e8f0"
    assert Settings(str(theme_settings)).get("window.theme") == "dark"

    window.theme_actions["light"].trigger()
    assert tab.input_text.styleSheet() == original
    assert qapp.palette().color(QPalette.ColorRole.PlaceholderText).name() == "#888888"
    window.close()


def test_dark_theme_handles_new_tabs_and_local_style_changes(qapp, theme_settings):
    window = MainWindow(confirm_on_close=False)
    window.set_theme("dark")
    window.open_filter_by_length_tab()
    window.show()
    qapp.processEvents()
    tab = window.tabs.currentWidget()
    assert "#171c24" in tab.log_area.styleSheet()
    assert "#e2e8f0" in tab.log_area.styleSheet()

    window.open_complement_tab()
    qapp.processEvents()
    sequence_tab = window.tabs.currentWidget()
    assert "border: none;" in sequence_tab.input_text.styleSheet()
    assert "border: 1px" not in sequence_tab.input_text.styleSheet()

    hint = QLabel("Hint", tab)
    hint.setStyleSheet("color: #888; background: #ffffff;")
    hint.ensurePolished()
    assert "#a0adbe" in hint.styleSheet()
    assert "#171c24" in hint.styleSheet()
    hint.setStyleSheet("color: #333; background: #f7f9fc;")
    assert "#e2e8f0" in hint.styleSheet()
    window.set_theme("light")
    assert hint.styleSheet() == "color: #333; background: #f7f9fc;"
    window.close()


@pytest.mark.parametrize(
    ("theme", "background", "foreground"),
    [("light", "#ffffff", "#1a1a1a"), ("dark", "#171c24", "#e2e8f0")],
)
def test_sequence_context_menu_uses_theme_colors(qapp, theme_settings, theme, background, foreground):
    window = MainWindow(confirm_on_close=False)
    menu = None
    try:
        window.set_theme(theme)
        window.open_rna_tab()
        window.show()
        qapp.processEvents()

        editor = window.tabs.currentWidget().input_text
        point = QPoint(20, 20)
        event = QContextMenuEvent(
            QContextMenuEvent.Reason.Mouse, point, editor.viewport().mapToGlobal(point)
        )
        editor.contextMenuEvent(event)
        qapp.processEvents()

        menu = qapp.activePopupWidget()
        assert isinstance(menu, QMenu)
        assert menu.palette().color(QPalette.ColorRole.Window).name() == background
        assert menu.palette().color(QPalette.ColorRole.WindowText).name() == foreground
    finally:
        if menu is not None:
            menu.close()
        window.close()


@pytest.mark.parametrize("theme", ["light", "dark", "system"])
def test_saved_theme_loaded_on_next_window(qapp, theme_settings, set_system_scheme, theme):
    set_system_scheme(Qt.ColorScheme.Dark)
    window = MainWindow(confirm_on_close=False)
    window.theme_actions[theme].trigger()
    window.close()
    restored = MainWindow(confirm_on_close=False)
    try:
        assert Settings(str(theme_settings)).get("window.theme") == theme
        assert restored.current_theme == theme
        assert restored.theme_actions[theme].isChecked()
        expected = "#ffffff" if theme == "light" else "#171c24"
        assert qapp.palette().color(QPalette.ColorRole.Base).name() == expected
    finally:
        restored.close()


@pytest.mark.parametrize(
    "saved",
    [
        {"window": {"theme": "missing"}},
        {"window": {"theme": []}},
        {"window": None},
        [],
        None,
    ],
)
def test_invalid_preferences_fall_back_to_system(qapp, theme_settings, saved):
    theme_settings.write_text(json.dumps(saved), encoding="utf-8")
    window = MainWindow(confirm_on_close=False)
    assert window.current_theme == "system"
    assert window.theme_actions["system"].isChecked()
    window.close()


def test_theme_recolor_keeps_white_button_text(qapp, theme_settings):
    manager = theme_manager()
    manager.name = "dark"
    style = manager.recolor("background: #ffffff; color: #ffffff;")
    assert style == "background: #171c24; color: #ffffff;"
