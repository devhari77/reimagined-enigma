# Flight Deal Finder

Watches for international **business-class** round trips from LGA/EWR/JFK,
4-12 days, over the next 6 months, under **$1200/person** (2 travelers), to a
destination that currently reads as safe — and emails you only when one shows up.

## Why this runs on GitHub Actions, not inside a Claude session

This was built from a Claude Code remote session, but that session's network
egress is restricted to an allowlist (npm/pypi/GitHub/Anthropic's own API) —
it cannot reach the Amadeus flight API, travel-advisory.info, or any general
site. GitHub Actions runners have normal internet access and free scheduled
(cron) runs on a public/private repo, so the actual daily check runs there
instead. This also means the 6-month watch doesn't depend on any Claude
session or container staying alive.

## One-time setup (you need to do this)

1. **Amadeus API credentials (free)**
   - Sign up at https://developers.amadeus.com/register
   - Create a new **Self-Service** app in your dashboard (Test environment is free, no card required)
   - Copy the **API Key** and **API Secret**

2. **Gmail App Password** (so the workflow can send you email from your own address)
   - Requires 2-Step Verification enabled on the Google account
   - Create one at https://myaccount.google.com/apppasswords (choose "Mail" / "Other")
   - Copy the 16-character password

3. **Add repo secrets** — in `devhari77/reimagined-enigma`: Settings → Secrets and variables → Actions → New repository secret
   - `AMADEUS_API_KEY`
   - `AMADEUS_API_SECRET`
   - `GMAIL_USER` → `s2radhak@gmail.com`
   - `GMAIL_APP_PASSWORD` → the 16-char app password from step 2

4. Done. The workflow (`.github/workflows/flight-deal-finder.yml`) runs daily
   and emails `GMAIL_USER` only when it finds a qualifying deal. You can also
   trigger it manually from the Actions tab ("Run workflow") to test it
   immediately after adding the secrets.

## How it decides "exceptional"

A hit must pass **all** of:
- Cabin: every segment of the itinerary priced as `BUSINESS` (Amadeus can otherwise
  return mixed-cabin itineraries even when you ask for business)
- Trip length: 4-12 days
- Price: total round-trip price for 2 adults, divided by 2, is under $1200
- Safety: destination country's live [travel-advisory.info](https://www.travel-advisory.info/)
  score is below 3.0 (roughly the US State Dept Level 3 "Reconsider Travel" threshold).
  **Fails closed** — if the safety data can't be fetched, nothing is treated as safe
  that run, so a data outage can only suppress alerts, never wrongly clear one.

A sub-$1200/person international business-class fare is rare on its own (typical
fares run $2,500-$8,000+), so the price filter does most of the "exceptional"
work; safety is the hard gate on top of it.

## Coverage & rate limits

Amadeus's free Test-environment tier has a monthly call quota, so this doesn't
brute-force every destination/date/duration combination every day. Instead each
run:
- checks 4 destinations (rotating through `destinations.py`'s ~48-airport list,
  so the full list cycles roughly every 12 days),
- at 3 date snapshots across the 6-month horizon (near/mid/far),
- across a few of the 4-12 day trip lengths (varied by date so all lengths get
  sampled over time),
- for all 3 origins.

That's a sampling strategy, not exhaustive search — it will catch broad dips,
not guarantee catching every possible day's fare. To widen coverage, raise
`DESTINATIONS_PER_RUN` / `DATE_OFFSETS_DAYS` in `config.py` (trades against
your Amadeus quota), or upgrade to an Amadeus production key (paid, pennies
per call, much better live-fare coverage than Test).

Already-alerted route/month combinations are suppressed for 21 days
(`ALERT_DEDUPE_DAYS`) so a persistent low fare doesn't re-email you daily.

## Self-limiting

The search horizon is fixed at 186 days from `config.START_DATE` (the day this
was built). After that, `search.py` exits immediately without searching or
emailing. Delete `.github/workflows/flight-deal-finder.yml` any time to stop
it early.

## Files

- `config.py` — all tunable thresholds/limits
- `destinations.py` — candidate destination list
- `amadeus_client.py` — Amadeus OAuth + Flight Offers Search wrapper
- `safety.py` — live travel-advisory scoring
- `search.py` — orchestration, run by the workflow
- `state.json` — rotation position + alert dedupe (committed back by the workflow)
- `results_log.jsonl` — append-only log of every hit ever found

## Running locally (optional, for testing)

```bash
cd flight-deal-finder
pip install -r requirements.txt
export AMADEUS_API_KEY=...
export AMADEUS_API_SECRET=...
python search.py
```
