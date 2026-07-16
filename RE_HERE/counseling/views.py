from datetime import datetime, time, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import (
    Counselor,
    CounselorCategory,
    CounselorFavorite,
    CounselorReport,
    CounselingReservation,
)


# 구현 1차: 목록, 상세, 신청, 기록
# 구현 2차: 찜 기능, 가장 빠른 상담 가능 시간순 정렬


def get_next_available_time(counselor, search_days=30):
    """
    상담사의 가장 빠른 예약 가능 시간을 반환한다.

    규칙:
    - 월요일~금요일
    - 09:00~18:00
    - 상담 시작 시간은 09시~17시
    - 상담 시간은 1시간
    - 취소되지 않은 예약 시간은 제외
    - 기본적으로 오늘부터 30일간 탐색
    """
    now = timezone.localtime()
    today = now.date()

    reserved_start_times = set(
        CounselingReservation.objects.filter(
            counselor=counselor,
            start_at__gte=now,
        )
        .exclude(
            status=CounselingReservation.ReservationStatus.CANCELED,
        )
        .values_list(
            "start_at",
            flat=True,
        )
    )

    for day_offset in range(search_days + 1):
        target_date = today + timedelta(days=day_offset)

        # 월요일=0, 일요일=6
        if target_date.weekday() >= 5:
            continue

        # 09시부터 17시까지 시작 가능
        for hour in range(9, 18):
            slot_naive = datetime.combine(
                target_date,
                time(hour, 0),
            )

            slot_start = timezone.make_aware(
                slot_naive,
                timezone.get_current_timezone(),
            )

            # 이미 지난 시간은 제외
            if slot_start <= now:
                continue

            if slot_start not in reserved_start_times:
                return slot_start

    return None


def available_sort_key(counselor):
    """
    가장 빠른 상담 가능 시간순 정렬 기준.

    예약 가능한 시간이 있는 상담사가 먼저 오고,
    시간이 같으면 이름순, id순으로 정렬한다.
    """
    if counselor.next_available_time is None:
        return (
            1,
            timezone.now(),
            counselor.name,
            counselor.id,
        )

    return (
        0,
        counselor.next_available_time,
        counselor.name,
        counselor.id,
    )


def counselor_list(request):
    sort = request.GET.get("sort", "name")
    category_id = request.GET.get("category")

    allowed_sorts = {
        "name",
        "popular",
        "available",
    }

    if sort not in allowed_sorts:
        sort = "name"

    counselors = Counselor.objects.filter(
        is_active=True,
    ).select_related("category")

    categories = CounselorCategory.objects.filter(
        is_active=True,
    )

    if category_id:
        counselors = counselors.filter(
            category_id=category_id,
        )

    if sort == "popular":
        counselors = counselors.annotate(
            reservation_count=Count(
                "reservations",
                filter=~Q(
                    reservations__status=(
                        CounselingReservation.ReservationStatus.CANCELED
                    ),
                ),
            )
        ).order_by(
            "-reservation_count",
            "name",
            "id",
        )

    elif sort == "available":
        counselor_list_data = list(counselors)

        for counselor in counselor_list_data:
            counselor.next_available_time = get_next_available_time(
                counselor,
            )

        counselor_list_data.sort(
            key=available_sort_key,
        )

        counselors = counselor_list_data

    else:
        counselors = counselors.order_by(
            "name",
            "id",
        )

    favorite_counselor_ids = set()

    if request.user.is_authenticated:
        favorite_counselor_ids = set(
            CounselorFavorite.objects.filter(
                user=request.user,
            ).values_list(
                "counselor_id",
                flat=True,
            )
        )

    return render(
        request,
        "counseling/counselor_list.html",
        {
            "counselors": counselors,
            "categories": categories,
            "sort": sort,
            "selected_category_id": category_id,
            "favorite_counselor_ids": favorite_counselor_ids,
        },
    )


