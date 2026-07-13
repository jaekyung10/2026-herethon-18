from datetime import timedelta
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import RoutineForm
from .models import Routine, RoutineRecord, Emotion, Bandage, EmotionTag
from django.utils import timezone
from .services import get_weekly_summary
from django.contrib import messages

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


# 루틴 삭제
@login_required
def routine_delete(request, routine_id):
    routine = get_object_or_404(
        Routine,
        id=routine_id,
        user=request.user,
        is_active=True,
    )

    if request.method == "POST":
        routine.delete()
        return redirect("routines:routine_list")

    return render(
        request,
        "routines/routine_delete.html",
        {
            "routine": routine,
        },
    )


#하루 달성 상태
def get_day_status(user, target_date):
    routines = Routine.objects.filter(
        user=user,
        is_active=True,
        created_at__date__lte=target_date,
    )

    total_count = routines.count()

    if total_count == 0:
        return {
            "status": "empty",
            "total_count": 0,
            "completed_count": 0,
        }

    completed_count = RoutineRecord.objects.filter(
        routine__in=routines,
        date=target_date,
        is_completed=True,
    ).count()

    if completed_count == total_count:
        status = "completed"
    elif target_date < timezone.localdate():
        status = "incomplete"
    else:
        status = "pending"

    return {
        "status": status,
        "total_count": total_count,
        "completed_count": completed_count,
    }

# 오늘 루틴 
@login_required
def routine_today(request):
    today = timezone.localdate()

    routines = Routine.objects.filter(
        user=request.user,
        created_at__date__lte=today,
    ).order_by("start_time")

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

    return render(request, "routines/routine_today.html", context,)


@login_required
def emotion_tagging(request):
    today = timezone.localdate()

    # 오늘 적용되는 활성 루틴
    routines = Routine.objects.filter(
        user=request.user,
        is_active=True,
        created_at__date__lte=today,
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
        messages.error(
            request,
            "루틴 달성률이 80% 이상일 때 감정을 기록할 수 있어요.",
        )
        return redirect("routines:routine_today")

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

    emotions = Emotion.objects.filter(is_active=True,).order_by("order", "id")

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

        # 선택된 감정 code를 정렬해서 조합 키 생성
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
    }

    return render(request, "routines/emotion_tagging.html", context,)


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