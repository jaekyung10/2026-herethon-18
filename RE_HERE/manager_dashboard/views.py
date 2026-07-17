from collections import defaultdict
from datetime import timedelta

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from counseling.models import (
    Counselor,
    CounselorReport,
    CounselingReservation,
)
from routines.models import EmotionTag, RoutineRecord

def _get_activity_dates_by_user(start_date, end_date):
    """
    지정한 기간에 사용자가 활동한 날짜를 사용자별로 반환한다.

    활동 기준
    - 완료된 루틴이 1개 이상 있는 날
    - 감정 기록을 작성한 날

    같은 날 루틴을 여러 개 완료하고 감정 기록도 작성해도
    활동일은 1일로 계산한다.
    """
    activity_dates_by_user = defaultdict(set)

    routine_activity_rows = (
        RoutineRecord.objects
        .filter(
            is_completed=True,
            date__range=(start_date, end_date),
            routine__user__is_staff=False,
            routine__user__is_active=True,
        )
        .values_list(
            "routine__user_id",
            "date",
        )
    )

    emotion_activity_rows = (
        EmotionTag.objects
        .filter(
            date__range=(start_date, end_date),
            user__is_staff=False,
            user__is_active=True,
        )
        .values_list(
            "user_id",
            "date",
        )
    )

    for user_id, activity_date in routine_activity_rows:
        activity_dates_by_user[user_id].add(
            activity_date
        )

    for user_id, activity_date in emotion_activity_rows:
        activity_dates_by_user[user_id].add(
            activity_date
        )

    return activity_dates_by_user

#관리자 대시보드 홈
# 관리자 대시보드 홈
@staff_member_required
def dashboard_home(request):
    """
    관리자에게 즉시 확인이 필요한 운영 정보와
    최근 서비스 참여 현황을 제공한다.
    """
    User = get_user_model()

    today = timezone.localdate()

    recent_7_days_start = (
        today - timedelta(days=6)
    )

    recent_30_days_start = (
        today - timedelta(days=29)
    )

    # ------------------------------
    # 1. 신고·상담사 운영 현황
    # ------------------------------

    pending_report_count = (
        CounselorReport.objects
        .filter(
            status=(
                CounselorReport
                .ReportStatus
                .PENDING
            ),
        )
        .count()
    )

    hidden_counselor_count = (
        Counselor.objects
        .filter(is_active=False)
        .count()
    )

    # ------------------------------
    # 2. 최근 서비스 참여 현황
    # ------------------------------

    total_user_count = (
        User.objects
        .filter(
            is_staff=False,
            is_active=True,
        )
        .count()
    )

    recent_activity = (
        _get_activity_dates_by_user(
            recent_7_days_start,
            today,
        )
    )

    recent_active_user_count = len(
        recent_activity
    )

    if total_user_count:
        recent_active_user_rate = round(
            recent_active_user_count
            / total_user_count
            * 100,
            1,
        )
    else:
        recent_active_user_rate = 0

    completed_counseling_count_30d = (
        CounselingReservation.objects
        .filter(
            status=(
                CounselingReservation
                .ReservationStatus
                .COMPLETED
            ),
            start_at__date__range=(
                recent_30_days_start,
                today,
            ),
        )
        .count()
    )

    # ------------------------------
    # 3. 최근 신고
    # ------------------------------

    recent_reports = (
        CounselorReport.objects
        .select_related(
            "reporter",
            "counselor",
        )
        .order_by("-created_at")[:5]
    )

    context = {
        "pending_report_count": (
            pending_report_count
        ),
        "hidden_counselor_count": (
            hidden_counselor_count
        ),
        "recent_active_user_count": (
            recent_active_user_count
        ),
        "recent_active_user_rate": (
            recent_active_user_rate
        ),
        "completed_counseling_count_30d": (
            completed_counseling_count_30d
        ),
        "recent_reports": recent_reports,
    }

    return render(
        request,
        "manager_dashboard/home.html",
        context,
    )

