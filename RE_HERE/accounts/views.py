from django.shortcuts import render, redirect
from django.contrib.auth import authenticate
from django.contrib.auth import login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone
from django.http import JsonResponse
from datetime import timedelta

from collections import Counter
from .forms import SignUpForm, LoginForm
from .models import UserProfile
from counseling.models import CounselorFavorite
from re_acts.models import ReActFavorite
from routines.models import Routine, RoutineTemplate
from routines.services import get_today



def index(request):
    return render(request, "accounts/index.html")

def check_phone_duplicate(request):
    """
    GET /accounts/check-phone/?phone_number=01012345678
    전화번호 중복 여부만 확인해서 JSON으로 반환.
    """
    phone_number = request.GET.get("phone_number", "").strip()

    if not phone_number:
        return JsonResponse(
            {"error": "전화번호를 입력해 주세요."},
            status=400,
        )

    is_duplicate = UserProfile.objects.filter(
        phone_number=phone_number
    ).exists()

    return JsonResponse({"is_duplicate": is_duplicate})

# 회원가입
def signup(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)

        if form.is_valid():
            phone_number = form.cleaned_data["phone_number"]
            password = form.cleaned_data["password"]
            username = form.cleaned_data["username"]

            if User.objects.filter(username=username).exists():
                form.add_error(
                    "username",
                    "이미 사용 중인 아이디입니다.",
                )

            elif UserProfile.objects.filter(
                phone_number=phone_number
            ).exists():
                form.add_error(
                    "phone_number",
                    "이미 가입된 전화번호입니다.",
                )

            else:
                with transaction.atomic():
                    user = User.objects.create_user(
                        username=username,
                        password=password,
                    )

                    UserProfile.objects.create(
                        user=user,
                        phone_number=phone_number,
                    )

                # 회원 생성에 성공한 경우에만 세션 저장 및 온보딩 이동
                request.session["onboarding_user_id"] = user.id
                return redirect("accounts:onboarding1")

    else:
        form = SignUpForm()

    return render(
        request,
        "accounts/signup.html",
        {"form": form},
    )


#사용자 유형 분류
def get_onboarding_user(request):
    user_id = request.session.get("onboarding_user_id")

    if not user_id:
        return None

    return User.objects.filter(id=user_id).first()


ANSWER_INDEX_TO_MIND_TYPE = {
    1: "green",
    2: "sky",
    3: "wind",
    4: "sun",
}

def determine_mind_type(profile):
    answers = [profile.question1, profile.question2, profile.question3]
    counter = Counter(answers)

    max_count = max(counter.values())
    candidates = sorted(
        answer for answer, count in counter.items() if count == max_count
    )
    chosen_answer = candidates[0]

    return ANSWER_INDEX_TO_MIND_TYPE[chosen_answer]

# 온보딩 1
def onboarding1(request):
    user = get_onboarding_user(request)

    if user is None:
        return redirect("accounts:signup")

    profile = UserProfile.objects.get(user=user)

    if request.method == "POST":
        answer = request.POST.get("answer")

        if answer in {"1", "2", "3", "4"}:
            profile.question1 = int(answer)
            profile.save()

            return redirect("accounts:onboarding2")

        return render(
            request,
            "accounts/onboarding1.html",
            {
                "error_message": "선택지를 하나 선택해 주세요.",
                "selected_answer": profile.question1,
            },
        )

    return render(
        request,
        "accounts/onboarding1.html",
        {
            "selected_answer": profile.question1,
        },
    )


# 온보딩 2
def onboarding2(request):
    user = get_onboarding_user(request)

    if user is None:
        return redirect("accounts:signup")

    profile = UserProfile.objects.get(user=user)

    if profile.question1 is None:
        return redirect("accounts:onboarding1")

    if request.method == "POST":
        answer = request.POST.get("answer")

        if answer in {"1", "2", "3", "4"}:
            profile.question2 = int(answer)
            profile.save()

            return redirect("accounts:onboarding3")

        return render(
            request,
            "accounts/onboarding2.html",
            {
                "error_message": "선택지를 하나 선택해 주세요.",
                "selected_answer": profile.question2,
            },
        )

    return render(
        request,
        "accounts/onboarding2.html",
        {
            "selected_answer": profile.question2,
        },
    )


# 온보딩 3
def onboarding3(request):
    user = get_onboarding_user(request)

    if user is None:
        return redirect("accounts:signup")

    profile = UserProfile.objects.get(user=user)

    if profile.question1 is None:
        return redirect("accounts:onboarding1")

    if profile.question2 is None:
        return redirect("accounts:onboarding2")

    if request.method == "POST":
        answer = request.POST.get("answer")

        if answer in {"1", "2", "3", "4"}:
            profile.question3 = int(answer)
            profile.is_onboarding_completed = True
            profile.mind_type = determine_mind_type(profile)
            profile.save()

            return redirect("accounts:signup_complete")

        return render(
            request,
            "accounts/onboarding3.html",
            {
                "error_message": "선택지를 하나 선택해 주세요.",
                "selected_answer": profile.question3,
            },
        )
    return render(
        request,
        "accounts/onboarding3.html",
        {
            "selected_answer": profile.question3,
        },
    )

    
