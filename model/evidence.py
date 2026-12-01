"""General public-price evidence validation; no mission pricing or capability inference."""
import math

def normalize_currency(value, currency, rates):
    """rates maps currency to USD per unit; missing rates remain missing."""
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        return None
    if currency == "USD":
        return value
    rate = rates.get(currency)
    if rate is None:
        return None
    rate = float(rate)
    return value * rate if math.isfinite(rate) and rate > 0 else None

def evidence_scope(filename, row):
    if filename in ("commercial_prices.csv", "international_retail_observations.csv"):
        return "Advertised unit price"
    if filename == "acquisition_awards.csv":
        return "Historical acquisition average"
    if filename == "public_sector_cost_context.csv":
        return row.get("price_scope", "Unknown scope")
    return "Unknown scope"

def is_unit_observation(scope):
    return scope in ("Advertised unit price", "Historical acquisition average", "Reported initial cost")
