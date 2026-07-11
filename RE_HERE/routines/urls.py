from django.urls import path

from . import views


app_name = "routines"

urlpatterns = [
    path("list/", views.routine_list, name="routine_list",),
    path("create/", views.routine_create, name="routine_create",),
    path("<int:routine_id>/update/", views.routine_update, name="routine_update",),
    path("<int:routine_id>/delete/", views.routine_delete, name="routine_delete",),
    path("", views.routine_today, name="routine_today"),

]