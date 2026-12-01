"""Forward curves. Provided: you don't need to change this file."""

# A storage year runs April to March. Day 0 is April 1; there is no leap day.
STORAGE_YEAR = (4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3)
DAYS_IN_MONTH = {1: 31, 2: 28, 3: 31, 4: 30, 5: 31, 6: 30, 7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31}

def storage_calendar(num_days=365):
    """The calendar month (1-12) of each trading day, starting from April 1."""
    months = []
    i = 0
    while len(months) < num_days:
        month = STORAGE_YEAR[i % 12]
        months.extend([month] * DAYS_IN_MONTH[month])
        i += 1
    return tuple(months[:num_days])

class ForwardCurve:
    """Prices in $ per lot for gas delivered on each trading day. ``prices`` and
    ``months`` are tuples, so the curve can't change after it's built.
    ``months`` defaults to the storage calendar."""

    def __init__(self, daily_prices, months=None):
        self.prices = tuple(float(p) for p in daily_prices)
        if months is None:
            months = storage_calendar(len(self.prices))
        self.months = tuple(int(m) for m in months)

    def price(self, t):
        return self.prices[t]

    def month(self, t):
        """Calendar month (1-12) of day t."""
        return self.months[t]

    def __len__(self):
        """The number of days in the curve. Python calls this when you write len(curve)."""
        return len(self.prices)

def curve_from_monthly(monthly_prices, num_days=365):
    """Map 12 monthly prices, in storage-year order (April first), to every day."""
    months = storage_calendar(num_days)
    by_month = dict(zip(STORAGE_YEAR, monthly_prices))
    return ForwardCurve([by_month[m] for m in months], months)
