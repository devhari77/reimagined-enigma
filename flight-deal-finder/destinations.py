"""Candidate international destinations with meaningful business-class service from NYC-area airports.

Each entry: (IATA airport code, city, ISO-3166 alpha-2 country code).
This list intentionally favors long-haul / premium-cabin routes, since that's
where a sub-$1200-per-person business-class round trip would be exceptional.
"""

DESTINATIONS = [
    # Europe
    ("LHR", "London", "GB"),
    ("CDG", "Paris", "FR"),
    ("AMS", "Amsterdam", "NL"),
    ("FRA", "Frankfurt", "DE"),
    ("MUC", "Munich", "DE"),
    ("MAD", "Madrid", "ES"),
    ("BCN", "Barcelona", "ES"),
    ("FCO", "Rome", "IT"),
    ("MXP", "Milan", "IT"),
    ("LIS", "Lisbon", "PT"),
    ("DUB", "Dublin", "IE"),
    ("KEF", "Reykjavik", "IS"),
    ("ATH", "Athens", "GR"),
    ("VIE", "Vienna", "AT"),
    ("CPH", "Copenhagen", "DK"),
    ("ARN", "Stockholm", "SE"),
    ("ZRH", "Zurich", "CH"),
    ("WAW", "Warsaw", "PL"),
    ("PRG", "Prague", "CZ"),
    ("BUD", "Budapest", "HU"),
    # Middle East
    ("IST", "Istanbul", "TR"),
    ("TLV", "Tel Aviv", "IL"),
    ("DXB", "Dubai", "AE"),
    ("DOH", "Doha", "QA"),
    ("AUH", "Abu Dhabi", "AE"),
    # Asia-Pacific
    ("NRT", "Tokyo", "JP"),
    ("HND", "Tokyo", "JP"),
    ("ICN", "Seoul", "KR"),
    ("SIN", "Singapore", "SG"),
    ("HKG", "Hong Kong", "HK"),
    ("BKK", "Bangkok", "TH"),
    ("DEL", "Delhi", "IN"),
    ("BOM", "Mumbai", "IN"),
    ("SYD", "Sydney", "AU"),
    ("AKL", "Auckland", "NZ"),
    # Americas
    ("YYZ", "Toronto", "CA"),
    ("YVR", "Vancouver", "CA"),
    ("MEX", "Mexico City", "MX"),
    ("CUN", "Cancun", "MX"),
    ("BOG", "Bogota", "CO"),
    ("LIM", "Lima", "PE"),
    ("SCL", "Santiago", "CL"),
    ("EZE", "Buenos Aires", "AR"),
    ("GRU", "Sao Paulo", "BR"),
    # Africa
    ("CMN", "Casablanca", "MA"),
    ("CAI", "Cairo", "EG"),
    ("NBO", "Nairobi", "KE"),
    ("JNB", "Johannesburg", "ZA"),
    ("CPT", "Cape Town", "ZA"),
]
