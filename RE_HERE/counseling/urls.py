from django.urls import path

from . import views


app_name = "counseling"


urlpatterns = [
    path(
        "", views.counselor_list, name="counselor_list",
    ),

    path(
        "history/", views.counseling_history, name="counseling_history",
    ),

    path(
        "<int:counselor_id>/favorite/", views.toggle_counselor_favorite, name="toggle_counselor_favorite",
    ),

    path(
        "counselors/<int:counselor_id>/report/", views.report_counselor, name="report_counselor",
    ),

    path(
        "<int:counselor_id>/apply/", views.counseling_apply, name="counseling_apply",
    ),

    path(
        "<int:counselor_id>/", views.counselor_detail, name="counselor_detail",
    ),
]