# Prediction Market Corporate Hedge Pricer & Venue Screen

Lightweight Python tools built to evaluate whether corporate event hedges (Premier League relegation, Ornn GPU compute pricing) can execute on public prediction-market CLOBs, and to screen target entities for venue eligibility.

## What This Shows
1. **Retail CLOB Depth vs. Corporate Block Size (`hedge_pricer.py`):** Walks live Polymarket CLOB asks and Kalshi `orderbook_fp` resting opposite bids to compute fillable notional, VWAP, slippage (bps), and shortfall against a $500,000 target hedge.
2. **Jurisdiction Screening (`screen_leads.py`):** Flags targets organized or operating in countries restricted on Kalshi or Polymarket International before spending research time (not legal advice).

## Quickstart
```bash
pip install -r requirements.txt
python hedge_pricer.py
python screen_leads.py
```

## Notes & Caveats
- Polymarket multi-outcome (`negRisk`) events can have additional synthetic liquidity from cross-outcome `NO` books not captured by a single `YES` ask walk.
- Kalshi API reads exclude multivariate (`MVE`) combos and pull directly via `series_ticker` (`KXEPLRELEGATION`, `KXB200*`, `KXH100*`) using the `orderbook_fp` schema.

## Output
Outputs can be viewed directly via running the ```python``` cmd or saving it into a file of chosen type like txt as such
```python hedge_pricer.py > results-2026_12_18.txt```
