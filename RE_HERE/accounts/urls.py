from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("signup/", views.signup, name="signup"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    path( "onboarding/1/", views.onboarding1, name="onboarding1",),
    path( "onboarding/2/", views.onboarding2, name="onboarding2",),
    path( "onboarding/3/", views.onboarding3, name="onboarding3", ),
    path( "signup/complete/", views.signup_complete, name="signup_complete", ),

    path("", views.index, name="index"),

    path( "mypage/", views.mypage, name="mypage", ),
    path( "mypage/favorites/activities/", views.favorite_activity_list, name="favorite_activity_list", ),
    path( "mypage/favorites/counselors/", views.favorite_counselor_list, name="favorite_counselor_list",
    ),
    path("mypage/support/", views.support_guide, name="support_guide",),
    path("onboarding/mind-type/", views.mind_type_reveal, name="mind_type_reveal"),
    path("onboarding/routine-setup/", views.routine_setup, name="routine_setup"),
    path("check-phone/", views.check_phone_duplicate, name="check_phone_duplicate"),
    

]