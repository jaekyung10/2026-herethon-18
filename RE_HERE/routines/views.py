from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from datetime import timedelta

from .forms import RoutineForm
from .models import (
    Bandage,
    Emotion,
    EmotionTag,
    Routine,
    RoutineRecord,
)
from .services import (
    get_routines_for_date,
    get_weekly_summary,
)

MAX_ROUTINE_COUNT = 10

# 루틴 목록
@login_required
def routine_list(request):
    today = timezone.localdate()

    routines = Routine.objects.filter(
        user=request.user,
        is_active=True,
    ).order_by("start_time")

    todo_routines = []
    completed_routines = []

    for routine in routines:
        record, _ = RoutineRecord.objects.get_or_create(
            routine=routine,
            date=today,
        )

        if record.is_completed:
            completed_routines.append(routine)
        else:
            todo_routines.append(routine)

    context = {
        "today": today,
        "todo_routines": todo_routines,
        "completed_routines": completed_routines,
    }

    return render(request, "routines/routine_list.html", context,)


# 루틴 생성
@login_required
def routine_create(request):
    current_count = Routine.objects.filter(
        user=request.user,
        is_active=True,
    ).count()

    if current_count >= MAX_ROUTINE_COUNT:
        return render(
            request,
            "routines/routine_form.html",
            {
                "form": RoutineForm(),
                "page_title": "루틴 추가",
                "error_message": (
                    f"루틴은 최대 {MAX_ROUTINE_COUNT}개까지 등록할 수 있습니다."
                ),
            },
        )

    if request.method == "POST":
        form = RoutineForm(request.POST)

        if form.is_valid():
            routine = form.save(commit=False)
            routine.user = request.user
            routine.order = current_count
            routine.save()

            return redirect("routines:routine_list")
    else:
        form = RoutineForm()

    return render(
        request,
        "routines/routine_create.html",
        {
            "form": form,
            "page_title": "루틴 추가",
        },
    )


# 루틴 수정
@login_required
def routine_update(request, routine_id):
    routine = get_object_or_404(
        Routine,
        id=routine_id,
        user=request.user,
        is_active=True,
    )

    if request.method == "POST":
        form = RoutineForm(
            request.POST,
            instance=routine,
        )

        if form.is_valid():
            form.save()
            return redirect("routines:routine_list")
    else:
        form = RoutineForm(instance=routine)

    return render(
        request,
        "routines/routine_create.html",
        {
            "form": form,
            "routine": routine,
            "page_title": "루틴 수정",
        },
    )


# 루틴 삭제 (비활성화하는 방식으로 변경)
@login_required
def routine_delete(request, routine_id):
    routine = get_object_or_404(
        Routine,
        id=routine_id,
        user=request.user,
        is_active=True,
    )

    if request.method == "POST":
        routine.is_active = False
        routine.ended_on = timezone.localdate()

        routine.save(
            update_fields=[
                "is_active",
                "ended_on",
            ]
        )

        return redirect("routines:routine_list")

    return render(
        request,
        "routines/routine_delete.html",
        {
            "routine": routine,
        },
    )



# 오늘 루틴 
@login_required
def routine_today(request):
    today = timezone.localdate()

    routines = get_routines_for_date(
        request.user,
        today,
    )

    todo_routines = []
    completed_routines = []

    for routine in routines:
        record, _ = RoutineRecord.objects.get_or_create(
            routine=routine,
            date=today,
        )

        item = {
            "routine": routine,
            "record": record,
        }

        if record.is_completed:
            completed_routines.append(item)
        else:
            todo_routines.append(item)

    context = {
        "today": today,
        "todo_routines": todo_routines,
        "completed_routines": completed_routines,
        "weekly_summary": get_weekly_summary(
            request.user,
            today,
        ),
    }

    return render(
        request,
        "routines/routine_today.html",
        context,
    )


