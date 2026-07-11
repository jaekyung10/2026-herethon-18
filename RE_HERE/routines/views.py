from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import RoutineForm
from .models import Routine


MAX_ROUTINE_COUNT = 10


# 루틴 목록 조회
@login_required
def routine_list(request):
    routines = Routine.objects.filter(
        user=request.user,
        is_active=True,
    )

    return render(
        request,
        "routines/routine_list.html",
        {
            "routines": routines,
            "routine_count": routines.count(),
            "max_routine_count": MAX_ROUTINE_COUNT,
        },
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
        "routines/routine_form.html",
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
        "routines/routine_confirm_delete.html",
        {
            "routine": routine,
        },
    )
