"""Convert Django models into the plain objects used by rules.py."""
from collections import defaultdict
from datetime import datetime, time, timedelta

from ..models import Assignment as DbAssignment
from .rules import Assignment as RuleAssignment
from .rules import Duty, StaffMember, TimeWindow, validate_replacement


def _dt(day, at):
    return datetime.combine(day, at)


def build_duty(session_room):
    session = session_room.session
    return Duty(
        id=session_room.pk,
        start=_dt(session.date, session.start_time),
        end=_dt(session.date, session.end_time),
        required_invigilators=session_room.required_invigilators,
        room=session_room.room.name,
    )


def _free_windows(profile, dates):
    """Build allowed windows from explicit availability and unavailability entries."""
    entries_by_date = defaultdict(list)
    for entry in profile.availabilities.filter(date__in=dates):
        start = _dt(entry.date, entry.start_time or time.min)
        end = _dt(entry.date, entry.end_time) if entry.end_time else (
            _dt(entry.date, time.min) + timedelta(days=1)
        )
        entries_by_date[entry.date].append((entry.is_available, start, end))

    windows = []
    for day in dates:
        cursor = _dt(day, time.min)
        day_end = cursor + timedelta(days=1)
        entries = entries_by_date.get(day, [])
        available = sorted(
            (start, end) for is_available, start, end in entries if is_available
        )
        blocked = sorted(
            (start, end) for is_available, start, end in entries if not is_available
        )

        allowed = available or [(cursor, day_end)]
        for blocked_start, blocked_end in blocked:
            remaining = []
            for start, end in allowed:
                if blocked_end <= start or blocked_start >= end:
                    remaining.append((start, end))
                    continue
                if start < blocked_start:
                    remaining.append((start, blocked_start))
                if blocked_end < end:
                    remaining.append((blocked_end, end))
            allowed = remaining

        windows.extend(
            TimeWindow(start, end)
            for start, end in allowed
            if start < end
        )
    return windows


def build_staff_member(profile, dates):
    return StaffMember(
        id=profile.pk,
        max_duties=profile.max_duties,
        availability=_free_windows(profile, dates),
        max_duty_hours=profile.max_duty_hours,
    )


def check_replacement(db_assignment, new_staff):
    """Return a tuple of rule violations (empty tuple means allowed)."""
    roster_assignments = (
        DbAssignment.objects.filter(roster=db_assignment.roster)
        .select_related("session_room__session", "session_room__room")
        .order_by("pk")
    )
    slot_counter = defaultdict(int)
    rule_assignments = []
    target = None
    for item in roster_assignments:
        slot_counter[item.session_room_id] += 1
        converted = RuleAssignment(
            item.staff_id,
            build_duty(item.session_room),
            slot_counter[item.session_room_id],
        )
        rule_assignments.append(converted)
        if item.pk == db_assignment.pk:
            target = converted

    dates = {target.duty.start.date()}
    staff = build_staff_member(new_staff, dates)
    return validate_replacement(staff, target, rule_assignments)