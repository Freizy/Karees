from datetime import date, time
from .models import LeaveRequest, Attendance

# Work day officially starts at 9:00 AM — adjust as needed
WORK_START_TIME = time(9, 0)


def is_on_approved_leave(user, check_date=None):
    check_date = check_date or date.today()
    return LeaveRequest.objects.filter(
        user=user,
        status='approved',
        start_date__lte=check_date,
        end_date__gte=check_date,
    ).exists()


def get_active_leave(user, check_date=None):
    check_date = check_date or date.today()
    return LeaveRequest.objects.filter(
        user=user,
        status='approved',
        start_date__lte=check_date,
        end_date__gte=check_date,
    ).first()


def close_stale_attendance(user=None):
    """
    Marks yesterday-or-earlier attendance records that have a check_in
    but no check_out as 'forgot_to_sign_out'. Called per-user on dashboard
    load, and can also run system-wide via a scheduled management command.
    """
    qs = Attendance.objects.filter(
        date__lt=date.today(),
        check_in__isnull=False,
        check_out__isnull=True,
        forgot_to_sign_out=False,
    )
    if user:
        qs = qs.filter(user=user)
    qs.update(forgot_to_sign_out=True)

def format_late_duration(late_minutes):
    hours, minutes = divmod(late_minutes, 60)
    if hours > 0 and minutes > 0:
        return f"{hours} hr{'s' if hours != 1 else ''} {minutes} min{'s' if minutes != 1 else ''}"
    elif hours > 0:
        return f"{hours} hr{'s' if hours != 1 else ''}"
    return f"{minutes} min{'s' if minutes != 1 else ''}"