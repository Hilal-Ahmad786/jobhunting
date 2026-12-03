"""Keep blocking service operations off the Qt event loop."""
from PyQt6.QtCore import QThread, pyqtSignal

class TaskWorker(QThread):
    completed = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, operation, parent=None):
        super().__init__(parent)
        self.operation = operation

    def run(self):
        try:
            result = self.operation()
            self.completed.emit(result)
        except Exception as exc:
            self.failed.emit(str(exc))
