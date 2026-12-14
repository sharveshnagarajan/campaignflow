"""Pure validation rules for structured campaign drafts."""
from urllib.parse import urlsplit

def validate_campaign(draft):
    findings = []
    for field in ("title", "description", "brand", "headline"):
        value = draft.get(field)
        if not isinstance(value, str) or not value.strip():
            findings.append({"severity": "critical", "field": field, "message": "Required text"})
    url = draft.get("cta_url")
    try:
        parsed = urlsplit(url) if isinstance(url, str) else None
        valid = bool(parsed and parsed.scheme == "https" and parsed.hostname
                     and not parsed.username and not parsed.password
                     and not any(c.isspace() or ord(c) < 32 for c in url))
    except ValueError:
        valid = False
    if not valid:
        findings.append({"severity": "critical", "field": "cta_url", "message": "Use an HTTPS URL without credentials"})
    return findings
