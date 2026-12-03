"""User-facing tools backed by the local career workspace."""
import json
from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QPushButton, QTextEdit, QInputDialog, QMessageBox, QFileDialog
from core.utils.career_tools import CareerWorkspace
from core.utils.documents import write_document

class CareerWorkspaceDialog(QDialog):
    def __init__(self, parent=None, jobs=None):
        super().__init__(parent)
        self.jobs = jobs or []
        self.store = CareerWorkspace()
        self._workers = set()
        self.setWindowTitle('Career Workspace')
        self.resize(1000, 650)
        layout = QVBoxLayout(self)
        buttons = QGridLayout()
        for index, (label, action) in enumerate([('Market snapshot', self.market), ('Log billable time', self.log_time), ('Create invoice', self.invoice), ('Add contact', self.contact), ('Matching contacts', self.matches), ('Saved records', self.records), ('Import public feed', self.feed), ('Research source', self.research), ('Work permits', self.work_permits), ('Draft proposal', self.proposal), ('Negotiation email', self.negotiation)]):
            button = QPushButton(label)
            button.clicked.connect(action)
            buttons.addWidget(button, index // 4, index % 4)
        layout.addLayout(buttons)
        self.output = QTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output)
        export = QPushButton('Export current view')
        export.clicked.connect(self.export)
        layout.addWidget(export)
        self.market()

    def show_data(self, data):
        self.output.setPlainText(json.dumps(data, indent=2, ensure_ascii=False))

    def ask(self, title, fields):
        result = {}
        for field in fields:
            value, ok = QInputDialog.getText(self, title, field.replace('_', ' ').title())
            if not ok:
                return None
            result[field] = value.strip()
        return result

    def market(self):
        self.show_data(self.store.capture_market_snapshot(self.jobs))

    def log_time(self):
        data = self.ask('Log time', ['client', 'project', 'hours', 'rate', 'currency'])
        if data:
            try:
                self.store.log_time(**data)
                self.show_data(self.store.list('time'))
            except ValueError as exc:
                QMessageBox.warning(self, 'Invalid time record', str(exc))

    def invoice(self):
        data = self.ask('Create invoice', ['client', 'currency'])
        if data:
            try:
                self.show_data(self.store.invoice(**data))
            except ValueError as exc:
                QMessageBox.warning(self, 'Invoice', str(exc))

    def contact(self):
        data = self.ask('Add contact you know', ['name', 'company', 'email', 'notes'])
        if data and data['name']:
            self.store.add('contact', data)
            self.show_data(self.store.list('contact'))

    def matches(self):
        self.show_data(self.store.contact_matches(self.jobs))

    def records(self):
        self.show_data({kind: self.store.list(kind) for kind in ['time', 'invoice', 'contact']})

    def run_task(self, operation):
        from gui.workers import TaskWorker
        worker = TaskWorker(operation, self)
        self._workers.add(worker)
        worker.completed.connect(self.show_data)
        worker.failed.connect(lambda error: self.output.setPlainText(error))
        worker.finished.connect(lambda: self._workers.discard(worker))
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def feed(self):
        data = self.ask('Public job/community feed', ['url'])
        if data:
            self.run_task(lambda: self.store.import_feed(data['url']))

    def research(self):
        data = self.ask('Company or official immigration information source', ['url'])
        if data:
            self.run_task(lambda: self.store.research_page(data['url']))

    def ai_draft(self, purpose):
        optimizer = getattr(self.parent(), 'cv_optimizer', None)
        if not optimizer:
            QMessageBox.information(self, 'API key required', 'Configure and test an OpenAI API key in Settings first.')
            return
        context, ok = QInputDialog.getMultiLineText(self, purpose, 'Provide the role/project, your relevant experience, terms and desired outcome:')
        if ok and context.strip():
            self.run_task(lambda: {'draft': optimizer._call_openai_api(
                'Draft a ' + purpose + '. Use only the supplied facts. Do not invent credentials, market rates or competing offers. Return plain text for review, without sending anything.\nContext: ' + context)})

    def proposal(self):
        self.ai_draft('freelance proposal')

    def negotiation(self):
        self.ai_draft('salary negotiation email')

    def work_permits(self):
        import webbrowser
        sources = {
            'United Kingdom': 'https://www.gov.uk/skilled-worker-visa',
            'Germany': 'https://www.make-it-in-germany.com/en/visa-residence/types/work-qualified-professionals',
            'Canada': 'https://www.canada.ca/en/immigration-refugees-citizenship/services/work-canada.html',
        }
        country, ok = QInputDialog.getItem(self, 'Official work-permit information', 'Country', list(sources), 0, False)
        if ok:
            webbrowser.open(sources[country])

    def reject(self):
        if not self._workers:
            super().reject()

    def closeEvent(self, event):
        if self._workers:
            self.output.setPlainText('Wait for the current request to finish before closing.')
            event.ignore()
        else:
            event.accept()

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, 'Export', 'career-workspace.pdf', 'PDF (*.pdf);;Text (*.txt);;Word (*.docx)')
        if path:
            try:
                write_document(path, self.output.toPlainText())
            except Exception as exc:
                QMessageBox.warning(self, 'Export failed', str(exc))
