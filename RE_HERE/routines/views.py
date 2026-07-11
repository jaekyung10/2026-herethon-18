from datetime import timedelta
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import RoutineForm
from .models import Routine, RoutineRecord
from django.utils import timezone
from .services import get_weekly_summary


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

    return render(
        request,
        "routines/routine_list.html",
        context,
    )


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
        "routines/routine_form.html",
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