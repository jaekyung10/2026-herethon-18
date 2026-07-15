from datetime import timedelta, date
from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from .models import Routine, RoutineRecord, WeeklyBox

def get_today():
    test_date = getattr(settings, "DEBUG_TEST_DATE", None)
    if settings.DEBUG and test_date:
        return date.fromisoformat(test_date)
    return timezone.localdate()


def get_routines_for_date(user, target_date):
    """
    특정 날짜에 사용자에게 적용되는 루틴을 반환한다.

    적용 조건:
    1. target_date 이전 또는 당일에 생성된 루틴
    2. 종료되지 않았거나 target_date가 종료일보다 이전인 루틴

    ended_on은 해당 날짜부터 루틴을 제외한다.
    """

    return (
        Routine.objects
        .filter(
            user=user,
            created_at__date__lte=target_date,
        )
        .filter(
            Q(ended_on__isnull=True)
            | Q(ended_on__gt=target_date)
        )
        .order_by("start_time")
    )


def get_day_completion_status(user, target_date):
    """
    특정 날짜에 적용되는 모든 루틴을 완료했는지 확인한다.
    """

    routines = get_routines_for_date(
        user,
        target_date,
    )

    total_count = routines.count()

    if total_count == 0:
        return {
            "is_completed": False,
            "total_count": 0,
            "completed_count": 0,
        }

    completed_count = RoutineRecord.objects.filter(
        routine__in=routines,
        date=target_date,
        is_completed=True,
    ).count()

    return {
        "is_completed": completed_count == total_count,
        "total_count": total_count,
        "completed_count": completed_count,
    }


def get_weekly_summary(user, reference_date=None):
    """
    reference_date가 포함된 주의
    월요일부터 일요일까지 완료 상태를 반환한다.
    """

    reference_date = reference_date or get_today()

    monday = reference_date - timedelta(
        days=reference_date.weekday()
    )

    weekly_summary = []

    for offset in range(7):
        target_date = monday + timedelta(days=offset)

        completion = get_day_completion_status(
            user,
            target_date,
        )

        weekly_summary.append(
            {
                "date": target_date,
                "is_today": target_date == reference_date,
                "is_future": target_date > reference_date,
                **completion,
            }
        )

    return weekly_summary

def get_or_create_weekly_box(user, reference_date=None):
    """
    reference_date가 포함된 주(월요일 시작)의 상자를 조회하거나 생성한다.

    이미 해당 주에 상자가 만들어져 있다면 그대로 반환하고,
    없다면 새로 생성한다.

    색상 결정 로직은 아직 미정이라 color_name은 빈 값으로 둔다.
    (TODO: 이번 주 EmotionTag/Bandage 조합을 기준으로 색상을 매칭하는 로직 추가 예정)
    """

    reference_date = reference_date or get_today()

    week_start = reference_date - timedelta(
        days=reference_date.weekday()
    )

    weekly_box, _ = WeeklyBox.objects.get_or_create(
        user=user,
        week_start=week_start,
    )

    return weekly_box