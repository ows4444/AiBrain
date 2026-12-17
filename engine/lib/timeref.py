"""The time a question asks about: "last week", "in March", "since 2026-11-01", read with no model.

`window(text, today)` gives the first time phrase of a question as (first day, last day, the words it
was read from), or None when the question names no time. Recall then leans toward the pages that came
into the brain in that window (Vault.recall), and says which window it read.

What is read, in this order, the first match winning:

    from|between <day> to|and|until <day>   a range; a day is any of the four forms below
    since <day>                              from that day to today
    2026-11-03 | 2026-11                     a date, or a whole month
    today | yesterday
    this|last week | month | year            a week runs Monday to Sunday
    <month> [<year>]                         a month; without a year, the latest one begun. A month alone
                                             needs `in`, `during`, `of`, `since`, `from` or `by` before it,
                                             so "what may change" and "march on" name no time
    in|during <year>                         a whole year; a bare number is no year

A phrase it cannot read is left in the question as words, as before.

`listing(text, said)` says whether the question asks for what came in at that time, as a list ("what did
I read last week", "what was added in March"): once the time phrase is out, every word left is a stop
word or one of LISTING_WORDS. "What did I read about spacing last week" leaves `spacing`, and asks about
a topic; so does "why do I lose what I learned last week", which leaves `lose`.
"""
import calendar
import datetime
import re

MONTHS = {name.lower(): number for number, name in enumerate(calendar.month_name) if name}
MONTHS.update({name.lower(): number for number, name in enumerate(calendar.month_abbr) if name})
MONTHS["sept"] = 9
MONTH = r"(?:%s)" % "|".join(sorted(MONTHS, key=len, reverse=True))
YEAR = r"(?:19|20)\d\d"
ISO_DAY = rf"{YEAR}-\d\d-\d\d"
ISO_MONTH = rf"{YEAR}-\d\d"
NAMED = rf"{MONTH}(?:\s+{YEAR})?"
DAY = rf"(?:{ISO_DAY}|{ISO_MONTH}|{NAMED}|today|yesterday)"
LEAD = r"(?:in|during|of|since|from|by)\s+"

# (pattern, what the match means); each pattern is whole words, any case.
FORMS = (
    ("range", rf"\b(?:from|between)\s+(?P<a>{DAY})\s+(?:to|and|until|till)\s+(?P<b>{DAY})\b"),
    ("since", rf"\bsince\s+(?P<a>{DAY}|last\s+(?:week|month|year)|this\s+(?:week|month|year))\b"),
    ("day", rf"\b(?P<a>{ISO_DAY}|{ISO_MONTH}|today|yesterday)\b"),
    ("relative", r"\b(?P<a>(?:this|last)\s+(?:week|month|year))\b"),
    ("month", rf"(?:\b{LEAD}(?P<a>{NAMED})\b|\b(?P<b>{MONTH}\s+{YEAR})\b)"),
    ("year", rf"\b(?:in|during)\s+(?P<a>{YEAR})\b"),
)
COMPILED = tuple((kind, re.compile(pattern, re.I)) for kind, pattern in FORMS)


def month_span(year, month):
    return datetime.date(year, month, 1), datetime.date(year, month, calendar.monthrange(year, month)[1])


def span_of(text, today):
    """(first day, last day) a phrase of one day's form names: a date, a month, a named month, today, a relative span."""
    text = " ".join(text.lower().split())
    if text == "today":
        return today, today
    if text == "yesterday":
        day = today - datetime.timedelta(days=1)
        return day, day
    if re.fullmatch(ISO_DAY, text):
        day = datetime.date.fromisoformat(text)
        return day, day
    if re.fullmatch(ISO_MONTH, text):
        return month_span(int(text[:4]), int(text[5:]))
    if text.endswith("week"):
        monday = today - datetime.timedelta(days=today.weekday())
        if text.startswith("last"):
            monday -= datetime.timedelta(days=7)
        return monday, monday + datetime.timedelta(days=6)
    if text.endswith("month"):
        year, month = today.year, today.month
        if text.startswith("last"):
            year, month = (year, month - 1) if month > 1 else (year - 1, 12)
        return month_span(year, month)
    if text.endswith("year"):
        year = today.year - (1 if text.startswith("last") else 0)
        return datetime.date(year, 1, 1), datetime.date(year, 12, 31)
    name, _, year = text.partition(" ")
    month = MONTHS[name]
    if year:
        return month_span(int(year), month)
    # A month with no year is the latest one begun: in December, "in March" is this year's; in February, last year's.
    return month_span(today.year if month <= today.month else today.year - 1, month)


def window(text, today):
    """(first day, last day, the words read) for the first time phrase in `text`; None when it names no time.

    A range given backwards is read forwards. A window that would end after today ends today.
    """
    for kind, pattern in COMPILED:
        m = pattern.search(text)
        if not m:
            continue
        if kind == "range":
            (a, _), (_, b) = span_of(m.group("a"), today), span_of(m.group("b"), today)
            start, end = min(a, b), max(a, b)
        elif kind == "since":
            start, end = span_of(m.group("a"), today)[0], today
        elif kind == "year":
            year = int(m.group("a"))
            start, end = datetime.date(year, 1, 1), datetime.date(year, 12, 31)
        else:
            start, end = span_of(m.group("a") or m.group("b"), today)
        return start, min(end, today) if start <= today else end, m.group(0).strip()
    return None


# The words of a question that asks what came in at a time and names nothing else: the doing, not the topic.
LISTING_WORDS = frozenset(
    "add added capture captured come came decide decided happen happened ingest ingested learn learned learnt "
    "new note noted notes read save saved think thought write wrote written brain page pages episode episodes "
    "decision decisions anything everything thing things all list show tell made make get got put".split())
WORD_RUN = re.compile(r"[^\W_]+")


def listing(text, said, stop_words):
    """True when, with the time phrase `said` out, `text` holds only stop words and LISTING_WORDS."""
    left = {w.lower() for w in WORD_RUN.findall(without(text, said))}
    return not (left - stop_words - LISTING_WORDS)


def without(text, said):
    """The question with the words of its time phrase taken out, so they are not searched for as words."""
    return " ".join(text.replace(said, " ", 1).split())
