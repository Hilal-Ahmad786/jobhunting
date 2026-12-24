#!/usr/bin/env python3
"""Application kit: cover letter, CV keyword tips, saved answers and follow-up emails (all offline, never sent)."""
from typing import Dict, List, Optional

from PyQt6.QtWidgets import (QApplication, QComboBox, QFileDialog, QHBoxLayout, QLabel, QMessageBox, QPlainTextEdit,
                             QPushButton, QScrollArea, QTabWidget, QVBoxLayout, QWidget)

from core.utils.application_kit import (DEFAULT_QUESTIONS, AnswerTemplates, cover_letter, cv_tips, detect_language,
                                        followup_email)
from core.utils.documents import write_document
from gui.dialogs.base_dialog import BaseDialog
from gui.styles.theme import StyleSheets, Theme


def _btn(text: str, kind: str = "secondary") -> QPushButton:
    b = QPushButton(text)
    b.setStyleSheet(StyleSheets.get_button_style(kind) + "QPushButton { min-width: 0; padding: 0 18px; min-height: 40px; max-height: 40px; }")
    return b


class ApplicationKitDialog(BaseDialog):
    def __init__(self, job: Optional[Dict], profile: Dict, applications: List[Dict], cv_text: str = "",
                 answers: Optional[AnswerTemplates] = None, parent: Optional[QWidget] = None, start_tab: int = 0):
        super().__init__(parent=parent, title="Application kit", width=820, height=760)
        self._job, self._profile, self._apps = job or {}, profile or {}, applications or []
        self._cv_text = cv_text or (profile or {}).get("cv_content", "")
        self._answers = answers or AnswerTemplates()
        c = Theme.get_colors()
        subtitle = (f"{job.get('title', '')}" if job else "Pick a job in Job Search or the Review Inbox for a tailored letter")
        self.add_header("Application kit", subtitle)
        layout = self.get_content_layout()
        tabs = QTabWidget()
        tabs.addTab(self._letter_tab(), "Cover letter")
        tabs.addTab(self._tips_tab(), "CV keywords")
        tabs.addTab(self._answers_tab(), "Saved answers")
        tabs.addTab(self._followup_tab(), "Follow-up email")
        tabs.setCurrentIndex(start_tab)
        layout.addWidget(tabs, 1)
        note = QLabel("Drafts use only what is in your profile. Anything in [BRACKETS] needs your own words. "
                      "Nothing is sent automatically \u2013 copy it or save it and apply yourself.")
        note.setWordWrap(True)
        note.setStyleSheet(f"font-size: 12px; color: {c.text_muted};")
        layout.addWidget(note)
        self.add_custom_button("Close", style="secondary", callback=self.accept)

    # -------------------------------------------------------------- helpers
    def _editor(self, text: str = "", min_h: int = 260) -> QPlainTextEdit:
        edit = QPlainTextEdit(text)
        edit.setStyleSheet(StyleSheets.get_input_style())
        edit.setMinimumHeight(min_h)
        return edit

    def _lang_combo(self, default: str) -> QComboBox:
        combo = QComboBox()
        combo.addItem("English", "en")
        combo.addItem("T\u00fcrk\u00e7e", "tr")
        combo.setCurrentIndex(0 if default == "en" else 1)
        combo.setStyleSheet(StyleSheets.get_combobox_style())
        return combo

    def _copy(self, edit: QPlainTextEdit, feedback: QLabel):
        QApplication.clipboard().setText(edit.toPlainText())
        feedback.setText("Copied to clipboard")

    def _save_file(self, edit: QPlainTextEdit, name: str):
        path, _ = QFileDialog.getSaveFileName(self, "Save", f"{name}.docx", "Word (*.docx);;Text (*.txt);;PDF (*.pdf)")
        if path:
            try:
                write_document(path, edit.toPlainText())
            except Exception as exc:   # noqa: BLE001 - show, don't crash the dialog
                QMessageBox.warning(self, "Could not save", str(exc))

    # -------------------------------------------------------------- tabs
    def _letter_tab(self) -> QWidget:
        page, lay = QWidget(), QVBoxLayout()
        page.setLayout(lay)
        if not self._job:
            lay.addWidget(QLabel("Open this from a job (Job Search \u2192 Cover letter, or the Review Inbox)."))
            lay.addStretch()
            return page
        top = QHBoxLayout()
        top.addWidget(QLabel("Language"))
        self._letter_lang = self._lang_combo(detect_language(self._job))
        top.addWidget(self._letter_lang)
        top.addStretch()
        lay.addLayout(top)
        self._letter = self._editor(cover_letter(self._job, self._profile, self._letter_lang.currentData()))
        lay.addWidget(self._letter, 1)
        self._letter_lang.currentIndexChanged.connect(
            lambda: self._letter.setPlainText(cover_letter(self._job, self._profile, self._letter_lang.currentData())))
        row, fb = QHBoxLayout(), QLabel("")
        copy, save = _btn("Copy", "primary"), _btn("Save as\u2026")
        copy.clicked.connect(lambda: self._copy(self._letter, fb))
        save.clicked.connect(lambda: self._save_file(self._letter, "cover_letter"))
        row.addWidget(copy)
        row.addWidget(save)
        row.addWidget(fb)
        row.addStretch()
        lay.addLayout(row)
        return page

    def _tips_tab(self) -> QWidget:
        page, lay = QWidget(), QVBoxLayout()
        page.setLayout(lay)
        c = Theme.get_colors()
        if not self._job:
            lay.addWidget(QLabel("Open this from a job to compare its keywords with your CV."))
            lay.addStretch()
            return page
        tips = cv_tips(self._job, self._profile, self._cv_text)

        def section(title, items, hint):
            head = QLabel(title)
            head.setStyleSheet(f"font-size: 14px; font-weight: 600; color: {c.text_primary};")
            lay.addWidget(head)
            body = QLabel(", ".join(items) if items else "\u2014")
            body.setWordWrap(True)
            lay.addWidget(body)
            h = QLabel(hint)
            h.setWordWrap(True)
            h.setStyleSheet(f"font-size: 12px; color: {c.text_muted};")
            lay.addWidget(h)

        section("Already on your profile / CV", tips["strengths"], "Lead with these in the first lines of your CV.")
        section("In the job ad but not in your CV", tips["add_if_true"],
                "Add a keyword only if you genuinely have the skill \u2013 ATS filters look for them, people check them.")
        if not self._cv_text:
            warn = QLabel("Tip: paste your CV in Profile Setup so this comparison is accurate.")
            warn.setStyleSheet(f"color: {c.warning};")
            lay.addWidget(warn)
        lay.addStretch()
        return page

    def _answers_tab(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner, lay = QWidget(), QVBoxLayout()
        inner.setLayout(lay)
        scroll.setWidget(inner)
        self._answer_edits = {}
        c = Theme.get_colors()
        lay.addWidget(self._muted("Write each answer once, then copy it into any application form. Left blank until you fill it in."))
        for key, en, tr in DEFAULT_QUESTIONS:
            head = QLabel(f"{en}  \u00b7  {tr}")
            head.setStyleSheet(f"font-size: 13px; font-weight: 600; color: {c.text_primary};")
            lay.addWidget(head)
            edit = self._editor(self._answers.get(key), 70)
            edit.setMaximumHeight(90)
            self._answer_edits[key] = edit
            row = QHBoxLayout()
            save, copy, fb = _btn("Save"), _btn("Copy"), QLabel("")
            save.clicked.connect(lambda _=False, k=key, e=edit, f=fb: (self._answers.set(k, e.toPlainText()), f.setText("Saved")))
            copy.clicked.connect(lambda _=False, e=edit, f=fb: self._copy(e, f))
            row.addWidget(save)
            row.addWidget(copy)
            row.addWidget(fb)
            row.addStretch()
            lay.addWidget(edit)
            lay.addLayout(row)
        lay.addStretch()
        return scroll

    def _muted(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setWordWrap(True)
        label.setStyleSheet(f"font-size: 12px; color: {Theme.get_colors().text_muted};")
        return label

    def _followup_tab(self) -> QWidget:
        page, lay = QWidget(), QVBoxLayout()
        page.setLayout(lay)
        if not self._apps:
            lay.addWidget(self._muted("No tracked applications yet. Approve a job in the Review Inbox or press Apply."))
            lay.addStretch()
            return page
        top = QHBoxLayout()
        self._app_combo = QComboBox()
        self._app_combo.setStyleSheet(StyleSheets.get_combobox_style())
        for app in self._apps:
            self._app_combo.addItem(f"{app.get('job_title', '')} \u2013 {app.get('company', '')} ({app.get('status', 'draft')})", app)
        self._mail_lang = self._lang_combo("en")
        top.addWidget(self._app_combo, 1)
        top.addWidget(self._mail_lang)
        lay.addLayout(top)
        self._subject = QLabel("")
        self._subject.setWordWrap(True)
        lay.addWidget(self._subject)
        self._mail = self._editor("", 220)
        lay.addWidget(self._mail, 1)
        row, fb = QHBoxLayout(), QLabel("")
        copy, subj = _btn("Copy email", "primary"), _btn("Copy subject")
        copy.clicked.connect(lambda: self._copy(self._mail, fb))
        subj.clicked.connect(lambda: (QApplication.clipboard().setText(self._mail_data["subject"]), fb.setText("Subject copied")))
        row.addWidget(copy)
        row.addWidget(subj)
        row.addWidget(fb)
        row.addStretch()
        lay.addLayout(row)
        self._app_combo.currentIndexChanged.connect(self._render_mail)
        self._mail_lang.currentIndexChanged.connect(self._render_mail)
        self._render_mail()
        return page

    def _render_mail(self):
        app = self._app_combo.currentData() or {}
        self._mail_data = followup_email(app, self._profile, self._mail_lang.currentData())
        self._subject.setText(f"<b>Subject:</b> {self._mail_data['subject']}")
        self._mail.setPlainText(self._mail_data["body"])
