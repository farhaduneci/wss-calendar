"""data/scraped.json + extras.json + overrides.json -> dist/*.ics (deterministic: no now())."""
import json, hashlib, re
from datetime import datetime, timezone
from pathlib import Path
from string import Template
from zoneinfo import ZoneInfo
from icalendar import Calendar, Event, vText

ROOT = Path(__file__).parent
load = lambda p: json.loads((ROOT / p).read_text())
meta = load("data/meta.json")
tz = ZoneInfo(meta["timezone"])
tpl = Template((ROOT / "templates/description.txt").read_text())


def load_events():
    ev = load("data/scraped.json")["events"] + load("data/extras.json")["events"]
    ov = load("data/overrides.json")
    out = []
    for e in ev:
        e = {**e, **ov.get(e["id"], {})}
        e["start_dt"] = datetime.fromisoformat(e["start"]).astimezone(tz)
        e["end_dt"] = datetime.fromisoformat(e["end"]).astimezone(tz)
        out.append(e)
    out.sort(key=lambda e: (e["start_dt"], e["id"]))
    return out


STATE = ROOT / "data/state.json"


def track_changes(events):
    """SEQUENCE and LAST-MODIFIED move only when an event's content changes, so re-runs are byte-stable and clients see real edits."""
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for e in events:
        h = hashlib.sha256(json.dumps({k: v for k, v in e.items() if not k.endswith("_dt")}, sort_keys=True, default=str).encode()).hexdigest()
        prev = state.get(e["id"])
        if prev is None:
            state[e["id"]] = {"hash": h, "sequence": 0, "modified": now}
        elif prev["hash"] != h:
            state[e["id"]] = {"hash": h, "sequence": prev["sequence"] + 1, "modified": now}
        e["_state"] = state[e["id"]]
    STATE.write_text(json.dumps(state, indent=2, sort_keys=True))


def describe(e):
    people = "; ".join(
        p["name"] + (f", {p['title']}" if p.get("title") else "") + (f" ({p['org']})" if p.get("org") else "")
        for p in e.get("performers", [])
    )
    online = e.get("mode") != "In person"
    text = tpl.substitute(
        mode_line=f"Format: {e['mode']}" if e.get("mode") else "",
        people=people,
        abstract=e.get("abstract", ""),
        url=meta["site"] + e["path"],
        join_line=f"Join online (needs registration, opens 15 min before): {meta['stream_url']}" if online else "",
    )
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def build(events, name):
    cal = Calendar()
    cal.add("prodid", meta["prodid"])
    cal.add("version", "2.0")
    cal.add("calscale", "GREGORIAN")
    cal.add("x-wr-calname", name)
    cal.add("name", name)
    cal.add("x-wr-caldesc", meta["calendar_desc"])
    cal.add("x-wr-timezone", meta["timezone"])
    cal.add("refresh-interval;value=duration", "PT6H")
    cal.add("x-published-ttl", "PT6H")
    for e in events:
        v = Event()
        v.add("uid", f"{e['id']}@{meta['uid_domain']}")
        title = e["title"]
        if e.get("performers") and e["kind"] == "seminar":
            title = f"{e['performers'][0]['name']}: {title}"
        v.add("summary", title)
        v.add("dtstart", e["start_dt"])
        v.add("dtend", e["end_dt"])
        stamp = datetime.strptime(e["_state"]["modified"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        v.add("dtstamp", stamp)
        v.add("last-modified", stamp)
        v.add("sequence", e["_state"]["sequence"])
        v.add("description", describe(e))
        v.add("url", meta["site"] + e["path"])
        v.add("location", e.get("location") or (meta["venue"] if e.get("mode") != "Online" else "Online"))
        v.add("status", "CANCELLED" if e.get("cancelled") else "CONFIRMED")
        v.add("categories", [e["kind"], e.get("mode") or ""])
        cal.add_component(v)
    cal.add_missing_timezones()
    return cal.to_ical()


def main():
    events = load_events()
    track_changes(events)
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    cards = []
    for f in meta["feeds"]:
        (dist / f["file"]).write_bytes(build(events, meta["calendar_name"]))
        cards.append(Template((ROOT / "templates/feed.html").read_text()).substitute(host=meta["host"], file=f["file"], name=f["name"], about=f["about"]))
        print(f["file"], len(events), "events")
    updated = max(e["_state"]["modified"] for e in events)
    page = Template((ROOT / "templates/index.html").read_text()).substitute(
        calendar_name=meta["calendar_name"], site=meta["site"], stream_url=meta["stream_url"], repo_url=meta["repo_url"], feeds="\n".join(cards),
        updated=datetime.strptime(updated, "%Y%m%dT%H%M%SZ").strftime("%Y-%m-%d %H:%M UTC"))
    (dist / "index.html").write_text(page)
    (dist / "_headers").write_text((ROOT / "templates/_headers").read_text())


main()
