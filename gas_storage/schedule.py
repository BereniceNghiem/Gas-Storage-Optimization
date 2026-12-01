# The autograder compares these strings exactly.
RATE_LIMIT = "rate limit"
CAPACITY = "capacity"
ENDING_INVENTORY = "ending inventory"
FRACTIONAL = "fractional lots"


class Schedule:
    """Moves for days 0..T-1: positive injects, negative withdraws.

    Fixed entry points: Schedule(moves), iteration over the moves,
    first_violation(facility) -> None or (day, reason), value(facility, curve) -> float.
    """

    def __init__(self, moves):
        self.moves = tuple(moves)

    def __iter__(self):
        """Python calls this when you loop over a schedule, as in: for m in schedule."""
        return iter(self.moves)

    def first_violation(self, facility):
        """The first illegal day and why, as (day, reason), starting from facility.v0.
        None if the schedule is legal.

        Per day, in this order: a non-whole move on an integral facility is
        FRACTIONAL; a move above I(v) or below -W(v) is RATE_LIMIT; a move that
        leaves [0, capacity] is CAPACITY. A schedule legal on every day that
        ends away from v_end fails on day T with ENDING_INVENTORY.
        """
        raise NotImplementedError

    def value(self, facility, curve):
        """Total cash flow in dollars. Does not check legality."""
        raise NotImplementedError
