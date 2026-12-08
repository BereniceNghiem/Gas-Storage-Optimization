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
from collections import deque
import pulp
from .schedule import Schedule

def solve_naive(facility, curve):
    """1e: a DP you formulate, with no speedups."""
    T = len(curve)
    C = facility.capacity
    neg_inf = float("-inf")
    dp = [[neg_inf] * (C + 1) for _ in range(T + 1)]
    decisions = [[None] * (C + 1) for _ in range(T)]
    dp[T][facility.v_end] = 0.0

    for t in range(T - 1, -1, -1):
        for v in range(C + 1):
            lo, hi = facility.move_range(v)
            for m in range(lo, hi + 1):
                next_v = facility.next_inventory(v, m)
                if dp[t + 1][next_v] == neg_inf:
                    continue
                candidate = facility.cash_flow(curve.price(t), m) + dp[t + 1][next_v]
                if candidate > dp[t][v]:
                    dp[t][v] = candidate
                    decisions[t][v] = m

    if dp[0][facility.v0] == neg_inf:
        raise ValueError("Ending inventory is unreachable")

    moves = []
    v = facility.v0
    for t in range(T):
        m = decisions[t][v]
        moves.append(m)
        v = facility.next_inventory(v, m)

    schedule = Schedule(moves)
    return schedule.value(facility, curve), schedule

def solve_low_memory(facility, curve):
    """2a: O(C) storage for the DP's values, still returning an optimal schedule."""
    T = len(curve)
    C = facility.capacity
    neg_inf = float("-inf")
    next_values = [neg_inf] * (C + 1)
    next_values[facility.v_end] = 0.0
    decisions = [[None] * (C + 1) for _ in range(T)]

    for t in range(T - 1, -1, -1):
        current_values = [neg_inf] * (C + 1)
        price = curve.price(t)

        for v in range(C + 1):
            lo, hi = facility.move_range(v)
            best_value = neg_inf
            best_move = None

            for m in range(lo, hi + 1):
                next_v = facility.next_inventory(v, m)
                if next_values[next_v] == neg_inf:
                    continue
                candidate = facility.cash_flow(price, m) + next_values[next_v]
                if candidate > best_value:
                    best_value = candidate
                    best_move = m

            current_values[v] = best_value
            decisions[t][v] = best_move

        next_values = current_values

    if next_values[facility.v0] == neg_inf:
        raise ValueError("Ending inventory is unreachable")

    moves = []
    v = facility.v0

    for t in range(T):
        m = decisions[t][v]
        moves.append(m)
        v = facility.next_inventory(v, m)

    schedule = Schedule(moves)
    return schedule.value(facility, curve), schedule

def solve_fast(facility, curve):
    """2b: O(T*C) time and O(C) value storage on a salt cavern. 3a: correct with ratchets too."""
    T = len(curve)
    C = facility.capacity
    neg_inf = float("-inf")

    if hasattr(facility, "ratchets"):
        brackets = [(r.lower, r.upper, r.injection_rate, r.withdrawal_rate) for r in facility.ratchets]
    else:
        brackets = [(0, C, facility.max_injection(0), facility.max_withdrawal(0))]

    next_values = [neg_inf] * (C + 1)
    next_values[facility.v_end] = 0.0
    decisions = [[None] * (C + 1) for _ in range(T)]

    for t in range(T - 1, -1, -1):
        price = curve.price(t)
        buy_price = price + facility.injection_cost
        sell_price = price - facility.withdrawal_cost
        current_values = [neg_inf] * (C + 1)

        for lower, upper, injection_rate, _ in brackets:
            candidates = deque()
            highest_next = min(C, upper + injection_rate)

            for next_v in range(highest_next, upper, -1):
                score = next_values[next_v] - buy_price * next_v
                while candidates:
                    last_v = candidates[-1]
                    last_score = next_values[last_v] - buy_price * last_v
                    if last_score > score:
                        break
                    candidates.pop()
                candidates.append(next_v)

            for v in range(upper, lower - 1, -1):
                while candidates and candidates[0] > v + injection_rate:
                    candidates.popleft()

                score = next_values[v] - buy_price * v
                while candidates:
                    last_v = candidates[-1]
                    last_score = next_values[last_v] - buy_price * last_v
                    if last_score > score:
                        break
                    candidates.pop()
                candidates.append(v)

                next_v = candidates[0]
                if next_values[next_v] != neg_inf:
                    current_values[v] = buy_price * v + next_values[next_v] - buy_price * next_v
                    decisions[t][v] = next_v - v

        for lower, upper, _, withdrawal_rate in brackets:
            candidates = deque()
            lowest_next = max(0, lower - withdrawal_rate)

            for next_v in range(lowest_next, lower):
                score = next_values[next_v] - sell_price * next_v
                while candidates:
                    last_v = candidates[-1]
                    last_score = next_values[last_v] - sell_price * last_v
                    if last_score > score:
                        break
                    candidates.pop()
                candidates.append(next_v)

            for v in range(lower, upper + 1):
                while candidates and candidates[0] < v - withdrawal_rate:
                    candidates.popleft()

                score = next_values[v] - sell_price * v
                while candidates:
                    last_v = candidates[-1]
                    last_score = next_values[last_v] - sell_price * last_v
                    if last_score > score:
                        break
                    candidates.pop()
                candidates.append(v)

                next_v = candidates[0]
                if next_values[next_v] == neg_inf:
                    continue

                candidate = sell_price * v + next_values[next_v] - sell_price * next_v
                if candidate > current_values[v]:
                    current_values[v] = candidate
                    decisions[t][v] = next_v - v

        next_values = current_values

    if next_values[facility.v0] == neg_inf:
        raise ValueError("Ending inventory is unreachable")

    moves = []
    v = facility.v0

    for t in range(T):
        m = decisions[t][v]
        moves.append(m)
        v = facility.next_inventory(v, m)

    schedule = Schedule(moves)
    return schedule.value(facility, curve), schedule

