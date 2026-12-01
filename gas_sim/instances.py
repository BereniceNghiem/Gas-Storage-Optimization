import json
from pathlib import Path

STORAGE_YEAR = (4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3)
DAYS_IN_MONTH = {1: 31, 2: 28, 3: 31, 4: 30, 5: 31, 6: 30, 7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31}

COMMON = ("capacity", "injection_cost", "withdrawal_cost", "v0", "v_end")

def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)

def save(instances, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(instances, fh, indent=1)

def by_name(instances):
    return {inst["name"]: inst for inst in instances}

def calendar(num_days):
    months = []
    i = 0
    while len(months) < num_days:
        m = STORAGE_YEAR[i % 12]
        months.extend([m] * DAYS_IN_MONTH[m])
        i += 1
    return months[:num_days]

def daily_prices(curve_spec):
    if "daily" in curve_spec:
        prices = [float(p) for p in curve_spec["daily"]]
        months = list(curve_spec.get("months") or calendar(len(prices)))
        return prices, months
    months = calendar(curve_spec.get("num_days", 365))
    by_month = dict(zip(STORAGE_YEAR, curve_spec["monthly"]))
    return [float(by_month[m]) for m in months], months

def build_facility(spec, module):
    common = {k: spec[k] for k in COMMON if k in spec}
    kind = spec["type"]
    if kind == "salt":
        return module.SaltCavern(injection_rate=spec["injection_rate"], withdrawal_rate=spec["withdrawal_rate"], **common)
    if kind == "depleted":
        ratchets = [module.Ratchet(*r) for r in spec["ratchets"]]
        return module.DepletedField(ratchets=ratchets, **common)
    return module.LNGTank(injection_rate=spec["injection_rate"], withdrawal_rate=spec["withdrawal_rate"], boil_off=spec["boil_off"], **common)

def build_curve(instance, module):
    prices, months = daily_prices(instance["curve"])
    return module.ForwardCurve(prices, months)
