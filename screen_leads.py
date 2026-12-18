"""
Basic venue-access screening aid (NOT legal advice).
Flags targets organized or operating in jurisdictions restricted on Kalshi or Polymarket International.
Note: Polymarket US (QCX LLC) is a separate CFTC-regulated venue from polymarket_intl.
"""

BLOCKED = {
    "kalshi": {"IE", "GB", "AU", "CA", "FR"},           # partial list
    "polymarket_intl": {"IE", "GB", "AU", "US", "FR"},  # partial list
}

# (name, country_organized, countries_operating); None = not yet verified
LEADS = [
    ("Wafer", None, ["US"]),
    ("SharonAI", None, ["AU"]),
    ("Exascale Labs", None, []),
    ("ChronoScale", None, ["US"]),
    ("Crystal Palace FC", "GB", ["GB"]),
    ("Manchester City FC", "GB", ["GB"]),
]


def screen(venue, organized, operating):
    hits = sorted({c for c in [organized, *operating] if c and c in BLOCKED[venue]})
    if hits:
        return f"STOP — restricted jurisdiction match: {', '.join(hits)}"
    if organized is None:
        return "UNKNOWN — verify country of organization"
    return "No match in partial blocklist (still requires legal review)"


if __name__ == "__main__":
    for name, organized, operating in LEADS:
        for venue in BLOCKED:
            print(f"{name:20} {venue:16} {screen(venue, organized, operating)}")