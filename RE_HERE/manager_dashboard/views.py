import logging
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


logger = logging.getLogger(__name__)

#관리자 대시보드 홈
@staff_member_required
def dashboard_home(request):
    User = get_user_model()

    pending_report_count = CounselorReport.objects.filter(
        status=CounselorReport.ReportStatus.PENDING,
    ).count()

    resolved_report_count = CounselorReport.objects.filter(
        status=CounselorReport.ReportStatus.RESOLVED,
    ).count()

    hidden_counselor_count = Counselor.objects.filter(
        is_active=False,
    ).count()

    total_user_count = User.objects.filter(
        is_staff=False,
        is_active=True,
    ).count()

    recent_reports = (
        CounselorReport.objects
        .select_related(
            "reporter",
            "counselor",
        )
        .order_by("-created_at")[:5]
    )

    return render(
        request,
        "manager_dashboard/home.html",
        {
            "pending_report_count": pending_report_count,
            "resolved_report_count": resolved_report_count,
            "hidden_counselor_count": hidden_counselor_count,
            "total_user_count": total_user_count,
            "recent_reports": recent_reports,
        },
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

    통계 기준
    - 일반 사용자: is_staff=False, is_active=True
    - 상담 건수: 취소되지 않은 상담 신청
    - 활동 참여: 완료된 RoutineRecord
    - 반창고 발급: EmotionTag 1건을 반창고 1개로 계산
    - 그래프: 최근 4개 달력 주의 반창고 발급 수
    """
    User = get_user_model()
    today = timezone.localdate()

    # -----------------------------------
    # 1. 전체 누적 통계
    # -----------------------------------

    total_user_count = User.objects.filter(
        is_staff=False,
        is_active=True,
    ).count()

    total_counseling_count = (
        CounselingReservation.objects
        .exclude(
            status=(
                CounselingReservation
                .ReservationStatus
                .CANCELED
            )
        )
        .count()
    )

    completed_routine_records = RoutineRecord.objects.filter(
        is_completed=True,
    )

    # 완료된 루틴 체크 건수
    total_activity_count = completed_routine_records.count()

    # 루틴을 한 번 이상 완료한 고유 사용자 수
    participating_user_count = (
        completed_routine_records
        .values("routine__user_id")
        .distinct()
        .count()
    )

    # EmotionTag 한 건당 반창고 한 개가 연결됨
    total_bandage_count = EmotionTag.objects.count()

    # -----------------------------------
    # 2. 이번 달·지난달 반창고 통계
    # -----------------------------------

    current_month_start = today.replace(day=1)

    previous_month_last_day = (
        current_month_start - timedelta(days=1)
    )

    previous_month_start = (
        previous_month_last_day.replace(day=1)
    )

    current_month_bandage_count = EmotionTag.objects.filter(
        date__gte=current_month_start,
        date__lte=today,
    ).count()

    previous_month_bandage_count = EmotionTag.objects.filter(
        date__gte=previous_month_start,
        date__lte=previous_month_last_day,
    ).count()

    # 일반적인 증감률:
    # (이번 달 - 지난달) / 지난달 * 100
    if previous_month_bandage_count == 0:
        if current_month_bandage_count > 0:
            change_rate = None
            change_rate_abs = None
            change_direction = "new"
        else:
            change_rate = 0
            change_rate_abs = 0
            change_direction = "same"
    else:
        change_rate = round(
            (
                current_month_bandage_count
                - previous_month_bandage_count
            )
            / previous_month_bandage_count
            * 100,
            1,
        )

        change_rate_abs = abs(change_rate)

        if change_rate > 0:
            change_direction = "increase"
        elif change_rate < 0:
            change_direction = "decrease"
        else:
            change_direction = "same"

    # -----------------------------------
    # 3. 최근 4주 주차별 반창고 통계
    # -----------------------------------

    weekly_labels = []
    weekly_counts = []
    chart_error = False

    try:
        # 이번 주 월요일
        current_week_start = (
            today - timedelta(days=today.weekday())
        )

        # 이번 주를 포함해 총 4주
        first_week_start = (
            current_week_start - timedelta(weeks=3)
        )

        for week_index in range(4):
            week_start = (
                first_week_start
                + timedelta(weeks=week_index)
            )

            week_end = week_start + timedelta(days=6)

            count = EmotionTag.objects.filter(
                date__gte=week_start,
                date__lte=week_end,
            ).count()

            weekly_labels.append(
                f"{week_start:%m/%d}~{week_end:%m/%d}"
            )
            weekly_counts.append(count)

    except Exception:
        # 요약 통계는 보여주되 그래프 영역만 숨김
        logger.exception(
            "관리자 통계 그래프 데이터를 계산하지 못했습니다."
        )
        chart_error = True
        weekly_labels = []
        weekly_counts = []

    # 기획 명세에 따라 누적 반창고 20개 미만이면
    # 그래프 대신 안내 문구 노출
    minimum_bandage_count = 20

    show_chart = (
        not chart_error
        and total_bandage_count >= minimum_bandage_count
    )

    context = {
        "total_user_count": total_user_count,
        "total_counseling_count": total_counseling_count,
        "total_activity_count": total_activity_count,
        "participating_user_count": participating_user_count,
        "total_bandage_count": total_bandage_count,

        "current_month_bandage_count": (
            current_month_bandage_count
        ),
        "previous_month_bandage_count": (
            previous_month_bandage_count
        ),

        "change_rate": change_rate,
        "change_rate_abs": change_rate_abs,
        "change_direction": change_direction,

        "weekly_labels": weekly_labels,
        "weekly_counts": weekly_counts,
        "chart_error": chart_error,
        "show_chart": show_chart,
        "minimum_bandage_count": minimum_bandage_count,
    }

    return render(
        request,
        "manager_dashboard/statistics.html",
        context,
    )