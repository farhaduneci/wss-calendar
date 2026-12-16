# Publishing an event schedule as a subscribable .ics feed (Google Calendar)

Legend: [V] = verified by fetching the source this session. [U] = not verifiable from a primary source; secondary or from memory.

## 1. Google Calendar "From URL"

- Add by URL works only for public calendars; path: Other calendars > Add > From URL. [V] https://support.google.com/calendar/answer/37100
- Imported .ics file = one-time copy, no sync. [V] https://support.google.com/calendar/answer/37118 . Subscribe via URL if you want updates.
- Google's public/secret address model (secret = for other apps, keep private; public = wider audience). [V] https://support.google.com/calendar/answer/37648
- Refresh latency: **no official figure found** in Google help pages fetched. Third-party reports: ~12-24h, up to 48h, no manual refresh button. [U] https://til.simonwillison.net/ics/google-calendar-ics-subscribe-link ("less than once every 24 hours"), https://jira.atlassian.com/browse/CONFCLOUD-76144 (3-24h). Plan for "changes appear within a day". Workaround (unsubscribe/resubscribe) is blog-reported, [U].
- REFRESH-INTERVAL / X-PUBLISHED-TTL: RFC 7986 defines REFRESH-INTERVAL as a *suggested* minimum polling interval ("clients SHOULD"); example `REFRESH-INTERVAL;VALUE=DURATION:P1W`. [V] https://datatracker.ietf.org/doc/html/rfc7986 . That Google ignores both: widely reported, no Google doc found [U]. Still emit REFRESH-INTERVAL;VALUE=DURATION:PT1H + X-PUBLISHED-TTL:PT1H for Apple/Outlook-class clients; harmless.
- One-click subscribe link: `https://www.google.com/calendar/render?cid=webcal://<host>/<path>.ics` (prompts user to confirm). Undocumented by Google, works; likely needs HTTPS feed. [V as reported, undocumented] https://til.simonwillison.net/ics/google-calendar-ics-subscribe-link . `calendar.google.com/calendar/r?cid=...` is the same endpoint form [U].
- Also offer plain `https://...ics` (for Add > From URL) and `webcal://...` (opens Apple Calendar etc.). webcal is a client-handled scheme alias for https/http, not in an official spec I could cite [U].
- Outlook: Subscribe from web; updates "approximately every 3 hours" (Outlook.com) / ~6h (Outlook web), "may take more than 24 hours". [V] https://support.microsoft.com/en-us/office/import-or-subscribe-to-a-calendar-in-outlook-com-or-outlook-on-the-web-cff1429c-5af6-41ec-a5b4-74f2c278e98c
- Apple Calendar: has per-subscription refresh setting (page: "Refresh calendars"), details not fetched. https://support.apple.com/guide/calendar/refresh-calendars-icl1024/mac [U]
- RFC 7986 privacy note: clients should randomize interval; for public calendar once/day is enough. [V] same RFC 7986 link.

## 2. ICS essentials (RFC 5545 unless noted; https://datatracker.ietf.org/doc/html/rfc5545)

