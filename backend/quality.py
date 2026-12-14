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

def validate_blocks(blocks):
    findings = []
    def add(severity, field, message):
        findings.append(dict(severity=severity, field=field, message=message))
    for kind in ("hero", "text", "cta"):
        if not any(b["type"] == kind and b["text"].strip() for b in blocks):
            add("critical", kind, "Missing nonempty " + kind)
    if sum(b["type"] == "hero" for b in blocks) != 1:
        add("critical", "hero", "Use exactly one hero heading")
    if blocks and blocks[0]["type"] != "hero":
        add("critical", "structure", "Start with the hero heading")
    for i, b in enumerate(blocks):
        if not b["text"].strip():
            add("critical", str(i), "Block text is empty")
        if b["type"] == "cta":
            findings.extend(f for f in validate_campaign(dict(title="x", description="x", brand="x", headline="x", cta_url=b.get("url"))) if f["field"] == "cta_url")
            if b["text"].strip().lower() in {"click here", "here", "read more"}:
                add("warning", str(i), "Use a descriptive CTA label")
        if b["type"] == "hero" and len(b["text"]) > 100:
            add("warning", str(i), "Consider a shorter headline")
    return findings
