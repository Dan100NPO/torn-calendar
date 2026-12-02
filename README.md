# Torn calendar

Auto-updating iCalendar feed of Torn official events and competitions, plus Happy Vegemites Ranked Wars (all-day events, Melbourne time, 30-minute alert before an upcoming war).

GitHub Actions runs every 3 hours, pulls the Torn API, rebuilds `torn.ics` and commits it only if something changed.

**Subscribe URL** (Apple Calendar → File → New Calendar Subscription):

    https://raw.githubusercontent.com/Dan100NPO/torn-calendar/main/torn.ics

## Setup

1. Add a repository secret `TORN_API_KEY` (Settings → Secrets and variables → Actions). The key is never committed.
2. Run the workflow once manually (Actions → Update Torn calendar → Run workflow).

## Files

- `fetch_torn.py` — read-only API calls → `torn_data.json`
- `build_torn_ics.py` — builds `torn.ics`; merges wars into `rw_history.json` so past wars stay on the calendar after they drop out of the API's last-5 list
