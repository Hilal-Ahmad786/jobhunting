#!/usr/bin/env python3
"""Completers with a readable, themed popup (the default popup is white-on-white)."""

from typing import Callable, List

from PyQt6.QtCore import Qt, QStringListModel
from PyQt6.QtWidgets import QCompleter, QLineEdit

from gui.styles.theme import Theme


def popup_style() -> str:
    c = Theme.get_colors()
    return f"""
        QListView {{
            background-color: {c.bg_secondary};
            color: {c.text_primary};
            border: 1px solid {c.border_medium};
            border-radius: 10px;
            padding: 6px;
            font-size: 13px;
            outline: none;
        }}
        QListView::item {{
            background-color: transparent;
            color: {c.text_primary};
            padding: 8px 12px;
            border-radius: 6px;
            min-height: 22px;
        }}
        QListView::item:hover {{ background-color: {c.bg_hover}; }}
        QListView::item:selected {{
            background-color: {c.primary};
            color: {c.text_light};
        }}
    """


def _prepare(completer: QCompleter) -> QCompleter:
    completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
    completer.setMaxVisibleItems(10)
    completer.popup().setStyleSheet(popup_style())
    return completer


def attach_list_completer(edit: QLineEdit, words: List[str]) -> QCompleter:
    """Static list, matches anywhere in the text."""
    completer = QCompleter(words, edit)
    completer.setFilterMode(Qt.MatchFlag.MatchContains)
    edit.setCompleter(_prepare(completer))
    return completer


def attach_dynamic_completer(edit: QLineEdit, provider: Callable[[str], List[str]]) -> QCompleter:
    """Suggestions computed per keystroke (accent/alias aware); never filtered again by Qt."""
    model = QStringListModel(edit)
    completer = QCompleter(model, edit)
    completer.setCompletionMode(QCompleter.CompletionMode.UnfilteredPopupCompletion)
    _prepare(completer)
    edit.setCompleter(completer)

    def refresh(text: str):
        results = provider(text)
        model.setStringList(results)
        if results:
            completer.complete()
        else:
            completer.popup().hide()

    edit.textEdited.connect(refresh)
    return completer
