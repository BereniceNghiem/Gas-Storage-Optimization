"""Staff-provided Part 3 tests on small, hand-checkable instances.

Run from the handout root:  python -m pytest tests
Private tests run only on the Gradescope autograder.
"""

from pathlib import Path
import pytest
import gas_storage as gs
from gas_sim import instances as io

PUBLIC = Path(__file__).resolve().parents[1] / "instances" / "public.json"


def instance(name):
    inst = io.by_name(io.load(PUBLIC))[name]
    return io.build_facility(inst["facility"], gs), io.build_curve(inst, gs)


@pytest.mark.parametrize("solve", [gs.solve_fast, gs.solve_lp])
def test_rates_come_from_the_start_of_day_bracket(solve):
    # Below 10 you can withdraw only 2 a day, so at most 4 lots can be sold on the
    # last two days. Buy 4 at 10, sell 2 and 2 at 40.
    f = gs.DepletedField(20, [gs.Ratchet(0, 9, 5, 2), gs.Ratchet(10, 20, 2, 5)], 0.0, 0.0)
    curve = gs.ForwardCurve([10.0, 10.0, 40.0, 40.0])
    value, schedule = solve(f, curve)
    assert value == pytest.approx(120.0, rel=1e-9)
    assert schedule.first_violation(f) is None
    assert schedule.value(f, curve) == pytest.approx(value, rel=1e-9)


def test_tank_rules_apply_boil_off():
    tank = gs.LNGTank(10, 5, 5, 0.0, 0.0, 0.5)
    assert tank.next_inventory(4.0, 1.0) == pytest.approx(3.0)
    # Only 2 of the 4 lots are left to withdraw after boil-off.
    assert tuple(tank.move_range(4.0)) == pytest.approx((-2.0, 5.0))


def test_boil_off_by_hand():
    # Buy 5 at 10. Half boils off overnight, so sell the other 2.5 at 30: -50 + 75.
    tank = gs.LNGTank(10, 5, 5, 0.0, 0.0, 0.5)
    curve = gs.ForwardCurve([10.0, 30.0])
    value, schedule = gs.solve_lp(tank, curve)
    assert value == pytest.approx(25.0, rel=1e-7)
    assert schedule.first_violation(tank) is None


def test_lp_schedule_stays_legal_for_a_full_year():
    tank, curve = instance("lng-00")
    value, schedule = gs.solve_lp(tank, curve)
    assert schedule.first_violation(tank) is None
    assert schedule.value(tank, curve) == pytest.approx(value, rel=1e-7)
