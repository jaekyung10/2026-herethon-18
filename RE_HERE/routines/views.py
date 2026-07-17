from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from datetime import timedelta, date
from django.utils import timezone

from collections import Counter
from .forms import RoutineForm
from .models import (Bandage, Emotion, EmotionTag, Routine, RoutineRecord, WeeklyBox)
from .services import (get_routines_for_date, get_weekly_summary, get_or_create_weekly_box, 
                       get_today, get_recent_weekly_boxes, get_day_completion_status)

MAX_ROUTINE_COUNT = 10

# 루틴 목록
@login_required
def routine_list(request):
    today = get_today()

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
    "is_edit_mode": request.GET.get("mode") == "edit",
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
    date_param = request.GET.get("date")

    if date_param:
        try:
            selected_date = date.fromisoformat(date_param)
        except ValueError:
            selected_date = get_today()
    else:
        selected_date = get_today()

    previous_date = selected_date - timedelta(days=1)
    next_date = selected_date + timedelta(days=1)

    routines = get_routines_for_date(
        request.user,
        selected_date,
    )

    todo_routines = []
    completed_routines = []

    for routine in routines:
        record, _ = RoutineRecord.objects.get_or_create(
            routine=routine,
            date=selected_date,
        )

        item = {
            "routine": routine,
            "record": record,
        }

        if record.is_completed:
            completed_routines.append(item)
        else:
            todo_routines.append(item)



    total_count = len(todo_routines) + len(completed_routines)

    if total_count == 0:
        achievement_rate = 0
    else:
        achievement_rate = int(
            len(completed_routines) / total_count * 100
        )

    day_summaries = []

    for offset in range(-2, 1):
        target_day = selected_date + timedelta(days=offset)

        completion = get_day_completion_status(request.user, target_day)
        day_total = completion["total_count"]

        day_rate = (
            int(completion["completed_count"] / day_total * 100)
            if day_total else 0
        )

        day_summaries.append({
            "date": target_day,
            "achievement_rate": day_rate,
            "is_selected": target_day == selected_date,
        })

    context = {
        "today": get_today(),
        "selected_date": selected_date,
        "previous_date": previous_date,
        "next_date": next_date,
        "achievement_rate": achievement_rate,
        "todo_routines": todo_routines,
        "completed_routines": completed_routines,
        "weekly_summary": get_weekly_summary(
            request.user,
            selected_date,
        ),
        "day_summaries": day_summaries,
    }

    return render(
        request,
        "routines/routine_today.html",
        context,
    )



@login_required
def emotion_tagging(request):
    today = get_today()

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

        # 이번 주(오늘 포함 최근 7일) 가장 많이 선택된 감정이
        # '특별 반창고' 트리거 감정과 같으면 오늘 반창고를 덮어씀
        week_tags = EmotionTag.objects.filter(
            user=request.user,
            date__range=(today - timedelta(days=6), today),
        ).prefetch_related("emotions")

        emotion_counter = Counter(
            emotion.code
            for tag in week_tags
            for emotion in tag.emotions.all()
        )

        if emotion_counter:
            dominant_code = emotion_counter.most_common(1)[0][0]

            special_bandage = Bandage.objects.filter(
                is_weekly_special=True,
                weekly_trigger_emotion__code=dominant_code,
                is_active=True,
            ).first()

            if special_bandage:
                emotion_tag.bandage = special_bandage
                emotion_tag.save(update_fields=["bandage"])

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
        "is_sunday": emotion_tag.date.weekday() == 6,
    }

    return render(
        request,
        "routines/emotion_result.html",
        context,
    )

@login_required
@require_POST
def routine_toggle(request, routine_id):
    today = get_today()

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
    today = get_today()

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
        "collected_date": previous_week_end,
    }

    return render(
        request,
        "routines/weekly_bandage_collection.html",
        context,
    )


@login_required
def weekly_box_intro(request):
    """5번 화면: 일요일 완료 안내 스플래시"""
    today = get_today()

    #관리자 제외 일요일에만 접근 가능
    if today.weekday() != 6 and not request.user.is_superuser:
        return redirect("routines:routine_list")

    return render(
        request,
        "routines/weekly_box_intro.html",
        {"today": today},
    )


@login_required
def weekly_box_loading(request):
    """6번 화면: 상자 포장 연출, 몇 초 후 자동으로 결과 화면 이동"""
    today = get_today()

    if today.weekday() != 6 and not request.user.is_superuser:
        return redirect("routines:routine_list")

    # 이 시점에 이번 주 상자를 실제로 확정(조회 또는 생성)
    get_or_create_weekly_box(request.user, today)

    return render(request, "routines/weekly_box_loading.html")


@login_required
def weekly_box_result(request):
    """7번 화면: 이번 주 상자 결과 (+ 지난 주간 탭으로 과거 상자 조회)"""
    today = get_today()
    current_week_start = today - timedelta(days=today.weekday())

    # ?week=YYYY-MM-DD 로 과거 주를 선택할 수 있음. 없으면 이번 주.
    selected_week_param = request.GET.get("week")

    if selected_week_param:
        try:
            selected_week_start = date.fromisoformat(selected_week_param)
        except ValueError:
            selected_week_start = current_week_start
    else:
        selected_week_start = current_week_start

    selected_box = get_object_or_404(
        WeeklyBox,
        user=request.user,
        week_start=selected_week_start,
    )

    recent_boxes = get_recent_weekly_boxes(request.user, today)

    return render(
        request,
        "routines/weekly_box_result.html",
        {
            "today": today,
            "week_start": current_week_start,
            "selected_box": selected_box,
            "selected_week_start": selected_week_start,
            "recent_boxes": recent_boxes,
        },
    )
