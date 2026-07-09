from django.urls import path

from . import views

app_name = "re_acts"

urlpatterns = [
    path("", views.activity_list, name="activity_list"),
    path("my/", views.my_activities, name="my_activities"),
    path("<int:activity_id>/", views.activity_detail, name="activity_detail"),
    path("<int:activity_id>/apply/", views.activity_apply, name="activity_apply"),
]