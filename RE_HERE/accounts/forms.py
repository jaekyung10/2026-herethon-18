from django import forms
from django.contrib.auth.models import User

from .models import UserProfile


class SignUpForm(forms.Form):
    phone_number = forms.CharField(
        max_length=11,
        label="전화번호",
        widget=forms.TextInput(
            attrs={
                "placeholder": "01012345678",
            }
        ),
    )

    username = forms.CharField(max_length=150, label="아이디", widget=forms.TextInput(attrs={
        "placeholder": "아이디를 입력하세요",
            }
        ),
    )

    password = forms.CharField(
        label="비밀번호",
        widget=forms.PasswordInput(
            attrs={
                "placeholder": "비밀번호를 입력하세요",
            }
        ),
    )

    def clean_phone_number(self):
        phone_number = self.cleaned_data["phone_number"]
        phone_number = phone_number.replace("-", "").replace(" ", "")

        if not phone_number.isdigit():
            raise forms.ValidationError("전화번호는 숫자만 입력해주세요.")

        if len(phone_number) != 11:
            raise forms.ValidationError("전화번호 11자리를 입력해주세요.")

        if UserProfile.objects.filter(
            phone_number=phone_number
        ).exists():
            raise forms.ValidationError("이미 가입된 전화번호입니다.")

        return phone_number

    def clean_username(self):
        username = self.cleaned_data["username"].strip()

        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("이미 사용 중인 아이디입니다.")

        return username


class LoginForm(forms.Form):
    phone_number = forms.CharField(
        max_length=11,
        label="전화번호",
        widget=forms.TextInput(
            attrs={
                "placeholder": "01012345678",
            }
        ),
    )

    password = forms.CharField(
        label="비밀번호",
        widget=forms.PasswordInput(
            attrs={
                "placeholder": "비밀번호를 입력하세요",
            }
        ),
    )

    def clean_phone_number(self):
        phone_number = self.cleaned_data["phone_number"]
        return phone_number.replace("-", "").replace(" ", "")