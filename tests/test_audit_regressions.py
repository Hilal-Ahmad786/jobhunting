"""Regression tests for real outputs, truthful failures and saved UI state."""
import os
import pytest
from unittest.mock import patch, Mock
from core.database.models import Job, Company, Location, JobType
from core.utils.documents import read_document, write_document
from core.utils.pipeline_manager import PipelineManager
from core.utils.job_filters import matches


def test_document_roundtrip(tmp_path):
    for suffix in ('.txt', '.docx', '.pdf'):
        path = tmp_path / ('cv' + suffix)
        write_document(path, 'Jane Developer\nPython and SQL\nExperience: five years')
        assert 'Python and SQL' in read_document(path)
        if suffix == '.pdf':
            assert path.read_bytes().startswith(b'%PDF')


def test_pipeline_validation_and_visibility(tmp_path):
    pipeline = PipelineManager(tmp_path / 'pipeline.db')
    assert not pipeline.add_url('not a URL')
    assert pipeline.add_url('https://company.test/jobs/1')
    assert not pipeline.add_url('https://company.test/jobs/1')
    assert pipeline.get_entries()[0].status.value == 'pending'


def test_live_failure_does_not_invent_jobs():
    from core.scrapers.linkedin_scraper import LinkedInScraper
    with patch.object(LinkedInScraper, 'safe_request', return_value=None):
        scraper = LinkedInScraper()
        try:
            assert scraper.scrape_jobs('developer', limit=2) == []
        finally:
            scraper.close()


def test_filters_reject_unknown_salary_and_sample():
    job = Job('Engineer', Company('Corp'), Location(is_remote=True), 'Python',
              'https://company.test/jobs/1', 'test', JobType.IT_PROGRAMMING)
    assert matches(job, {'location_type': 'remote'})
    assert not matches(job, {'salary_min': 100})
    job.extra_data['sample_data'] = True
    assert not matches(job, {})


def test_cv_worker_reports_missing_credentials():
    from gui.dialogs.cv_optimizer_dialog import CVOptimizationWorker
    worker = CVOptimizationWorker('My CV', {}, 'us')
    errors, results = [], []
    worker.error.connect(errors.append)
    worker.completed.connect(results.append)
    worker.run()
    assert errors and not results


def test_cv_adapter_uses_real_model_response():
    from core.ai.cv_optimizer import CVOptimizer
    optimizer = CVOptimizer('test-key')
    with patch.object(optimizer, '_call_openai_api', return_value='{"optimized_cv":"Actual tailored CV","cover_letter":"Letter"}'):
        result = optimizer.optimize_cv('Original CV', {'title': 'Engineer'})
    assert result['optimized_cv'] == 'Actual tailored CV'
    assert 'match_score' not in result


def test_window_state_roundtrip(tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QApplication
    from gui.main_window import MainWindow
    app = QApplication.instance() or QApplication([])
    monkeypatch.chdir(tmp_path)
    window = MainWindow()
    assert window.db_manager
    window._applications = [{'id': 1, 'job_title': 'Engineer', 'company': 'Corp', 'status': 'draft'}]
    window._persist_applications()
    window._on_profile_completed({'name': 'Test User', 'skills': ['Python']})
    window._update_stats()
    window._refresh_analytics()
    window._refresh_analytics()
    window.close()
    second = MainWindow()
    assert second._user_profile['name'] == 'Test User'
    assert second._applications[0]['status'] == 'draft'
    second.close()


def test_invoice_prevents_double_billing(tmp_path):
    from core.utils.career_tools import CareerWorkspace
    store = CareerWorkspace(tmp_path / 'career.db')
    store.log_time('Client', 'Project', '1.5', '12.50', 'USD')
    invoice = store.invoice('Client')
    assert invoice['total'] == '18.75'
    with pytest.raises(ValueError):
        store.invoice('Client')
    with pytest.raises(ValueError):
        store.log_time('Client', 'Project', '-1', '10')


def test_mobile_requires_token_and_excludes_private_data(tmp_path):
    import requests
    import json
    from core.utils.mobile_companion import MobileCompanion
    (tmp_path / 'application_tracker.json').write_text(json.dumps([{'job_title': 'Engineer', 'company': 'Corp', 'status': 'applied', 'notes': 'PRIVATE'}]))
    companion = MobileCompanion(tmp_path)
    port = companion.start()
    try:
        url = f'http://127.0.0.1:{port}'
        assert requests.get(url, timeout=3).status_code == 200
        assert requests.get(url + '/api/snapshot', timeout=3).status_code == 401
        response = requests.get(url + '/api/snapshot', headers={'Authorization': 'Bearer ' + companion.token}, timeout=3)
        assert response.status_code == 200
        assert 'PRIVATE' not in response.text
        assert response.json()['applications'][0]['status'] == 'applied'
    finally:
        companion.stop()


def test_feed_import_deduplicates_and_retains_source(tmp_path):
    from core.utils.career_tools import CareerWorkspace
    store = CareerWorkspace(tmp_path / 'career.db')
    response = Mock()
    response.content = b'<rss><channel><item><title>Engineer</title><link>https://company.test/job</link></item></channel></rss>'
    with patch('requests.get', return_value=response):
        assert store.import_feed('https://company.test/feed')['added'] == 1
        assert store.import_feed('https://company.test/feed')['added'] == 0
    assert store.list('feed_item')[0]['feed_url'] == 'https://company.test/feed'


@pytest.mark.parametrize('format_type,extension', [('csv','.csv'),('excel','.xlsx'),('pdf','.pdf'),('json','.json')])
def test_export_all_formats_create_requested_file(tmp_path, format_type, extension):
    from gui.dialogs.export_dialog import ExportWorker
    path = tmp_path / ('report' + extension)
    worker = ExportWorker({'applications': [{'job_title': 'Engineer', 'status': 'draft'}]}, str(path), format_type, {})
    errors = []
    worker.error.connect(errors.append)
    worker.run()
    assert not errors
    assert path.exists() and path.stat().st_size > 0


def test_job_table_does_not_mutate_caller_list():
    from PyQt6.QtWidgets import QApplication
    from gui.main_window import JobTableWidget
    app = QApplication.instance() or QApplication([])
    jobs = [{'title': 'First', 'url': 'https://company.test/1'}]
    table = JobTableWidget()
    table.set_jobs(jobs)
    table.add_job({'title': 'Second', 'url': 'https://company.test/2'})
    assert len(jobs) == 1
    assert table.rowCount() == 2
    table.close()
