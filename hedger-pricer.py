import json
import requests

GAMMA_URL = "https://gamma-api.polymarket.com"
CLOB_URL = "https://clob.polymarket.com"
KALSHI_URL = "https://api.elections.kalshi.com/trade-api/v2"

GPU_SERIES = [
    "KXB200W", "KXB200MON", "KXB200Q", "KXB200WS", "KXB200MS",
    "KXH100W", "KXH100MON", "KXH100Q", "KXH100WS", "KXH100MS",
]


def get_json(url, **params):
    """GET a URL and fail loudly if the request fails."""
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    return resp.json()


def fill(asks, budget, max_price=1.0):
    """Walk sorted (price, shares) asks cheapest-first up to budget and max_price."""
    spent, shares = 0.0, 0.0
    for price, size in sorted(asks):
        if price <= 0 or size <= 0:
            continue
        if price > max_price or spent >= budget:
            break
        take = min(size, (budget - spent) / price)
        shares += take
        spent += take * price
    return spent, shares


def report(name, asks, budget, max_price):
    valid_asks = [(p, s) for p, s in asks if p > 0 and s > 0]
    if not valid_asks:
        print(f"\n{name}: no sellers")
        return

    best = min(price for price, _ in valid_asks)
    spent, shares = fill(valid_asks, budget, max_price)
    if not shares:
        print(f"\n{name}: cheapest ask ${best:.3f} is above your limit (${max_price:.3f})")
        return

    vwap = spent / shares
    slip_bps = ((vwap - best) / best * 10_000) if best > 0 else 0.0
    print(f"\n{name}")
    print(f"  Best ask: ${best:.3f} | Average: ${vwap:.3f} | Slippage: {slip_bps:+.0f} bps")
    print(f"  Spent: ${spent:,.0f} | Payout: ${shares:,.0f} | Gain if it happens: ${shares - spent:,.0f}")
    if spent < budget - 0.01:
        print(f"  Short by ${budget - spent:,.0f}: needs OTC / block market-maker quote")


def _polymarket_token_index(market, side):
    raw_outcomes = market.get("outcomes")
    if raw_outcomes:
        outcomes = json.loads(raw_outcomes) if isinstance(raw_outcomes, str) else raw_outcomes
        for idx, label in enumerate(outcomes):
            if str(label).strip().lower() == side.strip().lower():
                return idx
    return 0 if side.upper() == "YES" else 1


def polymarket(query, keyword, side="YES", budget=500_000, max_price=1.0):
    data = get_json(
        f"{GAMMA_URL}/public-search",
        q=query,
        events_status="active",
        limit_per_type=10,
    )
    found = False
    for event in data.get("events", []):
        for m in event.get("markets", []):
            text = f"{m.get('question', '')} {m.get('groupItemTitle', '')}".lower()
            if not m.get("active") or m.get("closed") or keyword.lower() not in text:
                continue
            raw_ids = m.get("clobTokenIds")
            if not raw_ids:
                continue
            ids = json.loads(raw_ids) if isinstance(raw_ids, str) else raw_ids
            idx = _polymarket_token_index(m, side)
            if idx >= len(ids):
                continue
            book = get_json(f"{CLOB_URL}/book", token_id=ids[idx])
            asks = [(float(a["price"]), float(a["size"])) for a in book.get("asks", [])]
            report(f"[Polymarket] {m.get('question')} ({side})", asks, budget, max_price)
            found = True
    if not found:
        print(f"\n[Polymarket] nothing found for '{query}' / '{keyword}'")


def find_kalshi_series(*keywords):
    """Discover Kalshi series tickers matching any keyword."""
    data = get_json(f"{KALSHI_URL}/series")
    hits = []
    for s in data.get("series", []):
        text = f"{s.get('ticker', '')} {s.get('title', '')} {s.get('category', '')}".lower()
        if any(k.lower() in text for k in keywords):
            hits.append((s["ticker"], s.get("title")))
    return hits


def kalshi_by_series(series_ticker, keyword="", side="YES", budget=500_000, max_price=1.0):
    data = get_json(
        f"{KALSHI_URL}/markets",
        status="open",
        series_ticker=series_ticker,
        limit=200,
    )
    markets = data.get("markets", [])
    if not markets:
        print(f"\n[Kalshi] no open markets in series {series_ticker}")
        return

    matched = False
    for m in markets:
        text = f"{m.get('title', '')} {m.get('yes_sub_title', '')}".lower()
        if keyword and keyword.lower() not in text:
            continue
        matched = True
        book = get_json(f"{KALSHI_URL}/markets/{m['ticker']}/orderbook").get("orderbook_fp") or {}
        other = "no_dollars" if side.upper() == "YES" else "yes_dollars"
        # A resting NO bid at $0.40 is equivalent to a YES offer at $0.60, and vice versa.
        asks = [(round(1.0 - float(p), 4), float(q)) for p, q in (book.get(other) or [])]
        label = m.get("yes_sub_title") or m.get("title")
        report(f"[Kalshi] {m.get('title')} — {label} [{m['ticker']}] ({side})", asks, budget, max_price)

    if not matched:
        print(f"\n[Kalshi] no open markets matching '{keyword}' in {series_ticker}")


if __name__ == "__main__":
    print("=== POLYMARKET CHECKS ===")
    polymarket("Premier League Relegated", "Crystal Palace", side="YES")
    polymarket("Premier League Relegated", "Manchester City", side="YES")
    polymarket("B200", "7.50", side="NO")

    print("\n=== KALSHI EPL RELEGATION ===")
    kalshi_by_series("KXEPLRELEGATION", "Crystal Palace", side="YES")
    kalshi_by_series("KXEPLRELEGATION", "Manchester City", side="YES")

    print("\n=== KALSHI GPU COMPUTE SERIES ===")
    for s in GPU_SERIES:
        kalshi_by_series(s, side="YES")
    print(find_kalshi_series("h200", "a100", "ornn", "gpu", "compute", "b200", "h100"))
    for s in ["KXB200W", "KXB200MON", "KXH100MON"]:
        ms = get_json(f"{KALSHI_URL}/markets", series_ticker=s, limit=5).get("markets", [])
        print(s, [(m["ticker"], m["status"], m.get("close_time")) for m in ms])