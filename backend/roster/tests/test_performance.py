from datetime import datetime, timedelta
from platform import python_version
from time import perf_counter

from roster.services.allocation import allocate_duties
from roster.services.rules import Duty, StaffMember


def test_allocator_meets_documented_performance_target():
    staff = [
        StaffMember(id=f"staff-{index}", max_duties=10)
        for index in range(100)
    ]
    duties = [
        Duty(
            id=f"duty-{index}",
            start=datetime(2026, 1, 1, 8)
            + timedelta(
                days=index // 25,
                hours=2 * ((index % 25) // 5),
            ),
            end=datetime(2026, 1, 1, 8)
            + timedelta(
                days=index // 25,
                hours=2 * ((index % 25) // 5) + 1,
            ),
            room=f"room-{index % 5}",
        )
        for index in range(500)
    ]

    started = perf_counter()
    result = allocate_duties(staff, duties)
    elapsed = perf_counter() - started

    assert len(result.assignments) == 500
    assert result.unfilled == ()
    assert elapsed <= 5
    print(
        "Allocation benchmark: 100 staff, 500 duties, "
        f"{elapsed:.3f}s (target <= 5s; Python {python_version()})"
    )
