from django.urls import path

from . import views


app_name = "manager_dashboard"

urlpatterns = [
    path(
        "",
        views.dashboard_home,
        name="home",
    ),
    path(
        "reports/",
        views.report_list,
        name="report_list",
    ),
    path(
        "reports/<int:report_id>/",
        views.report_detail,
        name="report_detail",
    ),
    path(
        "reports/<int:report_id>/resolve/",
        views.resolve_report,
        name="resolve_report",
    ),
    path(
        "reports/<int:report_id>/dismiss/",
        views.dismiss_report,
        name="dismiss_report",
    ),
    path(
        "statistics/",
        views.statistics,
        name="statistics",
    ),
]