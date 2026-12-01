"""Staff-provided Part 1 tests on small, hand-checkable instances.

Run from the handout root:  python -m pytest tests
Private tests run only on the Gradescope autograder.
"""

import pytest
import gas_storage as gs


def test_salt_cavern_move_range_respects_rates_and_capacity():
    f = gs.SaltCavern(10, 4, 3, 1.0, 1.0)
    assert tuple(f.move_range(0)) == (0, 4)
    assert tuple(f.move_range(5)) == (-3, 4)
    assert tuple(f.move_range(8)) == (-3, 2)
    assert tuple(f.move_range(2)) == (-2, 4)


def test_cash_flow_signs():
    f = gs.SaltCavern(10, 4, 3, 2.0, 3.0)
    assert f.cash_flow(100.0, 3) == pytest.approx(-306.0)  # buy 3 lots, pay the injection cost
    assert f.cash_flow(100.0, -3) == pytest.approx(291.0)  # sell 3 lots, pay the withdrawal cost
    assert f.cash_flow(100.0, 0) == 0.0


def test_depleted_field_rates_by_bracket():
    ratchets = [gs.Ratchet(0, 9, 5, 2), gs.Ratchet(10, 19, 3, 4), gs.Ratchet(20, 30, 1, 6)]
    f = gs.DepletedField(30, ratchets, 1.0, 1.0)
    assert (f.max_injection(9), f.max_injection(10), f.max_injection(30)) == (5, 3, 1)
    assert (f.max_withdrawal(0), f.max_withdrawal(19), f.max_withdrawal(20)) == (2, 4, 6)
    assert tuple(f.move_range(9)) == (-2, 5)  # the start-of-day bracket sets the rate
    assert tuple(f.move_range(1)) == (-1, 5)


def test_value_sums_cash_flows():
    f = gs.SaltCavern(10, 4, 4, 1.0, 1.0)
    curve = gs.ForwardCurve([10.0, 20.0, 30.0])
    # buy 4 at 10 (+1 cost), hold, sell 4 at 30 (-1 cost)
    assert gs.Schedule([4, 0, -4]).value(f, curve) == pytest.approx(-44.0 + 116.0)


@pytest.mark.parametrize(
    "moves,want",
    [
        ([4, 0, -4], None),
        ([5, 0, -5], (0, "rate limit")),
        ([-1, 1, 0], (0, "capacity")),
        ([4, 4, 4], (2, "capacity")),
        ([4, 0, -3], (3, "ending inventory")),
        ([4, 1.5, -4], (1, "fractional lots")),
        ([4.0, 0.0, -4.0], None),
    ],
)
def test_first_violation_reports_first_illegal_day(moves, want):
    f = gs.SaltCavern(10, 4, 4, 1.0, 1.0)
    assert gs.Schedule(moves).first_violation(f) == want


def test_rate_limit_is_checked_before_capacity():
    f = gs.SaltCavern(10, 4, 4, 1.0, 1.0, v0=8, v_end=8)
    # over the rate and over capacity
    assert gs.Schedule([5]).first_violation(f) == (0, "rate limit")


def test_reachability_closed_form_without_ratchets():
    f = gs.SaltCavern(10, 2, 3, 1.0, 1.0, v_end=4)
    r = f.reachability(3)
    assert [(r.lo[t], r.hi[t]) for t in range(4)] == [(0, 10), (0, 10), (2, 7), (4, 4)]


def test_reachability_with_ratchets():
    ratchets = [gs.Ratchet(0, 4, 1, 2), gs.Ratchet(5, 10, 1, 4)]
    f = gs.DepletedField(10, ratchets, 1.0, 1.0, v_end=0)
    r = f.reachability(2)
    # From 5 or more you can withdraw 4 a day; from 4 or less only 2.
    assert (r.lo[1], r.hi[1]) == (0, 2)
    assert (r.lo[0], r.hi[0]) == (0, 6)


def check(f, curve, want):
    value, schedule = gs.solve_naive(f, curve)
    assert value == pytest.approx(want, rel=1e-9)
    assert schedule.first_violation(f) is None
    assert schedule.value(f, curve) == pytest.approx(value, rel=1e-9)
    return list(schedule)


def test_small_cavern_buys_low_and_sells_high():
    # Buy 1 at 10, sell 1 at 30, then hold.
    f = gs.SaltCavern(2, 1, 1, 0.0, 0.0)
    assert check(f, gs.ForwardCurve([10.0, 30.0, 20.0]), 20.0) == [1, -1, 0]


def test_full_rate_moves_are_considered():
    # Buy 4 at 10, sell 4 at 50.
    f = gs.SaltCavern(10, 4, 4, 0.0, 0.0)
    assert check(f, gs.ForwardCurve([10.0, 50.0]), 160.0) == [4, -4]


def test_costs_count_on_both_sides():
    # Buy 5 at 10 + 1, sell 5 at 30 - 2.
    f = gs.SaltCavern(10, 5, 5, 1.0, 2.0)
    assert check(f, gs.ForwardCurve([10.0, 20.0, 30.0]), 85.0) == [5, 0, -5]


def test_holds_when_costs_eat_the_spread():
    # Buying costs 15 and selling brings in 7.
    f = gs.SaltCavern(10, 4, 4, 5.0, 5.0)
    assert check(f, gs.ForwardCurve([10.0, 12.0]), 0.0) == [0, 0]


def test_must_end_at_v_end():
    # Selling is profitable, but the contract requires 5 lots at the end.
    f = gs.SaltCavern(10, 5, 5, 1.0, 1.0, v_end=5)
    assert check(f, gs.ForwardCurve([10.0, 50.0]), -55.0) == [5, 0]


def test_starts_from_v0():
    # Sell 4 at 20, buy 2 back at 10, sell the last 4 at 30.
    f = gs.SaltCavern(10, 4, 4, 0.0, 0.0, v0=6)
    assert check(f, gs.ForwardCurve([20.0, 10.0, 30.0]), 180.0) == [-4, 2, -4]


def test_unreachable_v_end_raises():
    f = gs.SaltCavern(10, 1, 1, 0.0, 0.0, v_end=5)
    with pytest.raises(ValueError):
        gs.solve_naive(f, gs.ForwardCurve([10.0, 20.0]))


def test_rates_come_from_the_start_of_day_bracket():
    # Below 10 you can withdraw only 2 a day, so at most 4 lots can be sold on the
    # last two days. Buy 4 at 10, sell 2 and 2 at 40.
    f = gs.DepletedField(20, [gs.Ratchet(0, 9, 5, 2), gs.Ratchet(10, 20, 2, 5)], 0.0, 0.0)
    check(f, gs.ForwardCurve([10.0, 10.0, 40.0, 40.0]), 120.0)
