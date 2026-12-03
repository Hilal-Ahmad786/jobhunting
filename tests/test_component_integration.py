"""Real HTTP parsing, SQLite, Qt signals, persistence and output readers together.

Only the external provider address is redirected to a controlled local HTTP server.
No scraper, database or UI-result methods are mocked.
"""
import csv
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import pytest
import requests
from PyQt6.QtCore import QEventLoop, QSettings, QTimer
from PyQt6.QtWidgets import QApplication
from core.scrapers.remoteok_scraper import RemoteOKScraper
from core.scrapers.scraper_manager import ScraperManager
from gui.main_window import MainWindow
from gui.dialogs.application_tracker_dialog import ApplicationTrackerDialog
from gui.dialogs.export_dialog import ExportWorker
from core.utils.mobile_companion import MobileCompanion
from core.utils.documents import read_document


def finish(worker, app):
    loop=QEventLoop()
    timer=QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(loop.quit)
    worker.finished.connect(loop.quit)
    timer.start(10000)
    if worker.isRunning():
        loop.exec()
    timer.stop()
    app.processEvents()
    assert not worker.isRunning(), 'Background operation timed out'


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv('OPENAI_API_KEY', raising=False)
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path/'settings'))
    app=QApplication.instance() or QApplication([])
    state={'status':200,'payload':[{'id':42,'position':'Python Engineer','company':'Fixture Corp','description':'Build Python services','salary_min':120000,'salary_max':150000,'tags':['Python']}]}
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass
        def do_GET(self):
            self.send_response(state['status'])
            self.send_header('Content-Type','application/json')
            self.end_headers()
            self.wfile.write(json.dumps(state['payload']).encode())
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    def provider(manager,name,config):
        scraper=RemoteOKScraper({'min_delay':0,'max_delay':0,'max_retries':0,'timeout':2})
        scraper.base_url=f'http://127.0.0.1:{server.server_port}'
        return scraper
    monkeypatch.setattr(ScraperManager,'_create_scraper_instance',provider)
    window=MainWindow()
    yield app,window,state,tmp_path
    if window._search_worker and window._search_worker.isRunning():
        window._search_worker.stop()
        window._search_worker.wait(10000)
    window.close()
    server.shutdown()
    server.server_close()
    thread.join(2)


def search(app,window):
    window._start_search({'keywords':'python','sources':['remoteok'],'location_type':'remote','salary_min':100000})
    finish(window._search_worker,app)


def test_http_search_sqlite_ui_and_restart(workspace):
    app,window,_,_=workspace
    search(app,window)
    assert len(window._jobs)==len(window._jobs_table.table.shown_jobs())==1
    job=window._jobs[0]
    assert job['id'] and job['title']=='Python Engineer'
    assert window.db_manager.get_job_by_id(job['id']).salary.min_amount==120000
    job['is_bookmarked']=True
    window._on_bookmark_job(job)
    search(app,window)
    assert len(window._jobs)==len(window.db_manager.get_jobs())==1
    restored=MainWindow()
    try:
        assert restored._jobs[0]['is_bookmarked']
        assert len(restored._jobs_table.table.shown_jobs())==1
    finally:
        restored.close()


def apply_in_tracker(window,monkeypatch):
    opened=[]
    monkeypatch.setattr('webbrowser.open',lambda url:opened.append(url))
    window._on_apply_job(window._jobs[0])
    assert opened and window._applications[0]['status']=='draft'
    dialog=ApplicationTrackerDialog(window,window._applications,window.db_manager)
    monkeypatch.setattr(dialog,'show_info',lambda *args:None)
    dialog.application_updated.connect(window._on_applications_updated)
    dialog._select_application(dialog._applications[0])
    dialog._on_status_changed(1)
    dialog._notes_edit.setPlainText('Private interview notes')
    dialog._save_changes()
    dialog.close()


def test_tracker_save_followups_restart_and_mobile(workspace,monkeypatch):
    app,window,_,path=workspace
    search(app,window)
    apply_in_tracker(window,monkeypatch)
    stored=json.loads((path/'data/application_tracker.json').read_text())
    assert stored[0]['status']=='applied' and stored[0]['applied_date']
    assert window.followup_tracker.get(stored[0]['id']).current_status=='applied'
    restored=MainWindow()
    companion=MobileCompanion(path/'data')
    port=companion.start()
    try:
        assert restored._applications==stored
        response=requests.get(f'http://127.0.0.1:{port}/api/snapshot',headers={'Authorization':'Bearer '+companion.token},timeout=3)
        assert response.status_code==200
        assert response.json()['jobs'][0]['title']=='Python Engineer'
        assert response.json()['applications'][0]['status']=='applied'
        assert 'Private interview notes' not in response.text
    finally:
        companion.stop()
        restored.close()


@pytest.mark.parametrize('extension,format_type',[('json','json'),('csv','csv'),('xlsx','excel'),('pdf','pdf')])
def test_saved_records_export_to_readable_formats(workspace,monkeypatch,extension,format_type):
    app,window,_,path=workspace
    search(app,window)
    apply_in_tracker(window,monkeypatch)
    output=path/('export.'+extension)
    worker=ExportWorker({'jobs':window._jobs,'applications':window._applications},str(output),format_type,{})
    errors=[]
    worker.error.connect(errors.append)
    worker.start()
    finish(worker,app)
    assert not errors
    if extension=='json':
        data=json.loads(output.read_text())
        assert data['jobs'][0]['id']==window._jobs[0]['id']
        assert data['applications'][0]['status']=='applied'
    elif extension=='csv':
        rows=list(csv.DictReader(output.open()))
        assert {row['section'] for row in rows}=={'jobs','applications'}
        assert any(json.loads(row['record']).get('status')=='applied' for row in rows)
    elif extension=='xlsx':
        from openpyxl import load_workbook
        book=load_workbook(output,read_only=True)
        assert book.sheetnames==['jobs','applications']
        assert book['jobs'].max_row==2 and book['applications'].max_row==2
        book.close()
    else:
        assert 'Python Engineer' in read_document(output)
        assert 'applied' in read_document(output)


def test_provider_http_failure_does_not_save_or_display_sample_jobs(workspace):
    app,window,state,_=workspace
    state['status']=503
    search(app,window)
    assert window._jobs==[] and window.db_manager.get_jobs()==[]
    assert len(window._jobs_table.table.shown_jobs())==0
    assert window._search_worker.errors


@pytest.mark.parametrize('keep_draft',[False,True])
def test_removed_or_draft_application_does_not_leave_active_followup(workspace,monkeypatch,keep_draft):
    app,window,_,_=workspace
    search(app,window)
    apply_in_tracker(window,monkeypatch)
    assert len(window.followup_tracker.get_all_active())==1
    records = [dict(window._applications[0],status='draft')] if keep_draft else []
    window._on_applications_updated({'applications':records})
    assert window.followup_tracker.get_all_active()==[]
