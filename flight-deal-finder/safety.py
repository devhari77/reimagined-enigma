"""Destination safety filter.

Uses travel-advisory.info's free, no-auth aggregated advisory API as a live proxy
for "safe to travel to and stay in". Score is 0 (safest) to 5 (worst); we exclude
anything at or above SAFETY_MAX_SCORE, which roughly tracks US State Dept
Level 3 ("Reconsider Travel") / Level 4 ("Do Not Travel").

Fails closed: any country we can't get a confident score for is treated as unsafe,
so a data outage can only suppress alerts, never wrongly green-light a destination.
"""
import requests

import config


def fetch_advisory_scores(timeout: int = 20) -> dict:
    """Returns {ISO alpha-2 country code: score(float)}. Returns {} on any failure."""
    try:
        resp = requests.get(config.SAFETY_API_URL, timeout=timeout)
        resp.raise_for_status()
        payload = resp.json()
    except (requests.RequestException, ValueError):
        return {}

    scores = {}
    data = payload.get("data", {}) if isinstance(payload, dict) else {}
    for entry in data.values():
        try:
            code = entry["iso_alpha2"].upper()
            score = float(entry["advisory"]["score"])
            scores[code] = score
        except (KeyError, TypeError, ValueError):
            continue
    return scores


def is_safe(country_code: str, scores: dict) -> bool:
    if country_code not in scores:
        return not config.SAFETY_FAIL_CLOSED
    return scores[country_code] < config.SAFETY_MAX_SCORE
