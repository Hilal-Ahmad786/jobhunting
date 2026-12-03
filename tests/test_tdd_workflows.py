"""Behavior-first tests for search, editing, exports and threaded tasks."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from threading import Event
from unittest.mock import Mock
import pytest
from core.database.models import Job, JobType, Company, Location, Salary, Currency
from core.utils.job_filters import matches


@pytest.fixture
def app(tmp_path, monkeypatch):
    from PyQt6.QtCore import QSettings
    from PyQt6.QtWidgets import QApplication
    monkeypatch.chdir(tmp_path)
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path))
    application = QApplication.instance() or QApplication([])
    yield application


@pytest.fixture
def job():
    return Job('Engineer', Company('Example employer'), Location(city='London'),
               'Engineering position', 'https://company.test/jobs/1', 'fixture', JobType.IT_PROGRAMMING)


def test_hybrid_filter_excludes_onsite_jobs(job):
    assert not matches(job, {'location_type': 'hybrid'})
    job.location.is_hybrid = True
    assert matches(job, {'location_type': 'hybrid'})


def test_onsite_filter_excludes_hybrid_jobs(job):
    job.location.is_hybrid = True
    assert not matches(job, {'location_type': 'onsite'})


def test_minimum_salary_offer_can_satisfy_minimum_filter(job):
    job.salary = Salary(min_amount=120000)
    assert matches(job, {'salary_min': 100000})


def test_maximum_salary_offer_can_satisfy_maximum_filter(job):
    job.salary = Salary(max_amount=80000)
    assert matches(job, {'salary_max': 100000})


@pytest.mark.parametrize('salary', [Salary(120000, 150000, Currency.EUR), Salary(120000,150000,period='project')])
def test_salary_filter_does_not_compare_incompatible_units(job, salary):
    job.salary = salary
    assert not matches(job, {'salary_min': 100000, 'currency': 'USD', 'salary_period': 'year'})


def test_last_day_filter_means_24_hours(job, monkeypatch):
    import core.utils.job_filters as filters
    now = datetime(2026,11,16,12,tzinfo=timezone.utc)
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return now
    monkeypatch.setattr(filters, 'datetime', Clock)
    job.posted_date = now - timedelta(hours=25)
    assert not matches(job, {'date_posted': 'day'})
    job.posted_date = now - timedelta(hours=24)
    assert matches(job, {'date_posted': 'day'})


def test_cancel_during_provider_discards_late_results(app, monkeypatch):
    from gui.main_window import SearchWorker
    worker = SearchWorker({}, ['one','two'])
    found, completed, calls = [], [], []
    def search(name):
        calls.append(name)
        worker.stop()
        return [{'url':'https://company.test/job'}]
    monkeypatch.setattr(worker, '_search_with_scraper', search)
    worker.job_found.connect(found.append)
    worker.completed.connect(completed.append)
    worker.run()
    assert found == []
    assert completed == [[]]
    assert calls == ['one']


def test_search_deduplicates_across_providers(app, monkeypatch):
    from gui.main_window import SearchWorker
    worker = SearchWorker({}, ['one','two'])
    monkeypatch.setattr(worker, '_search_with_scraper', lambda name: [{'url':'https://company.test/job','source':name}])
    found, completed = [], []
    worker.job_found.connect(found.append)
    worker.completed.connect(completed.append)
    worker.run()
    assert len(found) == len(completed[0]) == 1


def test_cancelled_tracker_edits_do_not_mutate_saved_records(app):
    from gui.dialogs.application_tracker_dialog import ApplicationTrackerDialog
    records = [{'id':1,'job_title':'Engineer','company':'Corp','status':'draft','notes':'Original','documents':[]}]
    before = deepcopy(records)
    dialog = ApplicationTrackerDialog(applications=records)
    dialog._select_application(dialog._applications[0])
    dialog._on_status_changed(1)
    dialog._applications[0]['documents'].append({'name':'draft'})
    dialog.reject()
    assert records == before


def test_saved_tracker_signal_is_a_snapshot(app, monkeypatch):
    from gui.dialogs.application_tracker_dialog import ApplicationTrackerDialog
    dialog = ApplicationTrackerDialog(applications=[{'id':1,'job_title':'Engineer','company':'Corp','status':'draft'}])
    monkeypatch.setattr(dialog,'show_info',lambda *args:None)
    saved=[]
    dialog.application_updated.connect(saved.append)
    dialog._save_changes()
    dialog._applications[0]['status']='rejected'
    assert saved[0]['applications'][0]['status']=='draft'
    dialog.close()


def test_export_rejects_reversed_date_range(app):
    from gui.dialogs.export_dialog import ExportDialog
    dialog=ExportDialog(data={'jobs':[]})
    dialog._date_input.setText('Nov 16, 2026 - Nov 01, 2026')
    with pytest.raises(ValueError, match='start|Start'):
        dialog._get_export_data()
    dialog.close()


def test_background_failure_emits_only_error(app):
    from gui.workers import TaskWorker
    def fail():
        raise ValueError('Service unavailable')
    worker=TaskWorker(fail)
    failures, results=[],[]
    worker.failed.connect(failures.append)
    worker.completed.connect(results.append)
    worker.run()
    assert failures==['Service unavailable'] and results==[]


def test_background_task_keeps_event_loop_responsive(app):
    from PyQt6.QtCore import QEventLoop,QTimer
    from gui.workers import TaskWorker
    release=Event()
    loop=QEventLoop()
    worker=TaskWorker(lambda: release.wait(2))
    results=[]
    worker.completed.connect(lambda result:(results.append(result),loop.quit()))
    timeout=QTimer()
    timeout.setSingleShot(True)
    timeout.timeout.connect(loop.quit)
    timeout.start(3000)
    QTimer.singleShot(20,release.set)
    worker.start()
    loop.exec()
    worker.wait(3000)
    timeout.stop()
    assert results==[True]
