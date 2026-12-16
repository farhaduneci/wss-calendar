# wss-calendar

Unofficial calendar feed (iCalendar) for the 11th Winter Seminar Series at Sharif University of Technology, built from <https://wss-sharif.com/timeline>. Not affiliated with the organizers.

Subscribe (not import) so schedule changes arrive: <https://wss-calendar.softwarexplore.workers.dev>. Google Calendar refreshes subscriptions about once a day.

## Update

```sh
python3 -I scrape.py                                 # site -> data/scraped.json
uv run --with icalendar python build_ics.py          # data -> dist/
npx wrangler deploy
```

- `data/scraped.json`: generated; each seminar and round table page carries exact ISO times and the abstract.
- `data/extras.json`: timeline entries with no detail page (registration, lunch, poster session, Lab Lounge, closing).
- `data/overrides.json`: hand edits keyed by event id; any field replaces the scraped value, `"cancelled": true` cancels.
- `data/state.json`: SEQUENCE and LAST-MODIFIED per event, bumped only when content changes, so rebuilds are byte-stable.
- `templates/`: description, landing page and header templates.

Notes in `docs/`: `research.md` (ICS and Google Calendar practices), `site-facts.md` (how the source site is built).
