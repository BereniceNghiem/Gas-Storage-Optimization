"""Storage facilities: capacity, rate limits, costs and the inventory transition.

Fixed entry points (see the handout for exact rules):

    SaltCavern(capacity, injection_rate, withdrawal_rate, injection_cost, withdrawal_cost, v0=0, v_end=0)
    Ratchet(lower, upper, injection_rate, withdrawal_rate)
    DepletedField(capacity, ratchets, injection_cost, withdrawal_cost, v0=0, v_end=0)
    LNGTank(capacity, injection_rate, withdrawal_rate, injection_cost, withdrawal_cost, boil_off, v0=0.0, v_end=0.0)

    facility.capacity, .injection_cost, .withdrawal_cost, .v0, .v_end, .integral
    facility.max_injection(v), facility.max_withdrawal(v)
    facility.move_range(v) -> (lo, hi)
    facility.next_inventory(v, m)
    facility.cash_flow(price, m)
    facility.reachability(T) -> Reachability (salt caverns and depleted fields)

LNGTank is Part 3. Design the class hierarchy so it slots in with small changes.
"""


class Reachability:
    """What facility.reachability(T) returns, for days t = 0..T.

    R_t is the set of inventories from which v_end can still be reached by day T.
    lo[t] and hi[t] are the smallest and largest inventories in R_t. You can add
    to this class, but keep those two names.
    """

    def __init__(self, lo, hi):
        self.lo = tuple(lo)
        self.hi = tuple(hi)


class Facility:
    """A storage facility, with inventory measured in lots.

    One move per day: m > 0 injects m lots, m < 0 withdraws -m lots. Rates are
    set by the inventory at the start of the day.
    """

    integral = True

    def __init__(
        self,
        capacity,
        injection_cost,
        withdrawal_cost,
        v0=0,
        v_end=0,
    ):
        self.capacity = capacity
        self.injection_cost = injection_cost
        self.withdrawal_cost = withdrawal_cost
        self.v0 = v0
        self.v_end = v_end

    def max_injection(self, v):
        """I(v): the most that can be injected on a day that starts at v."""
        raise NotImplementedError

    def max_withdrawal(self, v):
        """W(v): the most that can be withdrawn on a day that starts at v."""
        raise NotImplementedError

    def move_range(self, v):
        """(lo, hi): the smallest and largest legal move from inventory v.
        A move must respect the rate limits at v and keep the next inventory in
        [0, capacity]."""
        lo = max(-self.max_withdrawal(v), -v)
        hi = min(self.max_injection(v), self.capacity - v)
        return lo, hi

    def next_inventory(self, v, m):
        """Inventory at the start of the next day after move m from v."""
        return v + m

    def cash_flow(self, price, m):
        """Dollars received for move m at the given price (negative when buying):
        -(price + injection_cost) * m if m >= 0, else (price - withdrawal_cost) * -m."""
        if m >= 0:
            return -(price + self.injection_cost) * m
        return (price - self.withdrawal_cost) * (-m)

    def reachability(self, T):
        """A Reachability: the smallest and largest inventory on each day 0..T from which v_end can still be reached by day T."""
        lo = [0] * (T + 1)
        hi = [0] * (T + 1)

        reachable_next = {self.v_end}
        lo[T] = self.v_end
        hi[T] = self.v_end

        for day in range(T - 1, -1, -1):
            reachable_now = set()

            for inventory in range(self.capacity + 1):
                min_move, max_move = self.move_range(inventory)

                for move in range(min_move, max_move + 1):
                    next_inventory = self.next_inventory(inventory, move)

                    if next_inventory in reachable_next:
                        reachable_now.add(inventory)
                        break

            lo[day] = min(reachable_now)
            hi[day] = max(reachable_now)
            reachable_next = reachable_now

        return Reachability(lo, hi)


class SaltCavern(Facility):
    def __init__(
        self,
        capacity,
        injection_rate,
        withdrawal_rate,
        injection_cost,
        withdrawal_cost,
        v0=0,
        v_end=0,
    ):
        super().__init__(
            capacity,
            injection_cost,
            withdrawal_cost,
            v0,
            v_end,
        )
        self.injection_rate = injection_rate
        self.withdrawal_rate = withdrawal_rate

    def max_injection(self, v):
        return self.injection_rate

    def max_withdrawal(self, v):
        return self.withdrawal_rate


class Ratchet:
    """Rates that apply while the start-of-day inventory is in [lower, upper]."""

    def __init__(self, lower, upper, injection_rate, withdrawal_rate):
        self.lower = lower
        self.upper = upper
        self.injection_rate = injection_rate
        self.withdrawal_rate = withdrawal_rate


class DepletedField(Facility):
    """Brackets must be in increasing order, contiguous, and cover 0..capacity."""

    def __init__(
        self, capacity, ratchets, injection_cost, withdrawal_cost, v0=0, v_end=0
    ):
        super().__init__(
            capacity,
            injection_cost,
            withdrawal_cost,
            v0,
            v_end,
        )
        self.ratchets = tuple(ratchets)

    def _ratchet_at(self, v):
        for ratchet in self.ratchets:
            if ratchet.lower <= v <= ratchet.upper:
                return ratchet
        raise ValueError(f"No ratchet covers inventory {v}")

    def max_injection(self, v):
        return self._ratchet_at(v).injection_rate

    def max_withdrawal(self, v):
        return self._ratchet_at(v).withdrawal_rate


class LNGTank(Facility):
    """v_{t+1} = (1 - boil_off) * v_t + m_t; inventory is continuous. The tank doesn't need reachability."""

    integral = False

    def __init__(
        self,
        capacity,
        injection_rate,
        withdrawal_rate,
        injection_cost,
        withdrawal_cost,
        boil_off,
        v0=0.0,
        v_end=0.0,
    ):
        super().__init__(capacity, injection_cost, withdrawal_cost, v0, v_end)
        self.injection_rate = injection_rate
        self.withdrawal_rate = withdrawal_rate
        self.boil_off = boil_off

    def max_injection(self, v):
        return self.injection_rate

    def max_withdrawal(self, v):
        return self.withdrawal_rate

    def next_inventory(self, v, m):
        return (1 - self.boil_off) * v + m

    def move_range(self, v):
        inventory_after_boil_off = (1 - self.boil_off) * v
        lo = max(-self.max_withdrawal(v), -inventory_after_boil_off)
        hi = min(self.max_injection(v), self.capacity - inventory_after_boil_off)
        return lo, hi
