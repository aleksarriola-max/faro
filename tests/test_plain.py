"""Anyone must understand FARO: short sentences and common words, in both languages. Emergency texts aim for sixth grade or less."""
import html
import json
import re
from pathlib import Path

from faro import replies

STATIC = Path(__file__).parent.parent / "faro/static"


def syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    n = len(re.findall(r"[aeiouy]+", re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", w)))
    return max(1, n)


def sentences(text: str):
    return [s for s in re.split(r"(?<=[.!?:])\s+|\n+", text) if re.search(r"\w", s)]


def grade(texts) -> float:
    ss = [s for t in texts for s in sentences(t)]
    words = [w for s in ss for w in re.findall(r"[A-Za-z’']+", s)]
    return 0.39 * len(words) / len(ss) + 11.8 * sum(map(syllables, words)) / len(words) - 15.59


def js(name: str, lang: str):
    """Every quoted text of one language in a page's script."""
    s = (STATIC / name).read_text()
    if name == "home.js":
        block = s[s.index("const ES = {"):s.index("const nodes")]
    else:
        a, b = s.index("  en: {"), s.index("  es: {")
        block = s[a:b] if lang == "en" else s[b:s.index("\n};", b)]
    return [json.loads(x) for x in re.findall(r'"(?:[^"\\]|\\.)*"', block)]


def page():
    h = (STATIC / "home.html").read_text()
    return [html.unescape(re.sub("<[^>]+>", "", x)) for x in re.findall(r'data-t="\w+"[^>]*>(.*?)</(?:h\d|p|a|span|dd|th|caption|strong|q)>', h, re.S)]


def mail(lang: str):
    es = lang == "es"
    who = {"name": "Ana López" if es else "Ana Lopez", "age": 30}
    out = [replies.question(lang, "Luis", who, ["tu nombre" if es else "your name"]), replies.narrow(lang, who), replies.held(lang),
           replies.ask_reporter(lang, 4, "Luis", who, ["que está a salvo" if es else "that they are safe"])]
    out += [replies.reunited(lang, who["name"], i, "3 dic" if es else "Dec 3", "la escuela" if es else "the school", None, c, r) for i in ("safe", "help") for c in (True, False) for r in (True, False)]
    out += [replies.note(lang, k, who="Luis") for k in ("told", "review", "declined", "reopened", "closed", "erased")]
    for intent in ("safe", "help", "medical", "search", "offer", "other"):
        out.append(replies.receipt({"language": lang, "intent": intent, "people": [who], "location": None, "contact": None, "medical": False, "source": "rules"}, ["surname", "age"]))
    return out


def test_english_reads_at_sixth_grade_or_less():
    for name, texts in (("home", page()), ("scene", js("you.js", "en")), ("emails", mail("en"))):
        assert grade(texts) <= 6, (name, round(grade(texts), 1))


def test_sentences_are_short_in_both_languages():
    for name, texts in (("home en", page()), ("home es", js("home.js", "es")), ("scene en", js("you.js", "en")), ("scene es", js("you.js", "es")), ("emails en", mail("en")), ("emails es", mail("es"))):
        ss = [s for t in texts for s in sentences(t)]
        n = [len(s.split()) for s in ss]
        assert sum(n) / len(n) <= 10, (name, sum(n) / len(n))
        assert max(n) <= 22, (name, max(ss, key=lambda s: len(s.split())))


def test_no_office_words():
    office = r"coordina|consent|verif|register|registry|regist|reunif|notif|confirm|submit|process|identif"
    for texts in (page(), js("home.js", "es"), js("you.js", "en"), js("you.js", "es"), mail("en"), mail("es")):
        assert not [t for t in texts if re.search(office, t, re.I)]
