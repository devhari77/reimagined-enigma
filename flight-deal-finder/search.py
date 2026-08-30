#!/usr/bin/env python3
"""Daily international business-class deal check.

Rotates through a curated destination list (a few per run, to respect Amadeus'
free-tier call quota), samples a handful of dates/durations within the 6-month
horizon, and flags any business-class round trip that is:
  - 4-12 days
  - under $1200/person round trip (2 travelers)
  - to a destination that currently reads as safe (travel-advisory.info)

Writes a GitHub Actions step summary + sets `found`/`summary` outputs so the
workflow can decide whether to send an email. Designed to be silent (no
output-worthy findings) on most days -- that's the point.
"""
import json
import os
import sys
from datetime import date, timedelta

import config
import destinations
import safety
from amadeus_client import (
    AmadeusError,
    all_segments_are_business,
    get_access_token,
    search_business_offers,
    total_price_usd,
)


def load_state():
    if os.path.exists(config.STATE_FILE):
        with open(config.STATE_FILE) as f:
            return json.load(f)
    return {"rotation_index": 0, "alerted": {}}


def save_state(state):
    with open(config.STATE_FILE, "w") as f:
        json.dump(state, f, indent=2, sort_keys=True)


def prune_alerts(state, today):
    cutoff = today - timedelta(days=config.ALERT_DEDUPE_DAYS)
    state["alerted"] = {
        k: v for k, v in state["alerted"].items()
        if date.fromisoformat(v) >= cutoff
    }


def pick_destinations_for_today(state):
    all_dests = destinations.DESTINATIONS
    n = config.DESTINATIONS_PER_RUN
    start = state["rotation_index"] % len(all_dests)
    picked = [all_dests[(start + i) % len(all_dests)] for i in range(n)]
    state["rotation_index"] = (start + n) % len(all_dests)
    return picked


def candidate_durations(today):
    # Deterministic-but-varying spread across the allowed 4-12 day range, seeded by date
    # so different trip lengths get covered across successive daily runs.
    seed = today.toordinal()
    span = config.MAX_TRIP_DAYS - config.MIN_TRIP_DAYS
    out = []
    for i in range(config.DURATIONS_TO_SAMPLE):
        out.append(config.MIN_TRIP_DAYS + ((seed * (i + 3) + i * 5) % (span + 1)))
    return sorted(set(out)) or [7]


def main():
    today = date.today()
    horizon_end = config.START_DATE + timedelta(days=config.HORIZON_DAYS)
    if today > horizon_end:
        print(f"Search horizon ({horizon_end.isoformat()}) has elapsed; nothing to do.")
        emit_outputs(found=False, summary="")
        return

    api_key = os.environ.get("AMADEUS_API_KEY")
    api_secret = os.environ.get("AMADEUS_API_SECRET")
    if not api_key or not api_secret:
        print("AMADEUS_API_KEY / AMADEUS_API_SECRET not set.", file=sys.stderr)
        sys.exit(1)

    base_url = config.AMADEUS_BASE_URLS[config.AMADEUS_ENV]

    state = load_state()
    prune_alerts(state, today)
    todays_destinations = pick_destinations_for_today(state)
    durations = candidate_durations(today)

    try:
        token = get_access_token(base_url, api_key, api_secret)
    except AmadeusError as e:
        print(f"Could not authenticate with Amadeus: {e}", file=sys.stderr)
        save_state(state)
        sys.exit(1)

    advisory_scores = safety.fetch_advisory_scores()
    if not advisory_scores:
        print("WARNING: could not fetch safety advisory data; failing closed "
              "(no destination will be treated as safe this run).", file=sys.stderr)

    hits = []
    errors = []
    checked = 0

    for airport, city, country in todays_destinations:
        for offset in config.DATE_OFFSETS_DAYS:
            depart = today + timedelta(days=max(offset, config.BOOKING_LEAD_DAYS))
            if depart > horizon_end:
                continue
            for duration in durations:
                ret = depart + timedelta(days=duration)
                for origin in config.ORIGINS:
                    checked += 1
                    try:
                        offers = search_business_offers(
                            base_url, token, origin, airport,
                            depart.isoformat(), ret.isoformat(),
                            config.TRAVELERS, config.CURRENCY,
                            config.AMADEUS_MAX_RESULTS_PER_SEARCH,
                        )
                    except AmadeusError as e:
                        errors.append(f"{origin}->{airport} {depart}: {e}")
                        continue

                    for offer in offers:
                        if not all_segments_are_business(offer):
                            continue
                        total = total_price_usd(offer)
                        per_person = total / config.TRAVELERS
                        if per_person >= config.MAX_PRICE_PER_PERSON_USD:
                            continue
                        if not safety.is_safe(country, advisory_scores):
                            continue

                        dedupe_key = f"{origin}-{airport}-{depart.strftime('%Y-%m')}"
                        if dedupe_key in state["alerted"]:
                            continue

                        hits.append({
                            "origin": origin,
                            "destination": airport,
                            "city": city,
                            "country": country,
                            "depart": depart.isoformat(),
                            "return": ret.isoformat(),
                            "trip_days": duration,
                            "total_price_usd": round(total, 2),
                            "per_person_usd": round(per_person, 2),
                        })
                        state["alerted"][dedupe_key] = today.isoformat()

    if hits:
        with open(config.LOG_FILE, "a") as f:
            for h in hits:
                f.write(json.dumps({**h, "found_on": today.isoformat()}) + "\n")

    save_state(state)

    print(f"Checked {checked} origin/destination/date combinations across "
          f"{len(todays_destinations)} destinations.")
    if errors:
        print(f"{len(errors)} search errors (showing up to 5): {errors[:5]}", file=sys.stderr)
    if hits:
        print(f"EXCEPTIONAL: {len(hits)} deal(s) found.")
        for h in hits:
            print(f"  {h['origin']}->{h['destination']} ({h['city']}) "
                  f"{h['depart']}..{h['return']} ({h['trip_days']}d): "
                  f"${h['per_person_usd']}/person")
    else:
        print("No exceptional deals today.")

    summary = build_summary_markdown(hits)
    emit_outputs(found=bool(hits), summary=summary)


def build_summary_markdown(hits):
    if not hits:
        return ""
    lines = [
        "| Route | Dates | Trip length | Price/person (2 pax RT) |",
        "|---|---|---|---|",
    ]
    for h in hits:
        lines.append(
            f"| {h['origin']} → {h['destination']} ({h['city']}, {h['country']}) "
            f"| {h['depart']} → {h['return']} | {h['trip_days']} days "
            f"| **${h['per_person_usd']}** |"
        )
    return "\n".join(lines)


def emit_outputs(found: bool, summary: str):
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if not gh_out:
        return
    with open(gh_out, "a") as f:
        f.write(f"found={'true' if found else 'false'}\n")
        f.write("summary<<EOF\n")
        f.write(summary + "\n")
        f.write("EOF\n")


if __name__ == "__main__":
    main()
