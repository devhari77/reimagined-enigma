"""Thin wrapper around the Amadeus Self-Service Flight Offers Search API."""
import requests

TOKEN_PATH = "/v1/security/oauth2/token"
FLIGHT_OFFERS_PATH = "/v2/shopping/flight-offers"


class AmadeusError(RuntimeError):
    pass


def get_access_token(base_url: str, api_key: str, api_secret: str, timeout: int = 20) -> str:
    resp = requests.post(
        f"{base_url}{TOKEN_PATH}",
        data={
            "grant_type": "client_credentials",
            "client_id": api_key,
            "client_secret": api_secret,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=timeout,
    )
    if resp.status_code != 200:
        raise AmadeusError(f"token request failed: {resp.status_code} {resp.text[:300]}")
    return resp.json()["access_token"]


def search_business_offers(
    base_url: str,
    token: str,
    origin: str,
    destination: str,
    depart_date: str,
    return_date: str,
    adults: int,
    currency: str,
    max_results: int,
    timeout: int = 30,
):
    """Returns a list of raw Amadeus flight-offer dicts, or [] on a clean 'no results'."""
    params = {
        "originLocationCode": origin,
        "destinationLocationCode": destination,
        "departureDate": depart_date,
        "returnDate": return_date,
        "adults": adults,
        "travelClass": "BUSINESS",
        "currencyCode": currency,
        "max": max_results,
        "nonStop": "false",
    }
    resp = requests.get(
        f"{base_url}{FLIGHT_OFFERS_PATH}",
        params=params,
        headers={"Authorization": f"Bearer {token}"},
        timeout=timeout,
    )
    if resp.status_code == 400:
        # Amadeus returns 400 for "no offers found" on many test-env routes; treat as empty.
        return []
    if resp.status_code == 429:
        raise AmadeusError("rate limited (429)")
    if resp.status_code != 200:
        raise AmadeusError(f"flight-offers failed: {resp.status_code} {resp.text[:300]}")
    return resp.json().get("data", [])


def all_segments_are_business(offer: dict) -> bool:
    """Amadeus can return mixed-cabin itineraries even when travelClass=BUSINESS is requested
    (e.g. business on the long-haul leg, economy on a short connector). Require every segment,
    for every traveler, to be priced as BUSINESS before we trust the fare as a business-class deal.
    """
    try:
        for traveler_pricing in offer["travelerPricings"]:
            for fare_detail in traveler_pricing["fareDetailsBySegment"]:
                if fare_detail.get("cabin") != "BUSINESS":
                    return False
        return True
    except (KeyError, TypeError):
        return False


def total_price_usd(offer: dict) -> float:
    return float(offer["price"]["grandTotal"])
