# JobHunting - Quick Reference Guide

## Quick Start

```bash
# Activate environment
source job_hunter_env/bin/activate  # Mac/Linux
job_hunter_env\Scripts\activate     # Windows

# Run application
python main.py

# Run tests
python -m pytest tests/ -v
```

## Project Statistics

| Metric | Count |
|--------|-------|
| Total Scrapers | 30+ |
| Test Cases | 96 |
| GUI Dialogs | 5 |
| GUI Widgets | 10+ |
| Supported Currencies | 14 |
| Database Tables | 6 |

## File Locations

| Purpose | Path |
|---------|------|
| Main Entry | `main.py` |
| Database | `data/job_hunter.db` |
| Models | `core/database/models.py` |
| DB Manager | `core/database/database_manager.py` |
| Scrapers | `core/scrapers/*.py` |
| CV Optimizer | `core/ai/cv_optimizer.py` |
| Main Window | `gui/main_window.py` |
| Dialogs | `gui/dialogs/*.py` |
| Widgets | `gui/widgets/*.py` |
| Theme | `gui/styles/theme.py` |
| Tests | `tests/*.py` |

## Common Code Patterns

### Create a Job
```python
from core.database.models import Job, Company, Location, JobType

job = Job(
    title="Software Engineer",
    company=Company(name="Tech Corp"),
    location=Location(city="SF", country="USA"),
    description="Build software",
    url="https://example.com/job",
    source="LinkedIn",
    job_type=JobType.IT_PROGRAMMING
)
```

### Save to Database
```python
from core.database.database_manager import DatabaseManager

db = DatabaseManager("data/job_hunter.db")
job_id = db.save_job(job)
```

### Search Jobs
```python
# Simple search
jobs = db.search_jobs("python developer")

# Advanced search
jobs = db.search_jobs_advanced(
    keywords="python",
    job_types=[JobType.IT_PROGRAMMING],
    locations=["Remote"],
    remote_only=True
)
```

### Run Scraper
```python
from core.scrapers.scraper_manager import ScraperManager
from core.database.models import SearchQuery

manager = ScraperManager(db)
session = manager.search_jobs(
    SearchQuery(keywords="python", remote_only=True),
    specific_scrapers=["LinkedIn", "Indeed"]
)
```

### Optimize CV
```python
from core.ai.cv_optimizer import CVOptimizer

optimizer = CVOptimizer(api_key="sk-...")
result = optimizer.optimize_cv_for_job(user_profile, job)
print(result.optimized_cv)
print(result.match_score)
```

## Scraper Quick Reference

### By Region
| Region | Scraper |
|--------|---------|
| Global | LinkedIn, Indeed, Glassdoor |
| US | ZipRecruiter, CareerBuilder, Monster |
| India | Naukri |
| Middle East | Bayt |
| SE Asia | JobStreet |
| Canada | Workopolis |
| Australia | Seek |
| UK | Reed |
| Germany | StepStone |

### By Type
| Type | Scrapers |
|------|----------|
| Freelance | Upwork, Toptal, Guru, Freelancer |
| Remote | RemoteOK, FlexJobs, WeWorkRemotely, Arc.dev |
| Tech | Dice, StackOverflow, HackerNews, Web3Jobs |
| Aggregator | Jooble, Adzuna, SimplyHired |

## Database Tables

```
jobs            - Job listings
applications    - Application tracking
user_profiles   - User data
search_history  - Search queries
analytics       - Statistics
settings        - App configuration
```

## Test Commands

```bash
# All tests
python -m pytest tests/ -v

# Specific file
python -m pytest tests/test_models.py -v

# With output
python -m pytest tests/ -v -s

# Stop on first failure
python -m pytest tests/ -v -x
```

## Enums Reference

### JobType
- `IT_PROGRAMMING` - "it"
- `CIVIL_ENGINEERING` - "civil"
- `FREELANCE` - "freelance"
- `DIGITAL_MARKETING` - "marketing"
- `OTHER` - "other"

### ApplicationStatus
- `DRAFT`
- `APPLIED`
- `REVIEWED`
- `INTERVIEW_SCHEDULED`
- `INTERVIEWED`
- `OFFER_RECEIVED`
- `ACCEPTED`
- `REJECTED`
- `WITHDRAWN`

### Currency
- USD, EUR, GBP, AUD, CAD
- INR (India), AED (UAE), SAR (Saudi)
- SGD (Singapore), MYR (Malaysia)
- PHP (Philippines), IDR (Indonesia)
- VND (Vietnam), CHF, NOK, SEK, DKK

## GUI Theme Colors

### Light Theme
- Primary: `#2563eb`
- Background: `#ffffff`
- Text: `#1e293b`

### Dark Theme
- Primary: `#3b82f6`
- Background: `#0f172a`
- Text: `#f8fafc`

## API Keys Required

| Service | Environment Variable |
|---------|---------------------|
| OpenAI | `OPENAI_API_KEY` |

## Useful Links

- [PyQt6 Docs](https://doc.qt.io/qtforpython-6/)
- [OpenAI API](https://platform.openai.com/docs)
- [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)
- [Selenium](https://selenium-python.readthedocs.io/)

---
*Quick Reference v1.0 - January 2026*
