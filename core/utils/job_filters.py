"""Filtering shared by the desktop search and provider manager."""
from datetime import datetime, timezone, timedelta


def is_sample(job):
    metadata = getattr(job, 'extra_data', {}) or {}
    return any(metadata.get(k) for k in ('sample', 'sample_data', 'is_sample', 'demo')) or 'sample-' in job.url or 'example.com' in job.url


def matches(job, query):
    if is_sample(job):
        return False
    location_type = query.get('location_type')
    if (query.get('remote_only') or location_type == 'remote') and not job.location.is_remote:
        return False
    if location_type == 'hybrid' and not job.location.is_hybrid:
        return False
    if location_type == 'onsite' and (job.location.is_remote or job.location.is_hybrid):
        return False
    types = query.get('job_types') or []
    if types and job.job_type.value not in types:
        return False
    low, high = query.get('salary_min'), query.get('salary_max')
    if low or high:
        if not job.salary:
            return False
        currency = getattr(job.salary.currency, 'value', job.salary.currency)
        if currency != query.get('currency', 'USD') or job.salary.period != query.get('salary_period', 'year'):
            return False
        # Use the known endpoint when a posting only specifies a floor or cap.
        minimum = job.salary.min_amount if job.salary.min_amount is not None else job.salary.max_amount
        maximum = job.salary.max_amount if job.salary.max_amount is not None else job.salary.min_amount
        if low and (maximum is None or maximum < low):
            return False
        if high and (minimum is None or minimum > high):
            return False
    experience = job.requirements.experience_years
    if query.get('experience_min') is not None and (experience is None or experience < query['experience_min']):
        return False
    if query.get('experience_max') is not None and (experience is None or experience > query['experience_max']):
        return False
    days = {'day': 1, 'week': 7, 'month': 30, 'quarter': 90}.get(query.get('date_posted'))
    if days:
        if not job.posted_date:
            return False
        date = job.posted_date.replace(tzinfo=timezone.utc) if not job.posted_date.tzinfo else job.posted_date
        if datetime.now(timezone.utc) - date > timedelta(days=days):
            return False
    return True
