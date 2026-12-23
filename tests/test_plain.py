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
        a = s.index(f"const {lang.upper()} = {{")
        block = s[a:s.index("\n};", a)]
    else:
        a = s.index(f"  {lang}: {{")
        block = s[a:s.index("\n  },", a)]
    return [json.loads(x) for x in re.findall(r'"(?:[^"\\]|\\.)*"', block)]


def page():
    h = (STATIC / "home.html").read_text()
    return [html.unescape(re.sub("<[^>]+>", "", x)) for x in re.findall(r'data-t="\w+"[^>]*>(.*?)</(?:h\d|p|a|span|dd|th|caption|strong|q|li|label|button)>', h, re.S)]


def mail(lang: str):
    es = lang == "es"  # the few words a person would have written; the rest is FARO's
    who = {"name": "Ana López" if es else "Ana Lopez", "age": 30}
    out = [replies.question(lang, "Luis", who, ["tu nombre" if es else "your name"]), replies.narrow(lang, who), replies.held(lang),
           replies.ask_reporter(lang, 4, "Luis", who, ["que está a salvo" if es else "that they are safe"])]
    out += [replies.reunited(lang, who["name"], i, "3 dic" if es else "Dec 3", "la escuela" if es else "the school", None, c, r) for i in ("safe", "help") for c in (True, False) for r in (True, False)]
    out += [replies.note(lang, k, who="Luis") for k in ("told", "review", "declined", "reopened", "closed", "erased")]
    for intent in ("safe", "help", "medical", "search", "offer", "other"):
        out.append(replies.receipt({"language": lang, "intent": intent, "people": [who], "location": None, "contact": None, "medical": False, "source": "rules"}, ["surname", "age"]))
    return out


def test_english_reads_at_sixth_grade_or_less():
    for name, texts in (("home", page()), ("scene", js("you.js", "en")), ("live", js("live.js", "en")), ("emails", mail("en"))):
        assert grade(texts) <= 6, (name, round(grade(texts), 1))


def test_sentences_are_short_in_both_languages():
    for name, texts in (("home en", page()), *((f"{n} {k}", f(k)) for k in ("es", "pt", "fr") for n, f in (("home", lambda x: js("home.js", x)), ("scene", lambda x: js("you.js", x)), ("live", lambda x: js("live.js", x)), ("emails", mail))), ("scene en", js("you.js", "en")), ("live en", js("live.js", "en")), ("emails en", mail("en"))):
        ss = [s for t in texts for s in sentences(t)]
        n = [len(s.split()) for s in ss]
        assert sum(n) / len(n) <= 10, (name, sum(n) / len(n))
        assert max(n) <= 22, (name, max(ss, key=lambda s: len(s.split())))


def test_no_office_words():
    office = r"coordina|consent|verif|register|registry|regist|reunif|notif|confirm|submit|process|identif"
    for texts in (page(), js("you.js", "en"), js("live.js", "en"), mail("en"), *(f(k) for k in ("es", "pt", "fr") for f in (lambda x: js("home.js", x), lambda x: js("you.js", x), lambda x: js("live.js", x), mail))):
        assert not [t for t in texts if re.search(office, t, re.I)]


def test_the_page_and_the_scene_say_the_same_things_in_every_language():
    keys = lambda name, a: set(re.findall(r"[{,\n]\s*(\w+): ", (s := (STATIC / name).read_text())[(i := s.index(a)):s.index("\n};" if name == "home.js" else "\n  },", i)]))  # noqa: E731
    on_page = set(re.findall(r'data-t="(\w+)"', (STATIC / "home.html").read_text()))
    for k in ("ES", "PT", "FR"):
        assert on_page <= keys("home.js", f"const {k} = {{"), (k, on_page - keys("home.js", f"const {k} = {{"))
    assert keys("live.js", "  en: {") == keys("live.js", "  es: {") == keys("live.js", "  pt: {") == keys("live.js", "  fr: {")
    assert keys("you.js", "  en: {") == keys("you.js", "  es: {") == keys("you.js", "  pt: {") == keys("you.js", "  fr: {")