@login_required
def emotion_tagging(request):
    today = timezone.localdate()

    # 오늘 날짜에 실제로 적용되는 루틴 조회
    routines = get_routines_for_date(
        request.user,
        today,
    )

    total_count = routines.count()

    completed_count = RoutineRecord.objects.filter(
        routine__in=routines,
        date=today,
        is_completed=True,
    ).count()

    if total_count == 0:
        achievement_rate = 0
    else:
        achievement_rate = int(
            completed_count / total_count * 100
        )

    # 루틴 달성률이 80% 미만이면 감정 태깅 불가능
    if achievement_rate < 80:
        return render(
            request,
            "routines/emotion_tagging.html",
            {
                "today": today,
                "achievement_rate": achievement_rate,
                "is_unlocked": False,
                "emotions": [],
                "selected_ids": [],
            },
        )

    # 오늘 이미 감정 태깅을 했다면 결과 화면으로 이동
    existing_tag = EmotionTag.objects.filter(
        user=request.user,
        date=today,
    ).first()

    if existing_tag:
        return redirect(
            "routines:emotion_result",
            emotion_tag_id=existing_tag.id,
        )

    emotions = Emotion.objects.filter(
        is_active=True,
    ).order_by(
        "order",
        "id",
    )

    if request.method == "POST":
        selected_ids = request.POST.getlist("emotions")

        if not selected_ids:
            messages.error(
                request,
                "감정을 최소 1개 이상 선택해 주세요.",
            )

            return render(
                request,
                "routines/emotion_tagging.html",
                {
                    "today": today,
                    "emotions": emotions,
                    "achievement_rate": achievement_rate,
                    "selected_ids": [],
                    "is_unlocked": True,
                },
            )

        selected_emotions = Emotion.objects.filter(
            id__in=selected_ids,
            is_active=True,
        )

        # 전달된 ID 중 존재하지 않는 감정이 있는지 확인
        if selected_emotions.count() != len(set(selected_ids)):
            messages.error(
                request,
                "올바르지 않은 감정이 포함되어 있습니다.",
            )
            return redirect("routines:emotion_tagging")

        # 선택한 감정 code를 정렬하여 반창고 조합 키 생성
        selected_codes = sorted(
            selected_emotions.values_list(
                "code",
                flat=True,
            )
        )

        combination_key = ",".join(selected_codes)

        bandage = Bandage.objects.filter(
            combination_key=combination_key,
            is_active=True,
        ).first()

        if bandage is None:
            messages.error(
                request,
                "선택한 감정 조합에 해당하는 반창고가 아직 없습니다.",
            )

            return render(
                request,
                "routines/emotion_tagging.html",
                {
                    "today": today,
                    "emotions": emotions,
                    "achievement_rate": achievement_rate,
                    "selected_ids": selected_ids,
                    "is_unlocked": True,
                },
            )

        emotion_tag = EmotionTag.objects.create(
            user=request.user,
            date=today,
            bandage=bandage,
        )

        emotion_tag.emotions.set(selected_emotions)

        return redirect(
            "routines:emotion_result",
            emotion_tag_id=emotion_tag.id,
        )

    context = {
        "today": today,
        "emotions": emotions,
        "achievement_rate": achievement_rate,
        "selected_ids": [],
        "is_unlocked": True,
    }

    return render(
        request,
        "routines/emotion_tagging.html",
        context,
    )


@login_required
def emotion_result(request, emotion_tag_id):
    emotion_tag = get_object_or_404(
        EmotionTag.objects.select_related(
            "bandage",
        ).prefetch_related(
            "emotions",
        ),
        id=emotion_tag_id,
        user=request.user,
    )

    context = {
        "emotion_tag": emotion_tag,
        "bandage": emotion_tag.bandage,
        "selected_emotions": emotion_tag.emotions.all(),
    }

    return render(
        request,
        "routines/emotion_result.html",
        context,
    )

@login_required
@require_POST
def routine_toggle(request, routine_id):
    today = timezone.localdate()

    routine = get_object_or_404(
        Routine,
        id=routine_id,
        user=request.user,
        is_active=True,
    )

    record, _ = RoutineRecord.objects.get_or_create(
        routine=routine,
        date=today,
    )

    record.is_completed = not record.is_completed
    record.save(update_fields=["is_completed"])

    return redirect("routines:routine_list")

@login_required
def weekly_bandage_collection(request):
    today = timezone.localdate()

    # 이번 주 월요일
    current_week_start = today - timedelta(
        days=today.weekday()
    )

    # 지난주 월요일 ~ 일요일
    previous_week_start = current_week_start - timedelta(days=7)
    previous_week_end = current_week_start - timedelta(days=1)

    emotion_tags = (
        EmotionTag.objects.filter(
            user=request.user,
            date__range=(
                previous_week_start,
                previous_week_end,
            ),
        )
        .select_related("bandage")
        .prefetch_related("emotions")
        .order_by("date")
    )

    context = {
        "week_start": previous_week_start,
        "week_end": previous_week_end,
        "emotion_tags": emotion_tags,
        "bandage_count": emotion_tags.count(),
    }

    return render(
        request,
        "routines/weekly_bandage_collection.html",
        context,
    )