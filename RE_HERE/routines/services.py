from datetime import timedelta

from django.utils import timezone

from .models import Routine, RoutineRecord


def get_day_completion_status(user, target_date):
    """
    특정 날짜에 적용되는 루틴을 모두 완료했는지 확인한다.
    """

    routines = Routine.objects.filter(
        user=user,
        created_at__date__lte=target_date,
    )

    # is_active 필드가 있다면 추가
    # routines = routines.filter(is_active=True)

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
    reference_date가 포함된 주의 월요일부터 일요일까지 상태를 반환한다.
    """

    reference_date = reference_date or timezone.localdate()
    monday = reference_date - timedelta(days=reference_date.weekday())

    weekly_summary = []

    for offset in range(7):
        target_date = monday + timedelta(days=offset)
        completion = get_day_completion_status(user, target_date)

        weekly_summary.append(
            {
                "date": target_date,
                "is_today": target_date == reference_date,
                "is_future": target_date > reference_date,
                **completion,
            }
        )

    return weekly_summary