from email.message import EmailMessage

from core.projects import email_alerts, tenders


def _mail(sender, subject, body):
    m = EmailMessage()
    m["From"], m["Subject"], m["Message-ID"], m["Date"] = sender, subject, "<abc@x>", "Fri, 25 Dec 2026 10:00:00 +0000"
    m.set_content(body)
    return m.as_bytes()


def test_parse_alert_extracts_lead_and_ignores_other_senders():
    raw = _mail("Upwork <donotreply@upwork.com>", "New job: Next.js store developer",
                "Build a Next.js e-commerce site. View: https://www.upwork.com/jobs/~0123 thanks")
    lead = email_alerts.parse_alert(raw)
    assert lead["source"] == "Upwork alert" and lead["url"].startswith("https://www.upwork.com/jobs/")
    assert "Next.js" in lead["title"]
    assert email_alerts.parse_alert(_mail("friend@gmail.com", "hello", "hi")) is None


class FakeIMAP:
    def __init__(self, raw):
        self.raw, self.readonly, self.fetched = raw, None, []

    def login(self, u, p): pass
    def logout(self): pass

    def select(self, box, readonly=False):
        self.readonly = readonly
        return "OK", [b"1"]

    def search(self, charset, crit):
        return "OK", [b"1" if "upwork.com" in crit else b""]

    def fetch(self, mid, what):
        self.fetched.append(what)
        return "OK", [(b"1 (BODY[] {1}", self.raw)]


def test_read_alerts_is_read_only_and_peeks():
    fake = FakeIMAP(_mail("a@upwork.com", "Job", "https://upwork.com/jobs/1 wordpress site"))
    leads, err = email_alerts.read_alerts("h", "u", "p", imap_factory=lambda h: fake)
    assert err is None and len(leads) == 1 and fake.readonly is True and fake.fetched == ["(BODY.PEEK[])"]


def test_read_alerts_failure_is_returned_not_raised():
    def boom(h):
        raise OSError("down")
    leads, err = email_alerts.read_alerts("h", "u", "secret", imap_factory=boom)
    assert leads == [] and "alert mailbox" in err and "secret" not in err


def test_cpv_tags_and_title_helpers():
    assert "website" in tenders.cpv_tags(["72413000"])
    assert tenders._title({"hun": "x", "eng": "English title"}) == "English title"
    assert tenders._title({"hun": "only"}) == "only"
