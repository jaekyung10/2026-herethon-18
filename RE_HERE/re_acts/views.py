from datetime import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import ReActActivity, ReActApplication, ReActFavorite


def activity_list(request):
    """
    활동 페이지 - 1, 2
    - 활동 공고 목록
    - 카테고리 필터링
    - 빠른 활동순 정렬
    - 찜 여부 표시
    """
    today = timezone.localdate()
    selected_category = request.GET.get("category", "all")

    activities = ReActActivity.objects.filter(
        is_active=True,
        recruit_end_date__gte=today,
    )

    if selected_category != "all":
        activities = activities.filter(
            category=selected_category,
        )

    # 신청 취소 상태를 제외한 신청 건을 참여 인원으로 계산
    activities = activities.annotate(
        applied_count=Count(
            "applications",
            filter=~Q(
                applications__status=(
                    ReActApplication.Status.CANCELED
                ),
            ),
        )
    ).order_by(
        "activity_start_date",
        "recruit_end_date",
        "id",
    )

    favorite_activity_ids = set()

    if request.user.is_authenticated:
        favorite_activity_ids = set(
            ReActFavorite.objects.filter(
                user=request.user,
            ).values_list(
                "activity_id",
                flat=True,
            )
        )

    categories = [
        ("all", "전체"),
    ] + list(
        ReActActivity.Category.choices
    )

    context = {
        "activities": activities,
        "categories": categories,
        "selected_category": selected_category,
        "favorite_activity_ids": favorite_activity_ids,
    }

    return render(
        request,
        "re_acts/activity_list.html",
        context,
    )


def activity_detail(request, activity_id):
    """
    활동 페이지 - 3
    - 공고 상세보기
    - 신청 여부 확인
    - 찜 여부 확인
    """
    activity = get_object_or_404(
        ReActActivity,
        id=activity_id,
        is_active=True,
    )

    has_applied = False
    is_favorited = False

    if request.user.is_authenticated:
        # 신청 완료, 활동 승인, 활동 완료 상태라면
        # 이미 신청한 활동으로 처리
        has_applied = (
            ReActApplication.objects.filter(
                user=request.user,
                activity=activity,
            )
            .exclude(
                status=ReActApplication.Status.CANCELED,
            )
            .exists()
        )

        is_favorited = ReActFavorite.objects.filter(
            user=request.user,
            activity=activity,
        ).exists()

    # 신청 취소를 제외한 모든 신청 건을 인원에 포함
    applied_count = activity.applications.exclude(
        status=ReActApplication.Status.CANCELED,
    ).count()

    context = {
        "activity": activity,
        "has_applied": has_applied,
        "is_favorited": is_favorited,
        "applied_count": applied_count,
    }

    return render(
        request,
        "re_acts/activity_detail.html",
        context,
    )


@login_required
def activity_apply(request, activity_id):
    """
    활동 페이지 - 4
    - 공고 신청 페이지
    - 희망 활동 날짜, 이름, 전화번호 입력
    """
    activity = get_object_or_404(
        ReActActivity,
        id=activity_id,
        is_active=True,
    )

    today = timezone.localdate()

    if request.method == "POST":
        preferred_date_value = request.POST.get(
            "preferred_date"
        )
        name = request.POST.get(
            "name",
            "",
        ).strip()
        phone = request.POST.get(
            "phone",
            "",
        ).strip()

        if (
            not preferred_date_value
            or not name
            or not phone
        ):
            messages.error(
                request,
                "희망 활동 날짜, 이름, 전화번호를 모두 입력해주세요.",
            )
            return redirect(
                "re_acts:activity_apply",
                activity_id=activity.id,
            )

        try:
            preferred_date = datetime.strptime(
                preferred_date_value,
                "%Y-%m-%d",
            ).date()

        except ValueError:
            messages.error(
                request,
                "올바른 날짜 형식이 아닙니다.",
            )
            return redirect(
                "re_acts:activity_apply",
                activity_id=activity.id,
            )

        if not (
            activity.recruit_start_date
            <= today
            <= activity.recruit_end_date
        ):
            messages.error(
                request,
                "현재 모집 기간이 아닙니다.",
            )
            return redirect(
                "re_acts:activity_detail",
                activity_id=activity.id,
            )

        if not (
            activity.activity_start_date
            <= preferred_date
            <= activity.activity_end_date
        ):
            messages.error(
                request,
                "희망 활동 날짜는 활동 기간 안에서 선택해주세요.",
            )
            return redirect(
                "re_acts:activity_apply",
                activity_id=activity.id,
            )

        # 신청 완료, 활동 승인, 활동 완료 상태는
        # 모두 모집 인원에 포함
        applied_count = activity.applications.exclude(
            status=ReActApplication.Status.CANCELED,
        ).count()

        if applied_count >= activity.capacity:
            messages.error(
                request,
                "모집 인원이 마감되었습니다.",
            )
            return redirect(
                "re_acts:activity_detail",
                activity_id=activity.id,
            )

        existing_application = (
            ReActApplication.objects.filter(
                user=request.user,
                activity=activity,
            ).first()
        )

        if existing_application:
            # 신청 취소 상태에서만 재신청 가능
            if (
                existing_application.status
                != ReActApplication.Status.CANCELED
            ):
                messages.error(
                    request,
                    "이미 신청한 활동입니다.",
                )
                return redirect(
                    "re_acts:activity_detail",
                    activity_id=activity.id,
                )

            existing_application.preferred_date = (
                preferred_date
            )
            existing_application.name = name
            existing_application.phone = phone
            existing_application.status = (
                ReActApplication.Status.APPLIED
            )

            existing_application.save(
                update_fields=[
                    "preferred_date",
                    "name",
                    "phone",
                    "status",
                    "updated_at",
                ]
            )

            messages.success(
                request,
                "활동 신청이 완료되었습니다.",
            )
            return redirect(
                "re_acts:my_activities",
            )

        ReActApplication.objects.create(
            user=request.user,
            activity=activity,
            preferred_date=preferred_date,
            name=name,
            phone=phone,
            status=ReActApplication.Status.APPLIED,
        )

        messages.success(
            request,
            "활동 신청이 완료되었습니다.",
        )
        return redirect(
            "re_acts:my_activities",
        )

    context = {
        "activity": activity,
    }

    return render(
        request,
        "re_acts/activity_apply.html",
        context,
    )


@login_required
def my_activities(request):
    """
    활동 페이지 - 5
    - 내 활동 모아보기
    - 현재 로그인한 사용자의 신청 내역 조회
    """
    applications = (
        ReActApplication.objects.filter(
            user=request.user,
        )
        .select_related(
            "activity",
        )
        .order_by(
            "-created_at",
        )
    )

    context = {
        "applications": applications,
    }

    return render(
        request,
        "re_acts/my_activities.html",
        context,
    )


@login_required
@require_POST
def toggle_favorite(request, activity_id):
    activity = get_object_or_404(
        ReActActivity,
        id=activity_id,
        is_active=True,
    )

    favorite = ReActFavorite.objects.filter(
        user=request.user,
        activity=activity,
    ).first()

    if favorite:
        favorite.delete()

    else:
        ReActFavorite.objects.create(
            user=request.user,
            activity=activity,
        )

    return redirect(
        request.POST.get(
            "next",
            "re_acts:activity_list",
        )
    )