def counselor_detail(request, counselor_id):
    counselor = get_object_or_404(
        Counselor.objects.select_related("category"),
        id=counselor_id,
        is_active=True,
    )

    # 현재 시점으로부터 최근 90일
    now = timezone.now()
    three_months_ago = now - timedelta(days=90)

    # 최근 90일 이내에 실제로 완료된 상담 건수
    recent_counseling_count = (
        CounselingReservation.objects
        .filter(
            counselor=counselor,
            status=(
                CounselingReservation
                .ReservationStatus
                .COMPLETED
            ),
            start_at__gte=three_months_ago,
            start_at__lte=now,
        )
        .count()
    )

    is_favorited = False
    has_pending_report = False

    if request.user.is_authenticated:
        is_favorited = CounselorFavorite.objects.filter(
            user=request.user,
            counselor=counselor,
        ).exists()

        has_pending_report = CounselorReport.objects.filter(
            reporter=request.user,
            counselor=counselor,
            status=CounselorReport.ReportStatus.PENDING,
        ).exists()

    return render(
        request,
        "counseling/counselor_detail.html",
        {
            "counselor": counselor,
            "recent_counseling_count": recent_counseling_count,
            "is_favorited": is_favorited,
            "has_pending_report": has_pending_report,
            "report_reason_choices": (
                CounselorReport.ReportReason.choices
            ),
        },
    )

@login_required
@require_POST
def report_counselor(request, counselor_id):
    """
    로그인한 사용자가 상담사를 신고한다.

    신고 접수만 수행하며,
    상담사 프로필 비공개 처리는 관리자 대시보드에서 수행한다.
    """
    counselor = get_object_or_404(
        Counselor,
        id=counselor_id,
        is_active=True,
    )

    reason = request.POST.get("reason", "").strip()
    detail = request.POST.get("detail", "").strip()

    valid_reasons = {
        value
        for value, label
        in CounselorReport.ReportReason.choices
    }

    # 존재하지 않는 신고 사유값 차단
    if reason not in valid_reasons:
        messages.error(
            request,
            "신고 사유를 선택해주세요.",
        )
        return redirect(
            "counseling:counselor_detail",
            counselor_id=counselor.id,
        )

    # 기타 선택 시 상세 사유 필수
    if (
        reason == CounselorReport.ReportReason.OTHER
        and not detail
    ):
        messages.error(
            request,
            "기타 신고 사유를 입력해주세요.",
        )
        return redirect(
            "counseling:counselor_detail",
            counselor_id=counselor.id,
        )

    if len(detail) > 1000:
        messages.error(
            request,
            "상세 신고 내용은 1,000자 이하로 입력해주세요.",
        )
        return redirect(
            "counseling:counselor_detail",
            counselor_id=counselor.id,
        )

    # 사용자에게 빠르게 안내하기 위한 사전 중복 검사
    has_pending_report = CounselorReport.objects.filter(
        reporter=request.user,
        counselor=counselor,
        status=CounselorReport.ReportStatus.PENDING,
    ).exists()

    if has_pending_report:
        messages.info(
            request,
            "이미 처리 대기 중인 신고가 있습니다.",
        )
        return redirect(
            "counseling:counselor_detail",
            counselor_id=counselor.id,
        )

    try:
        CounselorReport.objects.create(
            reporter=request.user,
            counselor=counselor,
            reason=reason,
            detail=detail,
        )

    except IntegrityError:
        # 거의 동시에 두 번 제출되는 경우 등
        # DB 제약조건에서 중복 신고가 막힌 경우
        messages.info(
            request,
            "이미 처리 대기 중인 신고가 있습니다.",
        )
        return redirect(
            "counseling:counselor_detail",
            counselor_id=counselor.id,
        )

    messages.success(
        request,
        "신고가 정상적으로 접수되었습니다.",
    )

    return redirect(
        "counseling:counselor_detail",
        counselor_id=counselor.id,
    )

@login_required
@require_POST
def toggle_counselor_favorite(request, counselor_id):
    counselor = get_object_or_404(
        Counselor,
        id=counselor_id,
        is_active=True,
    )

    favorite, created = CounselorFavorite.objects.get_or_create(
        user=request.user,
        counselor=counselor,
    )

    if created:
        messages.success(
            request,
            f"{counselor.name} 상담사를 찜했습니다.",
        )
    else:
        favorite.delete()
        messages.success(
            request,
            f"{counselor.name} 상담사 찜을 해제했습니다.",
        )

    next_url = request.POST.get("next")

    if next_url:
        return redirect(next_url)

    return redirect(
        "counseling:counselor_list",
    )


