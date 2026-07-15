from datetime import timedelta, date
from django.conf import settings
from django.db.models import Q
from django.utils import timezone
from collections import Counter

from .models import Routine, RoutineRecord, WeeklyBox, EmotionTag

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
    reference_date = reference_date or get_today()

    week_start = reference_date - timedelta(
        days=reference_date.weekday()
    )

    week_end = week_start + timedelta(days=6)

    existing = WeeklyBox.objects.filter(
        user=user,
        week_start=week_start,
    ).first()

    if existing:
        return existing

    # 그 주에 태깅된 감정들의 color(hex)를 세어서 가장 많이 나온 색 계산
    week_tags = EmotionTag.objects.filter(
        user=user,
        date__range=(week_start, week_end),
    ).prefetch_related("emotions")

    color_counter = Counter()
    color_name_lookup = {}


    for tag in week_tags:
        for emotion in tag.emotions.all():
            if emotion.color:
                color_counter[emotion.color] += 1
                if emotion.color_name:
                    color_name_lookup[emotion.color] = emotion.color_name

    if color_counter:
        dominant_color = color_counter.most_common(1)[0][0]
        dominant_color_name = color_name_lookup.get(dominant_color, "")
    else:
        dominant_color = ""
        dominant_color_name = ""

    return WeeklyBox.objects.create(
        user=user,
        week_start=week_start,
        color_code=dominant_color,
        color_name=dominant_color_name,
    )

def get_recent_weekly_boxes(user, reference_date=None, count=5):
    """
    reference_date가 포함된 주를 기준으로,
    이미 만들어진 WeeklyBox를 과거순으로 최대 count개 조회한다.
    (아직 열리지 않은 미래 주는 포함하지 않는다)

    각 box에는 탭에 표시할 label(예: "이번 주", "1주 전")을 추가로 붙여서 반환한다.
    """

    reference_date = reference_date or get_today()

    current_week_start = reference_date - timedelta(
        days=reference_date.weekday()
    )

    boxes = list(
        WeeklyBox.objects.filter(
            user=user,
            week_start__lte=current_week_start,
        )
        .order_by("-week_start")[:count]
    )

    # 과거 -> 최신 순으로 뒤집어서, 화면에서 왼쪽이 과거 / 오른쪽이 최신이 되도록 함
    boxes.reverse()

    for box in boxes:
        weeks_diff = (current_week_start - box.week_start).days // 7

        if weeks_diff == 0:
            box.label = "이번 주"
        else:
            box.label = f"{weeks_diff}주 전"

    return boxes
