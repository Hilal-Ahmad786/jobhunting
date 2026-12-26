"""Visa / relocation / location-restriction signal read from a job's own text. Conservative: 'unknown' unless the ad says so.

Returns one of: 'sponsors' (visa sponsorship or relocation offered), 'restricted' (must already be authorised /
resident / citizen somewhere, or no sponsorship), 'unknown'. Never invented: it only reports what the text states.
"""
import re

_NO = re.compile(
    r"(no|not (able|offer\w*|provid\w*)|unable|cannot|can't|do not|don't|will not|won't)\s+(\w+\s+){0,3}(visa )?sponsor\w*|"
    r"without (the need for )?(visa )?sponsorship|sponsorship (is )?not (available|offered|provided)|"
    r"(must|should|need to) (be |already )?(legally )?(authori[sz]ed|eligible|entitled) to work|"
    r"(must|should) (be )?(a )?(us|u\.s\.|uk|eu|canadian|german) (citizen|resident|national)|"
    r"(citizens?|residents?) only|right to work in the (uk|us|eu)|must (reside|be (located|based|resident)) in (the )?"
    r"(us|u\.s\.|usa|united states|uk|united kingdom|canada|eu|europe|germany)|security clearance", re.I)
_YES = re.compile(
    r"(visa|work permit|blue card)\s+(sponsorship|support|assistance|relocation)|sponsor(s|ing)?\s+(a )?(work )?visas?|"
    r"relocation (assistance|package|support|bonus|allowance|budget|help)|we (will )?(help|assist|support) (with )?relocat\w*|"
    r"relocat\w+ (is )?(offered|provided|supported)|open to (international|global) (candidates|applicants|talent)|"
    r"work from anywhere|remote[- ]from[- ]anywhere|hiring (globally|worldwide)|\bfully remote\b.{0,40}\b(worldwide|global|anywhere)\b", re.I)


def signal(text: str) -> str:
    text = text or ""
    if _NO.search(text):
        return "restricted"
    if _YES.search(text):
        return "sponsors"
    return "unknown"


def score_adjust(flag: str, remote: bool) -> int:
    """Points to add to the 0-100 match score: reward offers, penalise restrictions (less for remote roles)."""
    if flag == "sponsors":
        return 8
    if flag == "restricted":
        return -12 if remote else -20
    return 0
