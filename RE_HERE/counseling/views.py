from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import render, get_object_or_404, redirect
from datetime import datetime, time, timedelta
from django.db import IntegrityError
from django.utils import timezone

from .models import Counselor, CounselorCategory, CounselingReservation

#구현 1차 : 목록, 상세, 신청, 기록만 구현

#구현 2차 때 프로필 정렬 방식 세부 구현하

def counselor_list(request):
    sort = request.GET.get("sort", "name")
    category_id = request.GET.get("category")

    counselors = Counselor.objects.filter(is_active=True).select_related("category")
    categories = CounselorCategory.objects.filter(is_active=True)

    if category_id:
        counselors = counselors.filter(category_id=category_id)

    if sort == "popular":
        counselors = counselors.annotate(
            reservation_count=Count(
                "reservations",
                filter=~Q(reservations__status=CounselingReservation.ReservationStatus.CANCELED),
            )
        ).order_by("-reservation_count", "name", "id")
    else:
        counselors = counselors.order_by("name", "id")

    return render(
        request,
        "counseling/counselor_list.html",
        {
            "counselors": counselors,
            "categories": categories,
            "sort": sort,
            "selected_category_id": category_id,
        },
    )


def counselor_detail(request, counselor_id):
    counselor = get_object_or_404(
        Counselor,
        id=counselor_id,
        is_active=True,
    )

    return render(
        request,
        "counseling/counselor_detail.html",
        {
            "counselor": counselor,
        },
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

        if not applicant_name or not applicant_phone or not reservation_date or not reservation_hour:
            messages.error(request, "필수 항목을 모두 입력해주세요.")
            return redirect("counseling:counseling_apply", counselor_id=counselor.id)

        try:
            reservation_hour = int(reservation_hour)

            # 9시~17시 시작만 허용
            if reservation_hour < 9 or reservation_hour > 17:
                messages.error(request, "상담 시간은 09:00~18:00 사이에서 선택해주세요.")
                return redirect("counseling:counseling_apply", counselor_id=counselor.id)

            date_obj = datetime.strptime(reservation_date, "%Y-%m-%d").date()

            # 월요일=0, 일요일=6
            if date_obj.weekday() >= 5:
                messages.error(request, "상담은 월요일부터 금요일까지만 신청할 수 있습니다.")
                return redirect("counseling:counseling_apply", counselor_id=counselor.id)

            start_naive = datetime.combine(date_obj, time(reservation_hour, 0))
            start_at = timezone.make_aware(start_naive)
            end_at = start_at + timedelta(hours=1)

            # 이미 같은 상담사 + 같은 시간 예약이 있는지 확인
            is_reserved = CounselingReservation.objects.filter(
                counselor=counselor,
                start_at=start_at,
                end_at=end_at,
            ).exclude(
                status=CounselingReservation.ReservationStatus.CANCELED
            ).exists()

            if is_reserved:
                messages.error(request, "이미 예약된 시간입니다. 다른 시간을 선택해주세요.")
                return redirect("counseling:counseling_apply", counselor_id=counselor.id)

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

            messages.success(request, "상담 신청이 완료되었습니다.")
            return redirect("counseling:counseling_history")

        except IntegrityError:
            messages.error(request, "이미 예약된 시간입니다. 다른 시간을 선택해주세요.")

        except ValueError:
            messages.error(request, "상담 날짜 또는 시간이 올바르지 않습니다.")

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
        .select_related("counselor", "counselor__category")
        .order_by("-start_at")
    )

    return render(
        request,
        "counseling/counseling_history.html",
        {
            "reservations": reservations,
        },
    )
