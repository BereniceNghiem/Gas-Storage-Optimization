"""Intrinsic value: the dynamic programs and the LP or MILP.

Every solver returns (value, schedule): the optimal value and a legal Schedule
that earns it. Raise ValueError if v_end is unreachable.

Intrinsic value as an LP in PuLP with HiGHS (pulp.HiGHS), and a MILP with ratchets.
The formulation is yours to work out.

Use PuLP 4, and create variables with ``prob.add_variable(name, lowBound, upBound)``,
as in lecture. ``prob.solve`` returns an object whose ``.status`` you can compare with
``pulp.LpSolveStatus.Optimal``. Read a variable's solved value with ``var.value()``, and
add up many terms with ``pulp.lpSum``.
Solve MILPs to proven optimality (``gapRel=0``): HiGHS's default 1e-4 gap is
far looser than the 1e-9 the DP must match.
"""

from .schedule import Schedule

def solve_naive(facility, curve):
    """1e: a DP you formulate, with no speedups."""
    raise NotImplementedError

def solve_low_memory(facility, curve):
    """2a: O(C) storage for the DP's values, still returning an optimal schedule."""
    raise NotImplementedError

def solve_fast(facility, curve):
    """2b: O(T*C) time and O(C) value storage on a salt cavern. 3a: correct with ratchets too."""
    raise NotImplementedError

def solve_lp(facility, curve):
    """(value, schedule), like the DP solvers, with the net daily moves as the schedule.

    SaltCavern (Part 2): LP. DepletedField (Part 3): MILP with one binary per bracket per day.
    LNGTank (Part 3): LP with continuous inventory and boil-off.
    """
    raise NotImplementedError

def solve_vectorized(facility, curve):
    """Extra credit: O(T*C*log R) time with NumPy and O(C) value storage, on salt caverns and depleted fields."""
    raise NotImplementedError
