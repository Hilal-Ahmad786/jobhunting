from core.ingest import reply_tracker as r

APPS = [{"id": 1, "company": "Sultan Kasrı Gurme Yemek", "status": "applied"},
        {"id": 2, "company": "Daikin", "status": "applied"},
        {"id": 3, "company": "NAR EV ALETLERİ SAN. VE DIŞ. TİC. A.Ş.", "status": "applied"},
        {"id": 4, "company": "Draft Co", "status": "draft"}]


def test_classify():
    assert r.classify("Mülakat daveti: Dijital Pazarlama Uzmanı") == "interview_scheduled"
    assert r.classify("Interview invitation – Marketing") == "interview_scheduled"
    assert r.classify("Başvurunuz hakkında", "Maalesef diğer adaylarla devam edeceğiz") == "rejected"
    assert r.classify("Update", "Unfortunately we are not moving forward") == "rejected"
    assert r.classify("Başvurunuz alındı") == "received"
    assert r.classify("Weekly newsletter") is None


def test_match():
    assert r.match_application("İK <ik@sultankasri.com>", "Başvurunuz", APPS)["id"] == 1
    assert r.match_application("Daikin Careers <no-reply@daikin.com>", "Hello", APPS)["id"] == 2
    assert r.match_application("hr@nar.com.tr", "Nar Ev Aletleri başvuru", APPS)["id"] == 3
    assert r.match_application("hr@draft.com", "Draft Co", APPS) is None      # drafts never match
    assert r.match_application("news@random.com", "Sale!", APPS) is None


class FakeIMAP:
    def __init__(self, msgs):
        self.msgs = msgs
    def login(self, u, p): pass
    def select(self, box, readonly=False):
        assert readonly
        return "OK", [b"1"]
    def search(self, *a): return "OK", [b" ".join(str(i).encode() for i in range(1, len(self.msgs) + 1))]
    def fetch(self, ids, spec):
        if "HEADER" in spec:
            rows = []
            for i, (frm, sub, mid, _b) in enumerate(self.msgs, 1):
                rows.append((b"x", f"From: {frm}\r\nSubject: {sub}\r\nMessage-ID: {mid}\r\nDate: x\r\n\r\n".encode()))
                rows.append(b")")
            return "OK", rows
        assert "PEEK" in spec
        return "OK", [(b"x", self.msgs[int(ids) - 1][3].encode()), b")"]
    def logout(self): pass


def test_checker_and_merge(tmp_path):
    msgs = [("Sultan Kasrı İK <ik@sultankasri.com>", "Görüşme hakkında", "<1>", "Sizi mülakata davet etmek istiyoruz"),
            ("Daikin <hr@daikin.com>", "Başvurunuz", "<2>", "Maalesef diğer adaylar ile devam edeceğiz"),
            ("shop@random.com", "Big sale", "<3>", "buy"),
            ("noreply@kariyer.net", "Yeni ilanlar", "<4>", "x")]
    chk = r.ReplyChecker("h", "u", "pw", tmp_path / "s.json", tmp_path / "e.jsonl", imap_factory=lambda h: FakeIMAP(msgs))
    ev = chk.check(APPS)
    assert {(e["app_id"], e["status"]) for e in ev} == {(1, "interview_scheduled"), (2, "rejected")}
    assert chk.check(APPS) == []                                       # seen: nothing twice
    apps = [dict(a) for a in APPS]
    assert r.merge_events(apps, tmp_path / "e.jsonl") == 2
    assert apps[0]["status"] == "interview_scheduled" and apps[1]["status"] == "rejected"
    assert r.merge_events(apps, tmp_path / "e.jsonl") == 0            # idempotent