- Lines end CRLF; lines SHOULD NOT exceed 75 octets, fold with CRLF + space. [V]
- UID: MUST be globally unique; persistent identity of the event. Make it deterministic from a stable slug, e.g. `<session-id>@yourdomain`. Never derive from title/time (edits would create duplicates). [V] (ical-generator/ics docs also recommend `localpart@domain`: https://github.com/sebbo2002/ical-generator , https://github.com/adamgibbons/ics)
- DTSTAMP: required, UTC; creation/last-revision time of the object. [V] LAST-MODIFIED: UTC, last revision of component. [V] For deterministic output: set from content (e.g. commit time of last change to that event, or a fixed build-input date), not `now()`; otherwise every rebuild diffs.
- SEQUENCE: starts 0, increments on significant changes by the organizer. [V] Mainly meaningful for iTIP (https://datatracker.ietf.org/doc/html/rfc5546) scheduling; for feeds bump on time/location change anyway (cheap, helps clients).
- Time forms: floating (no zone), UTC (`Z`), or `TZID=` which requires a VTIMEZONE per unique TZID. [V] Recommendation: for fixed-venue event, UTC is simplest and avoids VTIMEZONE bugs; use TZID+VTIMEZONE only if you want DST-correct recurring series (not needed for one-off schedule). Floating = shows same wall time everywhere; wrong for remote attendees.
- All-day: `DTSTART;VALUE=DATE:YYYYMMDD`; DTEND with DATE must match type [V]; DTEND is non-inclusive (last day + 1) per RFC 5545 3.8.2.2 [U, not in fetched excerpt].
- Cancellation: STATUS:CANCELLED exists for events (3.8.1.11) [V partially]. Google's behavior on feed events that disappear vs. get STATUS:CANCELLED: not documented; commonly reported that removed events vanish on next sync and CANCELLED are hidden [U]. Practice: keep the UID, set STATUS:CANCELLED and bump SEQUENCE for a few refresh cycles, then drop; verify with a test calendar.
- Calendar-level name: RFC 7986 NAME and COLOR, SOURCE, URL (once per calendar) [V]. X-WR-CALNAME / X-WR-TIMEZONE / X-WR-CALDESC are de facto non-standard Apple/Google extensions with no RFC [U]; emit both NAME and X-WR-CALNAME. Google honours X-WR-CALNAME [U].
- RFC 9073 adds PARTICIPANT (e.g. SPEAKER), VLOCATION, VRESOURCE (ROOM), STRUCTURED-DATA, STYLED-DESCRIPTION. [V] https://www.rfc-editor.org/rfc/rfc9073.html . Client support is poor [U]; keep speakers/rooms in plain DESCRIPTION/LOCATION. Don't put personal locations in public feed (RFC's own caution).
- Media type: `text/calendar` (registered in RFC 5545 section 8.1) [U for section, known].
- Event URL property to link to the session page: standard `URL`. [RFC 5545]

## 3. Hosting

- GitHub Pages: deploy via custom GitHub Actions workflow (upload-pages-artifact + deploy-pages), also on manual run. [V] https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site . Limits: 1 GB site, 100 GB/mo soft bandwidth, 10 min deploy timeout. [V] https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits . Cannot set custom headers (not documented as possible) [U]; Content-Type for `.ics` is by extension, check with `curl -I` after deploy [U].
- Cloudflare Pages: `_headers` file in output dir sets headers; e.g. `/*.ics` + `Content-Type: text/calendar; charset=utf-8`, `Cache-Control: public, max-age=3600`. 100 rules, 2000 chars/line. Not applied to Functions responses. [V] https://developers.cloudflare.com/pages/configuration/headers/ . (Content-Type override not explicitly documented there; test.)
- Scheduled rebuild: Actions `schedule` cron min every 5 min, may be delayed/dropped at top of hour, runs only on default branch, auto-disabled after 60 days of repo inactivity in public repos, UTC default. [V] https://docs.github.com/en/actions/writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows#schedule . Needed only if source is scraped; with hand-maintained data, rebuild on push.
- Given Google polls ~daily, hourly rebuild is plenty; sub-hour is pointless.
- Stable URL matters: subscribers pin the URL. Use custom domain, never change path.

## 4. Generators / validators

| Lib | Pros | Cons | Source |
|---|---|---|---|
| Python `icalendar` (collective) | BSD-2, RFC 5545 parser+generator, zoneinfo/dateutil/pytz, very active (5.6k commits) | RFC 7986/9073 support not stated in README; check changelog | https://github.com/collective/icalendar [V] |
| Python `ics.py` | Friendly API, Apache-2.0 | main is 0.8.0.dev0, stable 0.7 old, py 3.8-3.12 only; weaker for fine control | https://github.com/ics-py/ics-py [V] |
| JS `ical-generator` | MIT, active, 1 open issue; VTIMEZONE via `timezones-ical-library`/`@touch4it/ical-timezones` generator; serves `text/calendar` example; node+browser | host-TZ pitfalls with plain `Date`; use Luxon/Temporal/TZDate | https://github.com/sebbo2002/ical-generator [V] |
| JS `ics` (npm) | Simple `createEvents`, all-day via date arrays, nanoid UIDs | Time outputs only UTC/local-floating; no real TZID/VTIMEZONE; random default UID (set your own) | https://github.com/adamgibbons/ics [V] |

- Validators: icalendar.org validator (RFC 5545; URL/file/paste; max 512 KB) [V] https://icalendar.org/validator.html . Also: import into a throwaway Google calendar, Apple Calendar, Outlook; parse back with `icalendar` in CI (round-trip) [practice].
- Pick: Python `icalendar` (fixed output control, deterministic, easy YAML loading) or `ical-generator` if stack is JS/Astro.

## 5. Source of truth patterns

- Scrape site: always brittle, silent breakage, UID instability unless the site exposes IDs; good only when organizers won't adopt a data file. Add a CI guard: fail if event count drops >N or zero events.
- Hand-maintained YAML/JSON in git + generator: reviewable PRs, stable UIDs written explicitly in the file (`id: opening-keynote`), deterministic builds, git history = changelog. Recommended.
- Deterministic output: sort events by (start, id); fixed property order; DTSTAMP/LAST-MODIFIED from data/commit date; fixed PRODID; no `now()`. Then `git diff` of committed `dist/*.ics` (or CI comparing with deployed) shows exactly what changed.
- Changelog: generate CHANGES.md from diff of event sets (added/removed/time-changed by UID) in CI; optionally notify attendees (Telegram/email) when an event's time changes.
- Schema validate the YAML (JSON Schema) in CI; run icalendar.org-equivalent parse check; lint UID uniqueness.
- Optionally also expose JSON/HTML schedule from same data so the web page and feed cannot drift.

## 6. Sharing and organizer adoption

- Share three links on the event page: Google one-click (`render?cid=webcal://...`), `webcal://` (Apple/Outlook desktop), plain https `.ics` (copy/paste and download). Add note "updates can take up to a day" [from section 1].
- Tell attendees to subscribe, not import (import never updates). [V] https://support.google.com/calendar/answer/37118
- Per-event `URL` back to the page; emit a single-session "Add to calendar" .ics download as well.
- Organizer adoption: make a PR-based flow: organizers edit `schedule.yaml` (or a Google Sheet exported to CSV by CI as an alternative for non-git users), preview comes from PR deploy preview (Cloudflare Pages gives preview URLs per branch [U]). Publish the repo with README: "how to change a time". Offer the generator as drop-in so the official site can host `/schedule.ics` itself and redirect old URL.
- Public feed = public data only; no secret URLs, no attendee info.

## Recommended architecture

1. Repo: `data/schedule.yaml` (explicit stable `id` per session, tz, start/end local + venue tz, status active|cancelled, url, room, speakers) + JSON Schema.
2. `build.py` with Python `icalendar`: UTC times (or VTIMEZONE if needed), `UID=<id>@<domain>`, SEQUENCE and LAST-MODIFIED from per-event revision (git log date / explicit field), DTSTAMP = same, calendar NAME + X-WR-CALNAME + X-WR-TIMEZONE, REFRESH-INTERVAL/X-PUBLISHED-TTL PT1H, sorted + deterministic.
3. CI (GitHub Actions) on push + optional daily cron: validate schema, build, parse-back test, diff vs deployed feed -> changelog, fail on anomalies.
4. Host: Cloudflare Pages (`_headers` for `text/calendar`, short cache) or GitHub Pages (simplest; verify content-type), on custom domain with permanent `/schedule.ics`.
5. Event page: Google subscribe / webcal / https links + "updates within ~24h" note.
6. Cancelled sessions: STATUS:CANCELLED + SEQUENCE bump for a while, then remove; test Google behavior once on a scratch calendar.
7. Organizers: PR flow on YAML; hand them the repo, or hand the final .ics URL contract.

Open items to test empirically: Google handling of removed vs CANCELLED events; actual Content-Type on GitHub Pages; real Google refresh latency.
