import calendar
from datetime import timedelta

from django.utils import timezone

from routines.models import (
    EmotionTag,
    Routine,
    RoutineRecord,
)
from routines.services import (
    get_day_completion_status,
    get_routines_for_date,
    get_today,
)


def get_today_routine_summary(user, today=None):
    """
    오늘 적용되는 루틴의 전체 수, 완료 수, 남은 수,
    달성률과 미완료 루틴 목록을 반환한다.
    """

    today = today or get_today()

    # 현재 활성 여부가 아니라
    # 오늘 날짜에 실제로 적용되는 루틴을 조회한다.
    routines = get_routines_for_date(
        user,
        today,
    )

    total_count = routines.count()

    completed_routine_ids = list(
        RoutineRecord.objects.filter(
            routine__in=routines,
            date=today,
            is_completed=True,
        ).values_list(
            "routine_id",
            flat=True,
        )
    )

    completed_count = len(
        completed_routine_ids
    )

    remaining_routines = routines.exclude(
        id__in=completed_routine_ids,
    )

    achievement_rate = (
        int(
            completed_count
            / total_count
            * 100
        )
        if total_count > 0
        else 0
    )

    return {
        "total_count": total_count,
        "completed_count": completed_count,
        "remaining_count": (
            total_count - completed_count
        ),
        "remaining_routines": remaining_routines,
        "achievement_rate": achievement_rate,
        "is_all_completed": (
            total_count > 0
            and completed_count == total_count
        ),
    }


def get_weekly_bandages(user, today=None):
    """
    이번 주 월요일부터 오늘까지 획득한 반창고를 반환한다.

    사용자는 하루에 EmotionTag를 하나만 만들 수 있으므로
    EmotionTag 개수를 반창고 획득 개수로 사용할 수 있다.
    """

    today = today or get_today()

    monday = today - timedelta(
        days=today.weekday()
    )

    bandages = (
        EmotionTag.objects
        .filter(
            user=user,
            date__range=(
                monday,
                today,
            ),
        )
        .select_related(
            "bandage"
        )
        .prefetch_related(
            "emotions"
        )
        .order_by(
            "-date"
        )
    )

    return {
        "start_date": monday,
        "end_date": today,
        "count": bandages.count(),
        "items": bandages,
    }


def calculate_streak_days(user, today=None):
    """
    모든 루틴을 완료한 연속 날짜 수를 계산한다.

    오늘 루틴을 모두 완료했다면 오늘부터 계산한다.
    오늘 루틴이 아직 미완료라면 어제부터 계산한다.

    루틴이 하나도 없는 날짜는 달성일로 계산하지 않는다.
    """

    today = today or get_today()

    first_routine = (
        Routine.objects
        .filter(
            user=user,
        )
        .order_by(
            "created_at",
        )
        .first()
    )

    if first_routine is None:
        return 0

    first_routine_date = timezone.localdate(
        first_routine.created_at
    )

    today_status = get_day_completion_status(
        user,
        today,
    )

    if today_status["is_completed"]:
        target_date = today
    else:
        # 오늘은 아직 진행 중일 수 있으므로
        # 어제까지의 연속 기록은 유지한다.
        target_date = (
            today - timedelta(days=1)
        )

    streak_days = 0

    while target_date >= first_routine_date:
        status = get_day_completion_status(
            user,
            target_date,
        )

        if (
            status["total_count"] == 0
            or not status["is_completed"]
        ):
            break

        streak_days += 1
        target_date -= timedelta(days=1)

    return streak_days


def get_monthly_calendar(user, today=None):
    """
    이번 달 달력의 날짜별 루틴 완료 상태를 반환한다.

    상태:
    - completed: 해당 날짜의 모든 루틴 완료
    - incomplete: 과거 날짜지만 모두 완료하지 못함
    - pending: 오늘이며 아직 모두 완료하지 못함
    - empty: 해당 날짜에 적용되는 루틴 없음
    - future: 미래 날짜
    - outside: 이번 달 바깥 날짜
    """

    today = today or get_today()

    # 와이어프레임이 일요일부터 시작하므로
    # firstweekday=6 사용
    month_calendar = calendar.Calendar(
        firstweekday=6,
    )

    weeks = []

    for week in month_calendar.monthdatescalendar(
        today.year,
        today.month,
    ):
        week_items = []

        for target_date in week:
            is_current_month = (
                target_date.month
                == today.month
            )

            if not is_current_month:
                status = "outside"
                total_count = 0
                completed_count = 0

            elif target_date > today:
                status = "future"
                total_count = 0
                completed_count = 0

            else:
                completion = (
                    get_day_completion_status(
                        user,
                        target_date,
                    )
                )

                total_count = completion[
                    "total_count"
                ]

                completed_count = completion[
                    "completed_count"
                ]

                if total_count == 0:
                    status = "empty"

                elif completion["is_completed"]:
                    status = "completed"

                elif target_date == today:
                    status = "pending"

                else:
                    status = "incomplete"

            week_items.append(
                {
                    "date": target_date,
                    "day": target_date.day,
                    "status": status,
                    "is_today": (
                        target_date == today
                    ),
                    "is_current_month": (
                        is_current_month
                    ),
                    "total_count": total_count,
                    "completed_count": (
                        completed_count
                    ),
                }
            )

        weeks.append(
            week_items
        )

    return {
        "year": today.year,
        "month": today.month,
        "weekday_labels": [
            "일",
            "월",
            "화",
            "수",
            "목",
            "금",
            "토",
        ],
        "weeks": weeks,
    }


