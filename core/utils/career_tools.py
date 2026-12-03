"""Local career workspace: time records, invoices, contacts and market snapshots."""
import json
import sqlite3
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

class CareerWorkspace:
    def __init__(self, path='data/career_workspace.db'):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS records (id INTEGER PRIMARY KEY, kind TEXT NOT NULL, data TEXT NOT NULL, created_at TEXT NOT NULL)')

    def connect(self):
        return sqlite3.connect(self.path)

    def add(self, kind, data):
        with self.connect() as conn:
            cursor = conn.execute('INSERT INTO records(kind,data,created_at) VALUES(?,?,?)', (kind, json.dumps(data, ensure_ascii=False), datetime.now(timezone.utc).isoformat()))
            return cursor.lastrowid

    def list(self, kind):
        with self.connect() as conn:
            return [dict(json.loads(data), id=key, created_at=date) for key, data, date in conn.execute('SELECT id,data,created_at FROM records WHERE kind=? ORDER BY id DESC', (kind,))]

    def log_time(self, client, project, hours, rate, currency='USD'):
        try:
            hours, rate = Decimal(str(hours)), Decimal(str(rate))
        except InvalidOperation as exc:
            raise ValueError('Hours and rate must be numbers') from exc
        if not hours.is_finite() or not rate.is_finite() or hours <= 0 or rate < 0:
            raise ValueError('Hours must be positive and rate nonnegative')
        if not client.strip() or not project.strip():
            raise ValueError('Client and project are required')
        return self.add('time', dict(client=client.strip(), project=project.strip(), hours=str(hours), rate=str(rate), currency=currency.upper(), amount=str((hours * rate).quantize(Decimal('.01')))))

    def invoice(self, client, currency='USD'):
        invoices = self.list('invoice')
        billed = {key for invoice in invoices for key in invoice['entry_ids']}
        records = [r for r in self.list('time') if r['client'] == client and r['currency'] == currency.upper() and r['id'] not in billed]
        if not records:
            raise ValueError('No unbilled time for this client and currency')
        total = sum((Decimal(r['amount']) for r in records), Decimal(0))
        invoice = {'client': client, 'currency': currency.upper(), 'entry_ids': [r['id'] for r in records], 'total': str(total), 'lines': records}
        invoice['id'] = self.add('invoice', invoice)
        return invoice

    @staticmethod
    def market_report(jobs):
        skills, companies, sources = Counter(), Counter(), Counter()
        for job in jobs:
            requirements = job.get('requirements') or {}
            skills.update(set(requirements.get('skills_required', [])))
            company = job.get('company', {})
            companies.update([company.get('name', 'Unknown') if isinstance(company, dict) else str(company)])
            sources.update([job.get('source', 'Unknown')])
        return {'observed_jobs': len(jobs), 'skills': skills.most_common(20), 'companies': companies.most_common(20), 'sources': sources.most_common(), 'note': 'Describes saved postings only; not a forecast of the wider job market.'}

    def contact_matches(self, jobs):
        companies = {str((j.get('company') or {}).get('name', '')).casefold() for j in jobs if isinstance(j.get('company'), dict)}
        return [contact for contact in self.list('contact') if contact.get('company', '').casefold() in companies]

    def import_feed(self, url):
        """Import a user-selected public RSS/Atom feed, retaining source links."""
        from urllib.parse import urlparse
        import requests
        import xml.etree.ElementTree as ET
        if urlparse(url).scheme not in ('https', 'http'):
            raise ValueError('Use a public HTTP or HTTPS feed URL')
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        if len(response.content) > 2_000_000:
            raise ValueError('Feed is too large')
        root = ET.fromstring(response.content)
        items = root.findall('.//item') or root.findall('.//{http://www.w3.org/2005/Atom}entry')
        existing = {row.get('url') for row in self.list('feed_item')}
        added = 0
        for item in items[:100]:
            title = item.findtext('title') or item.findtext('{http://www.w3.org/2005/Atom}title') or 'Untitled'
            link = item.findtext('link')
            if not link:
                element = item.find('{http://www.w3.org/2005/Atom}link')
                link = element.get('href') if element is not None else None
            if link and link not in existing:
                self.add('feed_item', {'title': title, 'url': link, 'feed_url': url})
                existing.add(link)
                added += 1
        return {'added': added, 'items': self.list('feed_item')}

    def research_page(self, url):
        from urllib.parse import urlparse
        import requests
        from bs4 import BeautifulSoup
        if urlparse(url).scheme not in ('http', 'https'):
            raise ValueError('Use an HTTP or HTTPS source URL')
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        title = soup.title.get_text(' ', strip=True) if soup.title else url
        for element in soup(['script', 'style', 'nav', 'footer']):
            element.decompose()
        record = {'url': url, 'title': title, 'text': soup.get_text(' ', strip=True)[:20000], 'retrieved_at': datetime.now(timezone.utc).isoformat()}
        self.add('research', record)
        return record

    def capture_market_snapshot(self, jobs):
        report = self.market_report(jobs)
        self.add('market_snapshot', report)
        daily = {}
        for snapshot in self.list('market_snapshot'):
            daily.setdefault(snapshot['created_at'][:10], snapshot)
        ordered = sorted(daily.items())
        report['historical_days'] = len(ordered)
        if len(ordered) >= 2:
            baseline = dict(ordered[0][1]['skills'])
            current = dict(report['skills'])
            report['observed_skill_count_changes'] = {skill: current.get(skill, 0) - baseline.get(skill, 0) for skill in sorted(set(current) | set(baseline))}
        if len(ordered) >= 3:
            xs = [(datetime.fromisoformat(day) - datetime.fromisoformat(ordered[0][0])).days for day, _ in ordered]
            ys = [snapshot['observed_jobs'] for _, snapshot in ordered]
            mean_x, mean_y = sum(xs)/len(xs), sum(ys)/len(ys)
            denominator = sum((x-mean_x)**2 for x in xs)
            slope = sum((x-mean_x)*(y-mean_y) for x,y in zip(xs,ys))/denominator if denominator else 0
            report['seven_day_saved_posting_projection'] = round(max(0, mean_y + slope*(xs[-1]+7-mean_x)))
            report['projection_method'] = 'Linear extrapolation of this workspace’s saved-job counts; collection activity strongly affects the result.'
        else:
            report['projection_status'] = 'Collect snapshots on at least three separate days to calculate a projection.'
        return report
