"""Conservative English editing rules. No access to campaigns or the model."""
import re
from collections import Counter

EVENT = re.compile(r"\b(?:workshop|lecture|session|class|course|seminar|walk|tour|concert|recital|"
                   r"webinar|reading|festival|exhibition|meeting|conference|screening|event|clinic)\b")
MONTH = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|"
         r"aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)")
DAY = re.compile(r"\b(?:mon(?:day)?|tue(?:sday)?|wed(?:nesday)?|thu(?:rsday)?|fri(?:day)?|sat(?:urday)?|sun(?:day)?)\b|"
                 r"\b(?:today|tomorrow|tonight|weekend|daily|weekly)\b|"
                 r"\b\d{1,4}[./-]\d+|\b\d{1,2}(?:st|nd|rd|th)?\s+" + MONTH +
                 r"\b|\b" + MONTH + r"\s+\d{1,2}(?:st|nd|rd|th)?\b")
CLOCK = re.compile(r"\b(?:\d{1,2}:\d\d|\d{1,2}\s*[ap]\.?m|noon|midnight|sunrise|sunset)\b")
ACTION = re.compile(r"\b(?:visit|join|attend|contact|call|email|apply|order|subscribe|download|"
                    r"donate|buy|shop|request|submit|read|watch|explore|learn|follow|send|click)\b")
CHANNEL = re.compile(r"\b(?:phone|call|email|contact|website|link|app|desk|portal|in person|"
                     r"by post|reception|box office|scan|counter|form|button)\b")
PLACE = re.compile(r"\b(?:at (?!\d|noon|midnight)|near|inside|outside|room|hall|street|road|park|campus|museum|"
                   r"theatre|theater|library|centre|center|auditorium|gallery|garden)\b")


def advice(task, text, *, booking, roles, destination):
    """Ask for a specific missing detail, never supply its value."""
    source = text.casefold()
    if not re.search(r"[a-z]{2,}", source) or len(source.split()) < 2:
        return None
    action = booking or ACTION.search(source)
    event = EVENT.search(source)
    remote = "event" in roles or re.search(r"\b(?:virtual|remote|webinar|livestream)\b", source)
    channel = destination or CHANNEL.search(source) or "booking" in roles
    contact = destination or re.search(r"(?:\d[ ()+-]*){7,}|\b(?:link|button|form|below|above|desk|counter)\b", source)
    gap = None
    if re.search(r"\b(?:no|not|never|without|closed|cancelled|canceled|sold out|optional)\b", source):
        return None
    if not action and not destination:
        gap = "Specify what readers should do next and where to do it."
    elif booking and not channel:
        gap = "Explain how readers should complete the requested booking step."
    elif booking and not contact and "booking" in roles:
        gap = "Specify where readers can complete the reservation."
    elif not contact and re.search(r"\b(?:call|contact|email)\b", source):
        gap = "Add verified details readers can use to reach you."
    if task == "quality recommendations" and event:
        if not DAY.search(source) and not re.search(r"\b(?:ongoing|anytime|on demand)\b", source):
            return "Specify the confirmed day so readers know when to attend."
        if not CLOCK.search(source) and not re.search(r"\b(?:all day|anytime|on demand)\b", source):
            return "Add the confirmed start time so readers can plan ahead."
        if not remote and not PLACE.search(source) and not re.search(r"\bin\s+[A-Z]", text):
            return "Clarify where readers should meet or how they can attend."
    return gap


# Only transform two complete, independent invitations with an explicit next step.
PAIR = re.compile(
    r"(?P<lead>Join|Attend|Visit|Explore|See|Discover) (?P<topic>[\w '-]+)[.!] +"
    r"(?P<action>(?:Reserve|Register|Book|Contact|Call|Email|Sign up|Apply) [\w '-]+)[.!]?",
    re.ASCII)