# 마음 유형 공개
def mind_type_reveal(request):
    user = get_onboarding_user(request)

    if user is None:
        return redirect("accounts:signup")

    profile = UserProfile.objects.get(user=user)

    if not profile.mind_type:
        return redirect("accounts:onboarding3")

    # 온보딩-7: 1.4초 후 화면에서 자동으로 POST 제출 -> 추천 루틴 세팅(온보딩-8)으로 이동
    if request.method == "POST":
        return redirect("accounts:routine_setup")

    return render(
        request,
        "accounts/mind_type_reveal.html",
        {
            "username": user.username,
            "mind_type_label": profile.get_mind_type_display(),
        },
    )



# 유형별 기본 루틴 세팅
def routine_setup(request):
    user = get_onboarding_user(request)

    if user is None:
        return redirect("accounts:signup")

    profile = UserProfile.objects.get(user=user)

    if not profile.mind_type:
        return redirect("accounts:onboarding3")
    
    templates = RoutineTemplate.objects.filter(
                mind_type=profile.mind_type,
                is_active=True,
            ).order_by("order")
    
    if request.method == "POST":
        # 이미 루틴이 생성된 적 없다면, 유형별 기본 루틴을 그대로 복사해서 만들어준다
        if not Routine.objects.filter(user=user).exists():
            for index, template in enumerate(templates):
                routine = Routine.objects.create(
                user=user,
                title=template.title,
                start_time=template.start_time,
                end_time=template.end_time,
                order=index,
            )

                Routine.objects.filter(id=routine.id).update(
                    created_at=timezone.now() - timedelta(days=10)
                )
                

        request.session.pop("onboarding_user_id", None)
        return redirect("accounts:index")

    return render(
        request,
        "accounts/routine_setup.html",
        {
            "username": user.username,
            "mind_type_label": profile.get_mind_type_display(),
            "templates": templates,
        },
    )



# 회원가입 및 온보딩 완료 후
def signup_complete(request):
    user = get_onboarding_user(request)

    if user is None:
        return redirect("accounts:signup")

    profile, _ = UserProfile.objects.get_or_create(user=user)

    if profile.question1 is None:
        return redirect("accounts:onboarding1")

    if profile.question2 is None:
        return redirect("accounts:onboarding2")

    if (
        profile.question3 is None
        or not profile.is_onboarding_completed
    ):
        return redirect("accounts:onboarding3")

    if request.method == "POST":
        return redirect("accounts:mind_type_reveal")
    
    return render(
        request,
        "accounts/signup_complete.html",
    )


# 로그인
def login_view(request):
    if request.method == "POST":
        form = LoginForm(request.POST)

        if form.is_valid():
            phone_number = form.cleaned_data["phone_number"]
            password = form.cleaned_data["password"]

            try:
                profile = UserProfile.objects.get(
                    phone_number=phone_number
                )

            except UserProfile.DoesNotExist:
                form.add_error(
                    None,
                    "전화번호 또는 비밀번호가 올바르지 않습니다.",
                )

            else:
                user = authenticate(
                    request,
                    username=profile.user.username,
                    password=password,
                )

                if user is not None:
                    auth_login(request, user)
                    return redirect("dashboard:dashboard")

                form.add_error(
                    None,
                    "전화번호 또는 비밀번호가 올바르지 않습니다.",
                )

    else:
        form = LoginForm()

    return render(
        request,
        "accounts/login.html",
        {
            "form": form,
        },
    )


@login_required
def logout_view(request):
    auth_logout(request)
    return redirect("accounts:login")


@login_required
def mypage(request):
    """
    마이페이지 메인
    """

    user = request.user

    # 가입 당일을 1일째로 계산
    joined_date = timezone.localtime(
        user.date_joined
    ).date()

    today = get_today()

    usage_days = (
        today - joined_date
    ).days + 1

    display_name = (
        user.get_full_name()
        or getattr(user, "name", "")
        or user.username
    )

    context = {
        "display_name": display_name,
        "usage_days": usage_days,
    }

    return render(
        request,
        "accounts/mypage.html",
        context,
    )


@login_required
def favorite_activity_list(request):
    """
    현재 사용자가 찜한 연대활동 목록
    """

    favorites = (
        ReActFavorite.objects
        .filter(user=request.user)
        .select_related("activity")
        .order_by("-created_at")
    )

    context = {
        "favorites": favorites,
    }

    return render(
        request,
        "accounts/favorite_activities.html",
        context,
    )


@login_required
def favorite_counselor_list(request):
    """
    현재 사용자가 찜한 상담사 목록
    """

    favorites = (
        CounselorFavorite.objects
        .filter(user=request.user)
        .select_related("counselor")
        .order_by("-created_at")
    )

    context = {
        "favorites": favorites,
    }

    return render(
        request,
        "accounts/favorite_counselors.html",
        context,
    )


@login_required
def support_guide(request):
    """
    상담소 및 지원기관 안내
    """

    return render(
        request,
        "accounts/support_guide.html",
    )