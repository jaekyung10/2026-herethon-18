from django.urls import path
from .views import *

app_name = 'accounts'

urlpatterns = [
    path('signup/', signup, name="signup"),
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
    path("onboarding/1/", onboarding1, name="onboarding1"),
    path("onboarding/2/", onboarding2, name="onboarding2"),
    path("onboarding/3/", onboarding3, name="onboarding3"),
    path("signup/complete/", signup_complete, name="signup_complete"),
    path("", index, name="index"),
]