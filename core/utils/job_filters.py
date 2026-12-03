"""Filtering shared by the desktop search and provider manager."""
from datetime import datetime, timezone, timedelta


def is_sample(job):
    metadata = getattr(job, 'extra_data', {}) or {}
    return any(metadata.get(k) for k in ('sample', 'sample_data', 'is_sample', 'demo')) or 'sample-' in job.url or 'example.com' in job.url


def _location_text(job):
    loc = job.location
    parts = [getattr(loc, 'city', None), getattr(loc, 'state', None), getattr(loc, 'country', None)]
    extra = (getattr(job, 'extra_data', {}) or {}).get('location_text')
    return " ".join(p for p in parts + [extra] if p)


def location_rejects(job, query):
    """True when a place was requested and the job isn't there.

    Remote/worldwide jobs only pass when the user asked for remote work or ticked 'Include remote jobs'.
    Sources used to be trusted to honour the location; remote boards accept 'worldwide' for any place,
    and some (Arc.dev, Freelancer) ignore it entirely.
    """
    from core.utils.location_data import normalize, place_matches
    place = (query.get('location') or '').strip()
    if not place or normalize(place).startswith('remote') or query.get('location_type') == 'remote' \
            or query.get('remote_only'):
        return False
    if place_matches(place, _location_text(job)):
        return False
    return not (job.location.is_remote and query.get('include_remote'))


def matches(job, query):
    if is_sample(job):
        return False
    if location_rejects(job, query):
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