@login_required
def counseling_apply(request, counselor_id):
    counselor = get_object_or_404(
        Counselor,
        id=counselor_id,
        is_active=True,
    )

    if request.method == "POST":
        applicant_name = request.POST.get("applicant_name")
        applicant_phone = request.POST.get("applicant_phone")
        reservation_mode = request.POST.get("reservation_mode")
        reservation_date = request.POST.get("reservation_date")
        reservation_hour = request.POST.get("reservation_hour")
        message = request.POST.get("message", "")

        if (
            not applicant_name
            or not applicant_phone
            or not reservation_date
            or not reservation_hour
        ):
            messages.error(
                request,
                "필수 항목을 모두 입력해주세요.",
            )
            return redirect(
                "counseling:counseling_apply",
                counselor_id=counselor.id,
            )

        try:
            reservation_hour = int(reservation_hour)

            # 9시~17시 시작만 허용
            if reservation_hour < 9 or reservation_hour > 17:
                messages.error(
                    request,
                    "상담 시간은 09:00~18:00 사이에서 선택해주세요.",
                )
                return redirect(
                    "counseling:counseling_apply",
                    counselor_id=counselor.id,
                )

            date_obj = datetime.strptime(
                reservation_date,
                "%Y-%m-%d",
            ).date()

            # 월요일=0, 일요일=6
            if date_obj.weekday() >= 5:
                messages.error(
                    request,
                    "상담은 월요일부터 금요일까지만 신청할 수 있습니다.",
                )
                return redirect(
                    "counseling:counseling_apply",
                    counselor_id=counselor.id,
                )

            start_naive = datetime.combine(
                date_obj,
                time(reservation_hour, 0),
            )

            start_at = timezone.make_aware(
                start_naive,
                timezone.get_current_timezone(),
            )

            end_at = start_at + timedelta(hours=1)

            # 과거 날짜 또는 이미 지난 시간 차단
            if start_at <= timezone.now():
                messages.error(
                    request,
                    "이미 지난 시간에는 상담을 신청할 수 없습니다.",
                )
                return redirect(
                    "counseling:counseling_apply",
                    counselor_id=counselor.id,
                )

            # 이미 같은 상담사 + 같은 시간 예약이 있는지 확인
            is_reserved = (
                CounselingReservation.objects.filter(
                    counselor=counselor,
                    start_at=start_at,
                    end_at=end_at,
                )
                .exclude(
                    status=(
                        CounselingReservation.ReservationStatus.CANCELED
                    ),
                )
                .exists()
            )

            if is_reserved:
                messages.error(
                    request,
                    "이미 예약된 시간입니다. 다른 시간을 선택해주세요.",
                )
                return redirect(
                    "counseling:counseling_apply",
                    counselor_id=counselor.id,
                )

            CounselingReservation.objects.create(
                user=request.user,
                counselor=counselor,
                applicant_name=applicant_name,
                applicant_phone=applicant_phone,
                reservation_mode=reservation_mode,
                start_at=start_at,
                end_at=end_at,
                message=message,
            )

            messages.success(
                request,
                "상담 신청이 완료되었습니다.",
            )

            return redirect(
                "counseling:counseling_history",
            )

        except IntegrityError:
            messages.error(
                request,
                "이미 예약된 시간입니다. 다른 시간을 선택해주세요.",
            )

        except ValueError:
            messages.error(
                request,
                "상담 날짜 또는 시간이 올바르지 않습니다.",
            )

    return render(
        request,
        "counseling/counseling_apply.html",
        {
            "counselor": counselor,
        },
    )


@login_required
def counseling_history(request):
    reservations = (
        CounselingReservation.objects
        .filter(user=request.user)
        .select_related(
            "counselor",
            "counselor__category",
        )
        .order_by("-start_at")
    )

    return render(
        request,
        "counseling/counseling_history.html",
        {
            "reservations": reservations,
        },
    )