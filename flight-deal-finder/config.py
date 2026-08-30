"""Configuration for the international business-class flight deal finder."""
from datetime import date

# --- Trip requirements (from the user's ask) ---
ORIGINS = ["JFK", "EWR", "LGA"]          # LGA has almost no international long-haul business service;
                                          # kept for completeness, expect few/no hits from it.
CABIN_CLASS = "BUSINESS"
TRAVELERS = 2
MAX_PRICE_PER_PERSON_USD = 1200          # round trip, per person
MIN_TRIP_DAYS = 4
MAX_TRIP_DAYS = 12
CURRENCY = "USD"

# --- Search horizon: "next six months" from when this tool was built ---
START_DATE = date(2026, 8, 30)
HORIZON_DAYS = 186                       # ~6 months; script self-disables after this elapses
BOOKING_LEAD_DAYS = 3                    # don't search departures sooner than this

# --- Safety filter (travel-advisory.info aggregated score, 0=safest .. 5=worst) ---
SAFETY_API_URL = "https://www.travel-advisory.info/api"
SAFETY_MAX_SCORE = 3.0                   # exclude countries at/above this (~State Dept Level 3/4 territory)
SAFETY_FAIL_CLOSED = True                # if we can't verify safety data, treat destination as NOT safe

# --- Amadeus API ---
AMADEUS_ENV = "test"                     # "test" (free self-service) or "production"
AMADEUS_BASE_URLS = {
    "test": "https://test.api.amadeus.com",
    "production": "https://api.amadeus.com",
}
AMADEUS_MAX_RESULTS_PER_SEARCH = 5

# --- Call-budget controls (Amadeus free tier is quota-limited; this is a daily cron job) ---
DESTINATIONS_PER_RUN = 4                 # rotate through the full destination list a few per day
DATE_OFFSETS_DAYS = [15, 90, 165]        # near / mid / far snapshots within the horizon, each run
DURATIONS_TO_SAMPLE = 3                  # how many distinct trip lengths (in [MIN_TRIP_DAYS, MAX_TRIP_DAYS]) per run

# --- Dedup / alert throttling ---
ALERT_DEDUPE_DAYS = 21                   # don't re-alert on the same route/month combo within this window

STATE_FILE = "state.json"
LOG_FILE = "results_log.jsonl"
