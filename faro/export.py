"""PFIF 1.4 export: the open format that Google Person Finder defined, so other registries can take over a case."""
from datetime import datetime, timezone
from xml.sax.saxutils import escape

NS = "http://zesty.ca/pfif/1.4"


def _t(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def pfif(agent, domain: str, retention_days: int) -> str:
    """Only open searches and reunions the person agreed to. No contact details, no places, nobody who said no."""
    out = [f'<?xml version="1.0" encoding="UTF-8"?>\n<pfif:pfif xmlns:pfif="{NS}">']
    done = {(m["sought"], m["sought_person"]["name"]): m for m in agent.s.rows("SELECT * FROM matches WHERE state='connected' AND said_yes=1")}
    for c in agent.s.rows("SELECT * FROM cases WHERE status IN ('open','reunited') AND review IS NULL AND json_extract(facts,'$.intent')='search'"):
        for i, p in enumerate(c["facts"]["people"]):
            if not p.get("name"):
                continue
            rid, words = f"{domain}/case-{c['id']}-{i}", p["name"].split()
            m = done.get((c["id"], p["name"]))
            fields = [("person_record_id", rid), ("entry_date", _t(c["created"])), ("expiry_date", _t(c["created"] + retention_days * 86400)),
                      ("source_date", _t(c["created"])), ("source_name", "FARO"), ("full_name", p["name"]), ("given_name", words[0])]
            if len(words) > 1:
                fields.append(("family_name", " ".join(words[1:])))
            if p.get("age") is not None:
                fields.append(("age", str(p["age"])))
            note = [("note_record_id", rid + "-status"), ("person_record_id", rid), ("entry_date", _t(m["updated"] if m else c["created"])),
                    ("author_name", "FARO"), ("source_date", _t(m["updated"] if m else c["created"])),
                    ("status", "believed_alive" if m else "information_sought"),
                    ("text", "The person agreed to tell the family." if m else "A relative is looking for this person.")]
            def tags(items, pad):
                return "\n".join(f"{pad}<pfif:{k}>{escape(v)}</pfif:{k}>" for k, v in items)
            out.append(f"  <pfif:person>\n{tags(fields, '    ')}\n    <pfif:note>\n{tags(note, '      ')}\n    </pfif:note>\n  </pfif:person>")
    return "\n".join(out + ["</pfif:pfif>"])
