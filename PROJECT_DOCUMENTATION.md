# JobHunting Project - Complete Documentation

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Architecture](#2-architecture)
3. [Project Structure](#3-project-structure)
4. [Core Components](#4-core-components)
5. [Database Layer](#5-database-layer)
6. [Scraper System](#6-scraper-system)
7. [AI/CV Optimizer](#7-aicv-optimizer)
8. [GUI System](#8-gui-system)
9. [Testing Framework](#9-testing-framework)
10. [Development Process](#10-development-process)
11. [API Reference](#11-api-reference)
12. [Configuration](#12-configuration)
13. [Deployment](#13-deployment)
14. [Future Enhancements](#14-future-enhancements)

---

## 1. Project Overview

### 1.1 Purpose
JobHunting is a comprehensive desktop application for automating job search across 30+ platforms. It provides:
- Multi-platform job scraping
- AI-powered CV optimization
- Application tracking
- Analytics dashboard
- Intelligent job matching

### 1.2 Key Features
- **Multi-Platform Scraping**: Scrapes jobs from LinkedIn, Indeed, Glassdoor, and 27+ other platforms
- **Regional Support**: Specialized scrapers for India (Naukri), Middle East (Bayt), SE Asia (JobStreet), Canada (Workopolis)
- **Freelance Platforms**: Upwork, Toptal, Guru, Fiverr integration
- **AI CV Optimization**: OpenAI-powered CV tailoring for specific jobs
- **ATS Optimization**: Applicant Tracking System keyword optimization
- **Application Tracking**: Full pipeline management from application to offer
- **Analytics**: Job market insights, application success rates, salary trends

### 1.3 Technology Stack
| Component | Technology |
|-----------|------------|
| Language | Python 3.10+ |
| GUI Framework | PyQt6 |
| Database | SQLite |
| Web Scraping | BeautifulSoup4, Selenium, Requests |
| AI/ML | OpenAI GPT-4 |
| Testing | pytest |

### 1.4 Supported Job Types
```python
class JobType(Enum):
    CIVIL_ENGINEERING = "civil"
    IT_PROGRAMMING = "it"
    FREELANCE = "freelance"
    DIGITAL_MARKETING = "marketing"
    OTHER = "other"
```

### 1.5 Supported Currencies
```python
class Currency(Enum):
    USD = "USD"  # US Dollar
    EUR = "EUR"  # Euro
    GBP = "GBP"  # British Pound
    AUD = "AUD"  # Australian Dollar
    CAD = "CAD"  # Canadian Dollar
    CHF = "CHF"  # Swiss Franc
    INR = "INR"  # Indian Rupee
    AED = "AED"  # UAE Dirham
    SAR = "SAR"  # Saudi Riyal
    SGD = "SGD"  # Singapore Dollar
    MYR = "MYR"  # Malaysian Ringgit
    PHP = "PHP"  # Philippine Peso
    IDR = "IDR"  # Indonesian Rupiah
    VND = "VND"  # Vietnamese Dong
```

---

## 2. Architecture

### 2.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        GUI Layer (PyQt6)                        │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐           │
│  │MainWindow│ │ Dialogs  │ │ Widgets  │ │  Styles  │           │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘           │
└───────┼────────────┼────────────┼────────────┼──────────────────┘
        │            │            │            │
        ▼            ▼            ▼            ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Business Logic Layer                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │ScraperManager│  │ CVOptimizer  │  │   Analytics  │          │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘          │
└─────────┼─────────────────┼─────────────────┼───────────────────┘
          │                 │                 │
          ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                        Data Layer                                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │DatabaseManager│  │   Models    │  │  Migrations  │          │
│  └──────┬───────┘  └──────────────┘  └──────────────┘          │
└─────────┼────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────┐
│                     SQLite Database                              │
│  ┌────────┐ ┌────────────┐ ┌─────────────┐ ┌──────────┐        │
│  │  Jobs  │ │Applications│ │UserProfiles │ │ Analytics│        │
│  └────────┘ └────────────┘ └─────────────┘ └──────────┘        │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 Scraper Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      ScraperManager                              │
│  - Scraper registration and configuration                        │
│  - Intelligent scraper selection based on query                  │
│  - Session management and history                                │
│  - Progress and status callbacks                                 │
└───────────────────────────┬─────────────────────────────────────┘
                            │
            ┌───────────────┼───────────────┐
            ▼               ▼               ▼
┌───────────────┐ ┌───────────────┐ ┌───────────────┐
│  BaseScraper  │ │RequestsScraper│ │SeleniumScraper│
│   (Abstract)  │ │  (Abstract)   │ │  (Abstract)   │
└───────┬───────┘ └───────┬───────┘ └───────┬───────┘
        │                 │                 │
        ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Concrete Scrapers (30+)                       │
│                                                                  │
│  MAJOR PLATFORMS:                                                │
│  ├── LinkedInScraper      ├── IndeedScraper                     │
│  ├── GlassdoorScraper     ├── MonsterScraper                    │
│  ├── ZipRecruiterScraper  ├── CareerBuilderScraper              │
│  └── SimplyHiredScraper                                          │
│                                                                  │
│  REGIONAL PLATFORMS:                                             │
│  ├── NaukriScraper (India)     ├── BaytScraper (Middle East)   │
│  ├── JobStreetScraper (SE Asia)├── WorkopolisScraper (Canada)  │
│  ├── SeekScraper (Australia)   ├── ReedScraper (UK)            │
│  └── StepStoneScraper (Germany)                                 │
│                                                                  │
│  FREELANCE PLATFORMS:                                            │
│  ├── UpworkScraper    ├── ToptalScraper    ├── GuruScraper     │
│  ├── FreelancerScraper└── FiverrScraper                         │
│                                                                  │
│  TECH SPECIALIZED:                                               │
│  ├── DiceScraper           ├── StackOverflowJobsScraper        │
│  ├── HackerNewsJobsScraper ├── Web3JobsScraper                 │
│  └── AngelListScraper                                           │
│                                                                  │
│  REMOTE FOCUSED:                                                 │
│  ├── RemoteOKScraper  ├── FlexJobsScraper  ├── ArcDevScraper   │
│  └── WeWorkRemotelyScraper                                       │
│                                                                  │
│  AGGREGATORS:                                                    │
│  ├── JoobleScraper    ├── AdzunaScraper                        │
└─────────────────────────────────────────────────────────────────┘
```

### 2.3 GUI Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        MainWindow                                │
│  ┌─────────────┐  ┌──────────────────────────────────────────┐ │
│  │   Sidebar   │  │              Content Area                 │ │
│  │             │  │  ┌────────────────────────────────────┐  │ │
│  │ - Dashboard │  │  │         Dashboard View             │  │ │
│  │ - Jobs      │  │  │         Jobs List View             │  │ │
│  │ - Analytics │  │  │         Analytics View             │  │ │
│  │ - Settings  │  │  │         Application Tracker        │  │ │
│  │             │  │  └────────────────────────────────────┘  │ │
│  │ Quick Stats │  │                                          │ │
│  └─────────────┘  │  ┌────────────────────────────────────┐  │ │
│                   │  │       Job Details Panel            │  │ │
│                   │  └────────────────────────────────────┘  │ │
│                   └──────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘

Dialogs:
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│  SettingsDialog  │ │  ProfileWizard   │ │CVOptimizerDialog │
├──────────────────┤ ├──────────────────┤ ├──────────────────┤
│ - API Keys       │ │ - Personal Info  │ │ - Job Selection  │
│ - Scraping       │ │ - Professional   │ │ - CV Preview     │
│ - Notifications  │ │ - Skills         │ │ - Cover Letter   │
│ - Display        │ │ - Preferences    │ │ - Export Options │
│ - Data           │ │ - CV Upload      │ │                  │
└──────────────────┘ └──────────────────┘ └──────────────────┘

┌──────────────────┐ ┌──────────────────┐
│ApplicationTracker│ │   ExportDialog   │
├──────────────────┤ ├──────────────────┤
│ - Pipeline View  │ │ - Data Selection │
│ - Status Updates │ │ - Format Options │
│ - Timeline       │ │ - Date Range     │
│ - Notes          │ │ - Field Selection│
└──────────────────┘ └──────────────────┘
```

---

## 3. Project Structure

```
JobHunting/
├── main.py                          # Application entry point
├── requirements.txt                 # Python dependencies
├── config.ini                       # Configuration file
├── .env                             # Environment variables (API keys)
├── .env.example                     # Environment template
├── README.md                        # Project readme
├── PROJECT_DOCUMENTATION.md         # This file
│
├── core/                            # Core business logic
│   ├── __init__.py
│   │
│   ├── database/                    # Database layer
│   │   ├── __init__.py
│   │   ├── models.py               # Data models (Job, Company, etc.)
│   │   └── database_manager.py     # CRUD operations, queries
│   │
│   ├── scrapers/                    # Web scraping system
│   │   ├── __init__.py
│   │   ├── base_scraper.py         # Abstract base classes
│   │   ├── scraper_manager.py      # Scraper orchestration
│   │   │
│   │   │── # Major Platforms
│   │   ├── linkedin_scraper.py
│   │   ├── indeed_scraper.py
│   │   ├── Glassdoor_scraper.py
│   │   ├── monster_scraper.py
│   │   ├── ziprecruiter_scraper.py
│   │   ├── careerbuilder_scraper.py
│   │   ├── simplyhired_scraper.py
│   │   │
│   │   │── # Regional Platforms
│   │   ├── naukri_scraper.py       # India
│   │   ├── bayt_scraper.py         # Middle East
│   │   ├── jobstreet_scraper.py    # SE Asia
│   │   ├── workopolis_scraper.py   # Canada
│   │   ├── Seek_scraper.py         # Australia
│   │   ├── Reed_scraper.py         # UK
│   │   ├── StepStone_scraper.py    # Germany
│   │   │
│   │   │── # Freelance Platforms
│   │   ├── upwork_scraper.py
│   │   ├── toptal_scraper.py
│   │   ├── guru_scraper.py
│   │   ├── freelancer_scraper.py
│   │   ├── fiverr_scraper.py
│   │   │
│   │   │── # Tech Specialized
│   │   ├── Dice_scraper.py
│   │   ├── stackoverflow_jobs_scraper.py
│   │   ├── hackernews_jobs_scraper.py
│   │   ├── web3_jobs_scraper.py
│   │   ├── angellist_scraper.py
│   │   │
│   │   │── # Remote Focused
│   │   ├── remoteok_scraper.py
│   │   ├── flexjobs_scraper.py
│   │   ├── arc_dev_scraper.py
│   │   ├── weworkremotely_scraper.py
│   │   │
│   │   │── # Aggregators
│   │   ├── jooble_scraper.py
│   │   └── adzuna_scraper.py
│   │
│   └── ai/                          # AI/ML components
│       ├── __init__.py
│       └── cv_optimizer.py          # CV optimization engine
│
├── gui/                             # GUI components
│   ├── __init__.py
│   ├── main_window.py              # Main application window
│   │
│   ├── dialogs/                     # Dialog windows
│   │   ├── __init__.py
│   │   ├── base_dialog.py          # Base dialog class
│   │   ├── settings_dialog.py      # Application settings
│   │   ├── profile_wizard.py       # User profile setup
│   │   ├── cv_optimizer_dialog.py  # CV optimization UI
│   │   ├── application_tracker_dialog.py
│   │   └── export_dialog.py        # Data export
│   │
│   ├── widgets/                     # Reusable widgets
│   │   ├── __init__.py
│   │   ├── base_widgets.py         # Base widget components
│   │   ├── sidebar.py              # Navigation sidebar
│   │   ├── job_details_panel.py    # Job details display
│   │   ├── advanced_search_widget.py
│   │   └── analytics_dashboard.py  # Analytics charts
│   │
│   └── styles/                      # Styling system
│       ├── __init__.py
│       └── theme.py                 # Theme definitions
│
├── tests/                           # Test suite
│   ├── __init__.py
│   ├── test_models.py              # Model tests (31 tests)
│   ├── test_database.py            # Database tests (19 tests)
│   ├── test_scrapers.py            # Scraper tests (19 tests)
│   ├── test_cv_optimizer.py        # AI tests (9 tests)
│   ├── test_search_flow.py         # Integration tests (18 tests)
│   └── test_gui.py                 # GUI tests (requires PyQt6)
│
├── data/                            # Data storage
│   ├── job_hunter.db               # SQLite database
│   └── backups/                    # Database backups
│
├── config/                          # Configuration files
├── docs/                            # Additional documentation
├── examples/                        # Usage examples
└── scripts/                         # Utility scripts
```

---

## 4. Core Components

### 4.1 Data Models (`core/database/models.py`)

#### Job Model
```python
@dataclass
class Job:
    """Main job/project data model"""
    # Required fields
    title: str
    company: Company
    location: Location
    description: str
    url: str
    source: str
    job_type: JobType

    # Optional fields
    employment_type: str = "full_time"
    salary: Optional[Salary] = None
    requirements: JobRequirements = field(default_factory=JobRequirements)
    posted_date: Optional[datetime] = None
    application_deadline: Optional[datetime] = None
    scraped_date: datetime = field(default_factory=datetime.now)

    # Internal tracking
    id: Optional[int] = None
    is_bookmarked: bool = False
    match_score: Optional[float] = None
    notes: str = ""
    extra_data: Dict[str, Any] = field(default_factory=dict)
```

#### Company Model
```python
@dataclass
class Company:
    """Company information"""
    name: str
    industry: Optional[str] = None
    size: Optional[str] = None      # "1-10", "11-50", "51-200", etc.
    website: Optional[str] = None
    headquarters: Optional[str] = None
    description: Optional[str] = None
    logo_url: Optional[str] = None
```

#### Location Model
```python
@dataclass
class Location:
    """Location with remote/hybrid support"""
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    is_remote: bool = False
    is_hybrid: bool = False
    timezone: Optional[str] = None
    visa_sponsorship: bool = False
```

#### Salary Model
```python
@dataclass
class Salary:
    """Salary information"""
    min_amount: Optional[float] = None
    max_amount: Optional[float] = None
    currency: Currency = Currency.USD
    period: str = "year"  # year, month, hour, project
    is_negotiable: bool = False
```

#### UserProfile Model
```python
@dataclass
class UserProfile:
    """User profile and preferences"""
    # Personal
    name: str
    email: str
    phone: Optional[str] = None
    linkedin_url: Optional[str] = None

    # Professional
    current_title: Optional[str] = None
    experience_years: int = 0
    skills: List[str] = field(default_factory=list)
    certifications: List[str] = field(default_factory=list)
    education: List[Dict[str, str]] = field(default_factory=list)

    # CV management
    cv_templates: Dict[str, str] = field(default_factory=dict)

    # Job preferences
    preferred_job_types: List[JobType] = field(default_factory=list)
    preferred_locations: List[str] = field(default_factory=list)
    salary_expectations: Dict[str, Salary] = field(default_factory=dict)
    remote_preference: str = "hybrid"

    # Search keywords by category
    keywords_civil: List[str] = field(default_factory=list)
    keywords_it: List[str] = field(default_factory=list)
    keywords_freelance: List[str] = field(default_factory=list)

    # API keys
    openai_api_key: Optional[str] = None
```

#### Application Model
```python
@dataclass
class Application:
    """Job application tracking"""
    job_id: int
    job: Optional[Job] = None

    # Materials
    cv_version: str = "default"
    cover_letter: str = ""
    portfolio_links: List[str] = field(default_factory=list)

    # Status
    status: ApplicationStatus = ApplicationStatus.DRAFT
    applied_date: Optional[datetime] = None
    response_date: Optional[datetime] = None

    # Communication
    communications: List[Dict[str, Any]] = field(default_factory=list)

    # Interview
    interview_dates: List[datetime] = field(default_factory=list)
    interview_notes: str = ""

    # Outcome
    offer_details: Optional[Dict[str, Any]] = None
    rejection_reason: Optional[str] = None
```

#### Application Status Enum
```python
class ApplicationStatus(Enum):
    DRAFT = "draft"
    APPLIED = "applied"
    REVIEWED = "reviewed"
    INTERVIEW_SCHEDULED = "interview_scheduled"
    INTERVIEWED = "interviewed"
    OFFER_RECEIVED = "offer_received"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"
```

---

## 5. Database Layer

### 5.1 Database Schema

```sql
-- Jobs table
CREATE TABLE jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    company_name TEXT NOT NULL,
    company_data TEXT,           -- JSON
    location_data TEXT,          -- JSON
    description TEXT,
    url TEXT UNIQUE,
    source TEXT NOT NULL,
    job_type TEXT NOT NULL,
    employment_type TEXT DEFAULT 'full_time',
    salary_data TEXT,            -- JSON
    requirements_data TEXT,      -- JSON
    posted_date TEXT,
    application_deadline TEXT,
    scraped_date TEXT NOT NULL,
    is_bookmarked BOOLEAN DEFAULT FALSE,
    match_score REAL,
    notes TEXT DEFAULT '',
    extra_data TEXT,             -- JSON
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Applications table
CREATE TABLE applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER NOT NULL,
    cv_version TEXT NOT NULL,
    cover_letter TEXT,
    portfolio_links TEXT,        -- JSON array
    status TEXT NOT NULL DEFAULT 'draft',
    applied_date TEXT,
    response_date TEXT,
    communications TEXT,         -- JSON array
    interview_dates TEXT,        -- JSON array
    interview_notes TEXT,
    offer_details TEXT,          -- JSON
    rejection_reason TEXT,
    created_date TEXT NOT NULL,
    updated_date TEXT NOT NULL,
    FOREIGN KEY (job_id) REFERENCES jobs (id) ON DELETE CASCADE
);

-- User profiles table
CREATE TABLE user_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    phone TEXT,
    linkedin_url TEXT,
    portfolio_url TEXT,
    current_title TEXT,
    experience_years INTEGER DEFAULT 0,
    skills TEXT,                 -- JSON array
    certifications TEXT,         -- JSON array
    education TEXT,              -- JSON array
    cv_templates TEXT,           -- JSON object
    preferred_job_types TEXT,    -- JSON array
    preferred_locations TEXT,    -- JSON array
    salary_expectations TEXT,    -- JSON object
    remote_preference TEXT DEFAULT 'hybrid',
    keywords_civil TEXT,         -- JSON array
    keywords_it TEXT,            -- JSON array
    keywords_freelance TEXT,     -- JSON array
    auto_apply_enabled BOOLEAN DEFAULT FALSE,
    auto_apply_filters TEXT,     -- JSON object
    email_notifications BOOLEAN DEFAULT TRUE,
    desktop_notifications BOOLEAN DEFAULT TRUE,
    notification_keywords TEXT,  -- JSON array
    openai_api_key TEXT,
    other_api_keys TEXT,         -- JSON object
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Search history table
CREATE TABLE search_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query_data TEXT NOT NULL,    -- JSON
    results_count INTEGER DEFAULT 0,
    execution_time REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Analytics table
CREATE TABLE analytics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    total_jobs_found INTEGER DEFAULT 0,
    jobs_by_type TEXT,           -- JSON object
    jobs_by_source TEXT,         -- JSON object
    applications_sent INTEGER DEFAULT 0,
    responses_received INTEGER DEFAULT 0,
    interviews_scheduled INTEGER DEFAULT 0,
    offers_received INTEGER DEFAULT 0,
    response_rate REAL DEFAULT 0.0,
    interview_rate REAL DEFAULT 0.0,
    offer_rate REAL DEFAULT 0.0,
    avg_application_time REAL,
    avg_response_time REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Settings table
CREATE TABLE settings (
    key TEXT PRIMARY KEY,
    value TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 5.2 Database Indexes

```sql
CREATE INDEX idx_jobs_type ON jobs(job_type);
CREATE INDEX idx_jobs_source ON jobs(source);
CREATE INDEX idx_jobs_scraped_date ON jobs(scraped_date);
CREATE INDEX idx_jobs_bookmarked ON jobs(is_bookmarked);
CREATE INDEX idx_applications_status ON applications(status);
CREATE INDEX idx_applications_job_id ON applications(job_id);
CREATE INDEX idx_applications_date ON applications(applied_date);
```

### 5.3 DatabaseManager API

```python
class DatabaseManager:
    # Job operations
    def save_job(self, job: Job) -> int
    def get_job_by_id(self, job_id: int) -> Optional[Job]
    def get_jobs(self, job_type=None, source=None,
                 remote_only=False, bookmarked_only=False,
                 limit=100, offset=0) -> List[Job]
    def search_jobs(self, keywords: str, filters=None) -> List[Job]
    def search_jobs_advanced(self, keywords="", job_types=None,
                            locations=None, salary_min=None,
                            remote_only=False, sources=None) -> List[Job]
    def delete_job(self, job_id: int) -> bool
    def bookmark_job(self, job_id: int, bookmarked=True) -> bool

    # Application operations
    def save_application(self, application: Application) -> int
    def get_applications(self, job_id=None, status=None) -> List[Application]

    # User profile operations
    def save_user_profile(self, profile: UserProfile) -> int
    def get_user_profile(self, email=None) -> Optional[UserProfile]

    # Analytics operations
    def save_analytics(self, analytics: Analytics) -> int
    def get_analytics(self, date=None) -> Optional[Analytics]
    def calculate_current_analytics(self) -> Analytics

    # Search history
    def save_search_query(self, query: SearchQuery,
                         results_count: int, execution_time: float) -> int
    def get_search_history(self, limit=50) -> List[Dict]

    # Settings
    def set_setting(self, key: str, value: Any)
    def get_setting(self, key: str, default=None) -> Any

    # Maintenance
    def get_database_stats(self) -> Dict[str, Any]
    def cleanup_old_data(self, days_to_keep=90) -> Dict
    def backup_database(self, backup_path=None) -> str
    def vacuum_database(self)
    def export_data(self, file_path: str, tables=None) -> bool
    def import_data(self, file_path: str) -> bool
```

---

## 6. Scraper System

### 6.1 Base Scraper Classes

```python
class BaseScraper(ABC):
    """Abstract base class for all scrapers"""

    @abstractmethod
    def scrape_jobs(self, keywords: str, location: str,
                    limit: int = 50) -> List[Job]

    @abstractmethod
    def get_job_details(self, job_url: str) -> Dict[str, Any]

    def classify_job_type(self, title: str, description: str) -> JobType
    def clean_text(self, text: str) -> str
    def parse_salary(self, salary_str: str) -> Optional[Salary]
    def parse_date(self, date_str: str) -> Optional[datetime]


class RequestsScraper(BaseScraper):
    """HTTP-based scraper using requests + BeautifulSoup"""

    def __init__(self):
        self.session = requests.Session()
        self.headers = self._get_random_headers()

    def safe_request(self, url: str, method='GET', **kwargs)
    def _get_random_headers(self) -> Dict[str, str]
    def _generate_sample_jobs(self, keywords, location, limit) -> List[Job]


class SeleniumScraper(BaseScraper):
    """Browser-based scraper for JavaScript-heavy sites"""

    def __init__(self, headless: bool = True):
        self.driver = self._setup_driver(headless)

    def _setup_driver(self, headless: bool) -> WebDriver
    def wait_for_element(self, selector: str, timeout: int = 10)
    def scroll_to_load(self, scroll_pause: float = 1.0)
```

### 6.2 Scraper Manager

```python
class ScraperManager:
    """Orchestrates multiple scrapers"""

    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.scraper_configs = {}
        self.session_history = []
        self._setup_comprehensive_scrapers()

    def search_jobs(self, search_query: SearchQuery,
                   specific_scrapers: List[str] = None,
                   user_profile: UserProfile = None) -> ScrapingSession

    def get_scrapers_for_search(self, query: SearchQuery) -> List[str]
    def get_performance_stats(self) -> Dict[str, Any]
    def set_progress_callback(self, callback: Callable)
    def set_status_callback(self, callback: Callable)
```

### 6.3 Scraper Selection Logic

The ScraperManager intelligently selects scrapers based on:

1. **Job Type**:
   - IT/Programming → Tech-focused scrapers (Dice, StackOverflow, HackerNews)
   - Freelance → Freelance platforms (Upwork, Toptal, Guru)
   - Civil Engineering → General platforms with civil filters

2. **Location**:
   - India → Naukri
   - Middle East (UAE, Saudi, Qatar) → Bayt
   - SE Asia (Singapore, Malaysia, Philippines) → JobStreet
   - Canada → Workopolis
   - Australia → Seek
   - UK → Reed
   - Germany → StepStone

3. **Remote Preference**:
   - Remote Only → RemoteOK, FlexJobs, WeWorkRemotely, Arc.dev

4. **Default Core Scrapers**:
   - LinkedIn, Indeed, Glassdoor (always included)

### 6.4 Scraper Implementation Pattern

Each scraper follows this pattern:

```python
class ExampleScraper(RequestsScraper):
    """Scraper for Example.com"""

    def __init__(self):
        super().__init__()
        self.name = "Example"
        self.base_url = "https://example.com"
        self.logger = logging.getLogger(self.name)

    def scrape_jobs(self, keywords: str, location: str,
                    limit: int = 50) -> List[Job]:
        try:
            # 1. Build search URL
            url = self._build_search_url(keywords, location)

            # 2. Make request
            response = self.safe_request(url)
            if not response:
                return self._generate_sample_jobs(keywords, location, limit)

            # 3. Parse HTML
            soup = BeautifulSoup(response.text, 'html.parser')

            # 4. Extract job listings
            jobs = []
            for job_card in soup.select('.job-card'):
                job = self._parse_job_card(job_card)
                if job:
                    jobs.append(job)
                if len(jobs) >= limit:
                    break

            return jobs

        except Exception as e:
            self.logger.error(f"Scraping error: {e}")
            return self._generate_sample_jobs(keywords, location, min(limit, 10))

    def _build_search_url(self, keywords: str, location: str) -> str:
        params = {
            'q': keywords,
            'l': location
        }
        return f"{self.base_url}/jobs?{urlencode(params)}"

    def _parse_job_card(self, card) -> Optional[Job]:
        # Extract job details from HTML card
        pass

    def _generate_sample_jobs(self, keywords, location, limit) -> List[Job]:
        # Fallback sample data for testing/demo
        pass

    def get_job_details(self, job_url: str) -> Dict[str, Any]:
        # Get full job details from job page
        pass

    def close(self):
        # Cleanup resources
        super().close()
```

### 6.5 Complete Scraper List

| Scraper | Platform | Region | Type |
|---------|----------|--------|------|
| LinkedInScraper | LinkedIn | Global | Major |
| IndeedScraper | Indeed | Global | Major |
| GlassdoorScraper | Glassdoor | Global | Major |
| MonsterScraper | Monster | Global | Major |
| ZipRecruiterScraper | ZipRecruiter | US | Major |
| CareerBuilderScraper | CareerBuilder | US | Major |
| SimplyHiredScraper | SimplyHired | Global | Aggregator |
| NaukriScraper | Naukri | India | Regional |
| BaytScraper | Bayt | Middle East | Regional |
| JobStreetScraper | JobStreet | SE Asia | Regional |
| WorkopolisScraper | Workopolis | Canada | Regional |
| SeekScraper | Seek | Australia | Regional |
| ReedScraper | Reed | UK | Regional |
| StepStoneScraper | StepStone | Germany | Regional |
| UpworkScraper | Upwork | Global | Freelance |
| ToptalScraper | Toptal | Global | Freelance |
| GuruScraper | Guru | Global | Freelance |
| FreelancerScraper | Freelancer | Global | Freelance |
| FiverrScraper | Fiverr | Global | Freelance |
| DiceScraper | Dice | US | Tech |
| StackOverflowJobsScraper | Stack Overflow | Global | Tech |
| HackerNewsJobsScraper | HN Who's Hiring | Global | Tech |
| Web3JobsScraper | Web3 Jobs | Global | Tech |
| AngelListScraper | AngelList | Global | Startup |
| RemoteOKScraper | RemoteOK | Global | Remote |
| FlexJobsScraper | FlexJobs | Global | Remote |
| ArcDevScraper | Arc.dev | Global | Remote |
| WeWorkRemotelyScraper | We Work Remotely | Global | Remote |
| JoobleScraper | Jooble | Global | Aggregator |
| AdzunaScraper | Adzuna | Global | Aggregator |

---

## 7. AI/CV Optimizer

### 7.1 CVOptimizer Class

```python
class CVOptimizer:
    """AI-powered CV optimization using OpenAI GPT models"""

    def __init__(self, api_key: str, model: str = "gpt-4"):
        self.api_key = api_key
        self.model = model
        self.cv_formats = {
            'us': self._get_us_cv_template(),
            'eu': self._get_eu_cv_template(),
            'uk': self._get_uk_cv_template(),
            'freelance': self._get_freelance_template()
        }
        self.job_type_prompts = {
            JobType.CIVIL_ENGINEERING: self._get_civil_engineering_prompt(),
            JobType.IT_PROGRAMMING: self._get_it_programming_prompt(),
            JobType.DIGITAL_MARKETING: self._get_digital_marketing_prompt(),
            JobType.FREELANCE: self._get_freelance_prompt()
        }

    def optimize_cv_for_job(self, user_profile: UserProfile, job: Job,
                           cv_format: str = 'us',
                           include_cover_letter: bool = True) -> OptimizationResult
```

### 7.2 Optimization Process

1. **Analyze Job Requirements**
   - Extract key skills from job description
   - Identify must-have vs nice-to-have requirements
   - Determine experience level needed

2. **Skills Gap Analysis**
   - Compare user skills with job requirements
   - Identify matching skills
   - Find transferable skills
   - List missing skills

3. **Calculate Match Score**
   - Base score from skill match
   - Bonus for experience level match
   - Penalty for missing critical skills

4. **Generate Optimized CV**
   - Reorder sections for relevance
   - Highlight matching skills
   - Add relevant keywords
   - Adjust language for job type

5. **ATS Optimization**
   - Ensure proper formatting
   - Add relevant keywords
   - Remove graphics/tables issues
   - Check for parsing compatibility

6. **Generate Cover Letter**
   - Personalized for company
   - Highlights relevant experience
   - Addresses job requirements

### 7.3 Data Classes

```python
@dataclass
class OptimizationResult:
    optimized_cv: str
    cover_letter: str
    match_score: float
    improvements_made: List[str]
    ats_score: float
    keywords_added: List[str]
    sections_reordered: List[str]
    optimization_time: float

@dataclass
class SkillsGapAnalysis:
    matching_skills: List[str]
    missing_skills: List[str]
    transferable_skills: List[str]
    skill_match_percentage: float
    recommendations: List[str]
```

### 7.4 CV Format Templates

**US Format**:
- Contact info at top
- Professional summary
- Experience (reverse chronological)
- Skills
- Education

**EU Format (Europass)**:
- Personal information
- Work experience
- Education and training
- Personal skills
- Additional information

**UK Format**:
- Personal details
- Personal profile
- Key skills
- Employment history
- Education
- References

**Freelance Format**:
- Portfolio highlights
- Core competencies
- Project history
- Client testimonials
- Availability/rates

---

## 8. GUI System

### 8.1 Theme System (`gui/styles/theme.py`)

```python
@dataclass
class ThemeColors:
    # Primary colors
    primary: str
    primary_dark: str
    primary_light: str

    # Background colors
    bg_primary: str
    bg_secondary: str
    bg_tertiary: str

    # Text colors
    text_primary: str
    text_secondary: str
    text_muted: str

    # Status colors
    success: str
    warning: str
    error: str
    info: str

    # Border colors
    border: str
    border_light: str

LIGHT_THEME = ThemeColors(
    primary="#2563eb",
    primary_dark="#1d4ed8",
    primary_light="#3b82f6",
    bg_primary="#ffffff",
    bg_secondary="#f8fafc",
    bg_tertiary="#f1f5f9",
    text_primary="#1e293b",
    text_secondary="#475569",
    text_muted="#94a3b8",
    success="#22c55e",
    warning="#f59e0b",
    error="#ef4444",
    info="#3b82f6",
    border="#e2e8f0",
    border_light="#f1f5f9"
)

DARK_THEME = ThemeColors(
    primary="#3b82f6",
    primary_dark="#2563eb",
    primary_light="#60a5fa",
    bg_primary="#0f172a",
    bg_secondary="#1e293b",
    bg_tertiary="#334155",
    text_primary="#f8fafc",
    text_secondary="#cbd5e1",
    text_muted="#64748b",
    success="#22c55e",
    warning="#f59e0b",
    error="#ef4444",
    info="#3b82f6",
    border="#334155",
    border_light="#475569"
)

class Theme:
    _current_theme = "light"
    _colors = LIGHT_THEME

    @classmethod
    def set_theme(cls, theme: str)

    @classmethod
    def get_colors(cls) -> ThemeColors

class StyleSheets:
    @staticmethod
    def button(variant="primary") -> str

    @staticmethod
    def input() -> str

    @staticmethod
    def card() -> str

    @staticmethod
    def sidebar() -> str
```

### 8.2 Base Widgets (`gui/widgets/base_widgets.py`)

```python
class LoadingSpinner(QWidget):
    """Animated loading indicator"""

class StatusIndicator(QWidget):
    """Status indicator with color states"""
    class Status(Enum):
        IDLE = "idle"
        ACTIVE = "active"
        SUCCESS = "success"
        ERROR = "error"

class CollapsibleSection(QWidget):
    """Expandable/collapsible panel"""

class TagWidget(QWidget):
    """Tag chip with remove button"""

class SalaryRangeSlider(QWidget):
    """Dual-handle range slider for salary"""

class MatchScoreGauge(QWidget):
    """Circular gauge for match score display"""

class Card(QFrame):
    """Card container with shadow"""

class Badge(QLabel):
    """Badge/label component"""
```

### 8.3 Main Window Structure

```python
class MainWindow(QMainWindow):
    def __init__(self):
        # Setup UI components
        self._setup_sidebar()
        self._setup_content_area()
        self._setup_toolbar()
        self._setup_statusbar()
        self._setup_system_tray()

        # Initialize managers
        self.db_manager = DatabaseManager()
        self.scraper_manager = ScraperManager(self.db_manager)

    def _setup_sidebar(self):
        self._sidebar = Sidebar()
        self._sidebar.navigation_changed.connect(self._on_navigation_changed)

    def _setup_content_area(self):
        self._content_stack = QStackedWidget()
        self._dashboard_view = self._create_dashboard_view()
        self._jobs_view = self._create_jobs_view()
        self._analytics_view = self._create_analytics_view()

    def _on_navigation_changed(self, section: str):
        # Switch content based on navigation
        pass

    def show_settings_dialog(self):
        dialog = SettingsDialog(self)
        dialog.exec()

    def show_profile_wizard(self):
        wizard = ProfileWizard(self)
        wizard.exec()

    def show_cv_optimizer(self, job: Job = None):
        dialog = CVOptimizerDialog(job, self)
        dialog.exec()
```

### 8.4 Dialog Classes

```python
class SettingsDialog(BaseDialog):
    """Application settings"""
    # Tabs: API Keys, Scraping, Notifications, Display, Data

class ProfileWizard(QWizard):
    """User profile setup wizard"""
    # Pages: Personal, Professional, Skills, Preferences, CV Upload, Summary

class CVOptimizerDialog(BaseDialog):
    """CV optimization interface"""
    # Features: Job selection, CV preview, cover letter, export

class ApplicationTrackerDialog(BaseDialog):
    """Application pipeline management"""
    # Views: List, Kanban, Timeline

class ExportDialog(BaseDialog):
    """Data export options"""
    # Formats: JSON, CSV, Excel, PDF
```

---

## 9. Testing Framework

### 9.1 Test Structure

```
tests/
├── test_models.py          # 31 tests - Data model validation
├── test_database.py        # 19 tests - CRUD operations
├── test_scrapers.py        # 19 tests - Scraper functionality
├── test_cv_optimizer.py    # 9 tests - AI optimization
├── test_search_flow.py     # 18 tests - Integration tests
└── test_gui.py             # GUI tests (requires PyQt6)
```

### 9.2 Test Categories

**Unit Tests**:
- Model creation and serialization
- Database CRUD operations
- Individual scraper functionality
- CV optimizer methods

**Integration Tests**:
- End-to-end search flow
- Database persistence after scraping
- Scraper selection logic
- Session management

**GUI Tests** (requires PyQt6):
- Widget creation
- Dialog functionality
- Theme switching
- Navigation

### 9.3 Running Tests

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific test file
python -m pytest tests/test_models.py -v

# Run with coverage
python -m pytest tests/ --cov=core --cov-report=html

# Run only fast tests (skip slow scrapers)
python -m pytest tests/ -v -m "not slow"
```

### 9.4 Test Fixtures

```python
@pytest.fixture
def db_manager():
    """Create temporary database"""
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    manager = DatabaseManager(path)
    yield manager
    manager.close()
    os.unlink(path)

@pytest.fixture
def sample_job():
    """Create sample job for testing"""
    return Job(
        title="Software Engineer",
        company=Company(name="Test Corp"),
        location=Location(city="San Francisco"),
        description="Build software",
        url="https://example.com/job/123",
        source="LinkedIn",
        job_type=JobType.IT_PROGRAMMING
    )

@pytest.fixture
def sample_user_profile():
    """Create sample user profile"""
    return UserProfile(
        name="John Doe",
        email="john@example.com",
        skills=["Python", "JavaScript"],
        experience_years=5
    )
```

---

## 10. Development Process

### 10.1 Development Phases

The project was developed in 7 phases:

**Phase 1: GUI Foundation**
- Base dialog class
- Base widgets (LoadingSpinner, StatusIndicator, etc.)
- Theme system with light/dark modes

**Phase 2: Core Dialogs**
- SettingsDialog
- ProfileWizard
- CVOptimizerDialog
- ApplicationTrackerDialog
- ExportDialog

**Phase 3: Core Widgets**
- JobDetailsPanel
- AdvancedSearchWidget
- AnalyticsDashboard
- Sidebar navigation

**Phase 4: Main Window Enhancement**
- Sidebar integration
- Content area with views
- Toolbar and status bar
- System tray support

**Phase 5: Fix Existing Scrapers**
- Fixed stub scrapers (Glassdoor, Monster, Dice, etc.)
- Improved hybrid scrapers
- Added proper error handling

**Phase 6: New Platform Scrapers**
- Added 15 new scrapers
- Regional platforms (Naukri, Bayt, JobStreet, etc.)
- Specialized platforms (Web3Jobs, HackerNews, etc.)
- Updated scraper manager with intelligent selection

**Phase 7: Testing**
- Created comprehensive test suite
- Fixed test failures
- Added missing currencies to models
- Validated all components

### 10.2 Design Principles

1. **Separation of Concerns**
   - GUI layer separate from business logic
   - Database operations isolated in manager
   - Scrapers follow consistent interface

2. **Dependency Injection**
   - Components receive dependencies via constructor
   - Easy to mock for testing

3. **Graceful Degradation**
   - Scrapers fall back to sample data on failure
   - Error handling throughout

4. **Extensibility**
   - Easy to add new scrapers
   - Modular widget system
   - Configurable themes

### 10.3 Code Standards

- **Type Hints**: All functions have type annotations
- **Docstrings**: Classes and methods documented
- **Logging**: Comprehensive logging throughout
- **Error Handling**: Try/except with meaningful messages

---

## 11. API Reference

### 11.1 ScraperManager API

```python
# Search for jobs
session = scraper_manager.search_jobs(
    search_query=SearchQuery(
        keywords="python developer",
        locations=["Remote", "San Francisco"],
        job_types=[JobType.IT_PROGRAMMING],
        remote_only=True
    ),
    specific_scrapers=["LinkedIn", "Indeed"],
    user_profile=user_profile
)

# Get recommended scrapers
scrapers = scraper_manager.get_scrapers_for_search(query)

# Get performance statistics
stats = scraper_manager.get_performance_stats()

# Set callbacks
scraper_manager.set_progress_callback(lambda p: print(f"Progress: {p}%"))
scraper_manager.set_status_callback(lambda s: print(f"Status: {s}"))
```

### 11.2 DatabaseManager API

```python
# Save and retrieve jobs
job_id = db_manager.save_job(job)
job = db_manager.get_job_by_id(job_id)
jobs = db_manager.get_jobs(job_type=JobType.IT_PROGRAMMING, limit=50)

# Search jobs
results = db_manager.search_jobs("python")
results = db_manager.search_jobs_advanced(
    keywords="python",
    job_types=[JobType.IT_PROGRAMMING],
    locations=["San Francisco"],
    remote_only=True
)

# Bookmark management
db_manager.bookmark_job(job_id, True)
bookmarked = db_manager.get_jobs(bookmarked_only=True)

# Applications
app_id = db_manager.save_application(application)
applications = db_manager.get_applications(status=ApplicationStatus.APPLIED)

# User profile
db_manager.save_user_profile(profile)
profile = db_manager.get_user_profile(email="user@example.com")

# Analytics
analytics = db_manager.calculate_current_analytics()
db_manager.save_analytics(analytics)

# Maintenance
stats = db_manager.get_database_stats()
db_manager.backup_database("backup.db")
db_manager.cleanup_old_data(days_to_keep=90)
```

### 11.3 CVOptimizer API

```python
# Initialize optimizer
optimizer = CVOptimizer(api_key="sk-...")

# Optimize CV for job
result = optimizer.optimize_cv_for_job(
    user_profile=profile,
    job=job,
    cv_format='us',
    include_cover_letter=True
)

# Access results
print(result.optimized_cv)
print(result.cover_letter)
print(f"Match score: {result.match_score}")
print(f"ATS score: {result.ats_score}")
print(f"Keywords added: {result.keywords_added}")
```

---

## 12. Configuration

### 12.1 Environment Variables (`.env`)

```ini
# OpenAI API Key
OPENAI_API_KEY=sk-your-api-key-here

# Database path (optional)
DATABASE_PATH=data/job_hunter.db

# Logging level
LOG_LEVEL=INFO

# Scraping settings
SCRAPING_DELAY_MIN=1
SCRAPING_DELAY_MAX=3
MAX_RETRIES=3
```

### 12.2 Configuration File (`config.ini`)

```ini
[database]
path = data/job_hunter.db
backup_dir = data/backups

[scraping]
delay_min = 1
delay_max = 3
max_retries = 3
timeout = 30
user_agent_rotation = true

[ui]
theme = light
language = en
notifications = true

[api]
openai_model = gpt-4
```

### 12.3 Requirements (`requirements.txt`)

```
PyQt6>=6.6.0
selenium>=4.15.0
beautifulsoup4>=4.12.2
requests>=2.31.0
openai>=1.3.0
pandas>=2.1.0
webdriver-manager>=4.0.1
python-dateutil>=2.8.2
pillow>=10.0.0
colorlog>=6.7.0
email-validator>=2.1.0
cryptography>=41.0.0
fake-useragent>=1.4.0
plyer>=2.1.0
pytest>=7.0.0
pytest-qt>=4.2.0
```

---

## 13. Deployment

### 13.1 Installation

```bash
# Clone repository
git clone https://github.com/user/JobHunting.git
cd JobHunting

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt

# Setup environment
cp .env.example .env
# Edit .env with your API keys

# Run application
python main.py
```

### 13.2 Building Executable

```bash
# Install PyInstaller
pip install pyinstaller

# Build executable
pyinstaller --onefile --windowed \
    --add-data "config.ini:." \
    --add-data "gui/styles:gui/styles" \
    --name "JobHunter" \
    main.py
```

### 13.3 Docker Deployment

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
CMD ["python", "main.py"]
```

---

## 14. Future Enhancements

### 14.1 Planned Features

1. **Auto-Apply System**
   - Automatic job applications
   - Customizable filters
   - Application limits per day

2. **Email Integration**
   - Application confirmations
   - Interview reminders
   - Job alerts

3. **Browser Extension**
   - Quick save jobs from browser
   - One-click CV optimization

4. **Mobile App**
   - React Native companion app
   - Job notifications
   - Quick apply

5. **Advanced Analytics**
   - Salary prediction
   - Market trends
   - Success rate analysis

6. **AI Improvements**
   - Interview preparation
   - Skill recommendations
   - Career path suggestions

### 14.2 Technical Debt

1. Add more comprehensive error handling
2. Implement caching for API calls
3. Add rate limiting for scrapers
4. Improve test coverage for GUI
5. Add performance monitoring

### 14.3 API Integrations

Future integrations planned:
- Google Calendar (interviews)
- LinkedIn API (official)
- GitHub (portfolio)
- Gmail (communications)

---

## Appendix A: Troubleshooting

### Common Issues

**1. Scraper returns empty results**
- Check if the website structure changed
- Verify network connectivity
- Check rate limiting

**2. Database locked error**
- Ensure only one instance is running
- Check for zombie processes

**3. OpenAI API errors**
- Verify API key is valid
- Check rate limits
- Ensure sufficient credits

**4. GUI not displaying correctly**
- Update PyQt6 to latest version
- Check display scaling settings

### Logs Location

```
data/logs/job_hunter.log
data/logs/scraper.log
data/logs/error.log
```

---

## Appendix B: Glossary

| Term | Definition |
|------|------------|
| ATS | Applicant Tracking System |
| CV | Curriculum Vitae / Resume |
| Scraper | Automated data extraction program |
| Job Type | Category of job (IT, Civil, Freelance, etc.) |
| Match Score | AI-calculated job fit percentage |
| Pipeline | Application status progression |

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2025-01-23 | Initial release with 30+ scrapers |

---

*Document generated: January 23, 2026*
*Project: JobHunting v1.0.0*
