def project(base, annual_change, years=5):
    if base < 0 or annual_change <= -1 or years < 0:
        raise ValueError("Invalid scenario")
    return [base * (1 + annual_change) ** n for n in range(years + 1)]

def allocation(nonrecurring, recurring, quantity):
    if quantity <= 0 or min(nonrecurring, recurring) < 0:
        raise ValueError("Invalid integration budget")
    return recurring + nonrecurring / quantity