def solve_lp(facility, curve):
    """(value, schedule), like the DP solvers, with the net daily moves as the schedule.

    SaltCavern (Part 2): LP. DepletedField (Part 3): MILP with one binary per bracket per day.
    LNGTank (Part 3): LP with continuous inventory and boil-off.
    """
    T = len(curve)
    C = facility.capacity
    depleted = hasattr(facility, "ratchets")
    lng = hasattr(facility, "boil_off")
    prob = pulp.LpProblem("gas_storage", pulp.LpMaximize)

    if depleted:
        inventory = [prob.add_variable(f"v_{t}", 0, C, cat=pulp.LpInteger) for t in range(T + 1)]
        max_injection = max(r.injection_rate for r in facility.ratchets)
        max_withdrawal = max(r.withdrawal_rate for r in facility.ratchets)
    else:
        inventory = [prob.add_variable(f"v_{t}", 0, C) for t in range(T + 1)]
        max_injection = facility.max_injection(0)
        max_withdrawal = facility.max_withdrawal(0)

    injection = [prob.add_variable(f"in_{t}", 0, max_injection) for t in range(T)]
    withdrawal = [prob.add_variable(f"out_{t}", 0, max_withdrawal) for t in range(T)]

    profit = []
    for t in range(T):
        buy_price = curve.price(t) + facility.injection_cost
        sell_price = curve.price(t) - facility.withdrawal_cost
        profit.append(sell_price * withdrawal[t] - buy_price * injection[t])

    prob += pulp.lpSum(profit)
    prob += inventory[0] == facility.v0
    prob += inventory[T] == facility.v_end

    for t in range(T):
        if lng:
            prob += inventory[t + 1] == (1 - facility.boil_off) * inventory[t] + injection[t] - withdrawal[t]
        else:
            prob += inventory[t + 1] == inventory[t] + injection[t] - withdrawal[t]

    if depleted:
        active = [[prob.add_variable(f"z_{t}_{b}", 0, 1, cat=pulp.LpBinary) for b in range(len(facility.ratchets))] for t in range(T)]

        for t in range(T):
            prob += pulp.lpSum(active[t]) == 1
            prob += inventory[t] >= pulp.lpSum(r.lower * active[t][b] for b, r in enumerate(facility.ratchets))
            prob += inventory[t] <= pulp.lpSum(r.upper * active[t][b] for b, r in enumerate(facility.ratchets))
            prob += injection[t] <= pulp.lpSum(r.injection_rate * active[t][b] for b, r in enumerate(facility.ratchets))
            prob += withdrawal[t] <= pulp.lpSum(r.withdrawal_rate * active[t][b] for b, r in enumerate(facility.ratchets))

    solver = pulp.HiGHS(msg=False, gapRel=0) if depleted else pulp.HiGHS(msg=False)
    result = prob.solve(solver)

    if result.status != pulp.LpSolveStatus.Optimal:
        raise ValueError("Ending inventory is unreachable")

    moves = []

    if lng:
        current_inventory = facility.v0

        for t in range(T):
            target_inventory = inventory[t + 1].value()

            if t == T - 1:
                target_inventory = facility.v_end

            move = target_inventory - (1 - facility.boil_off) * current_inventory
            lo, hi = facility.move_range(current_inventory)
            move = max(lo, min(hi, move))
            moves.append(move)
            current_inventory = facility.next_inventory(current_inventory, move)
    else:
        for t in range(T):
            move = round(injection[t].value() - withdrawal[t].value())
            moves.append(move)

    schedule = Schedule(moves)
    return schedule.value(facility, curve), schedule

def solve_vectorized(facility, curve):
    """Extra credit: O(T*C*log R) time with NumPy and O(C) value storage, on salt caverns and depleted fields."""
    raise NotImplementedError
    