DEPENDENT = re.compile(r"\b(?:if|unless|until|before|after|then|first|only|except|while|when|"
                       r"once|instead|or|and|not|never|no|it|there|them|this|that|these|those)\b", re.I)


def compact_action(action):
    """Keep the recipient, channel and purpose of a short booking instruction."""
    match = re.fullmatch(r"((?:Contact|Call|Email) (?:the )?[\w-]+) to book a (\w+)", action)
    if match and len(action.split()) > 6 and EVENT.fullmatch(match[2]):
        return f"{match[1]} for {match[2]} booking"
    return action


def time_first(lead, topic):
    parts = re.fullmatch(r"(.+) (on|in) (\w+)", topic)
    if parts:
        subject, prep, time = parts.groups()
        if (prep == "on" and DAY.fullmatch(time.lower())) or (
                prep == "in" and re.fullmatch(MONTH, time.lower())):
            return f"{prep.title()} {time}, {lead.lower()} {subject}"
    return None


def fallback(task, text, tone):
    pair = PAIR.fullmatch(text)
    if not pair or DEPENDENT.search(text):
        return None
    lead, topic, action = pair.groups()
    if len(topic.split()) < 2 or len(action.split()) < 2 or not EVENT.search(text.casefold()):
        return None
    if task in {"headline", "seo title"}:
        return f"{lead} {topic}"
    if task == "cta":
        return compact_action(action)
    if task == "description":
        opening = time_first(lead, topic)
        if opening:
            return f"{opening}. {action}."
        if lead == "Join" and topic.startswith("our "):
            return f"Join us for the {topic[4:]}. {action}."
    if task == "tone" and tone == "formal":
        return f"{lead} {topic}. Please {action[0].lower()}{action[1:]}."
    if task == "rewrite":
        return f"{lead} {topic} and {action[0].lower()}{action[1:]}."
    if task in {"summary", "seo description"} and not topic.lower().startswith(("us ", "to ", "for ")):
        return f"{topic[0].upper()}{topic[1:]} — {action[0].lower()}{action[1:]}."
    return None


# Ignore only a small set of stylistic choices. Keep named entities and modifiers.
STYLE = set("a an the our your their you we us please kindly to for of at on in and is are "
            "join come attend visit explore see discover".split())
EQUIVALENT = {"registration": "register", "spot": "seat", "spots": "seats", "schedule": "book", "reserve": "book"}


def anchors(text):
    return [EQUIVALENT.get(word, word) for word in re.findall(r"\w+", text.casefold())
            if word not in STYLE]


def grounded(task, source, candidate, full):
    """Reject novel content words and lost subject matter in full-length edits."""
    pair = PAIR.fullmatch(source)
    original, proposed = anchors(source), anchors(candidate)
    if pair and task == "cta" and candidate == compact_action(pair["action"]):
        proposed = anchors(pair["action"])
    if not proposed or Counter(proposed) - Counter(original):
        return False
    if full and Counter(original) != Counter(proposed):
        return False
    if pair:
        topic, action = anchors(pair["topic"]), anchors(pair["action"])
        if task in {"headline", "seo title"} and Counter(topic) - Counter(proposed):
            return False
        if task == "cta" and proposed != action:
            return False
        if full:
            # A word inventory alone allows moving a date to the other action.
            # Keep the two factual spans intact, even when the clauses change order.
            if proposed not in (topic + action, action + topic):
                opening = time_first(pair["lead"], pair["topic"])
                if not opening or candidate != f"{opening}. {pair['action']}.":
                    return False
            if re.search(r"\bto " + re.escape(pair["action"].split()[0]) + r"\b", candidate, re.I):
                return False
    if task == "cta":
        verb = candidate.split()[0].casefold()
        if verb not in source.casefold().split() or not re.fullmatch(
                r"register|reserve|book|contact|call|email|sign|apply|order|subscribe|download|"
                r"donate|buy|shop|request|submit|read|watch|explore|visit|join|attend|see|discover", verb):
            return False
    return True
