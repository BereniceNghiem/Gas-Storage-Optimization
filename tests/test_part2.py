"""Staff-provided Part 2 tests on small, hand-checkable instances.

Run from the handout root:  python -m pytest tests
Private tests run only on the Gradescope autograder.
"""

import random
import time
from pathlib import Path
import pytest
import gas_storage as gs
from gas_sim import instances as io

SOLVERS = [gs.solve_low_memory, gs.solve_fast, gs.solve_lp]
PUBLIC = Path(__file__).resolve().parents[1] / "instances" / "public.json"


def instance(name):
    inst = io.by_name(io.load(PUBLIC))[name]
    return io.build_facility(inst["facility"], gs), io.build_curve(inst, gs)


def check(solve, f, curve, want):
    value, schedule = solve(f, curve)
    assert value == pytest.approx(want, rel=1e-9)
    assert schedule.first_violation(f) is None
    assert schedule.value(f, curve) == pytest.approx(value, rel=1e-9)
    return list(schedule)


@pytest.mark.parametrize("solve", SOLVERS)
def test_small_cavern_buys_low_and_sells_high(solve):
    # Buy 1 at 10, sell 1 at 30, then hold.
    f = gs.SaltCavern(2, 1, 1, 0.0, 0.0)
    assert check(solve, f, gs.ForwardCurve([10.0, 30.0, 20.0]), 20.0) == [1, -1, 0]


@pytest.mark.parametrize("solve", SOLVERS)
def test_full_rate_moves_are_considered(solve):
    # Buy 4 at 10, sell 4 at 50.
    f = gs.SaltCavern(10, 4, 4, 0.0, 0.0)
    assert check(solve, f, gs.ForwardCurve([10.0, 50.0]), 160.0) == [4, -4]


@pytest.mark.parametrize("solve", SOLVERS)
def test_costs_count_on_both_sides(solve):
    # Buy 5 at 10 + 1, sell 5 at 30 - 2.
    f = gs.SaltCavern(10, 5, 5, 1.0, 2.0)
    assert check(solve, f, gs.ForwardCurve([10.0, 20.0, 30.0]), 85.0) == [5, 0, -5]


@pytest.mark.parametrize("solve", SOLVERS)
def test_holds_when_costs_eat_the_spread(solve):
    # Buying costs 15 and selling brings in 7.
    f = gs.SaltCavern(10, 4, 4, 5.0, 5.0)
    assert check(solve, f, gs.ForwardCurve([10.0, 12.0]), 0.0) == [0, 0]


@pytest.mark.parametrize("solve", SOLVERS)
def test_must_end_at_v_end(solve):
    # Selling is profitable, but the contract requires 5 lots at the end.
    f = gs.SaltCavern(10, 5, 5, 1.0, 1.0, v_end=5)
    assert check(solve, f, gs.ForwardCurve([10.0, 50.0]), -55.0) == [5, 0]


@pytest.mark.parametrize("solve", SOLVERS)
def test_starts_from_v0(solve):
    # Sell 4 at 20, buy 2 back at 10, sell the last 4 at 30.
    f = gs.SaltCavern(10, 4, 4, 0.0, 0.0, v0=6)
    assert check(solve, f, gs.ForwardCurve([20.0, 10.0, 30.0]), 180.0) == [-4, 2, -4]


@pytest.mark.parametrize("solve", SOLVERS)
def test_unreachable_v_end_raises(solve):
    f = gs.SaltCavern(10, 1, 1, 0.0, 0.0, v_end=5)
    with pytest.raises(ValueError):
        solve(f, gs.ForwardCurve([10.0, 20.0]))


def test_low_memory_rates_come_from_the_start_of_day_bracket():
    # Below 10 you can withdraw only 2 a day, so at most 4 lots can be sold on the
    # last two days. Buy 4 at 10, sell 2 and 2 at 40.
    f = gs.DepletedField(20, [gs.Ratchet(0, 9, 5, 2), gs.Ratchet(10, 20, 2, 5)], 0.0, 0.0)
    check(gs.solve_low_memory, f, gs.ForwardCurve([10.0, 10.0, 40.0, 40.0]), 120.0)


def test_solvers_agree_on_small_random_salt_caverns():
    rng = random.Random(46964)
    for _ in range(50):
        C = rng.randint(3, 10)
        f = gs.SaltCavern(C, rng.randint(1, 4), rng.randint(1, 4), rng.random(), rng.random())
        curve = gs.ForwardCurve([rng.uniform(10, 60) for _ in range(rng.randint(2, 6))])
        want = gs.solve_naive(f, curve)[0]
        for solve in SOLVERS:
            check(solve, f, curve, want)


def test_lp_matches_the_fast_dp_on_a_full_year():
    f, curve = instance("medium-salt-00")
    check(gs.solve_lp, f, curve, gs.solve_fast(f, curve)[0])


def test_fast_dp_meets_the_time_limit_at_full_size():
    f, curve = instance("timing-salt-00")
    start = time.perf_counter()
    value, schedule = gs.solve_fast(f, curve)
    assert time.perf_counter() - start < 30
    assert schedule.first_violation(f) is None
    assert schedule.value(f, curve) == pytest.approx(value, rel=1e-9)