#신고 목록
@staff_member_required
def report_list(request):
    selected_status = request.GET.get("status", "")

    reports = (
        CounselorReport.objects
        .select_related(
            "reporter",
            "counselor",
            "processed_by",
        )
        .order_by("-created_at")
    )

    valid_statuses = {
        value
        for value, label
        in CounselorReport.ReportStatus.choices
    }

    if selected_status in valid_statuses:
        reports = reports.filter(
            status=selected_status,
        )

    return render(
        request,
        "manager_dashboard/report_list.html",
        {
            "reports": reports,
            "selected_status": selected_status,
            "report_status_choices": (
                CounselorReport.ReportStatus.choices
            ),
        },
    )

# 신고 상세
@staff_member_required
def report_detail(request, report_id):
    report = get_object_or_404(
        CounselorReport.objects.select_related(
            "reporter",
            "counselor",
            "processed_by",
        ),
        id=report_id,
    )

    return render(
        request,
        "manager_dashboard/report_detail.html",
        {
            "report": report,
        },
    )

#상담사 프로필 비공개 및 신고 조치 완료
@staff_member_required
@require_POST
@transaction.atomic
def resolve_report(request, report_id):
    report = get_object_or_404(
        CounselorReport.objects
        .select_for_update()
        .select_related("counselor"),
        id=report_id,
    )

    if report.status != CounselorReport.ReportStatus.PENDING:
        messages.info(
            request,
            "이미 처리된 신고입니다.",
        )
        return redirect(
            "manager_dashboard:report_detail",
            report_id=report.id,
        )

    admin_note = request.POST.get(
        "admin_note",
        "",
    ).strip()

    counselor = report.counselor
    counselor.is_active = False
    counselor.save(
        update_fields=["is_active"],
    )

    report.status = CounselorReport.ReportStatus.RESOLVED
    report.admin_note = admin_note
    report.processed_by = request.user
    report.processed_at = timezone.now()

    report.save(
        update_fields=[
            "status",
            "admin_note",
            "processed_by",
            "processed_at",
            "updated_at",
        ]
    )

    messages.success(
        request,
        f"{counselor.name} 상담사 프로필을 비공개 처리했습니다.",
    )

    return redirect(
        "manager_dashboard:report_detail",
        report_id=report.id,
    )

#신고 반려 조치
@staff_member_required
@require_POST
def dismiss_report(request, report_id):
    report = get_object_or_404(
        CounselorReport,
        id=report_id,
    )

    if report.status != CounselorReport.ReportStatus.PENDING:
        messages.info(
            request,
            "이미 처리된 신고입니다.",
        )
        return redirect(
            "manager_dashboard:report_detail",
            report_id=report.id,
        )

    admin_note = request.POST.get(
        "admin_note",
        "",
    ).strip()

    report.status = CounselorReport.ReportStatus.DISMISSED
    report.admin_note = admin_note
    report.processed_by = request.user
    report.processed_at = timezone.now()

    report.save(
        update_fields=[
            "status",
            "admin_note",
            "processed_by",
            "processed_at",
            "updated_at",
        ]
    )

    messages.success(
        request,
        "신고를 반려 처리했습니다.",
    )

    return redirect(
        "manager_dashboard:report_detail",
        report_id=report.id,
    )

