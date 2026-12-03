"""Read-only commercial equipment evidence and service-wait accounting."""
import csv
import math
from datetime import date
from pathlib import Path

DOMAINS = ("Airborne", "Ground", "Nearshore / inland water", "Oceanic", "Air–land hybrid")
CLASSES = ("Micro", "Small", "Medium", "Large", "Heavy")
REGIONS = ("United States", "Europe", "Ukraine", "Taiwan", "China", "Japan", "Rest of world")
LIFECYCLES = {
    "Disposable": "Replacement rather than routine recovery; verify supply availability.",
    "Attritable": "Loss may be acceptable; verify replacement availability and ownership policy.",
    "Recoverable": "Recovery and inspection are expected; recovery expense is not included in purchase prices.",
    "Repairable": "Repair is supported when technically feasible and economically justified; repair quotes are separate.",
    "Maintainable / reusable": "Planned maintenance and continued service; service costs are separate from purchase prices.",
}

def read_rows(path):
    with Path(path).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))

def load_observations(data_dir):
    root = Path(data_dir)
    rates = {"USD": 1.0}
    for row in read_rows(root / "fx_reference_2025.csv"):
        q = float(row["quoted_rate"])
        direction = row["quote_direction"]
        if not math.isfinite(q) or q <= 0 or direction not in ("USD per foreign unit", "foreign units per USD"):
            raise ValueError("Invalid FX reference")
        rates[row["currency"]] = q if direction == "USD per foreign unit" else 1 / q
    specs = {r["product"]: r["platform_class"] for r in read_rows(root / "commercial_mass_reference.csv")}
    unique = {}
    for filename in ("commercial_prices.csv", "international_retail_observations.csv"):
        for row in read_rows(root / filename):
            market = row.get("region") or row.get("market")
            cls = specs.get(row["product"])
            rate = rates.get(row["currency"])
            price = float(row["price"])
            if market not in REGIONS or cls not in CLASSES or rate is None or not math.isfinite(price) or price <= 0:
                continue
            # The existing Taiwan RC-N2 index URL points to Japan: exclude until corrected.
            if market == "Taiwan" and "/jp/" in row["source_url"]:
                continue
            observed = row.get("retrieval_date") or None
            if observed:
                try:
                    date.fromisoformat(observed)
                except ValueError:
                    observed = None
            item = dict(market=market, domain=row["domain"], platform_class=cls,
                        country=row.get("country") or market, product=row["product"],
                        configuration=row["configuration"], usd=price * rate,
                        observed=observed, source=row["source_url"])
            key = (market, item["country"], item["domain"], item["product"], item["configuration"], price, row["currency"], item["source"])
            previous = unique.get(key)
            if previous is None or (observed or "") > (previous["observed"] or ""):
                unique[key] = item
    return list(unique.values())

def build_view(observations, domain, platform_class, lifecycle, months):
    if domain not in DOMAINS or platform_class not in CLASSES or lifecycle not in LIFECYCLES or not isinstance(months, int) or not 0 <= months <= 24:
        raise ValueError("Invalid selection")
    matches = [r for r in observations if r["domain"] == domain and r["platform_class"] == platform_class]
    cards = []
    for market in REGIONS:
        prices = [r["usd"] for r in matches if r["market"] == market]
        cards.append(dict(market=market, low=min(prices) if prices else None, high=max(prices) if prices else None))
    cards = [cards[0]] + sorted(cards[1:], key=lambda c: (c["low"] is None, c["low"] or 0, c["market"]))
    # Separate series by country, product, configuration and seller source.
    # A dated observation is not necessarily a historical transaction.
    series = {}
    for r in matches:
        if r["observed"]:
            key = (r["market"], r["country"], r["product"], r["configuration"], r["source"])
            series.setdefault(key, {})[r["observed"]] = r["usd"]
    return dict(cards=cards, series={k: sorted(v.items()) for k,v in series.items()},
                observations=len(matches), lifecycle_note=LIFECYCLES[lifecycle],
                wait_months=months, first_year_unavailable=min(months, 12)/12)
