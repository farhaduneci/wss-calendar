"""Scrape wss-sharif.com into data/scraped.json (raw facts; hand edits go in data/overrides.json)."""
import json, re, sys, urllib.request
from html.parser import HTMLParser

BASE = "https://wss-sharif.com"
UA = "wss-calendar-scraper/1.0"


def get(path):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": UA})
    return urllib.request.urlopen(req, timeout=30).read().decode()


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.out = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        elif tag in ("p", "div", "li", "br", "h1", "h2", "h3"):
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip -= 1
        elif tag in ("p", "li", "div", "h1", "h2", "h3"):
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def visible(html):
    p = Text()
    p.feed(html)
    return re.sub(r"\n\s*\n+", "\n", "".join(p.out)).strip()


def jsonld_event(html):
    for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        d = json.loads(b)
        for e in d if isinstance(d, list) else [d]:
            if e.get("@type") == "EducationEvent" and "startDate" in e:
                return e


def section(text, start, ends):
    m = re.search(start + r"\s*(.*?)(?=" + "|".join(ends) + r"|\Z)", text, re.S)
    return m.group(1).strip() if m else ""


def main():
    timeline = get("/timeline")
    order = []
    for h in re.findall(r'href="(/(?:seminars|round-tables)/\d+)"', timeline):
        if h not in order:
            order.append(h)
    events = []
    for pos, path in enumerate(order):
        html = get(path)
        ld = jsonld_event(html)
        text = visible(html)
        mode = re.search(r"(Hybrid: in person and online|In person|Online)\b", text)
        perf = [
            {
                "name": p["name"],
                "title": p.get("jobTitle"),
                "org": (p.get("worksFor") or {}).get("name"),
            }
            for p in ld.get("performer", [])
        ]
        events.append(
            {
                "id": path.strip("/").replace("/", "-"),
                "path": path,
                "kind": "round-table" if "round-tables" in path else "seminar",
                "timeline_pos": pos,
                "title": ld["name"],
                "start": ld["startDate"],
                "end": ld["endDate"],
                "mode": mode.group(1) if mode else None,
                "performers": perf,
                "abstract": section(text, r"Abstract", [r"About the presenter", r"About the panel", r"Panelists", r"About the "]),
            }
        )
    json.dump({"source": BASE + "/timeline", "events": events}, open("data/scraped.json", "w"), indent=2, ensure_ascii=False)
    print(len(events), "events")
    for e in events:
        print(e["id"], e["start"][5:16], e["end"][11:16], e["mode"], "|", e["title"][:50], "|", len(e["abstract"]))


main()
