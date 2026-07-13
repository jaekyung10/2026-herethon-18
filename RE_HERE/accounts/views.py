from django.shortcuts import render, redirect
from django.contrib.auth import authenticate
from django.contrib.auth import login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction

from .forms import SignUpForm, LoginForm
from .models import UserProfile


def index(request):
    return render(request, "accounts/index.html")


# 회원가입
def signup(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)

        if form.is_valid():
            phone_number = form.cleaned_data["phone_number"]
            password = form.cleaned_data["password"]
            username = form.cleaned_data["username"]

            if User.objects.filter(username=username).exists():
                form.add_error("username", "이미 사용 중인 아이디입니다.",)

            elif UserProfile.objects.filter(
                phone_number=phone_number
            ).exists():
                form.add_error("phone_number", "이미 가입된 전화번호입니다.",)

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

            request.session["onboarding_user_id"] = user.id
            return redirect("accounts:onboarding1")
    else:
        form = SignUpForm()

    return render(request, "accounts/signup.html", {"form": form})


def get_onboarding_user(request):
    user_id = request.session.get("onboarding_user_id")

    if not user_id:
        return None

    return User.objects.filter(id=user_id).first()


#온보딩1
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
        {"selected_answer": profile.question1},
    )


#온보딩2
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
        {"selected_answer": profile.question2},
    )

#온보딩3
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
        {"selected_answer": profile.question3},
    )


#회원가입 & 온보딩 완료 후
def signup_complete(request):
    user = get_onboarding_user(request)

    if user is None:
        return redirect("accounts:signup")

    profile, _ = UserProfile.objects.get_or_create(user=user)

    if profile.question1 is None:
        return redirect("accounts:onboarding1")

    if profile.question2 is None:
        return redirect("accounts:onboarding2")

    if profile.question3 is None or not profile.is_onboarding_completed:
        return redirect("accounts:onboarding3")

    if request.method == "POST":
        # 온보딩용 세션 제거 후 첫 화면으로 이동
        request.session.pop("onboarding_user_id", None)
        return redirect("accounts:index")

    return render(request, "accounts/signup_complete.html")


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
        {"form": form},
    )

@login_required
def logout_view(request):
    auth_logout(request)
    return redirect("accounts:login")