@staff_member_required
def statistics(request):
    """
    전체 사용자의 비식별 활동 통계를 제공한다.

    활동 기준
    - 완료된 루틴이 있는 날
    - 감정 기록을 작성한 날

    주요 지표
    - 최근 7일 활동 사용자
    - 최근 7일 중 3일 이상 참여한 사용자
    - 활동 사용자 1인당 평균 활동일
    - 이전 7일 활동 사용자 중 최근 7일에
      3일 이상 활동한 사용자의 비율
    - 최근 4주 활동 사용자 추이
    - 최근 30일 상담 지원 현황
    """
    User = get_user_model()
    today = timezone.localdate()

    # -----------------------------------
    # 1. 기간 설정
    # -----------------------------------

    recent_7_days_start = (
        today - timedelta(days=6)
    )

    previous_7_days_end = (
        recent_7_days_start
        - timedelta(days=1)
    )

    previous_7_days_start = (
        previous_7_days_end
        - timedelta(days=6)
    )

    recent_30_days_start = (
        today - timedelta(days=29)
    )

    # -----------------------------------
    # 2. 최근 7일 핵심 지표
    # -----------------------------------

    total_user_count = (
        User.objects
        .filter(
            is_staff=False,
            is_active=True,
        )
        .count()
    )

    recent_activity = (
        _get_activity_dates_by_user(
            recent_7_days_start,
            today,
        )
    )

    previous_activity = (
        _get_activity_dates_by_user(
            previous_7_days_start,
            previous_7_days_end,
        )
    )

    recent_active_user_ids = set(
        recent_activity.keys()
    )

    previous_active_user_ids = set(
        previous_activity.keys()
    )

    recent_active_user_count = len(
        recent_active_user_ids
    )

    # 최근 7일 중 3일 이상 활동한 사용자
    consistent_user_count = sum(
        1
        for activity_dates
        in recent_activity.values()
        if len(activity_dates) >= 3
    )

    # 활동 사용자 1인당 평균 활동일
    if recent_active_user_count:
        total_activity_days = sum(
            len(activity_dates)
            for activity_dates
            in recent_activity.values()
        )

        average_activity_days = round(
            total_activity_days
            / recent_active_user_count,
            1,
        )
    else:
        average_activity_days = 0

    # 전체 활성 일반 사용자 중
    # 최근 7일 활동 사용자의 비율
    if total_user_count:
        active_user_rate = round(
            recent_active_user_count
            / total_user_count
            * 100,
            1,
        )
    else:
        active_user_rate = 0

    # -----------------------------------
    # 3. 주간 꾸준한 참여 유지율
    # -----------------------------------
    #
    # 이전 7일에 활동했던 사용자 중
    # 최근 7일에도 3일 이상 활동한 사용자를 계산한다.

    retained_user_ids = {
        user_id
        for user_id
        in previous_active_user_ids
        if len(
            recent_activity.get(
                user_id,
                set(),
            )
        ) >= 3
    }

    retained_user_count = len(
        retained_user_ids
    )

    if previous_active_user_ids:
        retention_rate = round(
            retained_user_count
            / len(previous_active_user_ids)
            * 100,
            1,
        )
    else:
        retention_rate = None

    # -----------------------------------
    # 4. 최근 4주 활동 사용자 추이
    # -----------------------------------

    current_week_start = (
        today - timedelta(
            days=today.weekday(),
        )
    )

    first_week_start = (
        current_week_start
        - timedelta(weeks=3)
    )

    weekly_labels = []
    weekly_active_user_counts = []
    weekly_consistent_user_counts = []

    for week_index in range(4):
        week_start = (
            first_week_start
            + timedelta(weeks=week_index)
        )

        week_end = (
            week_start
            + timedelta(days=6)
        )

        # 현재 주차에는 미래 날짜가
        # 포함되지 않도록 오늘까지만 집계한다.
        actual_week_end = min(
            week_end,
            today,
        )

        weekly_activity = (
            _get_activity_dates_by_user(
                week_start,
                actual_week_end,
            )
        )

        active_count = len(
            weekly_activity
        )

        consistent_count = sum(
            1
            for activity_dates
            in weekly_activity.values()
            if len(activity_dates) >= 3
        )

        weekly_labels.append(
            f"{week_start:%m/%d}"
            f"~{actual_week_end:%m/%d}"
        )

        weekly_active_user_counts.append(
            active_count
        )

        weekly_consistent_user_counts.append(
            consistent_count
        )

    four_week_activity = (
        _get_activity_dates_by_user(
            first_week_start,
            today,
        )
    )

    four_week_active_user_count = len(
        four_week_activity
    )

    # 민감 서비스의 비식별 보호를 위해
    # 최근 4주 활동 사용자가 5명 이상일 때만
    # 세부 그래프를 표시한다.
    minimum_user_count = 5

    show_activity_chart = (
        four_week_active_user_count
        >= minimum_user_count
    )

    # -----------------------------------
    # 5. 최근 7일 활동일 분포
    # -----------------------------------

    one_day_user_count = sum(
        1
        for activity_dates
        in recent_activity.values()
        if len(activity_dates) == 1
    )

    two_three_day_user_count = sum(
        1
        for activity_dates
        in recent_activity.values()
        if 2 <= len(activity_dates) <= 3
    )

    four_plus_day_user_count = sum(
        1
        for activity_dates
        in recent_activity.values()
        if len(activity_dates) >= 4
    )

    # -----------------------------------
    # 6. 최근 30일 상담 지원 현황
    # -----------------------------------
    #
    # 상담 예정일(start_at)이 아니라
    # 상담 신청이 생성된 날짜(created_at)를 기준으로 집계한다.
    #
    # 따라서 상담일이 미래인 신청 완료·상담 확정 기록도
    # 최근 30일 이내 신청된 기록이라면 통계에 포함된다.

    recent_counseling = (
        CounselingReservation.objects
        .filter(
            created_at__date__range=(
                recent_30_days_start,
                today,
            ),
        )
    )

    pending_counseling_count = (
        recent_counseling
        .filter(
            status=(
                CounselingReservation
                .ReservationStatus
                .PENDING
            ),
        )
        .count()
    )

    confirmed_counseling_count = (
        recent_counseling
        .filter(
            status=(
                CounselingReservation
                .ReservationStatus
                .CONFIRMED
            ),
        )
        .count()
    )

    completed_counseling_count = (
        recent_counseling
        .filter(
            status=(
                CounselingReservation
                .ReservationStatus
                .COMPLETED
            ),
        )
        .count()
    )

    canceled_counseling_count = (
        recent_counseling
        .filter(
            status=(
                CounselingReservation
                .ReservationStatus
                .CANCELED
            ),
        )
        .count()
    )

    context = {
        # 핵심 참여 지표
        "total_user_count": total_user_count,
        "recent_active_user_count": (
            recent_active_user_count
        ),
        "consistent_user_count": (
            consistent_user_count
        ),
        "average_activity_days": (
            average_activity_days
        ),
        "active_user_rate": (
            active_user_rate
        ),

        # 꾸준한 참여 유지율
        "retained_user_count": (
            retained_user_count
        ),
        "previous_active_user_count": (
            len(previous_active_user_ids)
        ),
        "retention_rate": (
            retention_rate
        ),

        # 최근 4주 추이
        "weekly_labels": (
            weekly_labels
        ),
        "weekly_active_user_counts": (
            weekly_active_user_counts
        ),
        "weekly_consistent_user_counts": (
            weekly_consistent_user_counts
        ),
        "four_week_active_user_count": (
            four_week_active_user_count
        ),
        "minimum_user_count": (
            minimum_user_count
        ),
        "show_activity_chart": (
            show_activity_chart
        ),

        # 활동일 분포
        "one_day_user_count": (
            one_day_user_count
        ),
        "two_three_day_user_count": (
            two_three_day_user_count
        ),
        "four_plus_day_user_count": (
            four_plus_day_user_count
        ),

        # 상담 지원
        "pending_counseling_count": (
            pending_counseling_count
        ),
        "confirmed_counseling_count": (
            confirmed_counseling_count
        ),
        "completed_counseling_count": (
            completed_counseling_count
        ),
        "canceled_counseling_count": (
            canceled_counseling_count
        ),
    }

    return render(
        request,
        "manager_dashboard/statistics.html",
        context,
    )