def get_last_week_routine_stats(
    user,
    today=None,
):
    """
    지난주 월요일부터 일요일까지
    각 루틴의 완료 횟수와 달성률을 반환한다.

    루틴이 주중에 생성되거나 종료됐다면,
    실제로 적용된 날짜만 달성률의 분모로 사용한다.
    """

    today = today or get_today()

    this_monday = today - timedelta(
        days=today.weekday()
    )

    last_week_start = (
        this_monday
        - timedelta(days=7)
    )

    last_week_end = (
        this_monday
        - timedelta(days=1)
    )

    # 루틴별로 실제 적용되던 날짜들을 저장한다.
    stats_by_routine_id = {}

    for offset in range(7):
        target_date = (
            last_week_start
            + timedelta(days=offset)
        )

        routines = get_routines_for_date(
            user,
            target_date,
        )

        for routine in routines:
            if (
                routine.id
                not in stats_by_routine_id
            ):
                stats_by_routine_id[
                    routine.id
                ] = {
                    "routine": routine,
                    "applicable_dates": set(),
                    "completed_count": 0,
                }

            stats_by_routine_id[
                routine.id
            ]["applicable_dates"].add(
                target_date
            )

    if not stats_by_routine_id:
        return {
            "start_date": last_week_start,
            "end_date": last_week_end,
            "items": [],
        }

    routine_ids = list(
        stats_by_routine_id.keys()
    )

    completed_records = (
        RoutineRecord.objects
        .filter(
            routine_id__in=routine_ids,
            date__range=(
                last_week_start,
                last_week_end,
            ),
            is_completed=True,
        )
        .values_list(
            "routine_id",
            "date",
        )
    )

    # 실제 적용 대상이었던 날짜의
    # 완료 기록만 센다.
    for (
        routine_id,
        record_date,
    ) in completed_records:
        routine_data = (
            stats_by_routine_id[
                routine_id
            ]
        )

        if (
            record_date
            in routine_data[
                "applicable_dates"
            ]
        ):
            routine_data[
                "completed_count"
            ] += 1

    stats = []

    for routine_data in (
        stats_by_routine_id.values()
    ):
        routine = routine_data[
            "routine"
        ]

        expected_count = len(
            routine_data[
                "applicable_dates"
            ]
        )

        completed_count = (
            routine_data[
                "completed_count"
            ]
        )

        achievement_rate = (
            int(
                completed_count
                / expected_count
                * 100
            )
            if expected_count > 0
            else 0
        )

        stats.append(
            {
                "routine": routine,
                "routine_id": routine.id,
                "title": routine.title,
                "start_time": (
                    routine.start_time
                ),
                "expected_count": (
                    expected_count
                ),
                "completed_count": (
                    completed_count
                ),
                "achievement_rate": (
                    achievement_rate
                ),
            }
        )

    # 화면에는 달성률이 높은 루틴부터 표시한다.
    stats.sort(
        key=lambda item: (
            -item[
                "achievement_rate"
            ],
            item["start_time"],
            item["routine_id"],
        )
    )

    return {
        "start_date": last_week_start,
        "end_date": last_week_end,
        "items": stats,
    }


def get_recommended_routine(stats):
    """
    지난주 루틴 중 달성률이 가장 낮은 루틴을 반환한다.
    """

    items = stats.get("items", [])

    if not items:
        return None

    return min(
        items,
        key=lambda item: (
            item["achievement_rate"],
            item["start_time"],
            item["routine_id"],
        ),
    )


def get_motivation_message(today_summary):
    """
    오늘 루틴 달성률에 따라 동기부여 문구를 반환한다.
    """

    total_count = today_summary[
        "total_count"
    ]
    achievement_rate = today_summary[
        "achievement_rate"
    ]

    if total_count == 0:
        return (
            "오늘 예정된 루틴이 아직 없어요. "
            "나를 위한 작은 루틴을 만들어 보세요."
        )

    if today_summary["is_all_completed"]:
        return (
            "오늘의 모든 활동을 완료했어요! "
            "오늘의 반창고를 확인해 보세요."
        )

    if achievement_rate == 0:
        return (
            "아직 오늘 달성한 활동이 없어요. "
            "하나부터 천천히 시작해 볼까요?"
        )

    if achievement_rate < 50:
        return (
            "천천히 해도 괜찮아요. "
            "작은 한 걸음부터 이어가 보세요."
        )

    if achievement_rate < 80:
        return (
            "절반 이상 해냈어요. "
            "조금만 더 이어가 볼까요?"
        )

    return (
        "거의 다 왔어요! "
        "오늘의 남은 루틴도 마무리해 보세요."
    )


def get_dashboard_context(user):
    """
    홈 대시보드 화면에 필요한 데이터를 한 번에 구성한다.
    """

    today = get_today()

    today_summary = get_today_routine_summary(
        user,
        today,
    )

    weekly_bandages = get_weekly_bandages(
        user,
        today,
    )

    last_week_stats = get_last_week_routine_stats(
        user,
        today,
    )

    return {
        "today": today,
        "today_summary": today_summary,
        "weekly_bandages": weekly_bandages,
        "streak_days": calculate_streak_days(
            user,
            today,
        ),
        "monthly_calendar": get_monthly_calendar(
            user,
            today,
        ),
        "last_week_stats": last_week_stats,
        "recommended_routine": (
            get_recommended_routine(
                last_week_stats,
            )
        ),
        "motivation_message": (
            get_motivation_message(
                today_summary,
            )
        ),
    }